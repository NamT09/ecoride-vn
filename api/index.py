import os
import re
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr
from html import escape
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

try:
    import psycopg
    from psycopg.rows import dict_row
except Exception:
    psycopg = None
    dict_row = None

app = FastAPI(title="Vietnam Fuel Price Calculator", version="3.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

SOURCE_LISTS = [
    "https://moit.gov.vn/tin-tuc/thong-bao",          # official announcements
    "https://moit.gov.vn/tin-tuc/cong-thuong-cong-luan",  # "Một số thông tin về việc điều hành giá xăng dầu"
    "https://moit.gov.vn/tin-tuc",                     # main news feed (both categories above appear here)
]
SOURCE_NAME = "Bộ Công Thương"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; VietnamFuelCalculator/3.0; +https://vercel.com)"
}
REQUEST_TIMEOUT = 20
VN_TZ = timezone(timedelta(hours=7))  # Vietnam (ICT, no DST)


def db():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    if psycopg is None:
        raise RuntimeError("psycopg is not installed")
    return psycopg.connect(url, row_factory=dict_row)


def init_db():
    with db() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS fuel_prices (
            id BIGSERIAL PRIMARY KEY,
            code TEXT NOT NULL,
            name TEXT NOT NULL,
            price_vnd INTEGER NOT NULL CHECK (price_vnd > 0),
            effective_at TIMESTAMPTZ NOT NULL,
            source_name TEXT NOT NULL,
            source_url TEXT NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL,
            UNIQUE(code, effective_at)
        )
        """)
        con.execute("CREATE INDEX IF NOT EXISTS idx_fuel_prices_code_effective ON fuel_prices(code, effective_at DESC)")
        con.execute("""
        CREATE TABLE IF NOT EXISTS test_email_log (
            ip TEXT NOT NULL,
            sent_at TIMESTAMPTZ NOT NULL
        )
        """)
        con.execute("CREATE INDEX IF NOT EXISTS idx_test_email_log_ip_time ON test_email_log(ip, sent_at DESC)")
        con.commit()


def parse_vnd(text: str) -> int:
    cleaned = text.replace(".", "").replace(",", "").replace(" ", "")
    value = int(cleaned)
    if value < 1_000 or value > 100_000:
        raise ValueError(f"Suspicious fuel price: {value}")
    return value


def extract_price(text: str, label: str) -> int:
    # The price must follow the label directly ("Xăng E10RON95-III: không cao hơn 19.845 đồng/lít").
    # [^\d]{0,80}? forbids digits between label and price, so a label mentioned earlier in the page
    # can never "borrow" the price of another fuel type further down.
    pattern = (
        rf"{re.escape(label)}[^\d]{{0,80}}?"
        rf"(\d{{1,3}}(?:[.,]\d{{3}})+)\s*(?:đồng\s*/\s*lít|đ\s*/\s*lít)"
    )
    for m in re.finditer(pattern, text, re.I):
        try:
            return parse_vnd(m.group(1))
        except ValueError:
            continue
    raise ValueError(f"Cannot extract {label}")


_DATE = r"ngày\s*(\d{1,2})\s*(?:tháng\s*|[./-])(\d{1,2})\s*(?:năm\s*|[./-])(\d{4})"
_TIME = r"(\d{1,2})\s*(?:giờ|h|g)\s*(\d{1,2})?\s*['’‘′`´]*"


def _iso(y: int, mo: int, d: int, hh: int, mm: int) -> str:
    datetime(y, mo, d, hh, mm)  # validate
    return f"{y:04d}-{mo:02d}-{d:02d}T{hh:02d}:{mm:02d}:00+07:00"


def parse_effective_at(text: str, title: str) -> str:
    """Effective time of the announcement, e.g. "15 giờ 00’ ngày 12 tháng 11 năm 2026".

    A page mentions several timestamps (previous period, tax measures, ...), so taking the first
    match is unreliable. Collect every "<hour> ngày <date>" and choose:
      1. the one on the same day/month as the title ("... ngày 12/11"), else
      2. the latest one (the new period is always newer than the periods it refers to).
    """
    found = []
    for m in re.finditer(rf"{_TIME}\s*{_DATE}", text, re.I):
        try:
            hh, mm, d, mo, y = int(m.group(1)), int(m.group(2) or 0), int(m.group(3)), int(m.group(4)), int(m.group(5))
            found.append((datetime(y, mo, d, hh, mm), d, mo))
        except ValueError:
            continue

    tm = re.search(r"ngày\s*(\d{1,2})\s*[./-]\s*(\d{1,2})(?:\s*[./-]\s*(\d{4}))?", title, re.I)
    title_dm = (int(tm.group(1)), int(tm.group(2))) if tm else None

    if found:
        same_day = [f for f in found if title_dm and (f[1], f[2]) == title_dm]
        chosen = max(same_day or found, key=lambda f: f[0])[0]
        return _iso(chosen.year, chosen.month, chosen.day, chosen.hour, chosen.minute)

    # Fallback: date in the title (year optional), default time 15:00.
    if tm:
        d, mo = int(tm.group(1)), int(tm.group(2))
        if tm.group(3):
            y = int(tm.group(3))
        else:
            years = re.findall(r"năm\s*(20\d{2})", text)
            y = int(max(set(years), key=years.count)) if years else datetime.now(timezone(timedelta(hours=7))).year
        try:
            return _iso(y, mo, d, 15, 0)
        except ValueError:
            pass

    raise ValueError("Cannot determine effective date")


def _vn_date(y: int, mo: int, d: int):
    try:
        return datetime(y, mo, d, tzinfo=VN_TZ)
    except ValueError:
        return None


def _parse_listing_date(raw: str):
    """Published date of a listing item: "17/12/2026" text, or 20261217 in an image URL."""
    if not raw:
        return None
    for m in re.finditer(r"(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})", raw):
        dt = _vn_date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        if dt:
            return dt
    for m in re.finditer(r"(\d{4})(\d{2})(\d{2})", raw):  # .../upload/2005517/20261217/...
        dt = _vn_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if dt:
            return dt
    return None


def discover_latest_announcement():
    """All fuel-price announcements on MOIT listings, newest first (by published date).

    MOIT publishes the same adjustment in more than one category: the dated
    "Thông tin về việc điều hành giá xăng dầu ngày dd/mm" in "thông báo" and an
    undated "Một số thông tin về việc điều hành giá xăng dầu" in "công luận".
    Ranking by the date in the TITLE (old approach) always lost the undated one,
    so the app kept serving the previous period. Ranking by the PUBLISHED date
    printed on the listing (with the image upload path as fallback) fixes that.
    """
    candidates: dict[str, tuple] = {}
    for list_url in SOURCE_LISTS:
        r = requests.get(list_url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        import unicodedata

        def _plain(text):
            t = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
            return "".join(c for c in t if unicodedata.category(c) != "Mn")

        for article in soup.find_all("article"):
            a = article.find("a", href=True)
            if a is None:
                continue
            title = " ".join(a.get_text(" ", strip=True).split())
            href = urljoin(list_url, a["href"])
            plain = _plain(title or a.get("title") or "")
            if not re.search(r"dieu\s*han\w*\s*gia\s*(?:ban\s*)?xang\s*dau", plain):
                continue
            if not title:  # link text empty: fall back to the title attribute
                title = " ".join((a.get("title") or "").split())

            date_el = article.find(class_="article-date")
            raw_date = date_el.get_text(" ", strip=True) if date_el else ""
            if not raw_date:  # fall back to the upload date in the thumbnail URL
                m = re.search(r"upload/\d+/(\d{8})/", str(article))
                raw_date = m.group(1) if m else ""
            published = _parse_listing_date(raw_date) or _parse_listing_date(title)
            if published is None:
                continue
            prev = candidates.get(href)
            if prev is None or published > prev[0]:
                candidates[href] = (published, title)

    if not candidates:
        raise ValueError("No recent fuel-price announcement found on MOIT listings")

    # newest -> (title, url)
    return max(
        ((title, href) for href, (published, title) in candidates.items()),
        key=lambda th: candidates[th[1]][0],
    )


def _mail_config():
    """Gmail settings from environment variables, or None when not configured.

    GMAIL_USER          the Gmail address that sends the mail
    GMAIL_APP_PASSWORD  a 16-character Google "App password" (NOT the normal account password)
    NOTIFY_EMAIL_TO     optional, one or more recipients separated by comma/space (default: GMAIL_USER)
    """
    user = (os.getenv("GMAIL_USER") or "").strip()
    password = re.sub(r"\s+", "", os.getenv("GMAIL_APP_PASSWORD") or "")
    raw_to = os.getenv("NOTIFY_EMAIL_TO") or user
    recipients = [x for x in re.split(r"[,;\s]+", raw_to) if x]
    if not user or not password or not recipients:
        return None
    return {"user": user, "password": password, "recipients": recipients}


def notification_configured() -> bool:
    return _mail_config() is not None


def _send_email(subject: str, text_body: str, html_body: str):
    cfg = _mail_config()
    if cfg is None:
        return {"configured": False, "sent": False}
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr(("FuelWise Việt Nam", cfg["user"]))
    msg["To"] = ", ".join(cfg["recipients"])
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15, context=ssl.create_default_context()) as smtp:
        smtp.login(cfg["user"], cfg["password"])
        smtp.send_message(msg)
    return {"configured": True, "sent": True, "recipients": len(cfg["recipients"])}


def _fmt_vnd(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _fmt_time(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%H:%M %d/%m/%Y")
    except Exception:
        return iso


def send_email_price_change(changes, effective_at, source_url):
    """Email one alert listing every fuel whose price changed. Missing config is a no-op."""
    if not changes or not notification_configured():
        return {"configured": notification_configured(), "sent": False}

    when = _fmt_time(effective_at)
    text_lines = ["GIÁ XĂNG VỪA THAY ĐỔI", ""]
    rows_html = ""
    for item in changes:
        delta = item["new"] - item["old"]
        direction = "tăng" if delta > 0 else "giảm"
        color = "#d16a55" if delta > 0 else "#22977a"
        text_lines.append(
            f'{item["name"]}: {_fmt_vnd(item["new"])} đ/lít ({direction} {_fmt_vnd(abs(delta))} đ/lít, kỳ trước {_fmt_vnd(item["old"])} đ/lít)'
        )
        rows_html += (
            f'<tr><td style="padding:10px 14px;border-bottom:1px solid #e6ebf3">{escape(item["name"])}</td>'
            f'<td style="padding:10px 14px;border-bottom:1px solid #e6ebf3;text-align:right"><b>{_fmt_vnd(item["new"])} đ/lít</b></td>'
            f'<td style="padding:10px 14px;border-bottom:1px solid #e6ebf3;text-align:right;color:{color}">{direction} {_fmt_vnd(abs(delta))} đ</td></tr>'
        )
    text_lines += ["", f"Hiệu lực: {when}", f"Nguồn: {source_url}", "", "Giá tham chiếu theo thông báo Bộ Công Thương, có thể khác giá bán thực tế tại cây xăng."]
    html_body = (
        '<div style="font-family:Arial,sans-serif;max-width:520px;color:#15213a">'
        '<h2 style="margin:0 0 12px">⛽ Giá xăng vừa thay đổi</h2>'
        f'<table style="border-collapse:collapse;width:100%;font-size:14px">{rows_html}</table>'
        f'<p style="font-size:13px;margin:14px 0 4px">Hiệu lực từ <b>{escape(when)}</b></p>'
        f'<p style="font-size:13px;margin:0"><a href="{escape(source_url, quote=True)}">Xem thông báo của Bộ Công Thương</a></p>'
        '<p style="font-size:11px;color:#78849a;margin-top:16px">Giá tham chiếu, có thể khác giá bán thực tế tại cây xăng. — FuelWise Việt Nam</p>'
        '</div>'
    )
    # Subject: từng giá vừa đổi, nhìn 1 phát thấy hết — "⛽ E5 17.342↓586 · E10 18.044↓689 đ/lít"
    parts = []
    for item in changes:
        delta = item["new"] - item["old"]
        arrow = "↑" if delta > 0 else "↓"
        parts.append(f'{item["name"].split()[0]} {_fmt_vnd(item["new"])}{arrow}{_fmt_vnd(abs(delta))}')
    subject = "⛽ " + " · ".join(parts) + " đ/lít"
    return _send_email(subject, "\n".join(text_lines), html_body)


def send_test_email():
    return _send_email(
        "FuelWise Việt Nam: email thử nghiệm",
        "Gmail đã được cấu hình đúng. Khi giá xăng thay đổi, bạn sẽ nhận email như thế này.",
        '<div style="font-family:Arial,sans-serif"><h3>✅ Gmail đã được cấu hình đúng</h3>'
        '<p>Khi giá xăng thay đổi, bạn sẽ nhận email như thế này.</p></div>',
    )


def collect_prices():
    title, source_url = discover_latest_announcement()
    r = requests.get(source_url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())

    # MOIT has used both RON95-III and E10RON95-III wording in 2026.
    e5 = extract_price(text, "Xăng E5RON92")
    e10 = extract_price(text, "Xăng E10RON95-III")
    if e5 == e10:
        raise ValueError(f"E5 and E10 prices are identical ({e5}); refusing to save")
    effective = parse_effective_at(text, title)

    now = datetime.now(timezone.utc).isoformat()
    values = {
        "E5_RON92": ("E5 RON92", e5),
        "E10_RON95_III": ("E10 RON95-III", e10),
    }

    changes = []
    with db() as con:
        previous_rows = con.execute("""
            SELECT DISTINCT ON (code) code, name, price_vnd
            FROM fuel_prices
            ORDER BY code, effective_at DESC, id DESC
        """).fetchall()
        previous = {row["code"]: row for row in previous_rows}
        for code, (name, new_price) in values.items():
            old_row = previous.get(code)
            if old_row and int(old_row["price_vnd"]) != new_price:
                changes.append({
                    "code": code, "name": name,
                    "old": int(old_row["price_vnd"]), "new": new_price
                })

        for code, (name, price) in values.items():
            con.execute("""
                INSERT INTO fuel_prices
                    (code, name, price_vnd, effective_at, source_name, source_url, updated_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (code, effective_at) DO UPDATE SET
                    price_vnd = EXCLUDED.price_vnd,
                    source_name = EXCLUDED.source_name,
                    source_url = EXCLUDED.source_url,
                    updated_at = EXCLUDED.updated_at
            """, (code, name, price, effective, SOURCE_NAME, source_url, now))
        con.commit()

    notification = {"configured": notification_configured(), "sent": False}
    notification_error = None
    if changes:
        try:
            notification = send_email_price_change(changes, effective, source_url)
        except Exception as exc:
            notification_error = str(exc)

    return {
        "announcement_title": title,
        "source_url": source_url,
        "effective_at": effective,
        "checked_at": now,
        "changes": changes,
        "notification": notification,
        "notification_error": notification_error,
        "prices": [
            {"code": code, "name": name, "price_vnd": price}
            for code, (name, price) in values.items()
        ],
    }


def latest_rows():
    with db() as con:
        return con.execute("""
            SELECT DISTINCT ON (code)
                code, name, price_vnd, effective_at, source_name, source_url, updated_at
            FROM fuel_prices
            ORDER BY code, effective_at DESC, id DESC
        """).fetchall()


def get_last_checked():
    with db() as con:
        row = con.execute("SELECT MAX(updated_at) AS last_checked FROM fuel_prices").fetchone()
        return row["last_checked"] if row else None


def should_refresh(now: datetime | None = None) -> bool:
    """Decide whether a user request should trigger a MOIT check.

    - Normally: re-check when data is older than 6 hours (catches ad-hoc announcements).
    - Thursday, from 15:00 Vietnam time (the regular adjustment slot): if no price with an
      effective time at/after today's 15:00 is stored yet, re-check every 10 minutes.
    """
    now = now or datetime.now(timezone.utc)
    with db() as con:
        row = con.execute(
            "SELECT MAX(updated_at) AS last_checked, MAX(effective_at) AS latest_effective FROM fuel_prices"
        ).fetchone()
    last = row["last_checked"] if row else None
    if last is None:
        return True
    if isinstance(last, str):
        last = datetime.fromisoformat(last.replace("Z", "+00:00"))
    age = (now - last).total_seconds()

    local = now.astimezone(VN_TZ)
    if local.weekday() == 3:  # Thursday
        slot = local.replace(hour=15, minute=0, second=0, microsecond=0)
        if local >= slot:
            latest = row["latest_effective"]
            if isinstance(latest, str):
                latest = datetime.fromisoformat(latest.replace("Z", "+00:00"))
            if latest is None or latest < slot:
                return age >= 10 * 60
    return age >= 6 * 3600


def check_cron_secret(authorization: str | None, x_cron_secret: str | None):
    secret = os.getenv("CRON_SECRET")
    if not secret:
        raise HTTPException(status_code=500, detail="CRON_SECRET is not configured")
    bearer = None
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()
    supplied = bearer or x_cron_secret
    if supplied != secret:
        raise HTTPException(status_code=401, detail="Invalid cron secret")


@app.get("/")
def root():
    return {"name": "Vietnam Fuel Price Calculator", "status": "ok"}


@app.get("/api/health")
def health():
    try:
        init_db()
        return {"status": "ok", "database": "connected", "last_checked": get_last_checked()}
    except Exception as e:
        return {"status": "degraded", "database": "unavailable", "error": str(e)}


@app.get("/api/prices")
def prices(refresh: bool = Query(False)):
    init_db()
    refresh_attempted = False
    refresh_error = None

    # A user request can recover a stale database between scheduled cron runs.
    # A manual refresh (button) is honoured at most once every 30 seconds so it cannot hammer MOIT.
    manual = False
    if refresh:
        last = get_last_checked()
        if isinstance(last, str):
            last = datetime.fromisoformat(last.replace("Z", "+00:00"))
        manual = last is None or (datetime.now(timezone.utc) - last).total_seconds() >= 30
    if manual or should_refresh():
        refresh_attempted = True
        try:
            collect_prices()
        except Exception as e:
            refresh_error = str(e)

    rows = latest_rows()
    if not rows:
        if refresh_error:
            raise HTTPException(status_code=503, detail=f"No price data available: {refresh_error}")
        raise HTTPException(status_code=503, detail="No price data available")

    return {
        "prices": rows,
        "refresh_attempted": refresh_attempted,
        "refresh_error": refresh_error,
        "last_checked": get_last_checked(),
        "notification_configured": notification_configured(),
    }


@app.get("/api/prices/{code}")
def price(code: str):
    init_db()
    with db() as con:
        row = con.execute("""
            SELECT code,name,price_vnd,effective_at,source_name,source_url,updated_at
            FROM fuel_prices
            WHERE code=%s
            ORDER BY effective_at DESC, id DESC
            LIMIT 1
        """, (code,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Fuel type not found")
    return dict(row)


@app.get("/api/history")
def history(
    limit: int = Query(100, ge=1, le=500),
    code: str | None = Query(None),
):
    """Return confirmed price records in chronological order for charting."""
    init_db()
    allowed = {"E5_RON92", "E10_RON95_III"}
    if code and code not in allowed:
        raise HTTPException(status_code=400, detail="Unsupported fuel code")
    with db() as con:
        if code:
            rows = con.execute("""
                SELECT code,name,price_vnd,effective_at,source_name,source_url,updated_at
                FROM (
                    SELECT DISTINCT ON (code, effective_at)
                        code,name,price_vnd,effective_at,source_name,source_url,updated_at,id
                    FROM fuel_prices
                    WHERE code=%s
                    ORDER BY code,effective_at,id DESC
                ) AS deduplicated
                ORDER BY effective_at DESC
                LIMIT %s
            """, (code, limit)).fetchall()
        else:
            rows = con.execute("""
                SELECT code,name,price_vnd,effective_at,source_name,source_url,updated_at,id
                FROM (
                    SELECT DISTINCT ON (code, effective_at)
                        code,name,price_vnd,effective_at,source_name,source_url,updated_at,id
                    FROM fuel_prices
                    ORDER BY code,effective_at,id DESC
                ) AS deduplicated
                ORDER BY effective_at DESC
                LIMIT %s
            """, (limit,)).fetchall()
    rows = list(reversed(rows))
    return {"history": rows, "count": len(rows)}


def _update_prices(
    authorization: str | None,
    x_cron_secret: str | None,
):
    check_cron_secret(authorization, x_cron_secret)
    try:
        init_db()
        result = collect_prices()
        return {"status": "updated", **result}
    except Exception as e:
        # Never overwrite known-good data when scraping fails.
        raise HTTPException(status_code=502, detail=f"Price update failed: {e}")


@app.get("/api/cron/update-prices")
def cron_update_prices_get(
    authorization: str | None = Header(default=None),
    x_cron_secret: str | None = Header(default=None),
):
    # Vercel Cron invokes the configured path with HTTP GET.
    return _update_prices(authorization, x_cron_secret)


@app.post("/api/cron/update-prices")
def cron_update_prices_post(
    authorization: str | None = Header(default=None),
    x_cron_secret: str | None = Header(default=None),
):
    # POST remains available for manual testing.
    return _update_prices(authorization, x_cron_secret)


def _test_email(authorization: str | None, x_cron_secret: str | None):
    check_cron_secret(authorization, x_cron_secret)
    if not notification_configured():
        raise HTTPException(status_code=400, detail="Gmail chưa được cấu hình: cần GMAIL_USER và GMAIL_APP_PASSWORD")
    try:
        return {"status": "sent", **send_test_email()}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gửi email thất bại: {e}")


@app.get("/api/cron/test-email")
def test_email_get(
    authorization: str | None = Header(default=None),
    x_cron_secret: str | None = Header(default=None),
):
    return _test_email(authorization, x_cron_secret)


@app.post("/api/cron/test-email")
def test_email_post(
    authorization: str | None = Header(default=None),
    x_cron_secret: str | None = Header(default=None),
):
    return _test_email(authorization, x_cron_secret)


def _client_ip(request: Request) -> str:
    """Real client IP. Vercel puts it in x-forwarded-for."""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip() or "unknown"
    return request.client.host if request.client else "unknown"


def _throttle_test_email(ip: str, min_interval_seconds: int = 60) -> bool:
    """True if this IP may send another test email now (max 1 per window)."""
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=min_interval_seconds)).isoformat()
    with db() as con:
        row = con.execute(
            "SELECT MAX(sent_at) AS last FROM test_email_log WHERE ip = %s AND sent_at > %s",
            (ip, cutoff),
        ).fetchone()
        return row is None or row.get("last") is None


def _log_test_email(ip: str):
    with db() as con:
        con.execute(
            "INSERT INTO test_email_log (ip, sent_at) VALUES (%s, %s)",
            (ip, datetime.now(timezone.utc).isoformat()),
        )
        con.execute("DELETE FROM test_email_log WHERE sent_at < (NOW() - INTERVAL '7 days')")
        con.commit()


@app.api_route("/api/test-email", methods=["GET", "POST"])
def public_test_email(request: Request):
    """Email thử một chạm cho UI. KHÔNG cần CRON_SECRET: người nhận cố định
    (NOTIFY_EMAIL_TO / GMAIL_USER) và giới hạn 1 mail / 60s / IP nên không lạm dụng được."""
    ip = _client_ip(request)
    if not _throttle_test_email(ip, 60):
        raise HTTPException(status_code=429, detail="Vừa gửi email thử rồi — đợi 60 giây rồi thử lại.")
    if not notification_configured():
        raise HTTPException(status_code=400, detail="Gmail chưa được cấu hình: cần GMAIL_USER và GMAIL_APP_PASSWORD")
    try:
        result = send_test_email()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gửi email thất bại: {e}")
    _log_test_email(ip)
    return {"status": "sent", **result}

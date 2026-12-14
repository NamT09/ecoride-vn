const $ = (id) => document.getElementById(id);
const fuelEl = $("fuel"), amountEl = $("amount"), litersEl = $("liters");
const unitEl = $("unitPrice"), litersResultEl = $("litersResult"), totalResultEl = $("totalResult");
const statusEl = $("status"), updatedEl = $("updatedAt"), sourceEl = $("source");
const refreshBtn = $("refreshBtn");
const money = n => new Intl.NumberFormat("vi-VN", {maximumFractionDigits:0}).format(Math.round(n)) + " đ";
const number = n => new Intl.NumberFormat("vi-VN", {minimumFractionDigits:0,maximumFractionDigits:3}).format(n);
let prices = [], historyRows = [], mode = "money", rangeMonths = 3, currentPrice = null;

function formatDate(value) {
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? "chưa xác định" : d.toLocaleString("vi-VN", {dateStyle:"short",timeStyle:"short"});
}
function amountValue() { return Number((amountEl.value || "").replace(/\D/g,"")) || 0; }
function formatAmountInput() {
  const digits = amountEl.value.replace(/\D/g,"");
  amountEl.value = digits ? new Intl.NumberFormat("vi-VN").format(Number(digits)) : "";
}
function renderCalculator() {
  currentPrice = prices.find(p => p.code === fuelEl.value) || null;
  if (!currentPrice) return;
  unitEl.textContent = money(currentPrice.price_vnd) + "/lít";
  const amount = amountValue(), liters = Number(litersEl.value) || 0;
  litersResultEl.textContent = amount > 0 ? number(amount / currentPrice.price_vnd) : "—";
  totalResultEl.textContent = liters > 0 ? money(liters * currentPrice.price_vnd) : "—";
  updatedEl.textContent = `Hiệu lực: ${formatDate(currentPrice.effective_at)} · Kiểm tra: ${formatDate(currentPrice.updated_at)}`;
  sourceEl.href = currentPrice.source_url || "https://moit.gov.vn/tin-tuc/thong-bao";
}
function setMode(next) {
  mode = next;
  $("moneyPanel").hidden = mode !== "money";
  $("litersPanel").hidden = mode !== "liters";
  $("moneyMode").classList.toggle("active", mode === "money");
  $("litersMode").classList.toggle("active", mode === "liters");
  $("moneyMode").setAttribute("aria-selected", String(mode === "money"));
  $("litersMode").setAttribute("aria-selected", String(mode === "liters"));
  renderCalculator();
}
function saveCalculation(label, result) {
  const item = {label, result, fuel: currentPrice?.name || "", time: Date.now()};
  let items = [];
  try { items = JSON.parse(localStorage.getItem("fuelwise-calculations") || "[]"); } catch {}
  items.unshift(item); localStorage.setItem("fuelwise-calculations", JSON.stringify(items.slice(0,5)));
  renderCalculationHistory();
}
function renderCalculationHistory() {
  let items = [];
  try { items = JSON.parse(localStorage.getItem("fuelwise-calculations") || "[]"); } catch {}
  $("calcHistory").textContent = items.length
    ? items.map(x => `${x.label} → ${x.result}`).join(" · ")
    : "Các phép tính gần đây sẽ hiển thị tại đây trên thiết bị của bạn.";
}
function setPrices(data, manual) {
  prices = data.prices || [];
  if (!prices.length) throw new Error("Không có dữ liệu giá");
  const previous = fuelEl.value;
  fuelEl.innerHTML = prices.map(p => `<option value="${p.code}">${p.name}</option>`).join("");
  if (prices.some(p => p.code === previous)) fuelEl.value = previous;
  renderCalculator();
  statusEl.classList.remove("status-error");
  if (data.refresh_error) {
    statusEl.classList.add("status-error");
    statusEl.textContent = "Đang dùng giá đã lưu; lần kiểm tra nguồn mới chưa thành công.";
  } else if (data.refresh_attempted) statusEl.textContent = "Đã kiểm tra và đồng bộ giá mới nhất.";
  else if (manual) statusEl.textContent = "Giá vừa được kiểm tra gần đây, đang dùng dữ liệu mới nhất.";
  else statusEl.textContent = "Đã tải giá tham chiếu mới nhất.";
  $("notifyStatus").textContent = "Thông báo Gmail " + (data.notification_configured ? "đã được cấu hình." : "chưa được cấu hình trên máy chủ.");
}
async function load(forceRefresh = false) {
  refreshBtn.disabled = true;
  if (forceRefresh) statusEl.textContent = "Đang kiểm tra giá mới từ Bộ Công Thương…";
  try {
    const response = await fetch(forceRefresh ? "/api/prices?refresh=true" : "/api/prices", {cache:"no-store"});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "API error");
    setPrices(data, forceRefresh);
  } catch (error) {
    statusEl.classList.add("status-error");
    statusEl.textContent = "Không tải được giá. Vui lòng thử lại sau.";
    unitEl.textContent = "—";
  } finally { refreshBtn.disabled = false; }
}
function drawChart(rows) {
  const host = $("chart");
  const cutoff = new Date(); cutoff.setMonth(cutoff.getMonth() - rangeMonths);
  const filtered = rows.filter(r => new Date(r.effective_at) >= cutoff);
  if (!filtered.length) {
    host.innerHTML = `<div class="chart-empty">Chưa có dữ liệu lịch sử trong khoảng thời gian này.<br>Dữ liệu sẽ xuất hiện sau các kỳ cập nhật giá tiếp theo.</div>`;
    return;
  }
  const codes = ["E5_RON92","E10_RON95_III"];
  const series = codes.map(code => filtered.filter(r => r.code === code).sort((a,b)=>new Date(a.effective_at)-new Date(b.effective_at)));
  const all = series.flat();
  if (!all.length) { host.innerHTML = '<div class="chart-empty">Chưa có dữ liệu biểu đồ.</div>'; return; }
  const vals = all.map(x=>Number(x.price_vnd));
  const min = Math.floor((Math.min(...vals)-500)/500)*500, max = Math.ceil((Math.max(...vals)+500)/500)*500;
  const width=640,height=230,left=58,right=16,top=16,bottom=35,plotW=width-left-right,plotH=height-top-bottom;
  const dates = [...new Set(all.map(x=>new Date(x.effective_at).getTime()))].sort((a,b)=>a-b);
  const x = t => left + (dates.length===1 ? plotW/2 : (dates.indexOf(t)/(dates.length-1))*plotW);
  const y = v => top + (max-v)/(max-min || 1)*plotH;
  let svg = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Biểu đồ lịch sử giá xăng E5 và E10">`;
  for(let i=0;i<5;i++){const val=min+(max-min)*i/4, yy=y(val);svg+=`<line x1="${left}" y1="${yy}" x2="${width-right}" y2="${yy}" stroke="var(--line)" stroke-dasharray="3 5"/><text x="${left-9}" y="${yy+4}" text-anchor="end" fill="var(--muted)" font-size="10">${Math.round(val/1000*10)/10}k</text>`;}
  const colors=["#2cb8a0","#5276e8"];
  series.forEach((items,index)=>{
    if(!items.length)return;
    const points=items.map(r=>`${x(new Date(r.effective_at).getTime())},${y(Number(r.price_vnd))}`).join(" ");
    svg+=`<polyline points="${points}" fill="none" stroke="${colors[index]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`;
    items.forEach(r=>{const xx=x(new Date(r.effective_at).getTime()), yy=y(Number(r.price_vnd));svg+=`<circle cx="${xx}" cy="${yy}" r="4" fill="${colors[index]}" stroke="var(--panel)" stroke-width="2"><title>${r.name}: ${money(r.price_vnd)} · ${formatDate(r.effective_at)}</title></circle>`;});
  });
  const labels=[dates[0],dates[Math.floor((dates.length-1)/2)],dates[dates.length-1]];
  labels.forEach(t=>{const d=new Date(t);svg+=`<text x="${x(t)}" y="${height-9}" text-anchor="middle" fill="var(--muted)" font-size="10">${d.toLocaleDateString("vi-VN",{month:"2-digit",day:"2-digit"})}</text>`;});
  svg+="</svg>";host.innerHTML=svg;
}
function renderStats(rows) {
  for(const [code,prefix] of [["E5_RON92","e5"],["E10_RON95_III","e10"]]){
    const items=rows.filter(r=>r.code===code).sort((a,b)=>new Date(a.effective_at)-new Date(b.effective_at));
    const latest=items.at(-1), previous=items.at(-2);
    $(prefix+"Latest").textContent=latest?money(latest.price_vnd):"—";
    const delta=latest&&previous?Number(latest.price_vnd)-Number(previous.price_vnd):null;
    const el=$(prefix+"Change");
    el.className=delta===null?"":delta>0?"up":delta<0?"down":"";
    el.textContent=delta===null?"Chưa đủ dữ liệu":delta===0?"Không đổi":`${delta>0?"Tăng":"Giảm"} ${money(Math.abs(delta))} so với kỳ trước`;
  }
}
async function loadHistory() {
  try{
    const r=await fetch("/api/history?limit=500",{cache:"no-store"});const data=await r.json();
    if(!r.ok)throw new Error("history");
    historyRows=data.history||[];renderStats(historyRows);drawChart(historyRows);
  }catch{ $("chart").innerHTML='<div class="chart-empty">Chưa thể tải lịch sử giá. Vui lòng thử lại sau.</div>'; }
}
fuelEl.addEventListener("change",()=>{renderCalculator();const chip=unitEl.closest(".price-chip");if(chip){chip.classList.remove("pop");void chip.offsetWidth;chip.classList.add("pop");}});
amountEl.addEventListener("input",()=>{formatAmountInput();renderCalculator();});
litersEl.addEventListener("input",renderCalculator);
$("moneyMode").addEventListener("click",()=>setMode("money"));
$("litersMode").addEventListener("click",()=>setMode("liters"));
$("presets").addEventListener("click",e=>{const btn=e.target.closest("[data-amount]");if(!btn)return;amountEl.value=Number(btn.dataset.amount).toLocaleString("vi-VN");document.querySelectorAll(".presets button").forEach(b=>b.classList.toggle("selected",b===btn));renderCalculator();saveCalculation(money(Number(btn.dataset.amount)),number(Number(btn.dataset.amount)/(currentPrice?.price_vnd||1))+" lít");});
amountEl.addEventListener("change",()=>{const n=amountValue();if(n&&currentPrice)saveCalculation(money(n),number(n/currentPrice.price_vnd)+" lít");});
litersEl.addEventListener("change",()=>{const n=Number(litersEl.value);if(n>0&&currentPrice)saveCalculation(number(n)+" lít",money(n*currentPrice.price_vnd));});
refreshBtn.addEventListener("click",()=>load(true));
document.querySelectorAll("[data-range]").forEach(btn=>btn.addEventListener("click",()=>{rangeMonths=Number(btn.dataset.range);document.querySelectorAll("[data-range]").forEach(b=>b.classList.toggle("selected",b===btn));drawChart(historyRows);}));
$("themeBtn").addEventListener("click",()=>{document.body.classList.toggle("dark");const dark=document.body.classList.contains("dark");localStorage.setItem("fuelwise-theme",dark?"dark":"light");$("themeBtn").textContent=dark?"☀":"☾";});
$("clearHistory").addEventListener("click",()=>{localStorage.removeItem("fuelwise-calculations");renderCalculationHistory();});
if(localStorage.getItem("fuelwise-theme")==="dark"){document.body.classList.add("dark");$("themeBtn").textContent="☀";}
renderCalculationHistory();load();loadHistory();
setInterval(()=>load(false),30*60*1000);

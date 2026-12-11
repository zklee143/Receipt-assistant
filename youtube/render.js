// 장면별 PNG 프레임 렌더링 (Playwright/Chromium)
const { chromium } = require('playwright');
const fs = require('fs');
const [,, jsonPath, outDir, mode] = process.argv;   // mode: long | short
const data = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));
const W = mode === 'short' ? 1080 : 1920, H = mode === 'short' ? 1920 : 1080;
const esc = s => String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\n/g,'<br>');

const css = `
*{margin:0;padding:0;box-sizing:border-box}
body{word-break:keep-all;width:${W}px;height:${H}px;font-family:'WenQuanYi Zen Hei',sans-serif;color:#fff;overflow:hidden;
 background:radial-gradient(circle at 80% 15%,#1d4e89 0,#0b1f3a 55%,#06142a 100%);position:relative}
.grid-bg{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.04) 1px,transparent 1px);background-size:60px 60px}
.brand{position:absolute;top:${mode==='short'?90:50}px;left:${mode==='short'?70:90}px;font-size:${mode==='short'?34:28}px;color:#7fd3ff;letter-spacing:2px}
.brand b{color:#ffc857}
.prog{position:absolute;top:0;left:0;height:8px;background:linear-gradient(90deg,#ffc857,#7fd3ff)}
.wrap{position:absolute;left:${mode==='short'?70:120}px;right:${mode==='short'?70:120}px;top:${mode==='short'?260:150}px}
.tag{display:inline-block;background:#ffc857;color:#0b1f3a;font-weight:bold;padding:${mode==='short'?'14px 34px':'8px 22px'};border-radius:40px;font-size:${mode==='short'?52:30}px;margin-bottom:${mode==='short'?40:26}px}
h1{font-size:${mode==='short'?112:76}px;line-height:1.25;margin-bottom:${mode==='short'?70:44}px;text-shadow:0 4px 20px rgba(0,0,0,.4)}
h1.hero{font-size:${mode==='short'?118:104}px;margin-top:${mode==='short'?200:90}px}
ul{list-style:none}
li{font-size:${mode==='short'?52:42}px;padding:${mode==='short'?'30px 36px':'20px 30px'};margin-bottom:${mode==='short'?28:18}px;background:rgba(255,255,255,.07);border-left:8px solid #7fd3ff;border-radius:10px}
.code{font-family:monospace;font-size:${mode==='short'?40:38}px;background:#02101f;color:#9fffb0;padding:26px 32px;border-radius:12px;margin-bottom:30px;border:1px solid #2b5c8f}
.g{display:grid;grid-template-columns:repeat(${mode==='short'?2:4},1fr);gap:${mode==='short'?30:24}px}
.g div{background:rgba(127,211,255,.12);border:2px solid #7fd3ff;border-radius:16px;text-align:center;font-size:${mode==='short'?54:38}px;padding:${mode==='short'?'60px 10px':'44px 10px'}}
.calc{background:#fff;color:#0b1f3a;border-radius:18px;padding:${mode==='short'?'40px 50px':'30px 50px'};width:${mode==='short'?'100%':'1100px'}}
.calc div{display:flex;justify-content:space-between;font-size:${mode==='short'?58:48}px;padding:${mode==='short'?'34px 0':'22px 0'};border-bottom:2px dashed #c9d3e0}
.calc div:last-child{border:none;color:#c0392b;font-weight:bold}
.note{margin-top:20px;font-size:${mode==='short'?36:28}px;color:#9fb6d1}
.mock{background:#fff;color:#1a1a1a;border-radius:10px;width:${mode==='short'?'100%':'1150px'};font-size:${mode==='short'?30:27}px;box-shadow:0 20px 50px rgba(0,0,0,.5);overflow:hidden}
.mock .t{padding:22px 30px;font-weight:bold;font-size:1.3em;border-bottom:3px solid #0b1f3a}
.mock .t small{display:block;font-weight:normal;font-size:.7em;color:#555}
.mock .s{background:#132f57;color:#fff;padding:12px 30px;font-weight:bold}
.mock table{width:100%;border-collapse:collapse}
.mock td,.mock th{padding:10px 30px;border-bottom:1px solid #ddd;text-align:left}
.mock th{background:#eef2f7}
.mock .r{text-align:right}
.mock .sum{background:#fff6dd;font-weight:bold}
.cap{position:absolute;left:0;right:0;bottom:${mode==='short'?260:60}px;text-align:center}
.cap span{display:inline-block;background:rgba(0,0,0,.72);padding:${mode==='short'?'22px 36px':'16px 34px'};border-radius:12px;font-size:${mode==='short'?50:44}px;max-width:${mode==='short'?940:1700}px;line-height:1.4}
`;
const mock = `<div class="mock"><div class="t">항공권 결제 내역서<small>Flight Ticket Payment Statement · 예시</small></div>
<div class="s">항공권 1 · 탑승객 HONG GILDONG</div>
<table><tr><th>구분</th><th>편명</th><th>구간</th><th>좌석</th></tr>
<tr><td>가는 편</td><td>XX 123</td><td>ICN → ATL</td><td>32A</td></tr>
<tr><td>오는 편</td><td>XX 456</td><td>ATL → ICN</td><td>32A</td></tr></table>
<div class="s">CHARGES</div>
<table><tr><td>기본 운임</td><td class="r">$600.00</td></tr><tr><td>세금·수수료</td><td class="r">$100.00</td></tr>
<tr class="sum"><td>TICKET AMOUNT</td><td class="r">$700.00</td></tr></table></div>`;

function page(sc, cap, idx, total) {
  sc.points = sc.points || [];
  let body = '';
  if (sc.tag) body += `<div class="tag">${esc(sc.tag)}</div>`;
  const hero = !sc.points.length && !sc.grid && !sc.calc && !sc.mock && !sc.code;
  body += `<h1 class="${hero?'hero':''}">${esc(sc.h)}</h1>`;
  if (sc.code) body += `<div class="code">${esc(sc.code)}</div>`;
  if (sc.grid) body += `<div class="g">${sc.grid.map(x=>`<div>${esc(x)}</div>`).join('')}</div>`;
  if (sc.calc) body += `<div class="calc">${sc.calc.map(r=>`<div><span>${esc(r[0])}</span><span>${esc(r[1])}</span></div>`).join('')}</div><div class="note">${esc(sc.note||'')}</div>`;
  if (sc.mock) body += mock;
  if (sc.points.length) body += `<ul>${sc.points.map(p=>`<li>${esc(p)}</li>`).join('')}</ul>`;
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${css}</style></head><body>
<div class="grid-bg"></div><div class="prog" style="width:${(idx+1)/total*100}%"></div>
<div class="brand"><b>AI</b> 비서 활용법</div><div class="wrap">${body}</div>
<div class="cap"><span>${esc(cap)}</span></div></body></html>`;
}

(async () => {
  fs.mkdirSync(outDir, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: W, height: H } });
  const list = [];
  const n = data.scenes.length;
  for (let i = 0; i < n; i++) {
    const sc = data.scenes[i];
    for (let j = 0; j < sc.cap.length; j++) {
      await p.setContent(page(sc, sc.cap[j], i, n));
      const f = `${outDir}/s${String(i).padStart(2,'0')}_${j}.png`;
      await p.screenshot({ path: f });
      list.push({ file: f, scene: i, text: sc.cap[j] });
    }
  }
  fs.writeFileSync(`${outDir}/frames.json`, JSON.stringify(list, null, 1));
  await b.close();
  console.log(list.length, 'frames');
})();

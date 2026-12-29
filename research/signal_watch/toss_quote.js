// 토스증권 종목 화면을 클라우드 브라우저로 열어, 화면이 받는 시세(기준가·현재가·시고저)를 JSON 한 줄로 찍는다. 로그인하지 않고 읽기만 한다.
// 사용: node toss_quote.js SOXL KORU   필요한 허용 주소: www·wts-info-api·wts-api·cdn-api·wts-cert-api·tuba-static.tossinvest.com, static.toss.im (2026-12-30 허락)
const { chromium } = require('playwright');
const CODE = { SOXL: 'US20100311002', KORU: 'US20130410003', SOXS: 'US20100311003' };
(async () => {
  const out = {}, b = await chromium.launch();
  try {
    const c = await b.newContext({ locale: 'ko-KR', timezoneId: 'Asia/Seoul' });
    await Promise.all(process.argv.slice(2).map(async t => {
      const p = await c.newPage(), code = CODE[t];
      const hit = p.waitForResponse(r => r.status() === 200 && r.url().includes('/stock-prices/detail?') && r.url().includes(code), { timeout: 35000 });
      hit.catch(() => {});
      try {
        await p.goto(`https://www.tossinvest.com/stocks/${code}/order`, { waitUntil: 'domcontentloaded', timeout: 30000 });
        const q = (await (await hit).json()).result.prices.find(x => x.productCode === code);
        out[t] = { time: q.tradeDateTime, base: q.base, close: q.close, open: q.open, high: q.high, low: q.low };
      } catch (e) { out[t] = { error: String(e.message).split('\n')[0].slice(0, 160) }; }
    }));
  } finally { await b.close(); }
  console.log(JSON.stringify(out));
})().catch(e => { console.log(JSON.stringify({ error: String(e.message).split('\n')[0].slice(0, 160) })); });

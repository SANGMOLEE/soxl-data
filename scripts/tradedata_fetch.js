// 관세청 수출입무역통계(tradedata.go.kr) — HS 8542 월별 수출입 + HSK 10단위 4품목 받아오기
// 쓰는 법: 브라우저에서 https://tradedata.go.kr/cts/index.do 를 연 뒤, 이 파일 내용을 그대로 실행한다
//          (Claude: 내장 브라우저 javascript_tool). 마지막 줄의 기간(YYYYMM)만 바꾼다. 한 번에 60개월까지.
// 결과: JSON 문자열 → scripts/update_export_8542.py 의 --json 입력으로 저장해 쓴다.
// 로그인은 필요 없다(2026-12-07 확인). 로그인·보안문자 화면이 뜨면 멈추고 사람에게 요청한다.
(async (fr, to) => {
  if (typeof ets_f_prccMenuLoad !== 'function' || !window.$ || !$.fn.kcs4gAjax) {
    throw new Error('tradedata.go.kr 첫 화면이 아님 또는 사이트 구조 변경');
  }
  ets_f_prccMenuLoad('/cts/hmpg/openETS0100019Q.do', { menuId: 'ETS_MNK_10200000' });
  await new Promise(r => setTimeout(r, 3500));
  const q = (col, hs) => new Promise((res, rej) => {
    $.fn.kcs4gAjax({
      url: '/cts/hmpg/retrieveTrade.do', type: 'POST', dataType: 'json',
      data: { tradeKind: 'ETS_MNK_1020000A', priodKind: 'MON', priodFr: fr, priodTo: to, statsBase: 'acptDd',
              ttwgTpcd: '1000', hsSgnGrpCol: col, hsSgnWhrCol: col, hsSgn: hs, showPagingLine: 100,
              sortColumn: '', sortOrder: '' },
      success: d => res(d), error: (x, s, e) => rej(new Error(s + ' ' + e))
    });
  });
  const num = s => Number(String(s == null ? '' : s).replace(/[,\s]/g, ''));
  const isMonth = i => /^\d{4}\.\d{2}$/.test(String(i.priodTitle || '').trim());
  const ym = i => String(i.priodTitle).trim().replace('.', '-');
  const a = await q('HS4_SGN', '8542');
  const hs4 = (a.items || []).filter(isMonth).map(i => ({
    ym: ym(i), exp_ton: num(i.expTtwg), exp_amt: num(i.expUsdAmt),
    imp_ton: num(i.impTtwg), imp_amt: num(i.impUsdAmt), bal: num(i.cmtrBlncAmt)
  }));
  const b = await q('HS10_SGN', '8542311000,8542321010,8542321030,8542323000');
  const hs10 = (b.items || []).filter(isMonth).map(i => ({
    ym: ym(i), code: String(i.hsSgn), name: String(i.korePrlstNm || ''), ton: num(i.expTtwg), amt: num(i.expUsdAmt)
  }));
  return JSON.stringify({ source: 'tradedata.go.kr retrieveTrade.do (acptDd, 천달러/톤)',
                          fetched_at: new Date().toISOString(), fr, to, hs4, hs10 });
})('202608', '202612');

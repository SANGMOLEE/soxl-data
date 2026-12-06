"""2026-12-06 사이클 저점 갱신 보고서의 수치 재현 (저장소 자료만 사용)."""
import numpy as np, pandas as pd
D = 'data/'
PEAK, PEAK_DATE = 14634.7, '2026-06-22'
s = pd.read_csv(D+'prices/SOX.csv', index_col=0, parse_dates=True)
l = pd.read_csv(D+'prices/SOXL.csv', index_col=0, parse_dates=True)
last = s.index[-1]
print('기준일', last.date(), 'SOX', round(s.close.iloc[-1], 2), 'SOXL', round(l.close.iloc[-1], 2))
print('고점 뒤 개월', round((last - pd.Timestamp(PEAK_DATE)).days / 30.44, 2))
sl = s.loc[PEAK_DATE:]
print('최저 종가', sl.close.idxmin().date(), round(sl.close.min(), 2), f'{sl.close.min()/PEAK-1:.1%}')
print('최저 장중', sl.low.idxmin().date(), round(sl.low.min(), 2), f'{sl.low.min()/PEAK-1:.1%}')
after = s.loc[sl.low.idxmin():]
print('저점 뒤 최고 장중', round(after.high.max(), 2), f'+{after.high.max()/sl.low.min()-1:.1%}',
      '최고 종가', round(after.close.max(), 2), f'+{after.close.max()/sl.close.min()-1:.1%} (최저 종가 대비)')
for n, x in [('SOX', s), ('SOXL', l)]:
    r = np.log(x.close).diff()
    print(n, '실현 일변동성 10일', f'{r.iloc[-10:].std():.1%}', '20일', f'{r.iloc[-20:].std():.1%}')
for f in ['VIXCLS', 'BAMLH0A0HYM2', 'NFCI', 'T10Y2Y']:
    m = pd.read_csv(D+f'macro/{f}.csv')
    print(f, m.date.iloc[-1], m.value.iloc[-1], '| 8주 전', m.value.iloc[-9] if f == 'NFCI' else '')
fg = pd.read_csv(D+'sentiment/fear_greed.csv'); print('공포탐욕', fg.iloc[-1, 0], fg.iloc[-1, 1])
e = pd.read_csv(D+'manual/korea_export_8542.csv', encoding='utf-8-sig').set_index('기간')['수출 금액'] / 1e5
print('HS8542 최근(억달러)', e.loc['2026-06':].round(1).to_dict())
print('C1 첫 4점(+15% 이하) 필요 월 수출액(억달러):',
      {m: round(1.15 * e[f'{int(m[:4])-1}{m[4:]}'], 1) for m in ['2026-12', '2027-02', '2027-03', '2027-05', '2027-06']})

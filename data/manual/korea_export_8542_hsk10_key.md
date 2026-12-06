# korea_export_8542_hsk10_key.csv

- 출처: 관세청 수출입무역통계(tradedata.go.kr) 품목별 수출, HSK 10단위, 월별, 수리일 기준
- 수집: 2026-12-07 KST, 브라우저에서 `/cts/hmpg/retrieveTrade.do` 직접 조회 (hsSgnGrpCol/hsSgnWhrCol=HS10_SGN)
- 범위: 2022-01 ~ 2026-10 (매월 15일 전후 확정치로 한 줄씩 추가)
- 단위: `amt_*` 백만 달러, `ton_*` 톤

| 열 접미사 | HSK | 품목 |
|---|---|---|
| 311000 | 8542.31-1000 | 모노리식 집적회로 (8542.31 프로세서·컨트롤러 소호) |
| 321010 | 8542.32-1010 | D램 |
| 321030 | 8542.32-1030 | 플래시 메모리 |
| 323000 | 8542.32-3000 | 복합구조칩(MCP) |

- 용도: 수출 단가의 품목 구성(믹스) 효과 점검, 고정믹스 가격지수 계산 (사이클 연구 I층 후보)

## 갱신 방법 (2026-12-07~)

1. 브라우저에서 https://tradedata.go.kr/cts/index.do 를 열고 `scripts/tradedata_fetch.js`를 실행한다(마지막 줄 기간만 바꿈). 로그인 불필요.
2. 나온 JSON을 파일로 저장해 `python3 scripts/update_export_8542.py --json <파일>` → 새 달 추가, 소급 수정 반영, 이상값 점검.
3. `python3 scripts/trough_timing_alarm.py`로 관문 판정 확인 후 커밋.

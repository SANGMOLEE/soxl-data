#!/usr/bin/env python3
"""
관세청 HS 8542 월별 수출 자료 갱신기 (2026-12-07 작성, SOXL 사이클 연구방)

흐름: 브라우저에서 scripts/tradedata_fetch.js 실행 → 나온 JSON을 파일로 저장 → 이 스크립트로 반영.
  python3 scripts/update_export_8542.py --json fetched.json [--dry-run]

반영 대상
  data/manual/korea_export_8542.csv          (UTF-8 BOM) 기간,HS코드,품목명,수출 중량(톤),수출 금액(천달러),수입 중량,수입 금액,무역수지
  data/manual/korea_export_8542_hsk10_key.csv (UTF-8)    ym, amt_<6자리>(백만 달러), ton_<6자리>(톤)

규칙
  - 새 달은 추가, 이미 있는 달은 값이 다르면 덮어쓰고 "수정" 목록에 남긴다(관세청 확정치 소급 수정 대비).
  - 점검: 금액·중량이 0 이하이면 중단. 3개월 단가가 전월 대비 ±40% 넘게 움직이면 경고(중단하지 않음).
  - HSK10 4품목 금액 합이 HS4 전체보다 크면 중단(자료 꼬임).
출력: 첫 줄 UPDATED / NO_CHANGE / ERROR, 그 아래 요약.
"""
import argparse, json, os, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(ROOT, "data", "manual", "korea_export_8542.csv")
KEY = os.path.join(ROOT, "data", "manual", "korea_export_8542_hsk10_key.csv")
CODES = ["8542311000", "8542321010", "8542321030", "8542323000"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    raw = json.load(open(a.json, encoding="utf-8"))
    if isinstance(raw, str):
        raw = json.loads(raw)
    hs4 = raw.get("hs4", []); hs10 = raw.get("hs10", [])
    if not hs4:
        print("NO_CHANGE"); print(f"받은 HS4 자료 없음 (조회 {raw.get('fr')}~{raw.get('to')}) — 아직 공표 전일 수 있음"); return

    for r in hs4:
        if not (r["exp_amt"] > 0 and r["exp_ton"] > 0):
            print("ERROR"); print(f"{r['ym']} 금액·중량 이상: {r}"); sys.exit(1)

    m = pd.read_csv(MAIN, encoding="utf-8-sig", dtype={"기간": str})
    added, revised = [], []
    for r in hs4:
        row = {"기간": r["ym"], "HS코드": 8542, "품목명": "전자집적회로", "수출 중량": r["exp_ton"],
               "수출 금액": int(r["exp_amt"]), "수입 중량": r["imp_ton"], "수입 금액": int(r["imp_amt"]),
               "무역수지": int(r["bal"])}
        hit = m.index[m["기간"] == r["ym"]]
        if len(hit):
            old = m.loc[hit[0]]
            if abs(float(old["수출 금액"]) - row["수출 금액"]) > 0.5 or abs(float(old["수출 중량"]) - row["수출 중량"]) > 0.05:
                revised.append(f"{r['ym']} 금액 {int(old['수출 금액']):,}→{row['수출 금액']:,} 중량 {old['수출 중량']}→{row['수출 중량']}")
                for k, v in row.items():
                    m.loc[hit[0], k] = v
        else:
            m = pd.concat([m, pd.DataFrame([row])], ignore_index=True); added.append(r["ym"])
    m = m.sort_values("기간").reset_index(drop=True)

    # HSK10
    k = pd.read_csv(KEY, dtype={"ym": str})
    key_added, key_rev = [], []
    by_m = {}
    for r in hs10:
        if r["code"] in CODES:
            by_m.setdefault(r["ym"], {})[r["code"]] = r
    for ym, d in sorted(by_m.items()):
        if len(d) != 4:
            print(f"경고: {ym} HSK10 4품목 중 {len(d)}개만 받음 — 그 달은 건너뜀"); continue
        tot4 = next((x["exp_amt"] for x in hs4 if x["ym"] == ym), None)
        s10 = sum(v["amt"] for v in d.values())
        if tot4 is not None and s10 > tot4 * 1.0001:
            print("ERROR"); print(f"{ym} HSK10 합계 {s10:,} > HS4 {tot4:,}"); sys.exit(1)
        row = {"ym": ym}
        for c in CODES:
            row[f"amt_{c[4:]}"] = round(d[c]["amt"] / 1000, 3)
        for c in CODES:
            row[f"ton_{c[4:]}"] = d[c]["ton"]
        hit = k.index[k["ym"] == ym]
        if len(hit):
            old = k.loc[hit[0]]
            if any(abs(float(old[c]) - row[c]) > 0.0015 for c in row if c != "ym"):
                key_rev.append(ym)
                for c, v in row.items():
                    k.loc[hit[0], c] = v
        else:
            k = pd.concat([k, pd.DataFrame([row])], ignore_index=True); key_added.append(ym)
    k = k.sort_values("ym").reset_index(drop=True)

    # 점검: 3개월 단가 변화
    amt = m.set_index("기간")["수출 금액"].astype(float); wt = m.set_index("기간")["수출 중량"].astype(float)
    u3 = amt.rolling(3).sum() / wt.rolling(3).sum()
    mom = (u3 / u3.shift(1) - 1) * 100; yoy = (u3 / u3.shift(12) - 1) * 100
    warns = [f"{ym} 3개월 단가 전월비 {mom[ym]:+.1f}%" for ym in added + [x.split()[0] for x in revised]
             if ym in mom.index and pd.notna(mom[ym]) and abs(mom[ym]) > 40]

    changed = bool(added or revised or key_added or key_rev)
    print("UPDATED" if changed else "NO_CHANGE")
    last = m["기간"].iloc[-1]
    print(f"HS 8542 최신 {last} · 추가 {added or '없음'} · 수정 {revised or '없음'} · HSK10 추가 {key_added or '없음'} 수정 {key_rev or '없음'}")
    print(f"최신 3개월 단가 전년비 {yoy.iloc[-1]:.1f}% · 전월비 {mom.iloc[-1]:+.1f}% · 월 수출 {amt.iloc[-1]/1e5:,.1f}억 달러")
    for w in warns:
        print("경고: " + w)
    if changed and not a.dry_run:
        with open(MAIN, "w", encoding="utf-8-sig", newline="") as f:
            m.to_csv(f, index=False)
        k.to_csv(KEY, index=False, encoding="utf-8")


if __name__ == "__main__":
    main()

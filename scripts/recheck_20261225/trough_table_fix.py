"""11/25 사이클 저점 전망 글의 날짜 근거 두 곳을 사실대로 고쳐 시기 확률표를 다시 셈한다.

1) 연준 첫 인상: 2026-12-09가 아니라 2026-09-16 (연준 성명 monetary20260916a)
2) 수출 전년비가 +15% 이하로 내려오는 달: 관세청 HS8542 확정치로 다시 셈

나머지 근거와 무게는 11/25 글 그대로 둔다. 실행: python scripts/recheck_20261225/trough_table_fix.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
COLS = ["~2027-01", "2~4월", "5~8월", "9월~"]
C1_LIMIT = 0.15          # C1 첫 점수: 수출 금액 전년비 +15% 이하
OLD_TABLE = np.array([20, 30, 35, 15.0])   # 11/25 글의 확률표
FIRST_HIKE = pd.Timestamp("2026-09-16")


def load_exports():
    df = pd.read_csv(ROOT / "data/manual/korea_export_8542.csv", encoding="utf-8-sig")
    df.index = pd.PeriodIndex(df["기간"].astype(str), freq="M")
    return df["수출 금액"].astype(float)      # 천 달러


def bucket(month):
    if month is None or month >= pd.Period("2027-09", "M"):
        return 3
    if month >= pd.Period("2027-05", "M"):
        return 2
    return 1 if month >= pd.Period("2027-02", "M") else 0


def required_levels(a):
    print("자료월   필요 수출액(억 달러)  10월 수준 대비  11월 수준 대비")
    for m in pd.period_range("2027-02", "2027-10", freq="M"):
        need = a[m - 12] * (1 + C1_LIMIT)
        r = [need / a[pd.Period(b, "M")] - 1 for b in ("2026-10", "2026-11")]
        print(f"{m}  {need / 1e5:8.0f}          {r[0]:+7.0%}        {r[1]:+7.0%}")


def export_lens(a, start):
    """지금처럼 12개월 최고였던 과거 달마다 그 뒤 15개월의 실제 경로를 이어 붙여, C1이 처음 켜지는 달을 센다."""
    start, hits = pd.Period(start, "M"), []
    for s in a.index[12:-15]:
        if a[s] < a[s - 11:s].max():
            continue
        path = a[:start].copy()
        first = None
        for h in range(1, 16):
            path[start + h] = a[start] * a[s + h] / a[s]
            if path[start + h] <= (1 + C1_LIMIT) * path[start + h - 12]:
                first = start + h
                break
        hits.append(bucket(first))
    share = np.bincount(hits, minlength=4) / len(hits)
    print(f"{start} 수준에서 시작, 과거 {len(hits)}번:", dict(zip(COLS, (share * 100).round())))
    return share


def fed_lens():
    """2022년 첫 인상(3/16)에서 저점(10/14)까지 212일을 그대로 더하고, 앞뒤 두 달로 편다."""
    mid = FIRST_HIKE + (pd.Timestamp("2022-10-14") - pd.Timestamp("2022-03-16"))
    days = pd.date_range(mid - pd.DateOffset(months=2), mid + pd.DateOffset(months=2))
    share = np.bincount([bucket(d.to_period("M")) for d in days], minlength=4) / len(days)
    print(f"첫 인상 {FIRST_HIKE.date()} + 212일 = {mid.date()}:", dict(zip(COLS, (share * 100).round())))
    return share


def median_day(t):
    q = (50 - t[0]) / t[1]
    return (pd.Timestamp("2027-02-01") + pd.Timedelta(days=int(q * 89))).date() if q <= 1 else "5월 이후"


if __name__ == "__main__":
    exports = load_exports()
    required_levels(exports)
    fed = fed_lens()
    lenses = {b: export_lens(exports, b) for b in ("2026-10", "2026-11")}
    # 11/25 글은 5~8월의 까닭을 수출, 첫 인상, 신용 셋으로 적었다. 몫은 셋이 같다고 보고,
    # 35% 전부를 진 경우와 7월 연구보다 늘어난 11%p만 진 경우를 양 끝으로 둔다.
    for name, total in (("35% 전부", 35), ("늘어난 11%p", 11)):
        for base, exp in lenses.items():
            t = OLD_TABLE.copy()
            t[2] -= 2 * total / 3
            t += total / 3 * (fed + exp)
            print(f"{name:10s} {base}:", dict(zip(COLS, t.round(1))), "가운데 날", median_day(t))
    new = np.array([20, 35, 25, 20.0])
    print("고친 표(5% 단위):", dict(zip(COLS, new)), "가운데 날", median_day(new))

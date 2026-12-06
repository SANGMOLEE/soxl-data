#!/usr/bin/env python3
"""
SOX 사이클 저점 시기 판별 알람 — "봄(조기)형 vs 하반기(지연)형" (2026-12-07 작성, SOXL 사이클 연구방)

무엇을 보나
  1) 메모리 관문(가장 강한 근거): 한국 HS 8542 수출 단가(3개월 합 금액 ÷ 3개월 합 중량)의 전년비가
     처음 +3% 이하로 내려간 달. 2008~2025 SOX 사이클 저점 6번 모두 그 달과 같거나 0~8개월 뒤였고
     (2016년 이후 4번은 ±1개월), 조건이 켜졌는데 저점이 안 온 적은 없었다.
     → 매달 "관문이 언제 열릴지"를 세 가지 경로(최근 추세 유지 / 추세 감쇠 / 보합)로 다시 계산한다.
  2) 상태 점수: 조기형 근거(관문 예상 ≤ 2027-05, SOX/QQQ 상대강도, 신용 정점 통과, 나스닥 11/20 저점 방어,
     SOX 11/20 종가 저점 방어) vs 지연형 근거(관문 예상 ≥ 2027-08, SOX·나스닥 신저가, 신용 악화, 단가 상승 지속).
  3) 사건 경보: 마지막 거래일에 판도가 바뀐 일만 ALERT로 올린다(상태 없는 계산: 전일과 비교).

데이터: 저장소 data/ (가격·거시는 자동 수집, 수출은 data/manual 수동 갱신 — 매월 15일 전후 관세청 확정치)
실행:   python3 scripts/trough_timing_alarm.py [--out DIR] [--replay]
출력:   첫 줄 상태(ALERT / WEEKLY / QUIET / ERROR), 둘째 줄 알림용 한 줄, 그 아래 상세. --out 이면 json·md 저장.
"""
import argparse, json, os, sys
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
KST = ZoneInfo("Asia/Seoul")

# ── 이번 사이클 기준값 (문서: cycle/SOX_상승기간_고점_연구, 외부AI_저점시기감사_답신) ──
PEAK_DATE, PEAK = "2026-06-22", 14634.72
PANIC_DATE, PANIC_CLOSE = "2026-11-20", 8408.59      # 첫 공황 저점(종가)
INTRADAY_LOW = 8129.23                              # 2026-11-25 장중
QQQ_PANIC_DATE = "2026-11-20"                       # 나스닥100(QQQ) 기준일 종가 = 방어선
GATE = 3.0                                          # 단가 3개월 전년비 관문(%)
EARLY_BY, LATE_FROM = "2027-05", "2027-08"           # 관문 예상월 판정선
RALLY_CONFIRM = 0.30                                # 관문 없이 저점 대비 +30% → 조기형 인정 검토
FLAT_BIAS = -2                                      # 과거 재현: '보합' 예상은 실제보다 중앙 2개월 늦었다 (2010~2025, 20회, 평균 절대오차 3.4개월)


def px(name):
    d = pd.read_csv(os.path.join(D, "prices", f"{name}.csv"), parse_dates=["date"]).set_index("date")
    return d["close"].astype(float).sort_index()


def mac(name):
    d = pd.read_csv(os.path.join(D, "macro", f"{name}.csv"), parse_dates=["date"]).set_index("date")
    return d["value"].astype(float).sort_index()


def exports():
    e = pd.read_csv(os.path.join(D, "manual", "korea_export_8542.csv"), encoding="utf-8-sig")
    e["m"] = pd.to_datetime(e["기간"].astype(str).str[:7] + "-01")
    e = e.set_index("m").sort_index()
    amt = e["수출 금액"].astype(float)
    wt = e["수출 중량"].astype(float)
    return amt, wt


# ───────────── 메모리 관문 ─────────────
FEAS_TARGETS = ["2027-04", "2027-05", "2027-06", "2027-07", "2027-08", "2027-09", "2027-10"]


def manual_age_days():
    """수출 파일이 저장소에 마지막으로 커밋된 뒤 지난 일수 (git 이력 필요; 없으면 None)"""
    try:
        import subprocess, time
        out = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%ct", "--",
                              "data/manual/korea_export_8542.csv"], capture_output=True, text=True, timeout=20)
        ts = int(out.stdout.strip())
        return (time.time() - ts) / 86400
    except Exception:
        return None


def feasibility(u3, last_m):
    """각 목표 달에 관문(+3% 이하)이 열리려면 필요한 단가 하락이, 남은 개월 수의 '역대 최대 하락'
    (2007~ 3개월 단가, 같은 기간 길이) 안에 드는지. 가장 이른 '가능한 달'을 돌려준다."""
    hist = u3.loc[:last_m].dropna()
    maxd = {k: float((hist / hist.shift(k) - 1).min()) for k in range(1, 13)}
    cur = float(hist.iloc[-1]); res = {}
    for tgt in FEAS_TARGETS:
        t = pd.Timestamp(tgt + "-01")
        k = (t.year - last_m.year) * 12 + t.month - last_m.month
        base = u3.get(t - pd.DateOffset(months=12))
        if k <= 0 or base is None or pd.isna(base):
            continue
        need = base * (1 + GATE / 100) / cur - 1
        res[tgt] = {"need_pct": round(need * 100, 1), "record_pct": round(maxd[min(k, 12)] * 100, 1),
                    "feasible": bool(need >= maxd[min(k, 12)])}
    earliest = next((m for m, v in res.items() if v["feasible"]), None)
    return res, earliest


def unit_price(amt, wt):
    u3 = amt.rolling(3).sum() / wt.rolling(3).sum()
    yoy = (u3 / u3.shift(12) - 1) * 100
    return u3, yoy


def project_gate(u3, origin, mode, horizon=30):
    """origin(월) 시점까지의 자료로 관문(전년비 ≤ GATE) 도달월을 추정.
    mode: 'trend' 최근 3개월 평균 월변화율 유지 / 'fade' 그 변화율이 6개월에 걸쳐 0으로 감쇠 / 'flat' 보합"""
    hist = u3.loc[:origin].dropna()
    if len(hist) < 16:
        return None
    g = np.log(hist.iloc[-1] / hist.iloc[-4]) / 3.0
    lvl = hist.iloc[-1]
    path = hist.copy()
    m = hist.index[-1]
    for k in range(1, horizon + 1):
        m = m + pd.DateOffset(months=1)
        if mode == "trend":
            gk = g
        elif mode == "fade":
            gk = g * max(0.0, 1 - k / 6.0)
        else:
            gk = 0.0
        lvl = lvl * np.exp(gk)
        path.loc[m] = lvl
        base = path.get(m - pd.DateOffset(months=12))
        if base is not None and lvl / base - 1 <= GATE / 100:
            return m
    return None


def memory_block(amt, wt, today):
    u3, yoy = unit_price(amt, wt)
    yoy = yoy.dropna()
    last_m = yoy.index[-1]
    out = {"last_month": last_m.strftime("%Y-%m"), "yoy3": round(float(yoy.iloc[-1]), 1),
           "yoy3_prev": round(float(yoy.iloc[-2]), 1),
           "u3_mom": round(float((u3.iloc[-1] / u3.iloc[-2] - 1) * 100), 1)}
    # 이번 사이클(고점 이후) 처음 관문 통과한 달
    since = yoy.loc[pd.Timestamp(PEAK_DATE).to_period("M").to_timestamp():]
    hit = since[since <= GATE]
    out["gate_open"] = bool(len(hit))
    out["gate_month"] = hit.index[0].strftime("%Y-%m") if len(hit) else None
    out["gate_new"] = bool(len(hit)) and hit.index[0] == last_m
    for mode in ("trend", "fade", "flat"):
        p = project_gate(u3, last_m, mode)
        out[f"proj_{mode}"] = p.strftime("%Y-%m") if p is not None else "30개월 밖"
        if mode == "flat" and p is not None:
            out["proj_main"] = (p + pd.DateOffset(months=FLAT_BIAS)).strftime("%Y-%m")
    out.setdefault("proj_main", "30개월 밖")
    # 목표 달에 관문을 열려면 필요한 단가 변화
    need = {}
    for tgt in ("2027-04", "2027-07", "2027-09"):
        t = pd.Timestamp(tgt + "-01")
        base = u3.get(t - pd.DateOffset(months=12))
        if base is not None and t > last_m:
            need[tgt] = round(float((base * (1 + GATE / 100) / u3.iloc[-1] - 1) * 100), 1)
    out["need_change_pct"] = need
    feas, earliest = feasibility(u3, last_m)
    _, earliest_prev = feasibility(u3, last_m - pd.DateOffset(months=1))
    out["feasibility"] = feas
    out["earliest_feasible"] = earliest
    out["earliest_feasible_prev"] = earliest_prev
    age = manual_age_days()
    out["manual_age_days"] = None if age is None else round(age, 1)
    # 자료 신선도: 관세청 확정치는 다음 달 15일 전후 → 오늘 기준 기대 최신월
    exp_m = (pd.Timestamp(today) - pd.Timedelta(days=46)).to_period("M").to_timestamp()
    out["expected_month"] = exp_m.strftime("%Y-%m")
    out["stale"] = bool(last_m < exp_m)
    return out


# ───────────── 가격·신용 상태 ─────────────
def state_on(day, S, Q, V, H, N):
    s = S.loc[:day]; q = Q.reindex(s.index).ffill(); rs = s / q
    v = V.reindex(s.index).ffill(); h = H.reindex(s.index).ffill(); n = N.reindex(s.index).ffill()
    last = s.iloc[-1]
    since_peak = s.loc[PEAK_DATE:]
    cyc_low = since_peak.min(); cyc_low_d = since_peak.idxmin()
    st = {
        "date": s.index[-1].strftime("%Y-%m-%d"),
        "sox": round(float(last), 2),
        "dd_peak_pct": round(float((last / PEAK - 1) * 100), 1),
        "cycle_low_close": round(float(cyc_low), 2), "cycle_low_date": cyc_low_d.strftime("%Y-%m-%d"),
        "rally_from_low_pct": round(float((last / cyc_low - 1) * 100), 1),
        "new_cycle_low_today": bool(last <= cyc_low and cyc_low_d == s.index[-1] and last < PANIC_CLOSE),
        "below_panic_close": bool(last < PANIC_CLOSE),
        "ma200": round(float(s.rolling(200).mean().iloc[-1]), 1),
        "rs20_pct": round(float((rs.iloc[-1] / rs.iloc[-21] - 1) * 100), 1),
        "rs60_pct": round(float((rs.iloc[-1] / rs.iloc[-61] - 1) * 100), 1),
        "no_new_low_20d": bool(s.iloc[-20:].min() > s.iloc[-80:-20].min() * 0.999),
        "vix": round(float(v.iloc[-1]), 2), "vix60max": round(float(v.iloc[-60:].max()), 2),
        "hy": round(float(h.iloc[-1]), 2), "hy60max": round(float(h.iloc[-60:].max()), 2),
        "hy60chg": round(float(h.iloc[-1] - h.iloc[-61]), 2),
        "nfci": round(float(n.iloc[-1]), 3),
        "qqq": round(float(q.iloc[-1]), 2),
    }
    qref = float(Q.loc[:QQQ_PANIC_DATE].iloc[-1])
    st["qqq_ref"] = round(qref, 2)
    st["qqq_below_ref"] = bool(q.iloc[-1] < qref)
    st["S1_price_rs"] = bool(st["rs20_pct"] > 0 and st["rs60_pct"] > 0 and st["no_new_low_20d"])
    st["S3_credit_peak_passed"] = bool(st["vix"] <= 0.7 * st["vix60max"] and st["hy"] <= st["hy60max"] - 0.3)
    return st


def verdict(mem, st):
    early, late, why_e, why_l = 0, 0, [], []
    pf = mem["proj_main"]
    if pf != "30개월 밖" and pf <= EARLY_BY:
        early += 2; why_e.append(f"관문 예상(보정) {pf} ≤ {EARLY_BY}")
    if pf == "30개월 밖" or pf >= LATE_FROM:
        late += 2; why_l.append(f"관문 예상(보정) {pf} ≥ {LATE_FROM}")
    if st["S1_price_rs"]:
        early += 1; why_e.append("SOX/QQQ 상대강도 20·60일 상승 + 20일 신저가 없음")
    if st["S3_credit_peak_passed"]:
        early += 1; why_e.append("VIX·하이일드 정점 통과")
    if st["qqq_below_ref"]:
        late += 1; why_l.append(f"QQQ {st['qqq']} < 11/20 종가 {st['qqq_ref']}")
    else:
        early += 1; why_e.append(f"QQQ 11/20 종가 {st['qqq_ref']} 방어")
    if st["below_panic_close"]:
        late += 1; why_l.append(f"SOX {st['sox']} < 11/20 종가 {PANIC_CLOSE}")
    else:
        early += 1; why_e.append(f"SOX 11/20 종가 {PANIC_CLOSE} 방어")
    if st["hy"] >= 4.0 or st["hy60chg"] >= 0.5:
        late += 1; why_l.append(f"신용 악화 (하이일드 {st['hy']}%, 60일 {st['hy60chg']:+}%p)")
    if mem["u3_mom"] >= 2.0:
        late += 1; why_l.append(f"단가 아직 상승 (3개월 단가 전월비 {mem['u3_mom']:+}%)")
    diff = early - late
    if mem["gate_open"]:
        v = f"저점 창 열림 ({mem['gate_month']} 관문 통과)"
    elif diff >= 2:
        v = "조기(봄)형 우세"
    elif diff <= -2:
        v = "지연(하반기)형 우세"
    else:
        v = "중립"
    early_confirm = (not mem["gate_open"]) and st["rally_from_low_pct"] >= RALLY_CONFIRM * 100 \
        and st["S1_price_rs"] and st["S3_credit_peak_passed"]
    return {"verdict": v, "early_pts": early, "late_pts": late, "why_early": why_e, "why_late": why_l,
            "early_confirm": bool(early_confirm)}


def run(today=None):
    S, Q = px("SOX"), px("QQQ")
    V, H, N = mac("VIXCLS"), mac("BAMLH0A0HYM2"), mac("NFCI")
    amt, wt = exports()
    today = today or datetime.now(KST).date()
    mem = memory_block(amt, wt, today)
    st = state_on(S.index[-1], S, Q, V, H, N)
    prev = state_on(S.index[-2], S, Q, V, H, N)
    vd, vd_prev = verdict(mem, st), verdict(mem, prev)

    alerts = []
    age = mem.get("manual_age_days")
    mem_fresh = (age is not None and age <= 3) or (age is None and pd.Timestamp(today).weekday() == 5)
    if mem_fresh and mem["earliest_feasible"] != mem["earliest_feasible_prev"]:
        alerts.append(f"메모리 경로로 가능한 가장 이른 관문 {mem['earliest_feasible_prev']} → {mem['earliest_feasible']} "
                      f"({mem['last_month']} 자료 반영). 그보다 이른 달은 역대 최대 단가 하락 속도로도 불가")
    if mem["gate_new"] and mem_fresh:
        alerts.append(f"★ 메모리 관문 통과: {mem['last_month']} 단가 3개월 전년비 {mem['yoy3']}% (≤ +{GATE}%). 2016년 이후 저점은 이 달 ±1개월")
    if st["new_cycle_low_today"]:
        alerts.append(f"SOX 사이클 신저가 종가 {st['sox']} (11/20 {PANIC_CLOSE} 아래) → 지연형 근거")
    if st["qqq_below_ref"] and not prev["qqq_below_ref"]:
        alerts.append(f"나스닥100(QQQ) {st['qqq']} — 11/20 종가 {st['qqq_ref']} 이탈 → 버블 차트 시간표 이동형")
    if (not st["qqq_below_ref"]) and prev["qqq_below_ref"]:
        alerts.append(f"QQQ {st['qqq']} — 11/20 종가 {st['qqq_ref']} 재회복")
    if vd["early_confirm"] and not vd_prev["early_confirm"]:
        alerts.append(f"조기형 인정 신호: 관문 없이 저점 대비 +{st['rally_from_low_pct']}% + 상대강도·신용 스위치 동시 → 예외 1/3 진입 조건")
    for k, lab in (("S1_price_rs", "가격·상대강도 스위치"), ("S3_credit_peak_passed", "신용 정점 통과 스위치")):
        if st[k] != prev[k]:
            alerts.append(f"{lab} {'켜짐' if st[k] else '꺼짐'}")
    if vd["verdict"] != vd_prev["verdict"]:
        alerts.append(f"판정 변경: {vd_prev['verdict']} → {vd['verdict']}")

    is_weekly = pd.Timestamp(today).weekday() == 5      # 토요일(KST) 실행 = 미국 금요일 종가 반영 뒤 주간 요약
    status = "ALERT" if alerts else ("WEEKLY" if is_weekly else "QUIET")
    one = (f"SOX 저점 시기 판별: {vd['verdict']} (조기 {vd['early_pts']} : 지연 {vd['late_pts']}) · "
           f"관문 예상 {mem['proj_main']} · 단가 전년비 {mem['yoy3']}%({mem['last_month']}) · "
           f"SOX {st['sox']:,.0f} (저점 대비 {st['rally_from_low_pct']:+}%) · 기준 {st['date']}")
    lines = [
        f"[메모리 관문] 최신 {mem['last_month']}: 3개월 단가 전년비 {mem['yoy3']}% (전월 {mem['yoy3_prev']}%), 단가 전월비 {mem['u3_mom']:+}%",
        f"  관문(≤+{GATE}%) {'통과 ' + mem['gate_month'] if mem['gate_open'] else '미통과'} · 예상 도달월 **{mem['proj_main']}** (보합 {mem['proj_flat']}에 과거 오차 보정 {FLAT_BIAS}개월; 과거 오차 −3~+13개월, 가격 하락이 시작되면 앞당겨짐) · 참고: 추세감쇠 {mem['proj_fade']}, 추세유지 {mem['proj_trend']}",
        f"  가능한 가장 이른 관문: {mem['earliest_feasible']} · 달별 필요 하락 vs 같은 기간 역대 최대: " +
        ", ".join(f"{k} {v['need_pct']:+}%/{v['record_pct']}%{'' if v['feasible'] else '✗'}" for k, v in mem["feasibility"].items()),
        f"[가격] SOX {st['sox']:,.2f} · 고점 대비 {st['dd_peak_pct']}% · 사이클 최저 종가 {st['cycle_low_close']:,.2f}({st['cycle_low_date']}) · 그 뒤 {st['rally_from_low_pct']:+}% · 200일선 {st['ma200']:,.0f}",
        f"[상대강도] SOX/QQQ 20일 {st['rs20_pct']:+}%, 60일 {st['rs60_pct']:+}% · 20일 신저가 없음 {st['no_new_low_20d']} → 스위치 {'ON' if st['S1_price_rs'] else 'OFF'}",
        f"[신용] VIX {st['vix']} (60일 최고 {st['vix60max']}) · 하이일드 {st['hy']}% (60일 최고 {st['hy60max']}, 60일 변화 {st['hy60chg']:+}) · NFCI {st['nfci']} → 스위치 {'ON' if st['S3_credit_peak_passed'] else 'OFF'}",
        f"[나스닥] QQQ {st['qqq']} vs 11/20 종가 {st['qqq_ref']} → {'이탈' if st['qqq_below_ref'] else '방어'}",
        f"[판정] {vd['verdict']} — 조기 근거: {'; '.join(vd['why_early']) or '없음'} / 지연 근거: {'; '.join(vd['why_late']) or '없음'}",
    ]
    if mem["stale"]:
        lines.append(f"⚠ 수출 자료가 {mem['last_month']}까지뿐입니다. {mem['expected_month']}분 관세청 확정치(매월 15일 전후)를 data/manual/korea_export_8542.csv에 추가해야 관문 계산이 최신이 됩니다.")
    return {"status": status, "one_line": one, "alerts": alerts, "lines": lines,
            "memory": mem, "state": st, "verdict": vd,
            "generated_at_kst": datetime.now(KST).strftime("%Y-%m-%d %H:%M")}


# ───────────── 과거 재현 (판별력 점검) ─────────────
def replay():
    amt, wt = exports()
    u3, yoy = unit_price(amt, wt)
    crossings = ["2011-06", "2016-01", "2018-12", "2022-09", "2025-03"]
    print("관문 예상월 정확도 (실제 관문월 기준 몇 개월 전에 예측했을 때, 예측−실제 개월)")
    print("실제관문 | 예측 시점 | 추세유지 | 추세감쇠 | 보합")
    errs = {"trend": [], "fade": [], "flat": []}
    for c in crossings:
        cm = pd.Timestamp(c + "-01")
        for k in (8, 6, 4, 2):
            o = cm - pd.DateOffset(months=k)
            row = []
            for mode in ("trend", "fade", "flat"):
                p = project_gate(u3, o, mode)
                if p is None:
                    row.append("밖"); errs[mode].append(np.nan)
                else:
                    e = (p.year - cm.year) * 12 + p.month - cm.month
                    row.append(f"{p.strftime('%Y-%m')}({e:+d})"); errs[mode].append(e)
            print(f"{c} | {o.strftime('%Y-%m')} (−{k}개월) | " + " | ".join(row))
    for mode, v in errs.items():
        a = np.array(v, dtype=float)
        print(f"{mode}: 평균 절대오차 {np.nanmean(np.abs(a)):.1f}개월, 30개월 밖 {int(np.isnan(a).sum())}건, 중앙 오차 {np.nanmedian(a):+.1f}")
    print()
    print("첫 공황 저점 때 알람이 말했을 관문 예상 vs 실제 (그때 알 수 있던 수출 자료만 사용)")
    cases = [("2011-08-19", "2011-10-03"), ("2015-08-25", "2016-02-11"), ("2018-12-24", "2018-12-24"),
             ("2020-03-18", "2020-03-18"), ("2022-03-14", "2022-10-14"), ("2024-08-07", "2025-04-08"), ("2026-11-20", None)]
    for p, t in cases:
        p_ = pd.Timestamp(p)
        avail = (p_ - pd.Timedelta(days=46)).to_period("M").to_timestamp()
        y = yoy.loc[:avail].dropna(); lastm = y.index[-1]; yv = float(y.iloc[-1])
        if yv <= GATE:
            proj = lastm
        else:
            f = project_gate(u3, lastm, "flat"); proj = f + pd.DateOffset(months=FLAT_BIAS) if f is not None else None
        mp = (proj.year - p_.year) * 12 + proj.month - p_.month if proj is not None else None
        mt = round((pd.Timestamp(t) - p_).days / 30.44, 1) if t else None
        print(f"{p} | 단가 전년비 {yv:.1f}% | 관문 예상 {proj.strftime('%Y-%m') if proj is not None else '밖'} (공황 +{mp}개월) | 실제 최종 저점 공황 +{mt}개월")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--replay", action="store_true")
    ap.add_argument("--today")
    a = ap.parse_args()
    if a.replay:
        replay(); return
    try:
        r = run(pd.Timestamp(a.today).date() if a.today else None)
    except Exception as ex:  # noqa
        print("ERROR"); print(f"계산 실패: {ex}"); sys.exit(1)
    print(r["status"]); print(r["one_line"])
    for x in r["alerts"]:
        print("ALERT: " + x)
    for x in r["lines"]:
        print(x)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "trough_timing.json"), "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1, default=str)
        with open(os.path.join(a.out, "trough_timing.md"), "w", encoding="utf-8") as f:
            f.write("\n".join([r["status"], r["one_line"]] + ["ALERT: " + x for x in r["alerts"]] + r["lines"]) + "\n")


if __name__ == "__main__":
    main()

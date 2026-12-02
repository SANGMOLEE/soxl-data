#!/usr/bin/env python3
"""
SOXL 규칙 알람 — D · E · 반등 뒤 숏 (2026-12-03 작성, "판단1" 세션)

비트코인 저점 알람처럼, 하루 두 번 "오늘 밤 어떤 규칙이 어느 가격에서 발동하는지"를 계산한다.

모드
  pre   : 개장 전 (뉴욕 08시대). 마지막 종가로 오늘 밤 발동 가격선을 계산한다.
  close : 마감 직전 (뉴욕 15시대). 실시간 가격·당일 범위로 D 발동 여부를 판정하고,
          종가에 해야 할 일(E·D 보유분 매도, 반등 뒤 숏)을 알린다.

데이터
  --source yahoo : GitHub Actions에서 실행 (야후 일봉 + 1분봉). 클라우드 작업 공간에서는 야후 접속이 막혀 있다.
  --source repo  : 저장소 일봉(data/prices)으로 시험. --live "시가,고가,저가,현재가" 로 장중 값을 흉내 낸다.

출력: --out 디렉터리에 soxl_alarm.json, soxl_alarm.md
규칙 정의는 프로젝트 문서 soxl/세션인계_판단1_2026-11-24.md 6-1장과 같다.
"""
import argparse, json, os, sys
from datetime import datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

NY, KST, UTC = ZoneInfo("America/New_York"), ZoneInfo("Asia/Seoul"), ZoneInfo("UTC")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 근거 숫자 (문서와 같게 유지)
EV_D = "2022~26 05:30 진입 43건 · 이익 70% · 중앙 +3.0% · 상위3뺀 +2.3% · 최악 −12.7%"
EV_E = "2015~ 일봉 근사 27건 · 이익 74% · 중앙 +4.0% · 최악 −13.3%"
EV_E15 = "전일 −15%↓ 11건 · 이익 45% · 중앙 −3.0% (사후 분할 — 금지 아님, 11/25 실전 +18.6%)"
EV_RS = "모의 규칙 · 필터 통과 15건 · 이익 80% · 최악 −15.2%"


# ───────────────────────── 데이터 ─────────────────────────
def yahoo_daily(sym):
    import yfinance as yf
    raw = yf.download(sym, period="2y", interval="1d", progress=False, auto_adjust=False, threads=False)
    if raw is None or raw.empty:
        raise RuntimeError(f"{sym} 일봉 빈 응답")
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    d = pd.DataFrame({k.lower(): raw[k].values for k in ("Open", "High", "Low", "Close")},
                     index=pd.to_datetime(raw.index).tz_localize(None).normalize())
    return d.dropna()


def yahoo_live(sym):
    """오늘(뉴욕) 1분봉. 정규장 시가·고가·저가·현재가와 정규장 시작/끝 시각."""
    import yfinance as yf
    t = yf.Ticker(sym)
    m = t.history(period="1d", interval="1m", prepost=True, auto_adjust=False)
    meta = getattr(t, "history_metadata", {}) or {}
    if m is None or m.empty:
        return None
    idx = m.index.tz_convert(NY)
    day = idx[-1].date()
    reg_s = reg_e = None
    ctp = meta.get("currentTradingPeriod", {}).get("regular", {})
    def _ts(x):   # yfinance 버전에 따라 정수(유닉스 초) 또는 Timestamp
        if isinstance(x, (int, float)):
            return datetime.fromtimestamp(x, NY)
        t_ = pd.Timestamp(x)
        return (t_.tz_localize(UTC) if t_.tzinfo is None else t_).tz_convert(NY).to_pydatetime()
    try:
        if ctp.get("start") is not None and ctp.get("end") is not None:
            reg_s, reg_e = _ts(ctp["start"]), _ts(ctp["end"])
            if reg_s.date() != day:      # 메타가 다른 날을 가리키면 기본값
                reg_s = reg_e = None
    except Exception:
        reg_s = reg_e = None
    if reg_s is None:
        reg_s = datetime.combine(day, dtime(9, 30), NY)
        reg_e = datetime.combine(day, dtime(16, 0), NY)
    reg = m[(idx >= reg_s) & (idx < reg_e)]
    pre = m[idx < reg_s]
    out = dict(day=str(day), reg_start=reg_s.isoformat(), reg_end=reg_e.isoformat(),
               last=float(m["Close"].iloc[-1]), last_time=idx[-1].isoformat(),
               pre_last=float(pre["Close"].iloc[-1]) if len(pre) else None)
    if len(reg):
        out.update(open=float(reg["Open"].iloc[0]), high=float(reg["High"].max()),
                   low=float(reg["Low"].min()), reg_last=float(reg["Close"].iloc[-1]))
    return out


def repo_daily(name, sub="prices"):
    d = pd.read_csv(os.path.join(ROOT, "data", sub, f"{name}.csv"), parse_dates=["date"]).set_index("date").sort_index()
    d = d[~d.index.duplicated()]
    if "value" in d:
        return d["value"].astype(float)
    return d[["open", "high", "low", "close"]].astype(float)


# ───────────────────────── 규칙 계산 ─────────────────────────
def kst(dt):
    return dt.astimezone(KST).strftime("%m/%d %H:%M")


def analyze(daily, vix_last, mode, live, now_ny):
    c, o, h, l = (daily[k].to_numpy(float) for k in ("close", "open", "high", "low"))
    dates = daily.index
    N = len(c)
    r = c / np.r_[np.nan, c[:-1]] - 1
    with np.errstate(divide="ignore", invalid="ignore"):
        pos = (c - l) / (h - l)
    isD = lambda k: k >= 2 and r[k] <= -0.08 and pos[k] <= 0.2 and r[k - 1] < 0

    i = N - 1
    C, rl = c[i], r[i]
    cap_D = C * 0.92
    open_E = C * 0.97

    # 오늘 정규장 시각
    if live and live.get("reg_start"):
        reg_s = datetime.fromisoformat(live["reg_start"]); reg_e = datetime.fromisoformat(live["reg_end"])
    else:
        day = now_ny.date()
        reg_s = datetime.combine(day, dtime(9, 30), NY); reg_e = datetime.combine(day, dtime(16, 0), NY)
    t_D = reg_e - timedelta(minutes=30)
    t_E = reg_s + timedelta(minutes=60)
    half = (reg_e - reg_s) < timedelta(hours=6)

    L, notify = [], False
    data = dict(last_date=str(dates[i].date()), last_close=round(C, 2), last_chg_pct=round(rl * 100, 2),
                D_cap=round(cap_D, 2), E_open_max=round(open_E, 2), vix=vix_last,
                D_time_kst=kst(t_D), E_time_kst=kst(t_E), close_time_kst=kst(reg_e), half_day=half)

    head = f"기준 종가 {dates[i]:%m/%d} {C:.2f} ({rl*100:+.1f}%)"
    if half:
        head += f" · 오늘 반일장(마감 {kst(reg_e)} KST)"
    L.append(head)

    D_possible = rl < 0
    E_possible = rl <= -0.12
    D_yesterday = isD(i)

    # ── 반등 뒤 숏 감시 (오늘 밤 = 인덱스 N)
    rs = []
    for s in range(max(2, N - 7), N):
        if not isD(s):
            continue
        k = N - s
        if not (2 <= k <= 7):
            continue
        if s + 1 < N and r[s + 1] >= 0.10:
            continue                                   # 반등 첫날 +10%↑ → 숏 금지
        thr = c[s] * 1.10
        if any(c[j] >= thr for j in range(s + 2, N)):
            continue                                   # 이미 지난 발동 기회(첫 도달만 인정)
        ma = (c[N - 199:N].sum() + thr) / 200 if N >= 199 else np.nan
        bear = thr < ma if ma == ma else None
        rs.append(dict(signal=str(dates[s].date()), day=k, thr=round(thr, 2), ma200=round(ma, 2) if ma == ma else None,
                       bear=bear, vix_ok=(vix_last is not None and vix_last < 30)))
    data["rebound_short"] = rs

    if mode == "pre":
        pre_p = live.get("pre_last") if live else None
        if pre_p:
            L.append(f"프리장 {pre_p:.2f} ({(pre_p/C-1)*100:+.1f}%)")
        # D
        if D_possible:
            notify = True
            L.append(f"■ D 가능 — {kst(t_D)} KST 가격이 {cap_D:.2f} 이하(−8%)이고 '당일 저가 + 범위×0.2' 아래면 SOXL 매수 → 다음 거래일 종가 매도")
            L.append(f"   근거: {EV_D}")
        else:
            L.append(f"■ D 불가 — 전일 상승({rl*100:+.1f}%)")
        # E
        if E_possible:
            notify = True
            line = f"■ E 가능 — 정규장 시가가 {open_E:.2f} 이하(−3% 갭락)로 열리면 {kst(t_E)} KST SOXL 매수 → 당일 종가({kst(reg_e)} KST) 매도"
            L.append(line)
            if pre_p:
                L.append(f"   프리장 {pre_p:.2f} 기준으로는 {'조건 안쪽' if pre_p <= open_E else '조건 바깥'}")
            L.append(f"   근거: {EV_E}")
            if rl <= -0.15:
                L.append(f"   참고: {EV_E15}")
            if D_possible:
                L.append(f"   E·D 겹침: {kst(t_D)}에 D 조건이 맞으면 E 물량을 팔지 말고 D로 전환, 아니면 종가 매도")
        else:
            L.append(f"■ E 불가 — 전일 {rl*100:+.1f}% (−12% 이하 아님)")
        # 보유분
        if D_yesterday:
            notify = True
            L.append(f"■ 어제 D 신호 — D 보유분은 오늘 종가({kst(reg_e)} KST) 매도")
        # 반등 뒤 숏
        for x in rs:
            notify = True
            f = []
            if x["bear"] is False: f.append(f"하락장 아님(200일선 {x['ma200']})")
            if not x["vix_ok"]: f.append(f"VIX {vix_last} ≥ 30 또는 미확인")
            L.append(f"■ 반등 뒤 숏(모의) — {x['signal']} D의 {x['day']}일째: 오늘 종가가 {x['thr']:.2f} 이상이면 종가에 SOXS 매수 "
                     f"(+10% / −15% / 5일)" + (f" · 필터 불통과: {', '.join(f)}" if f else ""))
        if not notify:
            L.append("→ 오늘 밤 발동 가능한 규칙 없음. 현금")

    else:  # close
        if not live or "open" not in live:
            L.append("정규장 데이터 없음(휴장이거나 수신 실패)")
            return dict(notify=False, lines=L, data=data)
        P, O, H, Lw = live["reg_last"], live["open"], live["high"], live["low"]
        line20 = Lw + 0.2 * (H - Lw)
        data.update(live_price=round(P, 2), live_open=round(O, 2), live_high=round(H, 2), live_low=round(Lw, 2),
                    D_line=round(line20, 2), live_time_kst=kst(datetime.fromisoformat(live["last_time"])))
        L.append(f"현재 {P:.2f} ({(P/C-1)*100:+.1f}%) · 정규장 시가 {O:.2f} 고가 {H:.2f} 저가 {Lw:.2f} · {data['live_time_kst']} KST")
        if now_ny >= reg_e:
            L.append("정규장이 이미 끝났음 — 아래는 마감 기준")
        # D
        if D_possible:
            c1, c2 = P <= cap_D, P < line20
            data["D_now"] = bool(c1 and c2)
            if c1 and c2:
                notify = True
                L.append(f"■ D 발동 중 — {kst(t_D)} KST에도 {min(cap_D, line20):.2f} 미만이면 SOXL 매수 → 다음 거래일 종가 매도")
                L.append(f"   (−8%선 {cap_D:.2f} · 저점권선 {line20:.2f})")
            elif c1:
                notify = True
                L.append(f"■ D 근접 — −8% 조건은 충족({P:.2f} ≤ {cap_D:.2f}), 저점권선 {line20:.2f} 위. {kst(t_D)}에 {line20:.2f} 아래로 내려오면 매수")
            else:
                L.append(f"■ D 미발동 — 현재 {P:.2f} > −8%선 {cap_D:.2f}")
        else:
            L.append("■ D 불가 — 전일 상승")
        # E 당일 청산
        if E_possible and O <= open_E:
            notify = True
            L.append(f"■ 오늘 E 발동일(시가 {O:.2f}) — E 보유분은 종가 매도. 단 D 발동이면 팔지 말고 D로 전환")
        # D 보유분
        if D_yesterday:
            notify = True
            L.append(f"■ 어제 D 신호 — D 보유분 오늘 종가({kst(reg_e)} KST) 매도")
        # 반등 뒤 숏
        for x in rs:
            near = P >= x["thr"] * 0.97
            if not near:
                L.append(f"■ 반등 뒤 숏(모의) 대기 — 기준 {x['thr']:.2f}, 현재 {P:.2f}")
                continue
            notify = True
            ma_now = (daily["close"].to_numpy(float)[-199:].sum() + P) / 200
            f = []
            if not P < ma_now: f.append(f"하락장 아님(200일선 {ma_now:.2f})")
            if not x["vix_ok"]: f.append(f"VIX {vix_last} ≥ 30 또는 미확인")
            state = "발동" if P >= x["thr"] else "근접"
            L.append(f"■ 반등 뒤 숏(모의) {state} — 종가가 {x['thr']:.2f} 이상이면 종가에 SOXS 매수 (+10% / −15% / 5일)"
                     + (f" · 필터 불통과: {', '.join(f)}" if f else ""))
        if not notify:
            L.append("→ 지금 발동하거나 종가에 할 일 없음")
    return dict(notify=notify, lines=L, data=data)


# ───────────────────────── 실행 ─────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["pre", "close"], required=True)
    ap.add_argument("--source", choices=["yahoo", "repo"], default="yahoo")
    ap.add_argument("--live", help="repo 시험용: 시가,고가,저가,현재가")
    ap.add_argument("--now", help="시험용 뉴욕 시각 YYYY-MM-DDTHH:MM")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()

    now_ny = datetime.fromisoformat(a.now).replace(tzinfo=NY) if a.now else datetime.now(NY)
    live, vix_last, err = None, None, []

    if a.source == "yahoo":
        daily = yahoo_daily("SOXL")
        try:
            live = yahoo_live("SOXL")
        except Exception as e:
            err.append(f"1분봉 실패: {e}")
        try:
            vx = yahoo_daily("^VIX")
            vix_last = round(float(vx["close"].iloc[-1]), 2)
            vl = yahoo_live("^VIX")
            if vl and vl.get("last"):
                vix_last = round(vl["last"], 2)
        except Exception as e:
            err.append(f"VIX 실패: {e}")
    else:
        daily = repo_daily("SOXL")
        v = repo_daily("VIXCLS", "macro").dropna()
        vix_last = round(float(v.iloc[-1]), 2)
        if a.live:
            O, H, Lw, P = map(float, a.live.split(","))
            day = now_ny.date()
            live = dict(day=str(day), reg_start=datetime.combine(day, dtime(9, 30), NY).isoformat(),
                        reg_end=datetime.combine(day, dtime(16, 0), NY).isoformat(), last=P, reg_last=P,
                        open=O, high=H, low=Lw, last_time=now_ny.isoformat(), pre_last=None)

    # 완료된 일봉만: 오늘(뉴욕) 정규장이 끝나기 전이면 오늘 봉은 뺀다
    today = pd.Timestamp(now_ny.date())
    end_today = datetime.fromisoformat(live["reg_end"]) if live and live.get("reg_end") else datetime.combine(now_ny.date(), dtime(16, 0), NY)
    daily = daily[daily.index < today] if now_ny < end_today + timedelta(minutes=5) else daily[daily.index <= today]

    trading_today = bool(live and live.get("day") == str(now_ny.date()))
    if a.source == "yahoo" and not trading_today:
        res = dict(notify=False, lines=[f"오늘({now_ny:%m/%d} 뉴욕) 미국장 휴장으로 보임 — 알람 없음"], data={})
    else:
        res = analyze(daily, vix_last, a.mode, live, now_ny)

    title = {"pre": "SOXL 오늘 밤 규칙 알람 (개장 전)", "close": "SOXL 마감 전 규칙 알람"}[a.mode]
    res.update(mode=a.mode, title=title, errors=err,
               generated_at_utc=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
               generated_at_kst=datetime.now(KST).strftime("%Y-%m-%d %H:%M"))
    md = [f"## {title}", f"생성 {res['generated_at_kst']} KST", ""] + [f"- {x}" if not x.startswith("   ") else f"  - {x.strip()}" for x in res["lines"]]
    if err:
        md += ["", "오류: " + " / ".join(err)]
    res["md"] = "\n".join(md)
    os.makedirs(a.out, exist_ok=True)
    json.dump(res, open(os.path.join(a.out, "soxl_alarm.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    open(os.path.join(a.out, "soxl_alarm.md"), "w", encoding="utf-8").write(res["md"] + "\n")
    print(res["md"])


if __name__ == "__main__":
    sys.exit(main())

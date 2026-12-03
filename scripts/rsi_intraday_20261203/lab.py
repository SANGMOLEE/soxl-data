# -*- coding: utf-8 -*-
"""SOXL 분봉 RSI 역추세 매매 검증 - 공용 함수.

자료: Yahoo Finance 분봉(프리장 04:00~09:30, 정규장 09:30~16:00, 애프터장 16:00~20:00 ET).
토스 '데이장'(20:00~04:00 ET, 블루오션 야간 거래)은 Yahoo에 없어 빠져 있다.
모든 체결은 신호가 확정된 봉의 '다음 봉 시가'로 가정한다(미래 값 참조 없음).
"""
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUTDIR = HERE / "out"          # 계산 결과(거래 내역·요약)
OUTDIR.mkdir(exist_ok=True)
REPO = HERE.parents[1]
COST_RT = 0.0025   # 왕복 비용 가정: 수수료 0.1% x 2 + 호가 차이·미끄러짐 0.05%


def clip_ext_wicks(df, tol=0.03):
    """확장시간(프리·애프터) 봉의 비정상 꼬리 정리.
    거래가 얇은 시간대에는 시세와 동떨어진 체결 한 건이 고가·저가로 찍힌다
    (예: 2024-08-02 17시 봉 몸통 29.8에 고가 47.83). 익절·손절 판정이 이런 값에
    걸리지 않도록, 자기 몸통과 앞뒤 봉 몸통 범위를 tol 넘게 벗어난 꼬리를 잘라낸다.
    정규장 봉과 종가(=RSI 계산)는 건드리지 않는다."""
    t = df.index.strftime("%H:%M")
    ext = (t < "09:30") | (t >= "16:00")
    bh = np.maximum(df["Open"], df["Close"]); bl = np.minimum(df["Open"], df["Close"])
    rh = np.maximum(bh, np.maximum(bh.shift(1).fillna(bh), bh.shift(-1).fillna(bh)))
    rl = np.minimum(bl, np.minimum(bl.shift(1).fillna(bl), bl.shift(-1).fillna(bl)))
    out = df.copy()
    out.loc[ext, "High"] = np.minimum(df["High"], rh * (1 + tol))[ext]
    out.loc[ext, "Low"] = np.maximum(df["Low"], rl * (1 - tol))[ext]
    return out


def load(itv, session="ext", clean=True):
    """session='ext' 프리+정규+애프터, 'rth' 정규장만. clean=True면 확장시간 불량 꼬리 정리."""
    df = pd.read_csv(DATA / f"SOXL_{itv}_ext.csv", index_col=0)
    df.index = pd.to_datetime(df.index, utc=True).tz_convert("America/New_York")
    df = df[["Open", "High", "Low", "Close", "Volume"]].astype(float)
    df = df[~df.index.duplicated()].sort_index()
    # 아직 끝나지 않은 마지막 봉 제거
    df = df.iloc[:-1]
    if clean:
        df = clip_ext_wicks(df)
    if session == "rth":
        t = df.index.strftime("%H:%M")
        df = df[(t >= "09:30") & (t < "16:00")]
    return df


def rsi_wilder(close, n=14):
    """와일더 RSI (트레이딩뷰·토스 기본값과 같은 방식: RMA 평활)."""
    d = close.diff()
    up = d.clip(lower=0.0)
    dn = (-d).clip(lower=0.0)
    au = up.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    ad = dn.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    rs = au / ad.replace(0.0, np.nan)
    out = 100.0 - 100.0 / (1.0 + rs)
    out = out.where(ad > 0, 100.0)
    out[au.isna()] = np.nan
    return out


def entries(rsi, side, thr, mode="cross"):
    """진입 신호가 확정된 봉의 위치(정수 인덱스).
    cross: 기준선을 새로 넘은 봉만. state: 기준선 밖에 있는 모든 봉.
    zone_exit: 기준선 밖에 있다가 안으로 되돌아온 봉(꺾임을 확인하고 진입)."""
    r = rsi.values
    prev = np.roll(r, 1)
    prev[0] = np.nan
    if mode == "zone_exit":
        sig = ((prev >= thr) & (r < thr)) if side == "short" else ((prev <= thr) & (r > thr))
    elif side == "short":
        sig = (r >= thr) & ((prev < thr) if mode == "cross" else True)
    else:
        sig = (r <= thr) & ((prev > thr) if mode == "cross" else True)
    sig &= ~np.isnan(r) & ~np.isnan(prev)
    return np.flatnonzero(sig)


def simulate(df, rsi, side, thr, tp=None, sl=None, rsi_exit=None, max_bars=None,
             mode="cross", cost=COST_RT, entry_idx=None):
    """한 번에 한 포지션. 진입 = 신호 다음 봉 시가.
    tp/sl: 진입가 대비 비율(예 0.03). 같은 봉에서 둘 다 닿으면 손절이 먼저라고 본다.
    rsi_exit: 숏이면 RSI가 이 값 이하, 롱이면 이상이 되는 봉의 다음 시가에 청산.
    max_bars: 이 봉 수만큼 보유한 뒤 다음 시가에 청산."""
    o, h, l, c = (df[k].values for k in ("Open", "High", "Low", "Close"))
    r = rsi.values
    n = len(df)
    sig = entries(rsi, side, thr, mode) if entry_idx is None else np.asarray(entry_idx)
    sgn = 1.0 if side == "long" else -1.0
    trades, free_from = [], 0
    for i in sig:
        e = i + 1
        if e >= n or e < free_from:
            continue
        ep = o[e]
        tp_px = ep * (1 + sgn * tp) if tp is not None else None
        sl_px = ep * (1 - sgn * sl) if sl is not None else None
        worst = best = ep
        xp, xi, why = None, None, None
        j = e
        while j < n:
            if j > e:   # 갭으로 손절·익절선을 건너뛴 경우 시가 체결
                if sl_px is not None and sgn * (o[j] - sl_px) <= 0:
                    xp, xi, why = o[j], j, "sl_gap"
                elif tp_px is not None and sgn * (o[j] - tp_px) >= 0:
                    xp, xi, why = o[j], j, "tp_gap"
            if xp is None:
                adverse = l[j] if side == "long" else h[j]
                favor = h[j] if side == "long" else l[j]
                if sl_px is not None and sgn * (adverse - sl_px) <= 0:
                    xp, xi, why = sl_px, j, "sl"
                elif tp_px is not None and sgn * (favor - tp_px) >= 0:
                    xp, xi, why = tp_px, j, "tp"
            if xp is not None:
                worst = min(worst, xp) if side == "long" else max(worst, xp)
                best = max(best, xp) if side == "long" else min(best, xp)
                break
            worst = min(worst, l[j]) if side == "long" else max(worst, h[j])
            best = max(best, h[j]) if side == "long" else min(best, l[j])
            held = j - e + 1
            hit_rsi = rsi_exit is not None and not np.isnan(r[j]) and sgn * (r[j] - rsi_exit) >= 0
            hit_time = max_bars is not None and held >= max_bars
            if hit_rsi or hit_time or j == n - 1:
                if j == n - 1:
                    xp, xi, why = c[j], j, "open_end"
                else:
                    xp, xi, why = o[j + 1], j + 1, ("rsi" if hit_rsi else "time")
                break
            j += 1
        gross = sgn * (xp / ep - 1.0)
        trades.append(dict(
            sig_time=df.index[i], entry_time=df.index[e], exit_time=df.index[xi],
            side=side, entry=ep, exit=xp, gross=gross, net=gross - cost,
            bars=xi - e + (0 if why in ("rsi", "time") else 1), why=why,
            mae=sgn * (worst / ep - 1.0), mfe=sgn * (best / ep - 1.0), rsi_at_sig=r[i]))
        free_from = xi if why in ("rsi", "time") else xi + 1
    return pd.DataFrame(trades)


def stats(t, col="net"):
    if len(t) == 0:
        return dict(n=0)
    x = t[col].values
    w, ls = x[x > 0], x[x <= 0]
    eq = np.cumprod(np.maximum(1 + x, 0.0))      # -100% 이하 손실이면 그 뒤 자산은 0
    ruin = bool((1 + x <= 0).any())
    # 숏은 보유 도중 평가손이 -100%를 넘으면 계좌가 먼저 청산된다(뒤에 값이 돌아와도 소용없음)
    if "side" in t and len(t):
        hit = (t["side"].values == "short") & (t["mae"].values <= -1.0)
        if hit.any():
            ruin = True
            eq = eq.copy(); eq[int(np.argmax(hit)):] = 0.0
    peak = np.maximum.accumulate(np.concatenate([[1.0], eq]))[1:]
    return dict(
        n=len(x), win=len(w) / len(x),
        avg_win=w.mean() if len(w) else 0.0, avg_loss=ls.mean() if len(ls) else 0.0,
        payoff=(w.mean() / -ls.mean()) if len(w) and len(ls) and ls.mean() < 0 else np.nan,
        exp=x.mean(), med=np.median(x), total=eq[-1] - 1, worst=x.min(), best=x.max(),
        mdd=(eq / peak - 1).min(), worst_mae=t["mae"].min(), med_bars=float(np.median(t["bars"])),
        max_bars=int(t["bars"].max()), ruin=ruin,
        pf=(w.sum() / -ls.sum()) if len(ls) and ls.sum() < 0 else np.nan)


def fmt(s):
    if s.get("n", 0) == 0:
        return "거래 없음"
    tail = "  ★파산(보유 중 원금 전액 이상 손실)" if s.get("ruin") else ""
    return (f"n={s['n']:4d} 승률={s['win']*100:5.1f}% 평균익={s['avg_win']*100:+6.2f}% 평균손={s['avg_loss']*100:+6.2f}% "
            f"손익비={s['payoff']:.2f} 기대값={s['exp']*100:+6.3f}% 누적={s['total']*100:+8.1f}% "
            f"MDD={s['mdd']*100:6.1f}% 최악거래={s['worst']*100:+6.1f}% 최악역행={s['worst_mae']*100:+6.1f}% "
            f"보유중앙={s['med_bars']:.0f}봉 최장={s['max_bars']}봉" + tail)


def daily_regime(ma=20):
    """전일까지의 일봉 종가로 본 추세: 종가 > 이동평균이면 상승 추세."""
    d = pd.read_csv(REPO / "data" / "prices" / "SOXL.csv", parse_dates=["date"]).set_index("date")
    up = (d["close"] > d["close"].rolling(ma).mean()).shift(1)   # 전일 정보만 사용
    return up


def simulate_each(df, side, idx, tp=None, sl=None, max_bars=None, rsi_exit=None):
    """무작위 진입 비교용: 주어진 모든 봉에서 '다음 봉 시가 진입'을 따로따로 계산한
    총수익률(비용 차감 전) 배열. RSI 청산은 쓰지 않는다."""
    o, h, l, c = (df[k].values for k in ("Open", "High", "Low", "Close"))
    n = len(df); sgn = 1.0 if side == "long" else -1.0
    out = np.empty(len(idx))
    for k, i in enumerate(idx):
        e = i + 1; ep = o[e]
        tp_px = ep * (1 + sgn * tp) if tp is not None else None
        sl_px = ep * (1 - sgn * sl) if sl is not None else None
        xp = None; j = e
        while j < n:
            if j > e:
                if sl_px is not None and sgn * (o[j] - sl_px) <= 0: xp = o[j]
                elif tp_px is not None and sgn * (o[j] - tp_px) >= 0: xp = o[j]
            if xp is None:
                adverse = l[j] if side == "long" else h[j]; favor = h[j] if side == "long" else l[j]
                if sl_px is not None and sgn * (adverse - sl_px) <= 0: xp = sl_px
                elif tp_px is not None and sgn * (favor - tp_px) >= 0: xp = tp_px
            if xp is not None: break
            if (max_bars is not None and j - e + 1 >= max_bars) or j == n - 1:
                xp = c[j] if j == n - 1 else o[j + 1]; break
            j += 1
        out[k] = sgn * (xp / ep - 1.0)
    return out

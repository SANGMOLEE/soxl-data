"""개선판 저점 점수(v2) 계산식. 차트(BTC_저점_v2_chart.html)의 자바스크립트와 같은 식이다.

값 점수(0~100, 낮을수록 쌈)   = 세 값의 '지금까지 전 기간 백분위' 평균
    고점 대비 = 종가 / 사상 최고 종가,  MVRV = 종가 / 실현가격,  2년 평균 대비 = 종가 / 730일 평균(최소 365일)
전환 점수(0~100, 높을수록 돌아섬) = 최근 30·70·150일 종가 범위 안에서 지금 종가의 위치 평균
신호: MVRV < 1 이면서 종가가 90일 최저인 날 '대기'가 걸리고, 그 뒤 종가가 처음
      30일 최고가 되면 조기 신호, 70일 최고가 되면 확인 신호. 새 90일 최저가 나오면 다시 대기.
"""
import numpy as np
import pandas as pd

ARM, EARLY, CONFIRM = 90, 30, 70


def pct_all(s, minn=365):
    r = s.expanding(min_periods=minn)
    return 100 * (r.rank(method="average") - 0.5) / r.count()


def value_parts(c, rp):
    return {"dd": c / c.cummax(), "mv": c / rp, "m2": c / c.rolling(730, min_periods=365).mean()}


def value_score(c, rp):
    p = pd.DataFrame({k: pct_all(v) for k, v in value_parts(c, rp).items()})
    p["v"] = p[["dd", "mv", "m2"]].mean(axis=1, skipna=False)
    return p


def turn_score(c):
    pos = lambda n: (c - c.rolling(n).min()) / (c.rolling(n).max() - c.rolling(n).min())
    return 100 * (pos(30) + pos(70) + pos(150)) / 3


def signals(c, rp, n, arm=ARM, zone=1.0):
    """[(신호 위치, 대기 중 최저 종가 위치)] - 그날까지의 자료만 쓴다"""
    v = c.values
    armed = ((c / rp < zone) & (c <= c.rolling(arm).min())).values
    high = (c >= c.rolling(n).max()).values
    out, low = [], None
    for i in range(len(v)):
        if armed[i] and (low is None or v[i] < v[low]):
            low = i
        elif low is not None and high[i]:
            out.append((i, low))
            low = None
    return out


def judge(c, sig):
    """신호 뒤 저점의 2배를 먼저 찍으면 성공(True), 저점을 먼저 깨면 실패(False), 아직이면 None"""
    v, res = c.values, []
    for i, low in sig:
        w = v[i:]
        up = np.argmax(w >= 2 * v[low]) if (w >= 2 * v[low]).any() else 10**9
        dn = np.argmax(w < v[low]) if (w < v[low]).any() else 10**9
        res.append(None if up == dn else bool(up < dn))
    return res

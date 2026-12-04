#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매시간 도는 비트코인 투매 감시 — 조건 다섯 개 중 세 개 이상이면 알람.

  1) 일봉 종가(한국 시간 09:00 마감)가 실현가격 아래
  2) 24시간 거래량이 평소의 4.4배 이상        (평소 = 직전 720시간의 가운데 값, 최근 24시간 안 최고)
  3) 72시간 낙폭 −25% 이상                    (최근 24시간 안 가장 깊은 값)
  4) 선물 미결제약정이 7일 최고에서 −12% 이상
  5) 선물이 현물보다 1.0% 넘게 싸짐           (최근 24시간 안 최저)

표준 라이브러리만 쓴다. 선물 자료(4·5)만 websocket-client 가 필요하고, 없으면 스스로 설치를 시도한다.
출력 첫 줄: ALERT_NEW(새로 충족·조건 추가) · ALERT_HOLD(충족 유지, 6시간마다 다시 알림) · HOLD(충족 유지) · QUIET · ERROR
출력 둘째 줄: 알림으로 보낼 한 줄. 셋째 줄부터: 조건별 값.
쓰는 법: python3 alarm_hourly.py
"""
import json, os, random, re, string, subprocess, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from statistics import median

VX24, DD72, OI7, PREM, NEED = 4.4, -0.25, -0.12, -1.0, 3
CRASH_DD, CRASH_UP = -0.35, 0.15                       # 붕괴형 저점 신호: 72시간 −35% 이상 + 시간봉이 저가보다 15% 넘게 되올라 마감
KST = timezone(timedelta(hours=9))


def get(url, tries=4):
    last = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=40) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            last = e; time.sleep(2 + 2 * k)
    raise RuntimeError(f"{url.split('?')[0]} -> {last}")


def tv(symbol, n=220, timeout=40):
    """트레이딩뷰 공개 시간봉 → [(시각, 시가, 고가, 저가, 종가)] (fetch_tv.py 와 같은 방법)."""
    from websocket import create_connection
    rs = lambda: "".join(random.choice(string.ascii_lowercase) for _ in range(12))
    msg = lambda f, p: (lambda s: f"~m~{len(s)}~m~{s}")(json.dumps({"m": f, "p": p}, separators=(",", ":")))
    ws = create_connection("wss://data.tradingview.com/socket.io/websocket", header=["Origin: https://www.tradingview.com"], timeout=timeout)
    cs = "cs_" + rs()
    for f, p in [("set_auth_token", ["unauthorized_user_token"]), ("chart_create_session", [cs, ""]),
                 ("resolve_symbol", [cs, "sym1", "=" + json.dumps({"symbol": symbol, "adjustment": "splits", "session": "extended"})]),
                 ("create_series", [cs, "s1", "s1", "sym1", "60", n])]:
        ws.send(msg(f, p))
    rows = {}; t0 = time.time()
    while time.time() - t0 < timeout:
        r = ws.recv()
        if re.match(r"~m~\d+~m~~h~\d+", r): ws.send(r); continue
        for m in re.finditer(r'"v":\[([-0-9.eE+,]+)\]', r):
            v = [float(x) for x in m.group(1).split(",")]
            if len(v) >= 5: rows[v[0]] = v[:5]
        if "symbol_error" in r or "critical_error" in r or "series_error" in r: raise RuntimeError(symbol + " 오류")
        if "series_completed" in r: break
    ws.close()
    if not rows: raise RuntimeError(symbol + " 자료 없음")
    return sorted(rows.values())


def main():
    # ---------- 현물 시간봉 · 실현가격
    k = get("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=1000")
    T = [int(x[0]) // 1000 for x in k]; H = [float(x[2]) for x in k]; L = [float(x[3]) for x in k]; C = [float(x[4]) for x in k]; V = [float(x[5]) for x in k]
    n = len(T)
    if n < 800: raise RuntimeError(f"시간봉이 모자람 ({n})")
    if time.time() - T[-1] > 2 * 3600: raise RuntimeError("시세가 2시간 넘게 멈춰 있음")
    cm = get("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD,CapMVRVCur&frequency=1d&page_size=10&start_time="
             + (datetime.now(timezone.utc) - timedelta(days=12)).strftime("%Y-%m-%d"))["data"]
    cm = [r for r in cm if r.get("CapMVRVCur")]; RP = float(cm[-1]["PriceUSD"]) / float(cm[-1]["CapMVRVCur"]); RPd = cm[-1]["time"][5:10]

    v24 = [None] * n
    for i in range(23, n): v24[i] = sum(V[i - 23:i + 1])
    def vx24(i):
        base = [x for x in v24[max(0, i - 24 - 719):i - 24 + 1] if x is not None]
        return v24[i] / median(base) if len(base) >= 300 else None
    def dd72(i): return L[i] / max(H[max(0, i - 71):i + 1]) - 1
    day = lambda i: T[i] // 86400

    def spot(e):                                          # e = 진행 중인 봉의 위치 (그 앞은 모두 마감된 봉)
        j = e
        while day(j) == day(e): j -= 1                    # j = 어제(UTC) 마지막 봉 → 그 종가가 마감된 일봉 종가
        vx = max(x for x in (vx24(i) for i in range(e - 24, e)) if x is not None)
        dd = min(dd72(i) for i in range(e - 24, e + 1))
        crash = [i for i in range(e - 24, e) if dd72(i) <= CRASH_DD and C[i] / L[i] - 1 >= CRASH_UP]
        return dict(dclose=C[j], c1=C[j] < RP, vx=vx, c2=vx >= VX24, dd=dd, c3=dd <= DD72, crash=bool(crash))
    now, prev = spot(n - 1), spot(n - 2)

    # ---------- 선물 (받지 못하면 4·5는 빈칸으로 둔다)
    fut_err = None
    try:
        try: import websocket  # noqa
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "websocket-client"], capture_output=True, timeout=180)
        oi = [r[4] for r in tv("BINANCE:BTCUSDT.P_OI")]; pm = [r[3] for r in tv("BINANCE:BTCUSDT_PREMIUM")]
        for s, (o, p) in ((now, (oi, pm)), (prev, (oi[:-1], pm[:-1]))):
            s["oi"] = o[-1] / max(o[-168:]) - 1; s["c4"] = s["oi"] <= OI7; s["pm"] = min(p[-24:]); s["c5"] = s["pm"] <= PREM
        now["oi_abs"] = oi[-1]
    except Exception as e:
        fut_err = str(e)[:100]
        for s in (now, prev): s.update(oi=None, c4=None, pm=None, c5=None)

    cnt = lambda s: sum(1 for c in ("c1", "c2", "c3", "c4", "c5") if s[c])
    a, b = cnt(now), cnt(prev); px = C[-1]; low24 = min(L[-25:]); hi72 = max(H[-72:])
    when = datetime.now(KST).strftime("%m/%d %H:%M")
    if a >= NEED and (b < NEED or a > b) or (now["crash"] and not prev["crash"]): status = "ALERT_NEW"
    elif a >= NEED and datetime.now(timezone.utc).hour % 6 == 0: status = "ALERT_HOLD"
    elif a >= NEED: status = "HOLD"
    else: status = "QUIET"
    mark = lambda c: "빈칸" if c is None else ("충족" if c else "미달")
    head = f"BTC 투매 조건 {a}/5" + (" ★붕괴형 저점 신호" if now["crash"] else "") + f" · {px:,.0f}달러 (실현가격 {RP:,.0f} 대비 {px / RP - 1:+.1%}) · 24시간 저가 {low24:,.0f} · 한국 시간 {when}"
    print(status); print(head)
    print(f"1) 일봉 종가 {now['dclose']:,.0f} ↔ 실현가격 {RP:,.0f}({RPd} 값): {mark(now['c1'])}")
    print(f"2) 24시간 거래량 평소의 {now['vx']:.1f}배 (기준 {VX24}배): {mark(now['c2'])}")
    print(f"3) 72시간 낙폭 {now['dd']:+.1%} (기준 −25%, 지금 기준선 {hi72 * (1 + DD72):,.0f}달러): {mark(now['c3'])}")
    print("4) 미결제약정 7일 최고 대비 " + (f"{now['oi']:+.1%} ({now['oi_abs']:,.0f} BTC)" if now["oi"] is not None else "받지 못함") + f" (기준 −12%): {mark(now['c4'])}")
    print("5) 선물 − 현물 괴리 24시간 최저 " + (f"{now['pm']:+.2f}%" if now["pm"] is not None else "받지 못함") + f" (기준 −1.0%): {mark(now['c5'])}")
    print(f"한 시간 전 {b}/5 → 지금 {a}/5" + (f" · 선물 자료 오류: {fut_err}" if fut_err else ""))


if __name__ == "__main__":
    try: main()
    except Exception as e:
        print("ERROR"); print(f"점검 실패: {str(e)[:200]}"); sys.exit(0)

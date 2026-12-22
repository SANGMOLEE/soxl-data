#!/usr/bin/env python3
"""v2 차트를 만든다: 옛 차트 HTML(가격·옛 점수·차트 도구) + Coin Metrics 실현가격 → BTC_저점_v2_chart.html

사용: python3 build.py && python3 build_v2.py       점수 식은 v2core.py(파이썬)와 v2_template.html(자바스크립트)이 같다.
"""
import json
import pathlib
import re

from build import TAG
from improve_study import cm
from zone_analysis import prices

HERE = pathlib.Path(__file__).parent


def main():
    old = (HERE / "BTC_BBS_full_history_chart.html").read_text(encoding="utf-8")
    raw = json.JSONDecoder().raw_decode(old[old.index(TAG) + len(TAG):])[0]
    lib = max(re.findall(r"<script>([\s\S]*?)</script>", old), key=lambda s: len(s) if "LightweightCharts" in s and TAG not in s else 0)
    c = prices()
    d = cm("btc", ["PriceUSD", "CapMVRVCur"])
    rp = (d.PriceUSD / d.CapMVRVCur).dropna()
    rp = rp.reindex(c.index[c.index <= rp.index[-1]]).ffill()
    n = (c.index < raw["btc"][0][0]).sum()
    data = {"pre0": str(c.index[0])[:10], "pre": [round(float(x), 4) for x in c.iloc[:n]], "rp": [float(f"{x:.6g}") for x in rp],
            "btc": raw["btc"], "bbs": [b and b[0] for b in raw["bbs"]], "asof": raw["asof"]}
    t = (HERE / "v2_template.html").read_text(encoding="utf-8")
    t = t.replace("/*__LIB__*/", lib).replace("/*__DATA__*/", json.dumps(data, separators=(",", ":")))
    out = HERE / "BTC_저점_v2_chart.html"
    out.write_text(t, encoding="utf-8")
    print(out.name, len(t), "바이트 | 가격", data["btc"][-1][0], "| 실현가격", str(rp.index[-1])[:10], round(float(rp.iloc[-1])))


if __name__ == "__main__":
    main()

"""데이장 추세 이어가기 확인 + M 무작위 비교."""
from s11_toss import *
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): L=rd("SOXL_5m.csv"); m15=rd("SOXL_15m.csv")
R=raw("SOXL"); m15["ed"]=m15.et.dt.normalize().dt.tz_localize(None); m15["eh"]=m15.et.dt.hour*100+m15.et.dt.minute
print("15분봉 데이장(20:00~04:00 ET) 봉 수 해별",m15[(m15.et.dt.hour>=20)|(m15.et.dt.hour<4)].groupby(m15.et.dt.year).size().to_dict(),"프리장",m15[(m15.eh>=400)&(m15.eh<930)].groupby(m15.et.dt.year).size().to_dict())
def table(d,h1,last):
    g=d.assign(ed=d.et.dt.normalize().dt.tz_localize(None),eh=d.et.dt.hour*100+d.et.dt.minute); P=g[g.eh==h1].set_index("ed").close; O=g[g.eh==930].set_index("ed").open; C_=g[g.eh==last].set_index("ed").close; ix=P.index.intersection(O.index); pc=(R.close.shift(1)).reindex(ix); return pd.DataFrame({"g":P[ix]/pc-1,"z":O[ix]/P[ix]-1,"rest":C_.reindex(ix)/O[ix]-1}).dropna(subset=["g","z"]).query("abs(g)<.6")
A=table(m15,345,1545); B=table(L,350,1555)
def go(t,th,a,b,c=C):
    q=t.loc[a:b]; m=q.g.abs()>=th; v=(np.sign(q.g)*q.z-c)[m]; return v
print("\n=== 데이장 추세 이어가기 (SOXL ±1배로 셈)")
for nm,t,a,b in (("확인 2021-12~2025-03-16",A,"2021-12","2025-03-16"),("이미 본 2025-03-17~2026-12",B,"2025-03-17","2026-12-22")):
    print(nm,"데이장 자료 있는 날",len(t.loc[a:b]))
    for th in (.02,.03,.05): v=go(t,th,a,b); show(f"  ±{th*100:.0f}%↑ 비용0.2%",list(v.items())); q=t.loc[v.index]; show("      위로만",list(v[q.g>0].items())); show("      아래로만",list(v[q.g<0].items()))
    v=go(t,.03,a,b,.006); show("  ±3%↑ 비용0.6%",list(v.items()))
print("\n대조: 04:00~09:30 구간을 방향 없이 항상 롱"); show("  2021-12~2025-03",list((A.z-C)[:"2025-03-16"].items())); show("  2025-03-17~",list((B.z-C).items()))
print("\n=== M 무작위 비교: 같은 국면(10일 평균 일중폭 10%↑) 날의 정규장 아무 15분봉 뒤 진입, 같은 청산")
rg=((R.high-R.low)/R.close.shift(1)).rolling(10).mean().shift(1); b=m15[(m15.eh>=930)&(m15.eh<1600)]; G={d:z[["open","high","low","close"]].values for d,z in b.groupby("ed") if rg.get(d,0)>=.10}; print("국면 날 수",len(G),{y:sum(d.year==y for d in G) for y in range(2022,2027)})
def ex(V,i,tp=.013,sl=.05):
    e=V[i,0]
    for o,h,l,c in V[i:]:
        if l<=e*(1-sl): return min(o,e*(1-sl))/e-1-C
        if h>=e*(1+tp): return tp-C
    return V[-1,3]/e-1-C
q=rsi(m15.close); sg=m15[(q<25)&(q.shift(1)>=25)&(m15.eh>=930)&(m15.eh<1545)]; S0=[]
for d,z in sg.groupby("ed"):
    if d in G: i=(z.eh.iloc[0]//100*60+z.eh.iloc[0]%100-570)//15+1; S0.append((d,i))
S0=[(d,i) for d,i in S0 if i<len(G[d])]; real=np.array([ex(G[d],i) for d,i in S0]); rn=np.random.default_rng(1)
al=np.array([np.mean([ex(G[d],rn.integers(1,len(G[d])-1)) for d,_ in S0]) for _ in range(2000)]); ks=list(G); an=np.array([np.mean([ex(G[ks[k]],i if i<len(G[ks[k]]) else 5) for k,(_,i) in zip(rn.integers(0,len(ks),len(S0)),S0)]) for _ in range(2000)])
print(line("M (15분봉 체결, 24시간 RSI)",summ(real,[d for d,_ in S0]),30)); print(f"같은 날 무작위 시각 평균 {al.mean()*100:+.2f}% p={np.mean(al>=real.mean()):.3f} | 같은 국면 아무 날·같은 시각 평균 {an.mean()*100:+.2f}% p={np.mean(an>=real.mean()):.3f}")

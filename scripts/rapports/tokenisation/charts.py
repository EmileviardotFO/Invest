import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in ["Inter.ttf","Inter-Bold.ttf","Inter-SemiBold.ttf"]:
    fm.fontManager.addfont("fonts/"+f)
plt.rcParams.update({"axes.formatter.use_mathtext":False,"font.family":"Inter","font.size":9,"axes.edgecolor":"#dbd0bd","axes.labelcolor":"#3b3a36",
 "xtick.color":"#5b5a55","ytick.color":"#5b5a55","axes.spines.top":False,"axes.spines.right":False,"figure.dpi":200})
INK="#1d4f6e"; UP="#17754f"; DOWN="#a53f1a"; SAND="#dbd0bd"; GREY="#8a8578"
def fr(x,d=1): return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
def save(fig,n): fig.tight_layout(); fig.savefig(f"img/{n}.png",facecolor="white"); plt.close(fig)

# 1 croissance
fig,ax=plt.subplots(figsize=(6.6,2.7))
lab=["juil. 2025\n(IOSCO)","déc. 2025\n(RWA.xyz)","juin 2026\n(IOSCO)","9 déc. 2026\n(RWA.xyz)"]; v=[16,18.6,37,42.85]
b=ax.bar(lab,v,color=[INK]*3+[UP],width=.55)
for r,x in zip(b,v): ax.text(r.get_x()+r.get_width()/2,x+.8,fr(x)+" Md$",ha="center",fontsize=8.5,fontweight="bold",color="#22211e")
ax.set_ylabel("Md$"); ax.set_ylim(0,50); ax.grid(axis="y",color="#eee6d8"); ax.set_axisbelow(True)
save(fig,"croissance")

# 2 composition
fig,ax=plt.subplots(figsize=(6.6,2.6))
cat=["Fonds de bons du Trésor US","Crédit privé","Matières premières (or)","Actions et ETF","Autres (dette non US, immobilier…)"]
v=[14.2,8.3,5.1,3.6,7.8]
y=range(len(cat))[::-1]
b=ax.barh(list(y),v,color=[INK,INK,INK,UP,GREY],height=.6)
ax.set_yticks(list(y)); ax.set_yticklabels(cat)
for r,x in zip(b,v): ax.text(x+.2,r.get_y()+r.get_height()/2,f"{fr(x)} Md$ ({x/39*100:.0f} %)".replace(".",","),va="center",fontsize=8.5)
ax.set_xlim(0,19); ax.set_xlabel(r"Md\$ — 3 novembre 2026, total ≈ 39 Md\$")
save(fig,"composition")

# 3 fonds Trésor
fig,ax=plt.subplots(figsize=(6.6,2.4))
n=["BUIDL (BlackRock / Securitize)","USYC (Circle)","USDY (Ondo)","BENJI (Franklin Templeton)","OUSG (Ondo)"]; v=[2.70,2.60,2.23,1.70,0.40]
y=range(len(n))[::-1]; b=ax.barh(list(y),v,color=[INK,GREY,UP,GREY,UP],height=.6)
ax.set_yticks(list(y)); ax.set_yticklabels(n)
for r,x in zip(b,v): ax.text(x+.04,r.get_y()+r.get_height()/2,fr(x,2)+" Md$",va="center",fontsize=8.5)
ax.set_xlim(0,3.3); ax.set_xlabel("Md$ — 15 septembre 2026 (RWA.xyz)")
save(fig,"tresor")

# 4 plateformes
fig,ax=plt.subplots(figsize=(6.6,2.6))
n=["Ondo Finance","Securitize","Libeara","WisdomTree","Superstate","xStocks (Kraken)"]; v=[4.04,3.81,0.99,0.66,0.62,0.53]
y=range(len(n))[::-1]; b=ax.barh(list(y),v,color=[UP,INK,GREY,GREY,GREY,GREY],height=.6)
ax.set_yticks(list(y)); ax.set_yticklabels(n)
for r,x in zip(b,v): ax.text(x+.05,r.get_y()+r.get_height()/2,fr(x,2)+" Md$",va="center",fontsize=8.5)
ax.set_xlim(0,4.8); ax.set_xlabel(r"Md\$ — Ondo, Securitize : RWA.xyz (oct. 2026) ; autres : DefiLlama (déc. 2026)")
save(fig,"plateformes")

# 5 drawdown
fig,ax=plt.subplots(figsize=(6.6,2.3))
n=["Securitize (SECZ)\n17,01 $ → 4,98 $","Figure (FIGR)\n78,00 $ → 26,06 $","Jeton ONDO\n2,14 $ → 0,22 $"]
v=[-(1-4.98/17.01)*100,-(1-26.06/78)*100,-(1-0.2172/2.14)*100]
b=ax.bar(n,v,color=DOWN,width=.5)
for r,x in zip(b,v): ax.text(r.get_x()+r.get_width()/2,x-7,f"{x:.0f} %".replace("-","−"),ha="center",fontsize=9,fontweight="bold",color=DOWN)
ax.set_ylim(-100,0); ax.set_ylabel("% depuis le plus haut"); ax.axhline(0,color=SAND)
save(fig,"baisses")

# 6 prévisions (log)
fig,ax=plt.subplots(figsize=(6.6,2.5))
n=["Aujourd'hui\n(déc. 2026)","McKinsey\n2030","Citi\n2030 (central)","BCG / ADDX\n2030"]; v=[0.043,2.0,5.5,16.1]
b=ax.bar(n,v,color=[UP,INK,INK,INK],width=.5); ax.set_yscale("log"); ax.set_ylim(0.02,40)
for r,x in zip(b,v): ax.text(r.get_x()+r.get_width()/2,x*1.25,(fr(x,3) if x<1 else fr(x,1))+" T$",ha="center",fontsize=8.5,fontweight="bold")
ax.set_ylabel(r"Milliers de Md\$ (log)"); from matplotlib.ticker import FuncFormatter, FixedLocator; ax.yaxis.set_major_locator(FixedLocator([0.03,0.1,0.3,1,3,10,30])); ax.yaxis.set_minor_locator(FixedLocator([])); ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_: (f"{v:g}").replace(".",",")))
save(fig,"previsions")

# 7 stablecoins vs actifs
fig,ax=plt.subplots(figsize=(6.6,1.9))
n=["Stablecoins (dollar numérique)","Actifs réels tokenisés"]; v=[278.1,42.85]
b=ax.barh([1,0],v,color=[GREY,UP],height=.55); ax.set_yticks([1,0]); ax.set_yticklabels(n)
for r,x in zip(b,v): ax.text(x+3,r.get_y()+r.get_height()/2,fr(x)+" Md$",va="center",fontsize=8.5)
ax.set_xlim(0,330); ax.set_xlabel("Md$ — 9 décembre 2026 (DefiLlama, RWA.xyz)")
save(fig,"stablecoins")
print("ok")

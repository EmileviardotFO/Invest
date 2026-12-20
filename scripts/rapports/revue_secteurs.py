"""Revue hebdomadaire : PER et VE/EBIT médians par secteur et maillon contre les médianes annuelles 2016-2025
(années avec au moins 5 sociétés), et décomposition cours / bénéfices sur 3 ans (médiane des sociétés de référence
bénéficiaires, capitalisation passée = PER x bénéfice net à la clôture de l exercice, au moins 6 sociétés).
Usage : python3 scripts/rapports/revue_secteurs.py <dossier contenant sectors_prev.json = version de la semaine passée>
Écrit <dossier>/secteurs_out.json et affiche le tableau. Ne modifie rien dans data/."""
import json,statistics as st,sys
SP=sys.argv[1]
s=json.load(open('data/sectors.json')); p=json.load(open(SP+'/sectors_prev.json'))
u=json.load(open('data/fundamentals/us.json'))['rows']; ser=json.load(open('data/fundamentals/us_series.json'))['t']
def hstats(h,i,ni):
    v=[r[i] for r in h if 2016<=r[0]<=2025 and r[i] is not None and r[ni]>=5]
    return (st.median(v),min(v),max(v),len(v)) if len(v)>=4 else None
def decomp(keyf):
    cs=[];bs=[]
    for r in u:
        if r.get('petite') or not keyf(r) or not r.get('rn') or r['rn']<=0 or not r.get('mc'): continue
        S=ser.get(r['tk']); 
        if not S: continue
        y=S['y']; 
        try: yl=int(r['fye'][:4])
        except: continue
        if yl-3 not in y: continue
        i=y.index(yl-3); rn0=S['rn'][i]; pe0=S['pe'][i]
        if not rn0 or rn0<=0 or not pe0 or pe0<=0: continue
        mc0=pe0*rn0
        cs.append(r['mc']/mc0-1); bs.append(r['rn']/rn0-1)
    if len(cs)<6: return None
    return round(100*st.median(cs)),round(100*st.median(bs)),len(cs)
out=[]
for niv,D,P,kf in [('secteur',s['secteurs'],p['secteurs'],lambda k:(lambda r:r.get('secteur')==k)),('maillon',s['maillons'],p['maillons'],lambda k:(lambda r:r.get('maillon')==k))]:
    for k,m in D.items():
        if m.get('n',0)<8 or m.get('pe') is None: continue
        hp=hstats(m['hist'],1,2); he=hstats(m['hist'],3,4)
        if not hp: continue
        pv=P.get(k,{}).get('pe')
        d=decomp(kf(k))
        out.append(dict(niv=niv,k=k,nom=m.get('nom',k),n=m['n'],pe=m['pe'],pe_prev=pv,med=round(hp[0],1),mn=hp[1],mx=hp[2],ecart=round(100*(m['pe']/hp[0]-1)),
          ev=m.get('ev_ebit'),evmed=round(he[0],1) if he else None,evmx=he[2] if he else None,roic=m.get('roic'),roe=m.get('roe'),fin=m.get('fin'),
          haut=m['pe']>hp[2],bas=m['pe']<hp[1],dec=d))
json.dump(out,open(SP+'/secteurs_out.json','w'),ensure_ascii=False,indent=0)
for o in sorted(out,key=lambda o:-o['ecart']):
    print(f"{o['niv'][:3]} {o['k'][:26]:26} n={o['n']:3} PER {o['pe']:6} (sem.préc {o['pe_prev']}) méd {o['med']} [{o['mn']}-{o['mx']}] {o['ecart']:+4}% EV {o['ev']}/{o['evmed']} roic {o['roic']} {'HAUT' if o['haut'] else ''}{'BAS' if o['bas'] else ''} dec={o['dec']}")

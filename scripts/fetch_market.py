"""Cours des catégories de la page Marchés (Yahoo Finance via yfinance, gratuit).

Lit : data/marches/*.json (ETF et sociétés décrits à la main), data/catalogue.json (indices complets, niveau allégé),
      data/market.json (dernier état connu)
Écrit : data/market.json — par valeur : dernière clôture, performances (1 jour, 1 semaine, 1 mois, depuis janvier,
        1 an, 5 ans), 52 clôtures hebdomadaires ; embarqué dans la page.
        docs/charts/<valeur>.json — 400 dernières séances + clôtures hebdomadaires sur 5 ans ; chargé à la demande
        par le graphique de cours.
        data/profiles.json — fiche d'identité de chaque valeur (secteur, effectifs, capitalisation), relue chaque mois.
Une valeur introuvable est notée dans « missing » et garde son dernier état connu ; le champ « alts » d'une valeur
donne des symboles de rechange.
"""
import json
import re
import time
from datetime import date, timedelta
from pathlib import Path

import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "market.json"
CHARTS = ROOT / "docs" / "charts"
CUR = {".PA": "EUR", ".DE": "EUR", ".AS": "EUR", ".MI": "EUR", ".HE": "EUR", ".BR": "EUR", ".MC": "EUR", ".SW": "CHF",
       ".L": "GBp", ".ST": "SEK", ".OL": "NOK", ".CO": "DKK"}


def pct(last, ref):
    return round((last / ref - 1) * 100, 2) if ref else None


def currency(tk):
    if tk.endswith("-EUR"):
        return "EUR"
    m = re.search(r"\.[A-Z]+$", tk)
    return CUR.get(m.group(0), "USD") if m else "USD"


def safe(tk):
    return re.sub(r"[^A-Za-z0-9]", "_", tk)


def tickers():
    """Valeur -> symboles Yahoo de rechange (champ « alts ») à essayer si le premier ne répond pas."""
    seen = {}
    for p in sorted((ROOT / "data" / "marches").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        for it in c.get("etfs", []) + c.get("companies", []):
            seen.setdefault(it["tk"], it.get("alts", []))
    return seen


def history(sym):
    try:
        h = yf.Ticker(sym).history(period="5y", interval="1d", auto_adjust=False)
        return h["Close"].dropna()
    except Exception as e:  # une valeur en panne ne doit pas bloquer les autres
        print(f"{sym} : échec ({e})")
        return []


LONG_BUDGET = 350  # historiques longs et dividendes relus par passage (le reste aux passages suivants)
PV = 5  # version de la fiche : l'augmenter force une relecture de toutes les fiches
INFO = {"sector": "sector", "industry": "industry", "country": "country", "city": "city", "employees": "fullTimeEmployees",
        "mcap": "marketCap", "mcur": "currency", "fcur": "financialCurrency", "web": "website", "sum": "longBusinessSummary",
        "pe": "trailingPE", "fpe": "forwardPE", "peg": "trailingPegRatio", "eps": "trailingEps", "feps": "forwardEps", "pb": "priceToBook", "dy": "dividendYield", "payout": "payoutRatio", "beta": "beta",
        "rev": "totalRevenue", "revg": "revenueGrowth", "earng": "earningsGrowth", "margin": "profitMargins",
        "opm": "operatingMargins", "roe": "returnOnEquity", "debt": "totalDebt", "cash": "totalCash", "fcf": "freeCashflow",
        "target": "targetMeanPrice", "tlow": "targetLowPrice", "thigh": "targetHighPrice", "reco": "recommendationKey",
        "nan": "numberOfAnalystOpinions", "ins": "heldPercentInsiders", "inst": "heldPercentInstitutions",
        "exdiv": "exDividendDate", "nextres": "earningsTimestampStart", "family": "fundFamily", "assets": "totalAssets",
        "ipo": "firstTradeDateMilliseconds"}


SEC_UA = {"User-Agent": "InvestOutlook invest-outlook@users.noreply.github.com", "Accept-Encoding": "identity"}
_SEC = {}


def sec_cik(sym):
    """Numéro CIK de la SEC pour une valeur cotée aux États-Unis (liste officielle des émetteurs, lue une fois)."""
    if "map" not in _SEC:
        try:
            import urllib.request
            r = urllib.request.urlopen(urllib.request.Request("https://www.sec.gov/files/company_tickers.json", headers=SEC_UA), timeout=60)
            _SEC["map"] = {v["ticker"].upper(): v["cik_str"] for v in json.loads(r.read()).values()}
        except Exception as e:
            print(f"SEC : liste des émetteurs indisponible ({e})")
            _SEC["map"] = {}
    return _SEC["map"].get(sym.upper().replace("-", "."), _SEC["map"].get(sym.upper()))


def sec_facts(cik):
    """Dépôts officiels SEC : anciens noms avec dates, État d'immatriculation, activité déclarée."""
    import urllib.request
    try:
        r = urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json", headers=SEC_UA), timeout=30)
        j = json.loads(r.read())
        time.sleep(0.15)  # la SEC demande moins de 10 requêtes par seconde
    except Exception as e:
        print(f"SEC {cik} : indisponible ({e})")
        return {}
    out = {"cik": int(cik), "secname": j.get("name"), "sic": j.get("sicDescription"), "inc": j.get("stateOfIncorporationDescription") or j.get("stateOfIncorporation")}
    fn = [{"n": x.get("name"), "from": (x.get("from") or "")[:4], "to": (x.get("to") or "")[:4]} for x in j.get("formerNames") or []]
    if fn:
        out["former"] = fn
    return {k: v for k, v in out.items() if v}


def history_facts(summary):
    """Faits datés tirés de la présentation officielle (Yahoo, rédigée d'après les documents de la société)."""
    out = {}
    if not summary:
        return out
    m = re.search(r"(?:founded|incorporated|established) in (\d{4})", summary)
    if m:
        out["founded"] = int(m.group(1))
    m = re.search(r"formerly known as (.+?) and changed its name to (.+?) in ([A-Z][a-z]+ )?(\d{4})", summary)
    if m:
        out["renamed"] = {"from": m.group(1).strip(), "to": m.group(2).strip(), "y": int(m.group(4))}
    m = re.search(r"is a subsidiary of ([^.]+)\.", summary)
    if m:
        out["parent"] = m.group(1).strip()
    return out


def profile(sym, old, light=False):
    """Fiche d'identité et chiffres clés (Yahoo) : relue au plus une fois par mois. Comptes annuels pour les sociétés."""
    if old and old.get("v") == PV and old.get("at", "") > (date.today() - timedelta(days=30)).isoformat():
        return old
    try:
        t = yf.Ticker(sym)
        i = t.info or {}
    except Exception as e:
        print(f"{sym} : fiche indisponible ({e})")
        return old
    keep = {k: i.get(src) for k, src in INFO.items()}
    off = i.get("companyOfficers") or []
    if off:
        keep["ceo"] = f"{off[0].get('name', '')} ({off[0].get('title', '')})".strip()
    keep = {k: v for k, v in keep.items() if v not in (None, "", "()")}
    keep.update(history_facts(keep.get("sum")))
    try:  # principaux détenteurs institutionnels (déclarations 13F pour les valeurs américaines), via Yahoo
        ih = t.institutional_holders
        if ih is not None and len(ih):
            keep["holders"] = [{"n": str(r["Holder"]), "p": round(float(r["pctHeld"]), 4)} for _, r in ih.head(8).iterrows() if r.get("pctHeld") == r.get("pctHeld")]
    except Exception as e:
        print(f"{sym} : détenteurs indisponibles ({e})")
    if "." not in sym and "=" not in sym and "-USD" not in sym:
        cik = sec_cik(sym)
        if cik:
            keep.update(sec_facts(cik))
    if keep.get("rev") and not light:
        try:  # chiffre d'affaires et résultat net des derniers exercices
            st = t.income_stmt
            fin = []
            for col in list(st.columns)[:5]:
                rev = st.at["Total Revenue", col] if "Total Revenue" in st.index else None
                ni = st.at["Net Income", col] if "Net Income" in st.index else None
                if rev == rev and rev is not None:
                    fin.append({"y": int(col.year), "rev": float(rev), "ni": float(ni) if ni == ni and ni is not None else None})
            if fin:
                keep["fin"] = sorted(fin, key=lambda x: x["y"])
        except Exception as e:
            print(f"{sym} : comptes indisponibles ({e})")
    return {**keep, "at": date.today().isoformat(), "v": PV} if keep else old


RSS = "https://news.google.com/rss/search?q={q}&hl=fr&gl=FR&ceid=FR:fr"


def headlines(name):
    """Six derniers titres de presse en français (flux Google Actualités)."""
    import urllib.parse
    import urllib.request
    import xml.etree.ElementTree as ET
    from email.utils import parsedate_to_datetime
    url = RSS.format(q=urllib.parse.quote(f'"{name}" action OR bourse OR résultats when:30d'))
    root = ET.fromstring(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())
    items = []
    for it in root.iter("item"):
        title = it.findtext("title", "").rsplit(" - ", 1)
        try:
            d = parsedate_to_datetime(it.findtext("pubDate", "")).strftime("%Y-%m-%d")
        except Exception:
            d = ""
        items.append({"t": title[0].strip(), "s": it.findtext("source") or (title[1] if len(title) > 1 else ""), "d": d, "u": it.findtext("link", "")})
    return sorted(items, key=lambda x: x["d"], reverse=True)[:6]


def batch(tks):
    """Clôtures de nombreuses valeurs en peu de requêtes (lots de 80). Valeur -> série, absente si rien n'est revenu."""
    got = {}
    for k in range(0, len(tks), 80):
        chunk = tks[k:k + 80]
        try:
            df = yf.download(chunk, period="5y", interval="1d", auto_adjust=False, group_by="ticker", threads=True, progress=False)
        except Exception as e:
            print(f"lot {k} : échec ({e})")
            continue
        for tk in chunk:
            try:
                c = (df[tk]["Close"] if len(chunk) > 1 else df["Close"]).dropna()
                if hasattr(c, "columns"):
                    c = c.iloc[:, 0]
                if len(c) >= 2:
                    got[tk] = c
            except Exception:
                pass
        print(f"lot {k} : {len(got)} valeurs reçues au total")
        time.sleep(1)
    return got


def main():
    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"t": {}}
    T, missing = out.setdefault("t", {}), []
    CHARTS.mkdir(parents=True, exist_ok=True)
    PF = ROOT / "data" / "profiles.json"
    profiles = json.loads(PF.read_text(encoding="utf-8")) if PF.exists() else {}
    curated = tickers()
    names = {}
    for p in sorted((ROOT / "data" / "marches").glob("*.json")):
        for it in json.loads(p.read_text(encoding="utf-8")).get("companies", []):
            if "=" not in it["tk"] and not it["tk"].endswith("-EUR"):
                names.setdefault(it["tk"], it["name"])
    NW = ROOT / "data" / "headlines.json"
    news = json.loads(NW.read_text(encoding="utf-8")) if NW.exists() else {}
    news_fail, stale = 0, (date.today() - timedelta(days=2)).isoformat()
    CAT = ROOT / "data" / "catalogue.json"
    light = [i["tk"] for i in json.loads(CAT.read_text(encoding="utf-8"))["items"]] if CAT.exists() else []
    light = [t for t in light if t not in curated]
    closes = batch(list(curated) + light)
    long_left = [LONG_BUDGET]
    new_profiles, fails = 0, 0
    for tk in list(curated) + light:
        full = tk in curated
        src, close = tk, closes.get(tk, [])
        if len(close) < 2 and full:
            close = history(tk)
        for alt in curated.get(tk, []):
            if len(close) >= 2:
                break
            src, close = alt, history(alt)
        if len(close) < 2:
            missing.append(tk)
            continue
        close.index = close.index.tz_localize(None) if close.index.tz is not None else close.index
        # Fiche d'identité : toujours pour les valeurs décrites à la main ; par tranches de 300 nouvelles pour le catalogue
        pf = profiles.get(tk)
        if full or pf or (new_profiles < 300 and fails < 15):
            fresh = profile(src, pf, light=not full)
            if fresh is not pf:
                new_profiles += 1
                fails = 0 if fresh else fails + 1
                time.sleep(0.1)
            pf = fresh
        if pf:
            profiles[tk] = pf
        cur = (pf or {}).get("mcur") or currency(src)
        if cur == "USX":  # contrats agricoles américains cotés en cents : ramenés en dollars
            close, cur = close / 100, "USD"
        last, d = float(close.iloc[-1]), close.index[-1]

        def at(day):  # dernière clôture à cette date ou avant
            s = close[close.index <= day]
            return float(s.iloc[-1]) if len(s) else None

        five = float(close.iloc[0]) if (d - close.index[0]).days > 1750 else None  # 5 ans si l'historique les couvre
        weekly = close.resample("W-FRI").last().dropna()
        T[tk] = {
            "cur": cur, "l": round(last, 4), "d": d.strftime("%Y-%m-%d"),
            "p": {"d1": pct(last, float(close.iloc[-2])), "w1": pct(last, at(d - timedelta(days=7))),
                  "m1": pct(last, at(d - timedelta(days=30))), "ytd": pct(last, at(d.replace(month=1, day=1) - timedelta(days=1))),
                  "y1": pct(last, at(d - timedelta(days=365))), "y5": pct(last, five)},
            "hi": round(float(close.tail(252).max()), 4), "lo": round(float(close.tail(252).min()), 4),
        }
        if full:  # série hebdomadaire embarquée : secours du graphique quand le fichier n'est pas joignable
            T[tk]["w"] = [round(float(v), 4) for v in weekly.tail(53)]
        if src != tk:
            T[tk]["src"] = src
        if pf and pf.get("mcap"):
            T[tk]["mc"], T[tk]["mcur"] = pf["mcap"], pf.get("mcur")
        for k in ("pe", "fpe", "peg"):  # valorisation embarquée dans la page (médianes par catégorie, alertes)
            if pf and isinstance(pf.get(k), (int, float)) and 0 < pf[k] < 1000:
                T[tk][k] = round(pf[k], 2)
        if pf and pf.get("web"):
            T[tk]["web"] = re.sub(r"^https?://(www\.)?", "", pf["web"]).split("/")[0]
        if tk in names and news_fail < 10 and news.get(tk, {}).get("at", "") < stale:
            try:
                news[tk] = {"at": date.today().isoformat(), "items": headlines(names[tk])}
                news_fail = 0
            except Exception as e:
                news_fail += 1
                print(f"{tk} : titres indisponibles ({e})")
            time.sleep(0.2)
        daily = close.tail(400 if full else 130)
        older = weekly[weekly.index < daily.index[0]]
        # Historique long (clôtures mensuelles depuis la cotation) et dividendes versés : relus au plus une fois par mois,
        # LONG_BUDGET valeurs par passage (les valeurs décrites à la main d'abord), gardés d'un passage à l'autre.
        cf = CHARTS / f"{safe(tk)}.json"
        try:
            prev = json.loads(cf.read_text(encoding="utf-8")) if cf.exists() else {}
        except Exception:
            prev = {}
        lg = {k: prev[k] for k in ("mx", "dv", "lat") if k in prev}
        if lg.get("lat", "") < (date.today() - timedelta(days=30)).isoformat() and long_left[0] > 0:
            long_left[0] -= 1
            try:
                h = yf.Ticker(src).history(period="max", interval="1mo", auto_adjust=False, actions=True)
                k100 = 100 if (pf or {}).get("mcur") == "USX" else 1
                cl = h["Close"].dropna() / k100
                lg = {"mx": [[x.strftime("%Y-%m"), round(float(v), 4)] for x, v in cl.items()],
                      "dv": [[x.strftime("%Y-%m"), round(float(v) / k100, 6)] for x, v in h["Dividends"].items() if v > 0] if "Dividends" in h else [],
                      "lat": date.today().isoformat()}
                time.sleep(0.15)
            except Exception as e:
                print(f"{tk} : historique long indisponible ({e})")
        (CHARTS / f"{safe(tk)}.json").write_text(json.dumps({**lg,
            "t": tk, "cur": cur, "info": {k: v for k, v in (pf or {}).items() if k not in ("at", "v")}, "news": news.get(tk, {}).get("items", []),
            "wd": [x.strftime("%Y-%m-%d") for x in older.index], "wc": [round(float(v), 4) for v in older],
            "d": [x.strftime("%Y-%m-%d") for x in daily.index], "c": [round(float(v), 4) for v in daily],
        }, separators=(",", ":")), encoding="utf-8")
    wanted = set(curated) | set(light)
    for tk in [t for t in T if t not in wanted]:  # valeur sortie des listes : on ne la garde pas dans la page
        del T[tk]
    PF.write_text(json.dumps(profiles, ensure_ascii=False, indent=0), encoding="utf-8")
    NW.write_text(json.dumps(news, ensure_ascii=False, indent=0), encoding="utf-8")
    out["updated"] = date.today().isoformat()
    out["missing"] = [t for t in missing if t in curated]
    out["missing_catalogue"] = [t for t in missing if t not in curated]
    out["note"] = "Généré par scripts/fetch_market.py (Yahoo Finance via yfinance). Clôtures non ajustées des dividendes, en devise de cotation."
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(T)} valeurs ; introuvables : {len(out['missing'])} décrites à la main {out['missing']}, {len(out['missing_catalogue'])} du catalogue ; {new_profiles} fiches relues")


if __name__ == "__main__":
    main()

"""Catalogue élargi : composition du S&P 500 et du STOXX Europe 600, classée dans les catégories de la page Marchés.

Écrit : data/catalogue.json — {items: [{tk, name, sym, pays, sub, cat, idx}], log: [...]}.
Sources gratuites, sans Wikipédia : positions publiées du SPDR SPY (State Street), jeu de données GitHub pour les secteurs,
positions de l'ETF iShares STOXX Europe 600 pour l'Europe. Si une source échoue, la liste précédente est conservée.
Les valeurs déjà décrites à la main dans data/marches/*.json ne sont pas reprises ici.
"""
import csv
import io
import json
import re
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "catalogue.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept-Language": "de-DE,de;q=0.9,en;q=0.8"}
SP_CSV = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
EU_CSV = ("https://www.ishares.com/de/privatanleger/de/produkte/251931/ishares-stoxx-europe-600-ucits-etf-de-fund/"
          "1478772653255.ajax?fileType=csv&fileName=EXSA_holdings&dataType=fund")
GICS = {"information technology": "tech", "it": "tech", "informationstechnologie": "tech", "health care": "sante",
        "gesundheitsversorgung": "sante", "gesundheitswesen": "sante", "financials": "finance", "finanzen": "finance",
        "energy": "energie", "energie": "energie", "industrials": "electrification", "industrie": "electrification",
        "consumer discretionary": "luxe", "zyklische konsumgüter": "luxe", "consumer staples": "alimentation",
        "nichtzyklische konsumgüter": "alimentation", "basiskonsumgüter": "alimentation", "materials": "mines",
        "materialien": "mines", "roh-, hilfs- & betriebsstoffe": "mines", "utilities": "services-publics",
        "versorger": "services-publics", "real estate": "immobilier", "immobilien": "immobilier",
        "communication services": "logiciels", "communication": "logiciels", "kommunikation": "logiciels",
        "kommunikationsdienste": "logiciels"}
SECT_FR = {"tech": "Technologie", "sante": "Santé", "finance": "Finance", "energie": "Énergie", "electrification": "Industrie",
           "luxe": "Consommation discrétionnaire", "alimentation": "Consommation de base", "mines": "Matériaux",
           "services-publics": "Services publics", "immobilier": "Immobilier", "logiciels": "Communication", "defense": "Défense"}
EXCH = [("paris", ".PA"), ("xetra", ".DE"), ("london", ".L"), ("swiss", ".SW"), ("copenhagen", ".CO"), ("helsinki", ".HE"),
        ("oslo", ".OL"), ("madrid", ".MC"), ("italiana", ".MI"), ("amsterdam", ".AS"), ("brussels", ".BR"), ("lisbon", ".LS"),
        ("wiener", ".VI"), ("irish", ".IR"), ("warsaw", ".WA"), ("stockholm", ".ST"), ("nordic", ".ST")]
LAND = {"deutschland": ("Allemagne", ".DE"), "frankreich": ("France", ".PA"), "vereinigtes königreich": ("Royaume-Uni", ".L"),
        "schweiz": ("Suisse", ".SW"), "niederlande": ("Pays-Bas", ".AS"), "spanien": ("Espagne", ".MC"), "italien": ("Italie", ".MI"),
        "schweden": ("Suède", ".ST"), "dänemark": ("Danemark", ".CO"), "finnland": ("Finlande", ".HE"), "norwegen": ("Norvège", ".OL"),
        "belgien": ("Belgique", ".BR"), "portugal": ("Portugal", ".LS"), "österreich": ("Autriche", ".VI"), "irland": ("Irlande", ".IR"),
        "polen": ("Pologne", ".WA"), "luxemburg": ("Luxembourg", ".PA"),
        "germany": ("Allemagne", ".DE"), "france": ("France", ".PA"), "united kingdom": ("Royaume-Uni", ".L"),
        "switzerland": ("Suisse", ".SW"), "netherlands": ("Pays-Bas", ".AS"), "spain": ("Espagne", ".MC"), "italy": ("Italie", ".MI"),
        "sweden": ("Suède", ".ST"), "denmark": ("Danemark", ".CO"), "finland": ("Finlande", ".HE"), "norway": ("Norvège", ".OL"),
        "belgium": ("Belgique", ".BR"), "austria": ("Autriche", ".VI"), "ireland": ("Irlande", ".IR"), "poland": ("Pologne", ".WA")}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8-sig", errors="replace")


SPY_XLSX = "https://www.ssga.com/us/en/intermediary/library-content/products/fund-data/etfs/us/holdings-daily-us-en-spy.xlsx"


def sp500(log):
    rows, names = [], {}
    try:  # source officielle : positions quotidiennes de l'ETF SPDR S&P 500 (State Street)
        import pandas as pd
        req = urllib.request.Request(SPY_XLSX, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
        t = pd.read_excel(io.BytesIO(raw), header=None)
        h = next(i for i in range(15) if "Ticker" in [str(x).strip() for x in t.iloc[i]])
        t.columns = [str(x).strip() for x in t.iloc[h]]
        for _, r in t.iloc[h + 1:].iterrows():
            tk, nm = str(r.get("Ticker", "")).strip(), str(r.get("Name", "")).strip()
            if tk and tk not in ("nan", "-", "CASH_USD") and nm != "nan" and len(tk) <= 6:
                names[tk] = nm
        log.append(f"S&P 500 : {len(names)} lignes (State Street, positions du SPDR SPY)")
    except Exception as e:
        log.append(f"S&P 500, State Street : échec ({e})")
    try:
        for r in csv.DictReader(io.StringIO(get(SP_CSV))):
            rows.append((r["Symbol"], r["Security"], r.get("GICS Sector", ""), r.get("GICS Sub-Industry", "")))
        log.append(f"S&P 500 : {len(rows)} lignes (jeu de données GitHub)")
    except Exception as e:
        log.append(f"S&P 500, jeu de données : échec ({e})")
    if names:  # la liste officielle fait foi : on garde les secteurs GICS du jeu de données quand ils existent
        known = {r[0].replace(".", "-"): r for r in rows}
        rows = [known.get(tk.replace(".", "-"), (tk, nm.title(), "", "")) for tk, nm in names.items()]
    out = []
    for sym, name, sector, sub in rows:
        cat = GICS.get(sector.strip().lower(), "etats-unis")
        if "aerospace" in sub.lower():
            cat = "defense"
        elif cat == "tech" and ("software" in sub.lower() or "it consulting" in sub.lower() or "internet services" in sub.lower()):
            cat = "logiciels"
        out.append({"tk": sym.strip().replace(".", "-"), "name": name.strip(), "sym": sym.strip(), "pays": "États-Unis",
                    "sub": sub.strip() or sector.strip(), "cat": cat, "idx": "S&P 500"})
    return out


def stoxx600(log):
    uk = ("https://www.ishares.com/uk/individual/en/products/251931/ishares-stoxx-europe-600-ucits-etf-de-fund/"
          "1506575576011.ajax?fileType=csv&fileName=EXSA_holdings&dataType=fund")
    lines = start = None
    us = ("https://www.ishares.com/us/products/264617/ishares-core-msci-europe-etf/1467271812596.ajax"
          "?fileType=csv&fileName=IEUR_holdings&dataType=fund")  # secours : MSCI Europe élargi (environ 1 000 lignes)
    for i, url in enumerate([EU_CSV + "&siteEntryPassthrough=true", us]):
        try:
            lines = [l.lstrip("\ufeff").strip('"') if n < 5 else l for n, l in enumerate(get(url).splitlines())]
        except Exception as e:
            log.append(f"STOXX Europe 600 : adresse {i} en échec ({e})")
            continue
        start = next((n for n, l in enumerate(lines[:40]) if l.lower().lstrip('"').startswith(("emittententicker", "ticker", "issuer ticker"))), None)
        if start is not None:
            break
        log.append(f"STOXX Europe 600 : adresse {i}, en-tête introuvable ; début : " + " | ".join(lines[:3])[:160])
    if start is None:
        return []
    rd = csv.DictReader(io.StringIO("\n".join(lines[start:])))
    f = {k.lower().strip(): k for k in rd.fieldnames}
    col = lambda *names: next((f[n] for n in names if n in f), None)
    c_t, c_n, c_s = col("emittententicker", "ticker", "issuer ticker"), col("name"), col("sektor", "sector")
    c_a, c_l, c_x = col("anlageklasse", "asset class"), col("standort", "location"), col("börse", "exchange")
    out, unknown = [], set()
    for r in rd:
        if not r.get(c_t) or (c_a and r[c_a].strip().lower() not in ("aktien", "equity")):
            continue
        land = LAND.get((r.get(c_l) or "").strip().lower())
        ex = (r.get(c_x) or "").lower()
        suf = next((s for k, s in EXCH if k in ex), land[1] if land else None)
        if not suf:
            unknown.add(r.get(c_x) or "?")
            continue
        sym = r[c_t].strip().rstrip(".")
        tk = re.sub(r"[ ./]", "-", sym) + suf
        cat = GICS.get((r.get(c_s) or "").strip().lower(), "europe")
        out.append({"tk": tk, "name": r[c_n].strip().title(), "sym": sym, "pays": land[0] if land else (r.get(c_l) or "").strip(),
                    "sub": SECT_FR.get(cat, (r.get(c_s) or "").strip()), "cat": cat, "idx": "Europe"})
    log.append(f"STOXX Europe 600 : {len(out)} lignes ; places non reconnues : {sorted(unknown)[:8]}")
    return out


def main():
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"items": []}
    curated = set()
    for p in (ROOT / "data" / "marches").glob("*.json"):
        c = json.loads(p.read_text(encoding="utf-8"))
        curated |= {i["tk"] for i in c.get("etfs", []) + c.get("companies", [])}
    log = []
    us, eu = sp500(log), stoxx600(log)
    keep = lambda idx: [i for i in old["items"] if i.get("idx") == idx]
    if len(us) < 400:
        us = keep("S&P 500"); log.append(f"S&P 500 : liste précédente conservée ({len(us)})")
    if len(eu) < 200:
        eu = keep("Europe"); log.append(f"Europe : liste précédente conservée ({len(eu)})")
    seen, items = set(curated), []
    for it in us + eu:
        if it["tk"] not in seen:
            seen.add(it["tk"]); items.append(it)
    OUT.write_text(json.dumps({"updated": date.today().isoformat(), "log": log, "items": items}, ensure_ascii=False, indent=0), encoding="utf-8")
    print("\n".join(log)); print(f"{len(items)} valeurs au catalogue élargi")


if __name__ == "__main__":
    main()

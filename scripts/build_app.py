"""Données de l'application iPhone Invest Outlook (projet Xcode dans ios/).

L'app ne contient aucune donnée personnelle : elle lit ces fichiers publics sur GitHub Pages
(https://emileviardotfo.github.io/Invest/data/app/…), puis le portefeuille et les listes restent dans le téléphone.

Lit : data/market.json, data/marches.json, data/marches/*.json, data/analyses.json, data/catalogue.json, data/news.json,
      data/suivi.json, data/queue.json, data/instruments.json, data/prices.json, data/fx.json, data/radar.json,
      data/fundamentals/us.json, docs/fiches/*.json, docs/charts/*.json
Écrit (docs/data/app/) :
  core.json     cours allégés, catégories, analyses, news, veille, instruments (ISIN → cotation, pour le portefeuille)
  search.json   catalogue complet (recherche)
  fichier.json  fichier entreprises : analyses + radar (ratios SEC calculés par nous), classes provisoires
  secteurs.json évolution des secteurs (médiane des sociétés, indice équipondéré) et performances par période
Lancer : python3 scripts/build_app.py (appelé aussi à la fin de build_site.py)
"""
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"
OUT = DOCS / "data" / "app"

PERF = ["d1", "w1", "m1", "ytd", "y1", "y5"]
# Périodes des secteurs : nombre de séances (quotidien) ou de semaines (hebdomadaire)
PERIODES = [("m1", "d", 21), ("m2", "d", 42), ("m3", "d", 63), ("m6", "d", 126), ("y1", "d", 250), ("y3", "w", 156)]

# Classes du fichier entreprises : PROVISOIRES, à définir avec Emile (affichées telles quelles dans l'app)
CRITERES = {
    "leader": "Parmi les 3 plus grosses capitalisations de son secteur dans le fichier.",
    "pepite": "Capitalisation sous 20 Md€, qualité ≥ 65 et valorisation ≥ 65 (analyse) ou qualité ≥ 70 et décote ≥ 70 (radar), hors piège.",
    "emergent": "Chiffre d'affaires en hausse d'au moins 20 % par an sur 3 ans, capitalisation sous 50 Md€.",
    "piege": "Signalé par le radar : marges au plus haut du cycle ou bénéfices en chute.",
}


def load(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def fname(tk):
    return "".join(c if c.isalnum() else "_" for c in tk)


def perf(a, b):
    return round((b / a - 1) * 100, 2) if a and b else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    market = load(DATA / "market.json", {"t": {}})
    fx = load(DATA / "fx.json", {}).get("EURUSD", {}).get("last") or 1.08
    MT = market.get("t", {})
    # Cours allégés : [devise, dernier, date, d1, w1, m1, ytd, y1, y5, PER, PER prévu, capitalisation, devise cap., domaine, haut 52s, bas 52s]
    v = {}
    for tk, m in MT.items():
        p = m.get("p") or {}
        v[tk] = [m.get("cur"), m.get("l"), m.get("d")] + [p.get(k) for k in PERF] + [
            m.get("pe"), m.get("fpe"), m.get("mc"), m.get("mcur"), m.get("web"), m.get("hi"), m.get("lo")]

    idx = load(DATA / "marches.json", {"families": []})
    cats = {}
    for f in sorted((DATA / "marches").glob("*.json")):
        c = load(f)
        keep = ("tk", "name", "sym", "pays", "sub", "desc", "domain", "isin", "ter", "etf")
        cats[c["id"]] = {
            "id": c["id"], "name": c["name"], "updated": c.get("updated"), "insight": c.get("insight"),
            "companies": [{k: i[k] for k in keep if k in i} for i in c.get("companies", [])],
            "etfs": [{k: i[k] for k in keep if k in i} for i in c.get("etfs", [])],
            "basket": c.get("basket", []),
        }
    cat_of = {}
    for c in cats.values():
        for i in c["companies"] + c["etfs"]:
            cat_of.setdefault(i["tk"], c["id"])

    analyses = (load(DATA / "analyses.json", {"t": {}}) or {}).get("t", {})
    fiches = {}
    for f in sorted((DOCS / "fiches").glob("*.json")):
        F = load(f)
        if F.get("tk"):
            fiches[F["tk"]] = {"f": f.stem, "full": bool(F.get("notes") and F.get("piliers"))}
    charts = sorted(p.stem for p in (DOCS / "charts").glob("*.json"))
    # Composition des ETF (scripts/fetch_holdings.py) : symbole -> fichier docs/etf/<f>.json, chargé à la demande
    etf_comp = {}
    for f in sorted((DOCS / "etf").glob("*.json")) if (DOCS / "etf").exists() else []:
        E = load(f)
        if E.get("tk") and E.get("rows"):
            etf_comp[E["tk"]] = f.stem

    news = load(DATA / "news.json", {"items": []})
    items = sorted(news.get("items", []), key=lambda x: (x.get("date", ""), bool(x.get("top"))), reverse=True)[:300]
    suivi = load(DATA / "suivi.json", {})
    qi = load(DATA / "queue.json", {"items": []}).get("items", [])
    inst = load(DATA / "instruments.json", {"items": {}, "bonds": {}})
    prices = load(DATA / "prices.json", {"series": {}}).get("series", {})

    # Catégorie de chaque nouvelle (filtre de l'onglet News) : sujet de marché, sinon catégorie de la société
    radar_sect = {r["tk"]: r.get("secteur") for r in (load(DATA / "radar.json", {"rows": []}) or {}).get("rows", [])}
    news_rows = []
    for n in items:
        r = {k: n.get(k) for k in ("ticker", "date", "kind", "title", "source", "url", "tone", "top", "lang")}
        r["cat"] = n.get("cat") or cat_of.get(n.get("ticker")) or radar_sect.get(n.get("ticker")) or ""
        news_rows.append(r)
    names_cat = {c["id"]: c["name"] for c in cats.values()}
    names_cat.update({"douane": "Droits de douane", "telecoms-medias": "Télécoms et médias"})
    counts = {}
    for r in news_rows:
        if r["cat"]:
            counts[r["cat"]] = counts.get(r["cat"], 0) + 1
    news_cats = [{"id": k, "name": names_cat.get(k, k)} for k, _ in sorted(counts.items(), key=lambda x: -x[1])]

    core = {
        "updated": market.get("updated"),
        "eurusd": fx,
        "v": v,
        "families": idx.get("families", []),
        "cats": cats,
        "an": analyses,
        "fiches": fiches,
        "charts": charts,
        "etf": etf_comp,
        "news": news_rows,
        "newsCats": news_cats,
        "suivi": {"seuil": suivi.get("seuil"), "seuils": suivi.get("seuils", {}), "tickers": suivi.get("tickers", []),
                  "valo": suivi.get("valo", {}),
                  # Seuils des tableaux de veille (data/veille/*.json) : affichés dans « À regarder » quand ils sont franchis
                  "veille": [{k: a[k] for k in ("ticker", "below", "above", "label") if k in a}
                             for vf in sorted((DATA / "veille").glob("*.json"))
                             for a in (load(vf, {}) or {}).get("alerts", [])]},
        # Logos vérifiés (scripts/fetch_logos.py) : docs/logos/<valeur>.png ; sinon initiales, jamais de logo deviné
        "logos": sorted(tk for tk, r in (load(DATA / "logos.json", {}) or {}).items() if r.get("status") == "ok"),
        "queue": {"total": len(qi), "fait": sum(1 for i in qi if i.get("status") == "fait")},
        # Fiches produits publiques (ISIN → cotation, prix de référence datés) : aucune quantité ici
        "instruments": inst.get("items", {}),
        "bonds": inst.get("bonds", {}),
        "px": {tk: [s.get("last"), s.get("last_date"), s.get("currency")] for tk, s in prices.items()},
    }

    # ---------- Recherche ----------
    seen, search = set(), []
    for c in cats.values():
        for i in c["companies"] + c["etfs"]:
            if i["tk"] not in seen:
                seen.add(i["tk"])
                search.append([i["tk"], i.get("name"), i.get("sym"), i.get("pays", ""), i.get("sub", ""), c["id"], 1 if i.get("etf") else 0])
    for i in (load(DATA / "catalogue.json", {"items": []}) or {}).get("items", []):
        if i["tk"] not in seen:
            seen.add(i["tk"])
            search.append([i["tk"], i.get("name"), i.get("sym"), i.get("pays", ""), i.get("sub", ""), i.get("cat", ""), 0])

    # ---------- Fichier entreprises ----------
    def cap_eur(tk):
        m = MT.get(tk) or {}
        mc, cur = m.get("mc"), m.get("mcur")
        if not mc:
            return None
        return round(mc / 1e9 / (fx if cur == "USD" else 1), 1) if cur in ("EUR", "USD") else None

    names = {s[0]: s for s in search}
    us = {r["tk"]: r for r in (load(DATA / "fundamentals" / "us.json", {"rows": []}) or {}).get("rows", [])}
    us.update({r["tk"]: r for r in (load(DATA / "fundamentals" / "eu.json", {"rows": []}) or {}).get("rows", [])})  # Europe (ESEF)
    radar = {r["tk"]: r for r in (load(DATA / "radar.json", {"rows": []}) or {}).get("rows", [])}
    rows = {}
    for tk, arr in analyses.items():
        a = sorted(arr, key=lambda x: x["d"], reverse=True)[0]
        if a.get("type") == "ETF":  # les fonds ont leur analyse, mais pas de place dans le fichier des entreprises
            continue
        n = a.get("n") or {}
        s = names.get(tk)
        rows[tk] = {"tk": tk, "name": (s[1] if s else tk), "sect": cat_of.get(tk) or (radar.get(tk) or {}).get("secteur") or (s[5] if s else ""),
                    "pays": s[3] if s else "", "q": n.get("q"), "p": n.get("p"), "v": n.get("v"), "conf": n.get("conf"),
                    "verdict": a.get("verdict"), "d": a.get("d"), "cap": n.get("cap") or cap_eur(tk), "per": n.get("per"), "src": "analyse"}
    for tk, r in radar.items():
        u = us.get(tk, {})
        row = rows.get(tk) or {"tk": tk, "name": (names[tk][1] if tk in names else r["name"].title()), "sect": r["secteur"],
                                "pays": r.get("pays") or "États-Unis", "cap": round(r["mc"] / 1000 / fx, 1) if r.get("mc") else None, "src": "radar",
                                "per": u.get("pe")}
        row.update({"rq": r.get("qualite"), "rd": r.get("decote"), "rs": r.get("score"), "piege": bool(r.get("piege")),
                    "why": r.get("why"), "maillon": r.get("maillon"),
                    "r": {k: u.get(k) for k in ("pe", "ev_ebit", "fcf_y", "nd_ebitda", "mb", "mop", "roic", "g1", "g3", "g5", "dd", "pe_med10") if u.get(k) is not None}})
        rows[tk] = row
    # Classes provisoires
    by_sect = {}
    for r in rows.values():
        by_sect.setdefault(r["sect"], []).append(r)
    for L in by_sect.values():
        for r in sorted([x for x in L if x.get("cap")], key=lambda x: -x["cap"])[:3]:
            r.setdefault("cl", []).append("leader")
    for r in rows.values():
        cl = r.setdefault("cl", [])
        cap = r.get("cap") or 0
        good = (r.get("q") or 0) >= 65 and (r.get("v") or 0) >= 65 or (r.get("rq") or 0) >= 70 and (r.get("rd") or 0) >= 70
        if r.get("piege"):
            cl.append("piege")
        elif good and 0 < cap < 20:
            cl.append("pepite")
        g3 = (r.get("r") or {}).get("g3")
        if g3 is not None and g3 >= 20 and 0 < cap < 50:
            cl.append("emergent")
    fichier = {"criteres": CRITERES, "rows": sorted(rows.values(), key=lambda r: -(r.get("cap") or 0))}

    # ---------- Secteurs ----------
    tperf, series = {}, {}
    for c in cats.values():
        for i in c["companies"]:
            tk = i["tk"]
            p = DOCS / "charts" / f"{fname(tk)}.json"
            if not p.exists() or tk in tperf:
                continue
            ch = load(p)
            d, w = [x for x in (ch.get("c") or []) if x], [x for x in (ch.get("wc") or []) if x]
            row = {}
            for key, kind, n in PERIODES:
                s = d if kind == "d" else w
                row[key] = perf(s[-n - 1], s[-1]) if len(s) > n else None
            row["y5"] = ((MT.get(tk) or {}).get("p") or {}).get("y5")
            tperf[tk] = row
            series[tk] = (ch.get("wd") or [])[-157:], (ch.get("wc") or [])[-157:]
    secteurs = []
    for fam in idx.get("families", []):
        for cc in fam["cats"]:
            c = cats.get(cc["id"])
            if not c or not c["companies"]:
                continue
            tks = [i["tk"] for i in c["companies"] if i["tk"] in tperf]
            med = {}
            for key in [k for k, _, _ in PERIODES] + ["y5"]:
                vals = [tperf[t][key] for t in tks if tperf[t].get(key) is not None]
                med[key] = round(statistics.median(vals), 2) if len(vals) >= 3 else None
            # Indice équipondéré hebdomadaire sur 3 ans (base 100), sociétés présentes sur toute la période
            full = [series[t] for t in tks if len(series[t][1]) >= 157]
            ix = []
            if len(full) >= 3:
                dates = full[0][0]
                for k in range(157):
                    ix.append([dates[k], round(statistics.mean(s[1][k] / s[1][0] * 100 for s in full), 2)])
            secteurs.append({"id": c["id"], "name": c["name"], "family": fam["name"], "n": len(tks), "perf": med,
                             "idx": ix, "tks": tks})
    sect = {"periodes": ["m1", "m2", "m3", "m6", "y1", "y3", "y5"], "secteurs": secteurs, "t": tperf,
            "note": "Évolution d'un secteur = médiane des performances de ses sociétés sur la période (cours en devise locale). "
                    "Indice : moyenne équipondérée des cours hebdomadaires rebasés à 100. 10 ans : historique pas encore collecté."}

    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    for name, obj in (("core", core), ("search", {"items": search}), ("fichier", fichier), ("secteurs", sect)):
        (OUT / f"{name}.json").write_text(dump(obj), encoding="utf-8")
    print(f"App : core {len(dump(core)) // 1024} Ko, {len(search)} valeurs, fichier {len(fichier['rows'])} sociétés, "
          f"{len(secteurs)} secteurs")


if __name__ == "__main__":
    main()

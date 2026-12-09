"""Actualités des valeurs suivies : flux RSS Google News (gratuit, sans clé).

Lit : data/universe.json (valeurs avec "page": true), data/suivi.json, data/analyses.json, data/instruments.json,
      data/marches/*.json (noms), data/news.json (déjà collecté)
Sujets de marché (MARCHE) : les premiers titres de chaque recherche sont marqués « top » (à la une de l'app).
Écrit : data/news.json — ajoute les nouveaux titres, ne supprime rien, garde les 400 plus récents.
Classement simple par mots-clés (Résultats, Analystes, Acquisition, Communiqué…) et ton (hausse / baisse).
"""
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UNIVERSE = ROOT / "data" / "universe.json"
OUT = ROOT / "data" / "news.json"
RSS = "https://news.google.com/rss/search?q={q}&hl=fr&gl=FR&ceid=FR:fr"

KINDS = [
    ("Résultats", r"chiffre d'affaires|résultats|trimestre|semestre|bénéfice|earnings|quarterly|revenue|guidance|profit"),
    ("Analystes", r"objectif de cours|relève|abaisse|recommandation|analyste|upgrade|downgrade|price target|analyst"),
    ("Acquisition", r"rachat|acquisition|rachète|cession|fusion|acquire|merger|takeover|buyout|\bdeal\b"),
    ("Dividende", r"dividende|dividend|buyback"),
    ("Communiqué", r"communiqué|annonce|augmentation de capital"),
]
# Sujets de marché et de secteur : (identifiant, catégorie de la page Marchés, édition, recherche Google Actualités).
# Édition « en » = Google Actualités États-Unis en anglais (couverture mondiale), « fr » = France en français.
# Les premiers titres de chaque recherche sont marqués « top » (à la une de l'app). Catégorie = filtre de l'onglet News.
MARCHE = [
    ("_bourse", "etats-unis", "en", "stock market Wall Street when:2d"),
    ("_bourse_eu", "europe", "en", "European stocks STOXX 600 when:2d"),
    ("_bourse_fr", "europe", "fr", '"CAC 40" OR "Bourse de Paris" when:2d'),
    ("_japon", "japon", "en", "Nikkei Japan stocks when:2d"),
    ("_emergents", "emergents", "en", "emerging markets stocks China India when:2d"),
    ("_taux", "obligations", "en", "Fed OR ECB interest rates bond yields when:2d"),
    ("_crypto", "crypto", "en", "bitcoin crypto market when:2d"),
    ("_or", "or-matieres", "en", "gold OR oil OR copper prices when:2d"),
    ("_douane", "douane", "en", "tariffs trade war stocks when:2d"),
    ("_tech", "tech", "en", "semiconductor stocks Nvidia TSMC when:2d"),
    ("_quantique", "quantique", "en", "quantum computing stocks when:3d"),
    ("_logiciels", "logiciels", "en", "software AI stocks when:2d"),
    ("_sante", "sante", "en", "pharma biotech medtech stocks when:2d"),
    ("_finance", "finance", "en", "bank stocks insurers when:2d"),
    ("_energie", "energie", "en", "oil gas stocks OPEC when:2d"),
    ("_electrification", "electrification", "en", "power grid electrification data center power stocks when:3d"),
    ("_defense", "defense", "en", "defense aerospace stocks when:2d"),
    ("_luxe", "luxe", "en", "luxury consumer stocks LVMH when:3d"),
    ("_alimentation", "alimentation", "en", "food beverage stocks salmon seafood when:3d"),
    ("_mines", "mines", "en", "mining stocks copper lithium when:3d"),
    ("_services_publics", "services-publics", "en", "utilities renewables stocks when:3d"),
    ("_immobilier", "immobilier", "en", "REIT real estate stocks when:3d"),
]
RSS_EDITIONS = {
    "fr": "https://news.google.com/rss/search?q={q}&hl=fr&gl=FR&ceid=FR:fr",
    "en": "https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en",
}
TOP_KINDS = {"Résultats", "Analystes", "Acquisition", "Dividende"}
UP = r"hausse|bondit|relève|record|grimpe|progresse|rebondit|surge|soar|jump|rall(y|ies)|climb|\brise|gain|beat|upgrade"
DOWN = r"baisse|chute|recule|abaisse|abaiss|lâche|perd|déçoit|plonge|fall|drop|slump|plunge|tumble|sink|slide|miss|downgrade|\bcut"


def classify(title):
    t = title.lower()
    kind = next((k for k, p in KINDS if re.search(p, t)), "Presse")
    tone = "up" if re.search(UP, t) and not re.search(DOWN, t) else "down" if re.search(DOWN, t) else "flat"
    return kind, tone


def main():
    u = json.loads(UNIVERSE.read_text(encoding="utf-8"))
    out = json.loads(OUT.read_text(encoding="utf-8"))
    seen = {n["url"] for n in out["items"]} | {n["title"] for n in out["items"]}
    added = 0
    # Valeurs à couvrir : fiches du site, veille, sociétés analysées, lignes cotées des fiches produits
    names, pays = {}, {}
    for f in sorted((ROOT / "data" / "marches").glob("*.json")):
        for i in json.loads(f.read_text(encoding="utf-8")).get("companies", []):
            names.setdefault(i["tk"], i["name"])
            pays.setdefault(i["tk"], i.get("pays", ""))
    todo = [(it["ticker"], it["name"]) for c in u["categories"] for it in c["items"] if it.get("page")]
    extra = list(json.loads((ROOT / "data" / "suivi.json").read_text(encoding="utf-8")).get("tickers", []))
    extra += list(json.loads((ROOT / "data" / "analyses.json").read_text(encoding="utf-8")).get("t", {}))
    inst = json.loads((ROOT / "data" / "instruments.json").read_text(encoding="utf-8")).get("items", {})
    extra += [i["ticker"] for i in inst.values() if i.get("ticker") and i.get("kind") == "Action"]
    for tk in extra:
        if tk in names and tk not in {t for t, _ in todo}:
            todo.append((tk, names[tk]))
    # Sociétés françaises : presse française ; les autres : presse anglophone (bien plus fournie)
    jobs = [(tk, f'"{nm}" action OR bourse when:7d' if pays.get(tk, "France") == "France" else f'"{nm}" stock OR shares when:7d',
             None, "fr" if pays.get(tk, "France") == "France" else "en") for tk, nm in todo]
    jobs += [(tk, q, cat, ed) for tk, cat, ed, q in MARCHE]
    for tk, query, topic, ed in jobs:
            it = {"ticker": tk}
            url = RSS_EDITIONS[ed].format(q=urllib.parse.quote(query))
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                root = ET.fromstring(urllib.request.urlopen(req, timeout=60).read())
            except Exception as e:
                print(f"{it['ticker']} : échec du flux ({e})")
                continue
            for rank, item in enumerate(root.iter("item")):
                if topic and rank >= 6:
                    break
                title = item.findtext("title", "").rsplit(" - ", 1)
                source = item.findtext("source") or (title[1] if len(title) > 1 else "")
                title, link = title[0].strip(), item.findtext("link", "")
                if not title or link in seen or title in seen:
                    continue
                kind, tone = classify(title)
                d = parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
                row = {"ticker": it["ticker"], "date": d, "kind": kind, "title": title, "source": source, "url": link, "tone": tone}
                if topic:
                    row["cat"] = topic
                    row["lang"] = ed
                if (topic and rank < 3) or kind in TOP_KINDS:
                    row["top"] = True
                out["items"].append(row)
                seen |= {link, title}
                added += 1
    out["items"].sort(key=lambda n: n["date"], reverse=True)
    out["items"] = out["items"][:600]
    out["updated"] = date.today().isoformat()
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{added} nouvelle(s) actualité(s)")


if __name__ == "__main__":
    main()

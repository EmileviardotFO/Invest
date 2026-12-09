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
    ("Résultats", r"chiffre d'affaires|résultats|trimestre|semestre|bénéfice"),
    ("Analystes", r"objectif de cours|relève|abaisse|recommandation|analyste|upgrade|downgrade"),
    ("Acquisition", r"rachat|acquisition|rachète|cession|fusion"),
    ("Dividende", r"dividende"),
    ("Communiqué", r"communiqué|annonce|augmentation de capital"),
]
# Grands sujets de marché : (identifiant, libellé, recherche Google Actualités)
MARCHE = [
    ("_bourse", "Bourses", '"CAC 40" OR "Wall Street" OR "Bourse de Paris" when:2d'),
    ("_taux", "Taux et banques centrales", '(BCE OR Fed) taux when:2d'),
    ("_crypto", "Crypto", 'bitcoin cours when:2d'),
    ("_matieres", "Matières premières", '(pétrole OR cuivre OR or) cours when:2d'),
    ("_douane", "Droits de douane", '"droits de douane" when:2d'),
]
TOP_KINDS = {"Résultats", "Analystes", "Acquisition", "Dividende"}
UP = r"hausse|bondit|relève|record|grimpe|progresse|rebondit"
DOWN = r"baisse|chute|recule|abaisse|lâche|perd|déçoit|plonge"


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
    names = {}
    for f in sorted((ROOT / "data" / "marches").glob("*.json")):
        for i in json.loads(f.read_text(encoding="utf-8")).get("companies", []):
            names.setdefault(i["tk"], i["name"])
    todo = [(it["ticker"], it["name"]) for c in u["categories"] for it in c["items"] if it.get("page")]
    extra = list(json.loads((ROOT / "data" / "suivi.json").read_text(encoding="utf-8")).get("tickers", []))
    extra += list(json.loads((ROOT / "data" / "analyses.json").read_text(encoding="utf-8")).get("t", {}))
    inst = json.loads((ROOT / "data" / "instruments.json").read_text(encoding="utf-8")).get("items", {})
    extra += [i["ticker"] for i in inst.values() if i.get("ticker") and i.get("kind") == "Action"]
    for tk in extra:
        if tk in names and tk not in {t for t, _ in todo}:
            todo.append((tk, names[tk]))
    jobs = [(tk, f'"{nm}" action OR bourse when:7d', None) for tk, nm in todo] + [(tk, q, lab) for tk, lab, q in MARCHE]
    for tk, query, topic in jobs:
            it = {"ticker": tk}
            url = RSS.format(q=urllib.parse.quote(query))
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
                    row["topic"] = topic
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

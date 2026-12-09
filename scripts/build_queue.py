"""File d'attente des analyses profondes (étage 2) : quelles sociétés les passes Claude prennent ensuite.

Lit : data/queue.json (état existant, jamais effacé), data/radar.json et data/fundamentals/us.json (étage 1, s'ils
      existent), data/classification.json + classification_overrides.json, docs/fiches/ (fiches déjà faites).
      Secours si l'étage 1 n'a pas encore tourné : data/catalogue.json, data/marches/*.json et data/profiles.json
      (capitalisation Yahoo, utilisée seulement pour classer les leaders).
Écrit : data/queue.json — {"updated", "note", "items": [{symbol, name, place, pays, secteur, maillon, type, source,
        priority, reason, added, status, started, done}]}.

Règles :
- une société déjà dans la file garde sa ligne (statut, dates) : le script n'efface rien ;
- exclues : les fiches de docs/fiches/ et la passe santé du 2026-12-08 (EXCLUS) ;
- par maillon : les 3 premiers par capitalisation en « complete », du 4e au 10e en « rapide » (source leader) ;
  les meilleures notes du radar en « rapide » (source radar), environ moitié couverture, moitié radar ;
- secteurs entrelacés : chaque tour donne un élément à chaque secteur, pour que tous reçoivent leurs leaders ;
- priority = ordre de passage, le plus petit d'abord ; il suit le rythme d'une passe (1 complète puis 6 rapides) ;
- complément automatique quand il reste moins de MIN_TODO éléments « todo » ; reconstruction de l'ordre des « todo »
  la première fois que le radar existe (ou avec --rebuild).
"""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "queue.json"

MIN_TODO = 120          # en dessous, la file est complétée
TARGET_COMPLETE = 36    # fiches complètes ajoutées à chaque construction
TARGET_RAPIDE = 216     # fiches rapides (6 par complète)
TOP_COMPLETE = 3        # rang dans le maillon jusqu'auquel la fiche est complète
TOP_LEADER = 10         # rang jusqu'auquel la société est « leader »
EXCLUS = {"ISRG", "MDT", "SYK", "BSX", "ABT", "BDX", "SHL.DE", "EL.PA"}  # passe santé du 2026-12-08
EMILE = [  # demandes d'Emile, en tête de file si la fiche n'est pas déjà complète
    {"symbol": "PRY.MI", "name": "Prysmian S.p.A.", "place": "Euronext Milan", "pays": "Italie", "secteur": "electrification",
     "maillon": "equipement-electrique", "type": "complete", "reason": "Demande d'Emile : fiche complète"},
]
SECTOR_ORDER = ["tech", "electrification", "sante", "finance", "logiciels", "energie", "defense", "luxe", "alimentation",
                "mines", "services-publics", "telecoms-medias", "immobilier"]
PAYS = {"United States": "États-Unis", "Ireland": "Irlande", "United Kingdom": "Royaume-Uni", "Switzerland": "Suisse",
        "Netherlands": "Pays-Bas", "Canada": "Canada", "Bermuda": "Bermudes", "Jersey": "Jersey", "Taiwan": "Taïwan"}


def load(p, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def safe(tk):
    return "".join(c if c.isalnum() else "_" for c in tk)


def classifier():
    c = load(DATA / "classification.json")
    o = (load(DATA / "classification_overrides.json", {}) or {}).get("tickers", {})
    maillons = {m["id"]: m for m in c["maillons"]}

    def by_sic(sic):
        best = None
        for lo, hi, m in c["sic"]:
            if sic is not None and lo <= sic <= hi and (best is None or hi - lo < best[0]):
                best = (hi - lo, m)
        return best[1] if best else None

    def classify(tk, sic=None, industry=None):
        m = o.get(tk, {}).get("maillon") or (by_sic(sic) if sic else None) or c["yahoo"].get(industry or "")
        if not m:
            return None, None, []
        themes = list(dict.fromkeys(maillons[m]["themes"] + o.get(tk, {}).get("themes", [])))
        return maillons[m]["secteur"], m, themes
    return classify, maillons


def candidates_sec(classify):
    """Étage 1 : sociétés américaines de data/fundamentals/us.json, capitalisation calculée par nous."""
    us = load(DATA / "fundamentals" / "us.json")
    if not us:
        return []
    out = []
    for r in us["rows"]:
        if r.get("mc") is None or not r.get("maillon"):
            continue
        out.append({"symbol": r["tk"], "name": r["name"], "place": r.get("exch") or "NYSE ou Nasdaq",
                    "pays": "États-Unis", "secteur": r["secteur"], "maillon": r["maillon"], "mc": r["mc"]})
    return out


def candidates_catalogue(classify):
    """Secours : valeurs américaines du catalogue de la page Marchés, classées par capitalisation Yahoo (en dollars)."""
    prof = load(DATA / "profiles.json", {})
    names = {}
    for it in (load(DATA / "catalogue.json", {}) or {}).get("items", []):
        names[it["tk"]] = it["name"]
    for p in sorted((DATA / "marches").glob("*.json")):
        for co in (load(p, {}) or {}).get("companies", []):
            names.setdefault(co["tk"], co["name"])
    out, seen = [], set()
    for tk, name in names.items():
        base = name.split("(")[0].strip().lower()  # une seule ligne par société (Fox A / Fox B, Alphabet A / C)
        if base in seen:
            continue
        pr = prof.get(tk) or {}
        if pr.get("country") != "United States" or pr.get("mcur") != "USD" or not pr.get("mcap") or "." in tk:
            continue
        sec, m, _ = classify(tk, None, pr.get("industry"))
        if not m:
            continue
        seen.add(base)
        out.append({"symbol": tk, "name": name, "place": "NYSE ou Nasdaq", "pays": "États-Unis",
                    "secteur": sec, "maillon": m, "mc": pr["mcap"]})
    return out


def interleave(groups):
    """groups : {secteur: [éléments déjà ordonnés]} -> liste qui fait tourner les secteurs."""
    order = [s for s in SECTOR_ORDER if s in groups] + [s for s in groups if s not in SECTOR_ORDER]
    out, i = [], 0
    while any(groups[s] for s in order):
        for s in order:
            if groups[s]:
                out.append(groups[s].pop(0))
        i += 1
    return out


def rank_within_sector(items):
    """À l'intérieur d'un secteur : tour à tour chaque maillon (le plus gros maillon d'abord), rang croissant."""
    by_m = {}
    for it in items:
        by_m.setdefault(it["maillon"], []).append(it)
    for v in by_m.values():
        v.sort(key=lambda x: x["_rank"])
    ms = sorted(by_m, key=lambda m: -sum(x["mc"] for x in by_m[m]))
    out = []
    while any(by_m[m] for m in ms):
        r = min(by_m[m][0]["_rank"] for m in ms if by_m[m])
        for m in ms:
            if by_m[m] and by_m[m][0]["_rank"] == r:
                out.append(by_m[m].pop(0))
    return out


def main():
    today = date.today().isoformat()
    rebuild = "--rebuild" in sys.argv
    classify, maillons = classifier()
    q = load(OUT, {"items": []}) or {"items": []}
    items = q.get("items", [])
    radar = load(DATA / "radar.json")
    if radar and not any(i.get("source") == "radar" for i in items):
        rebuild = True  # premier radar disponible : on refait l'ordre des « todo » pour faire place au radar
    done_fiches = {p.stem for p in (ROOT / "docs" / "fiches").glob("*.json")}

    def excluded(sym):
        return sym in EXCLUS or safe(sym) in done_fiches

    # Les demandes d'Emile et les promotions ne sont jamais retirées par une reconstruction.
    kept = [i for i in items if i.get("status") != "todo" or i.get("source") in ("emile", "promotion")] if rebuild else items
    old_todo = {i["symbol"]: i for i in items if i.get("status") == "todo"} if rebuild else {}
    present = {i["symbol"] for i in kept}
    todo_n = sum(1 for i in kept if i.get("status") == "todo")
    if todo_n >= MIN_TODO and not rebuild:
        print(f"File : {todo_n} éléments à faire, rien à ajouter")
        return

    cands = candidates_sec(classify)
    source_note = "étage 1 (SEC)"
    if not cands:
        cands = candidates_catalogue(classify)
        source_note = "secours : catalogue de la page Marchés (capitalisation Yahoo pour le classement)"
    # rang par maillon
    by_m = {}
    for c in cands:
        by_m.setdefault(c["maillon"], []).append(c)
    for v in by_m.values():
        v.sort(key=lambda x: -x["mc"])
        for k, c in enumerate(v, 1):
            c["_rank"] = k

    new = []
    # 1. demandes d'Emile
    for e in EMILE:
        if e["symbol"] not in present and not excluded(e["symbol"]):
            new.append(dict(e, source="emile", _kind=e["type"]))
    # 2. leaders
    comp, rap = {}, {}
    for c in cands:
        if excluded(c["symbol"]) or c["symbol"] in present or c["_rank"] > TOP_LEADER:
            continue
        nm = maillons[c["maillon"]]["nom"]
        if c["_rank"] <= TOP_COMPLETE:
            c.update(type="complete", reason=f"Leader du maillon {nm} (n° {c['_rank']} par capitalisation)")
            comp.setdefault(c["secteur"], []).append(c)
        else:
            c.update(type="rapide", reason=f"N° {c['_rank']} du maillon {nm} par capitalisation")
            rap.setdefault(c["secteur"], []).append(c)
        c["source"] = "leader"
    comp_list = interleave({s: rank_within_sector(v) for s, v in comp.items()})
    rap_list = interleave({s: rank_within_sector(v) for s, v in rap.items()})
    # 3. radar : meilleures notes, hors leaders déjà retenus
    radar_list = []
    if radar:
        taken = {c["symbol"] for c in comp_list + rap_list} | present
        rows = sorted(radar.get("rows", []), key=lambda r: -(r.get("score") or 0))
        per_sector = {}
        for r in rows:
            if r["tk"] in taken or excluded(r["tk"]) or r.get("piege"):
                continue
            per_sector.setdefault(r["secteur"], []).append({
                "symbol": r["tk"], "name": r["name"], "place": r.get("exch") or "NYSE ou Nasdaq", "pays": "États-Unis",
                "secteur": r["secteur"], "maillon": r["maillon"], "type": "rapide", "source": "radar",
                "reason": "Radar : " + (r.get("why") or f"note {r.get('score')}")})
        radar_list = interleave(per_sector)
    # mélange rapide : moitié couverture, moitié radar
    mixed, a, b = [], list(rap_list), list(radar_list)
    while a or b:
        if a:
            mixed.append(a.pop(0))
        if b:
            mixed.append(b.pop(0))
    comp_sel = [n for n in new if n["type"] == "complete"] + comp_list
    comp_sel = comp_sel[:TARGET_COMPLETE]
    rap_sel = [n for n in new if n["type"] == "rapide"] + mixed
    rap_sel = rap_sel[:TARGET_RAPIDE]

    base = max([i.get("priority", 0) for i in kept] + [0])
    added = []
    nc = max(len(comp_sel), (len(rap_sel) + 5) // 6)
    for k in range(nc):
        if k < len(comp_sel):
            added.append((base + k * 7 + 1, comp_sel[k]))
        for j, it in enumerate(rap_sel[k * 6:(k + 1) * 6]):
            added.append((base + k * 7 + 2 + j, it))
    for prio, it in added:
        old = old_todo.get(it["symbol"], {})
        kept.append({"symbol": it["symbol"], "name": it["name"], "place": it["place"], "pays": it["pays"],
                     "secteur": it["secteur"], "maillon": it["maillon"], "type": it["type"], "source": it["source"],
                     "priority": prio, "reason": it["reason"], "added": old.get("added", today), "status": "todo",
                     "started": None, "done": None})
    kept.sort(key=lambda i: i.get("priority", 0))
    out = {
        "updated": today,
        "note": ("File des analyses profondes (étage 2). priority = ordre de passage, le plus petit d'abord ; une passe prend "
                 "la première « complete » et les six premières « rapide » encore « todo », les passe « en_cours » (started) "
                 "puis « fait » (done). source : emile (demande), leader (3 premiers du maillon en complète, 4e à 10e en "
                 "rapide), radar (meilleures notes de data/radar.json). Construite par scripts/build_queue.py, qui n'efface "
                 f"jamais une ligne. Dernière construction : {source_note}."),
        "items": kept,
    }
    OUT.write_text("{\n" + f'"updated": {json.dumps(out["updated"])},\n"note": {json.dumps(out["note"], ensure_ascii=False)},\n'
                   + '"items": [\n' + ",\n".join(json.dumps(i, ensure_ascii=False) for i in kept) + "\n]\n}\n", encoding="utf-8")
    todo = [i for i in kept if i["status"] == "todo"]
    print(f"File : {len(todo)} à faire ({sum(i['type'] == 'complete' for i in todo)} complètes), source {source_note}")


if __name__ == "__main__":
    main()

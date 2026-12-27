"""Suivi des analyses : planning des passes de nuit, avancement, contrôles et corrections.

Lit : data/queue.json, data/controles/*.json, data/revues/*.md, docs/fiches/*.json
Écrit : data/suivi/suivi.json (machine) et trois notes Markdown lisibles par toute IA et par Obsidian :
  data/suivi/Planning des analyses.md, Avancement des analyses.md, Contrôles et corrections.md
Appelé par build_site.py (donc à chaque passe, chaque soir) et par le workflow de l'étage 1 après la file.
Recopié tel quel dans le coffre Cerveau (20 Patrimoine/Bourse/Invest Outlook/Suivi/).
Un fichier n'est réécrit que si son contenu change (hors ligne de date de génération) : pas de commit inutile.
Rien de personnel : uniquement la file publique, les contrôles et les revues du dépôt.
Lancer : python3 scripts/suivi.py
"""
import collections
import datetime as dt
import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "suivi"
REPO = "https://github.com/EmileviardotFO/Invest/blob/main"

# ---------------------------------------------------------------- paramètres (un seul endroit)
PASSES = [(1, 13), (4, 47)]          # heures locales des passes de nuit (heure des Féroé)
PAR_PASSE = {"complete": 1, "rapide": 6}
NB_PASSES_PLANNING = 14              # 7 nuits
OBJECTIF = {"date": "2027-01-07", "complete": 50, "rapide": 300}   # fixé dans la revue du dimanche
RANG_SOURCE = {"emile": 0, "promotion": 1}  # puis leader et radar, dans l'ordre de priority

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Atlantic/Faroe")
except Exception:  # pragma: no cover
    TZ = dt.timezone.utc

TYPE_FR = {"complete": "complète", "rapide": "rapide"}


def lire(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None


def nom(it):
    return f"{it.get('name') or it['symbol']} ({it['symbol']})"


def ligne_item(it):
    plus = " · petite capitalisation" if it.get("petite") else ""
    return (f"{nom(it)} — {it.get('maillon') or it.get('secteur') or '?'} · {it.get('pays') or '?'} · "
            f"source {it.get('source')}{plus}")


def prochaines_passes(maintenant, n):
    out, jour = [], maintenant.astimezone(TZ).date()
    while len(out) < n:
        for h, m in PASSES:
            t = dt.datetime(jour.year, jour.month, jour.day, h, m, tzinfo=TZ)
            if t > maintenant:
                out.append(t)
        jour += dt.timedelta(days=1)
    return out[:n]


def planning(items, maintenant):
    todo = [i for i in items if i.get("status") == "todo"]
    todo.sort(key=lambda i: (RANG_SOURCE.get(i.get("source"), 2), i.get("priority", 10 ** 9)))
    files = {t: [i for i in todo if i.get("type") == t] for t in PAR_PASSE}
    passes = []
    for t in prochaines_passes(maintenant, NB_PASSES_PLANNING):
        p = {"heure_locale": t.strftime("%Y-%m-%d %H:%M"), "utc": t.astimezone(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")}
        for typ, k in PAR_PASSE.items():
            p[typ] = [files[typ].pop(0) for _ in range(min(k, len(files[typ])))]
        passes.append(p)
    return passes


def taux(bilan):
    tot = sum(bilan.values()) or 0
    err = bilan.get("corrigé", 0) + bilan.get("à refaire", 0)
    return round(100 * err / tot, 1) if tot else None


def fr(x):
    """Nombre au format français (virgule décimale)."""
    return "—" if x is None else str(x).replace(".", ",")


def court(s, n=260):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def main():
    maintenant = dt.datetime.now(dt.timezone.utc)
    q = lire(DATA / "queue.json") or {"items": []}
    items = q.get("items", [])
    stat = collections.Counter(i.get("status") for i in items)

    # ------------------------------------------------ avancement
    faits = [i for i in items if i.get("status") == "fait" and i.get("done")]
    par_jour = collections.defaultdict(lambda: {"complete": 0, "rapide": 0})
    for i in faits:
        par_jour[i["done"][:10]][i.get("type", "rapide")] += 1
    histo, cc, cr = [], 0, 0
    for d in sorted(par_jour):
        cc += par_jour[d]["complete"]; cr += par_jour[d]["rapide"]
        histo.append({"date": d, **par_jour[d], "cumul_complete": cc, "cumul_rapide": cr})
    en_cours = [i for i in items if i.get("status") == "en_cours"]
    sect = collections.defaultdict(lambda: {"fait": 0, "todo": 0, "complete_fait": 0})
    for i in items:
        s = sect[i.get("secteur") or "?"]
        if i.get("status") == "fait":
            s["fait"] += 1
            s["complete_fait"] += i.get("type") == "complete"
        elif i.get("status") == "todo":
            s["todo"] += 1
    jours = histo[-7:]
    rythme = {k: round(sum(j[k] for j in jours) / len(jours), 1) if jours else 0 for k in ("complete", "rapide")}
    reste_obj = {k: max(0, OBJECTIF[k] - (cc if k == "complete" else cr)) for k in ("complete", "rapide")}
    projection = {}
    for k in ("complete", "rapide"):
        if reste_obj[k] == 0:
            projection[k] = "atteint"
        elif rythme[k]:
            projection[k] = (maintenant.date() + dt.timedelta(days=int(-(-reste_obj[k] // rythme[k])))).isoformat()
        else:
            projection[k] = None

    # ------------------------------------------------ contrôles
    ctrl = []
    for f in sorted(glob.glob(str(DATA / "controles" / "*.json"))):
        d = lire(f)
        if not d:
            continue
        bilan = d.get("bilan") or {}
        ctrl.append({
            "date": d.get("date") or Path(f).stem, "fichier": f"data/controles/{Path(f).name}",
            "heure": d.get("heure"), "perimetre": d.get("perimetre"), "bilan": bilan, "taux_erreur": taux(bilan),
            "fiches": [{"symbole": x.get("symbole"), "type": x.get("type"), "statut": x.get("statut"),
                        "ecarts": len(x.get("ecarts") or []), "note": x.get("note")} for x in d.get("fiches") or []],
            "recurrents": [{"erreur": r.get("erreur"), "occurrences": r.get("occurrences"), "consigne": r.get("consigne")}
                           for r in d.get("recurrents") or [] if isinstance(r, dict)],
            "reste": d.get("reste") or [], "notes_sur_100": d.get("notes_sur_100"), "limites": d.get("limites"),
        })
    dernier_ctrl = ctrl[-1]["date"] if ctrl else None
    statut_fiches, a_controler = collections.Counter(), []
    for f in sorted(glob.glob(str(ROOT / "docs" / "fiches" / "*.json"))):
        x = lire(f)
        if not isinstance(x, dict) or "notes" not in x:
            continue
        st = (x.get("controle") or {}).get("statut") or "pas encore contrôlée"
        statut_fiches[st] += 1
        if st == "pas encore contrôlée":
            a_controler.append({"symbole": x.get("tk") or Path(f).stem, "date": x.get("date"), "type": x.get("type")})
    a_controler.sort(key=lambda r: str(r.get("date") or ""))
    revues = [{"date": Path(f).stem, "fichier": f"data/revues/{Path(f).name}"}
              for f in sorted(glob.glob(str(DATA / "revues" / "*.md")))]

    plan = planning(items, maintenant)
    genere = maintenant.strftime("%Y-%m-%d %H:%M UTC")
    machine = {
        "genere": genere,
        "note": "Généré par scripts/suivi.py (dépôt Invest). Planning = simulation de la règle de réservation des passes "
                "de nuit sur la file actuelle ; il change si la file est réordonnée (revue du dimanche, étage 1) ou si une "
                "promotion entre.",
        "file": {"total": len(items), **{k: stat.get(k, 0) for k in ("todo", "en_cours", "fait")},
                 "maj_file": q.get("updated")},
        "en_cours": [{k: i.get(k) for k in ("symbol", "name", "type", "started")} for i in en_cours],
        "planning": [{"heure_locale": p["heure_locale"], "utc": p["utc"],
                      "complete": [{k: i.get(k) for k in ("symbol", "name", "maillon", "pays", "source", "priority", "reason")} for i in p["complete"]],
                      "rapide": [{k: i.get(k) for k in ("symbol", "name", "maillon", "pays", "source", "priority")} for i in p["rapide"]]}
                     for p in plan],
        "objectif": OBJECTIF, "realise": {"complete": cc, "rapide": cr}, "rythme_7_jours": rythme,
        "projection_objectif": projection, "historique": histo,
        "secteurs": {k: v for k, v in sorted(sect.items())},
        "controles": ctrl, "statut_fiches": dict(statut_fiches), "a_controler": a_controler, "revues": revues,
    }

    fm = lambda titre: (f"---\ntype: suivi\nthème: \"[[Invest Outlook]]\"\nagent: invest-outlook\nmaj: {genere[:10]}\n"
                        f"source: \"Invest Outlook — scripts/suivi.py ({REPO}/data/suivi)\"\n---\n"
                        f"# {titre}\n\n> Note générée automatiquement après chaque passe (dépôt Invest, `scripts/suivi.py`) : "
                        "ne pas modifier à la main. Données : `data/suivi/suivi.json`. "
                        "Voir aussi [[Planning des analyses]] · [[Avancement des analyses]] · [[Contrôles et corrections]].\n"
                        f"\nGénéré le {genere}.\n")

    # ------------------------------------------------ note : planning
    L = [fm("Planning des analyses"),
         f"**File** : {stat.get('todo', 0)} à faire · {stat.get('en_cours', 0)} en cours · {stat.get('fait', 0)} faites "
         f"(file mise à jour le {q.get('updated', '?')}).",
         "",
         "Règle des passes (01 h 13 et 04 h 47, heure des Féroé) : chacune prend 1 analyse complète et 6 rapides, "
         "demandes d'Emile d'abord, puis promotions, puis leaders et radar dans l'ordre de la file. Le planning ci-dessous "
         "est une **prévision** : il bouge si une promotion entre, si la revue du dimanche réordonne la file ou si une passe échoue.",
         ""]
    if en_cours:
        L += ["## En cours", ""] + [f"- {nom(i)} — {TYPE_FR.get(i.get('type'), i.get('type'))}, commencée {i.get('started')}"
                                    for i in en_cours] + [""]
    nuit = None
    for p in plan:
        j = p["heure_locale"][:10]
        if j != nuit:
            nuit = j
            L += [f"## Nuit du {dt.date.fromisoformat(j).strftime('%d/%m/%Y')}", ""]
        L.append(f"### Passe de {p['heure_locale'][11:]}")
        L += [f"- **Complète** : {ligne_item(i)}" for i in p["complete"]] or ["- Complète : file vide"]
        L += [f"- Rapide : {ligne_item(i)}" for i in p["rapide"]]
        L.append("")
    planning_md = "\n".join(L) + "\n"

    # ------------------------------------------------ note : avancement
    L = [fm("Avancement des analyses"),
         "## Objectif",
         "",
         "| | Objectif au " + dt.date.fromisoformat(OBJECTIF["date"]).strftime("%d/%m/%Y") + " | Réalisé | Reste | Rythme (moyenne 7 derniers jours actifs) | Atteint vers |",
         "|---|---|---|---|---|---|",
         f"| Complètes | {OBJECTIF['complete']} | {cc} | {reste_obj['complete']} | {fr(rythme['complete'])} / jour | {projection['complete'] or '—'} |",
         f"| Rapides | {OBJECTIF['rapide']} | {cr} | {reste_obj['rapide']} | {fr(rythme['rapide'])} / jour | {projection['rapide'] or '—'} |",
         "",
         "Décompte : éléments passés à « fait » dans `data/queue.json` (les analyses faites hors de la file, comme les passes "
         "sectorielles d'avant le 8/12, ne sont pas comptées ici).",
         "",
         "## Jour par jour",
         "",
         "| Jour | Complètes | Rapides | Cumul complètes | Cumul rapides |",
         "|---|---|---|---|---|"]
    L += [f"| {h['date']} | {h['complete']} | {h['rapide']} | {h['cumul_complete']} | {h['cumul_rapide']} |" for h in histo]
    L += ["", "## Couverture par secteur", "", "| Secteur | Faites | dont complètes | À faire |", "|---|---|---|---|"]
    L += [f"| {k} | {v['fait']} | {v['complete_fait']} | {v['todo']} |"
          for k, v in sorted(sect.items(), key=lambda kv: (-kv[1]["fait"], kv[0]))]
    L += ["", "## Revues du dimanche", ""]
    L += [f"- [{r['date']}]({REPO}/{r['fichier']}) — dans le coffre : [[{r['date']} Revue]]" for r in revues] or ["- aucune"]
    avancement_md = "\n".join(L) + "\n"

    # ------------------------------------------------ note : contrôles (brief hebdomadaire)
    L = [fm("Contrôles et corrections"),
         "Brief du double contrôle (relecture indépendante, à la source, des analyses de la semaine ; tous les dimanches "
         "à 07 h 23 depuis le 14/12/2026, quotidien avant).",
         "",
         "## État des fiches analysées",
         ""]
    L += [f"- {k} : {v}" for k, v in statut_fiches.most_common()]
    L += ["", f"Dernier contrôle enregistré : **{dernier_ctrl or 'aucun'}**. "
              f"Fiches pas encore contrôlées : **{len(a_controler)}** (prises au prochain contrôle, les plus anciennes d'abord).", ""]
    L += ["## Évolution du taux d'erreur", "", "| Contrôle | Fiches | ok | corrigé | à revoir | à refaire | Taux d'erreur | Reste |",
          "|---|---|---|---|---|---|---|---|"]
    for c in ctrl:
        b = c["bilan"]
        L.append(f"| {c['date']} | {sum(b.values())} | {b.get('ok', 0)} | {b.get('corrigé', 0)} | {b.get('à revoir', 0)} | "
                 f"{b.get('à refaire', 0)} | {fr(c['taux_erreur'])} % | {len(c['reste'])} |")
    L += ["", "Taux d'erreur = (corrigé + à refaire) / fiches contrôlées. Au-delà de 20 % sur une semaine, la consigne du "
              "contrôle recommande de revenir à un contrôle plus fréquent.", ""]
    for c in reversed(ctrl):
        L += [f"## Contrôle du {c['date']}", "", f"[Fichier complet]({REPO}/{c['fichier']}) · {c.get('heure') or ''}", "",
              f"**Périmètre** : {court(c['perimetre'], 500)}", ""]
        mod = [f for f in c["fiches"] if f["statut"] != "ok"]
        if mod:
            L += ["**Fiches modifiées ou signalées**", ""] + [
                f"- {f['symbole']} ({f['type']}) — {f['statut']}, {f['ecarts']} écart(s)" + (f" : {court(f['note'], 200)}" if f.get("note") else "")
                for f in mod] + [""]
        if c.get("notes_sur_100"):
            L += [f"**Notes sur 100** : {court(c['notes_sur_100'], 400)}", ""]
        if c["recurrents"]:
            L += ["**Erreurs récurrentes**", ""] + [
                f"- {court(r['erreur'], 300)}" + (f" — consigne proposée : {court(r['consigne'], 300)}" if r.get("consigne") else "")
                for r in c["recurrents"]] + [""]
        if c["reste"]:
            L += [f"**Reste pour le contrôle suivant** : {', '.join(map(str, c['reste']))}", ""]
    if a_controler:
        L += ["## À contrôler au prochain passage", ""] + [
            f"- {r['symbole']} — {r.get('type') or '?'}, analyse du {r.get('date') or '?'}" for r in a_controler] + [""]
    controles_md = "\n".join(L) + "\n"

    OUT.mkdir(exist_ok=True)
    ecrits = 0
    for name, txt in [("suivi.json", json.dumps(machine, ensure_ascii=False, indent=1) + "\n"),
                      ("Planning des analyses.md", planning_md), ("Avancement des analyses.md", avancement_md),
                      ("Contrôles et corrections.md", controles_md)]:
        p = OUT / name
        sans_date = lambda s: re.sub(r'(Généré le |^maj: |"genere": ")[^\n"]*', "", s, flags=re.M)
        if p.exists() and sans_date(p.read_text(encoding="utf-8")) == sans_date(txt):
            continue
        p.write_text(txt, encoding="utf-8"); ecrits += 1
    print(f"Suivi des analyses : {ecrits} fichier(s) réécrit(s), {len(plan)} passes planifiées, "
          f"{stat.get('todo', 0)} à faire, {len(ctrl)} contrôle(s)")


if __name__ == "__main__":
    main()

"""Règles d'alerte du plan (data/plan.json) appliquées aux cours, puis notification ntfy.

Lit : data/plan.json, data/prices.json, data/companies/*.json, data/alerts_sent.json
Écrit : data/alerts_sent.json (pour ne pas notifier deux fois la même chose)
Notifie : https://ntfy.sh/<NTFY_TOPIC> si le secret GitHub NTFY_TOPIC existe (app ntfy gratuite sur iPhone).
Les alertes sur les communiqués (objectif abaissé) viendront avec la lecture automatique des communiqués AMF.
"""
import json
import os
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SENT = DATA / "alerts_sent.json"


def notify(title, body):
    topic = os.environ.get("NTFY_TOPIC")
    print(f"ALERTE — {title} : {body}")
    if topic:
        url = f"https://ntfy.sh/{topic}?" + urllib.parse.urlencode({"title": title, "tags": "chart_with_downwards_trend"})
        urllib.request.urlopen(urllib.request.Request(url, data=body.encode("utf-8")), timeout=30)


def notify_click(title, body, url, up=True):
    topic = os.environ.get("NTFY_TOPIC")
    print(f"MOUVEMENT — {title} : {body} ({url})")
    if topic:
        q = urllib.parse.urlencode({"title": title, "tags": "chart_with_upwards_trend" if up else "chart_with_downwards_trend"})
        req = urllib.request.Request(f"https://ntfy.sh/{topic}?{q}", data=body.encode("utf-8"), headers={"Click": url})
        urllib.request.urlopen(req, timeout=30)


def main():
    plan = json.loads((DATA / "plan.json").read_text(encoding="utf-8"))
    prices = json.loads((DATA / "prices.json").read_text(encoding="utf-8"))["series"]
    sent = json.loads(SENT.read_text(encoding="utf-8")) if SENT.exists() else {}
    rules = {a["id"]: a for a in plan["alerts"]}
    today = date.today().isoformat()
    for co_file in (DATA / "companies").glob("*.json"):
        co = json.loads(co_file.read_text(encoding="utf-8"))
        s = prices.get(co["ticker"])
        if not s:
            continue
        name, last = co["name"], s["last"]
        found = []
        m = s["monthly"]
        if "drop_1m" in rules and len(m) > 1:
            ch = (last / m[-2]["c"] - 1) * 100
            if ch <= rules["drop_1m"]["threshold"]:
                found.append(("drop_1m", f"{name} {ch:+.1f} % depuis la fin du mois précédent ({last} €)"))
        low = s.get("low_52w")
        if "low_52w" in rules and low and last <= low:
            found.append(("low_52w", f"{name} clôture à {last} €, au plus bas sur 52 semaines"))
        if "results" in rules:
            for e in co.get("events", []):
                days = (date.fromisoformat(e["date"]) - date.today()).days
                if 0 <= days <= 7:
                    found.append(("results", f"{name} : {e['label']} le {e['date']}"))
        for rid, text in found:
            key = f"{co['ticker']}:{rid}:{s['last_date'][:7] if rid != 'results' else text}"
            if key not in sent:
                notify(rules[rid]["label"], text)
                sent[key] = today
    # Mouvements marquants des valeurs suivies (data/suivi.json) : une notification par valeur et par jour,
    # avec un lien vers la fiche (ntfy « Click »). Variation = dernier cours / clôture précédente, lue dans market.json.
    sv, mk = DATA / "suivi.json", DATA / "market.json"
    if sv.exists() and mk.exists():
        cfg, T = json.loads(sv.read_text(encoding="utf-8")), json.loads(mk.read_text(encoding="utf-8"))["t"]
        cats = {}
        for p in (DATA / "marches").glob("*.json"):
            c = json.loads(p.read_text(encoding="utf-8"))
            for i in c.get("companies", []) + c.get("etfs", []):
                cats.setdefault(i["tk"], (c["id"], i["name"]))
        try:
            for i in json.loads((DATA / "catalogue.json").read_text(encoding="utf-8"))["items"]:
                cats.setdefault(i["tk"], (i["cat"], i["name"]))
        except Exception:
            pass
        # Seuils de valorisation (data/suivi.json « valo ») : PER prévu ou PEG sous le seuil choisi, une notification par mois
        for tk, rule in (cfg.get("valo") or {}).items():
            t = T.get(tk) or {}
            cat, name = cats.get(tk, ("etats-unis", tk))
            for k, lab in (("fpe", "PER prévu"), ("pe", "PER 12 mois"), ("peg", "PEG")):
                lim = rule.get(k + "_max")
                if lim is not None and t.get(k) is not None and t[k] <= lim:
                    key = f"valo:{tk}:{k}:{t['d'][:7]}"
                    if key not in sent:
                        notify_click(f"{name} : {lab} {t[k]:.1f}", f"{name} : {lab} à {t[k]:.1f}, sous ton seuil de {lim} (cours {t['l']} {t.get('cur', '')}). Vérifier que la baisse du multiple ne vient pas d'un bénéfice exceptionnel avant d'agir.",
                                     f"https://emileviardotfo.github.io/Invest/#/marche/{cat}/{urllib.parse.quote(tk)}")
                        sent[key] = today
        for tk in cfg.get("tickers", []):
            t = T.get(tk)
            if not t or not t.get("p") or t["p"].get("d1") is None:
                continue
            thr, ch = cfg.get("seuils", {}).get(tk, cfg.get("seuil", 8)), t["p"]["d1"]
            key = f"move:{tk}:{t['d']}"
            if abs(ch) >= thr and key not in sent:
                cat, name = cats.get(tk, ("etats-unis", tk))
                notify_click(f"{name} {ch:+.1f} %", f"{name} : {ch:+.1f} % depuis la clôture précédente ({t['l']} {t.get('cur', '')}). Ouvrir la fiche, puis « Creuser avec Claude » pour comprendre pourquoi.",
                             f"https://emileviardotfo.github.io/Invest/#/marche/{cat}/{urllib.parse.quote(tk)}", up=ch > 0)
                sent[key] = today
    # Seuils des tableaux de veille (data/veille/*.json) : une notification par franchissement et par mois
    for vf in sorted((DATA / "veille").glob("*.json")):
        for al in json.loads(vf.read_text(encoding="utf-8")).get("alerts", []):
            s = prices.get(al["ticker"])
            if not s:
                continue
            last = s["last"]
            hit = ("below" in al and last < al["below"]) or ("above" in al and last > al["above"])
            key = f"veille:{al['id']}:{s['last_date'][:7]}"
            if hit and key not in sent:
                cur = {"EUR": "€", "USD": "$", "GBP": "£", "CHF": "CHF"}.get(s.get("currency", "USD"), s.get("currency", ""))
                fmt = f"{last:,.2f}" if last < 1000 else f"{last:,.0f}"
                notify(al["label"], f"Clôture à {fmt} {cur} le {s['last_date']}".replace(",", " ").replace(".", ","))
                sent[key] = today
    # Sorties d'adresses bitcoin suivies (data/onchain.json) : une notification par adresse et par jour
    oc = DATA / "onchain.json"
    if oc.exists():
        thr, titre = {}, {}
        for vf in sorted((DATA / "veille").glob("*.json")):
            v = json.loads(vf.read_text(encoding="utf-8"))
            for w in v.get("onchain", []):
                thr[w["id"]] = w.get("seuil", v.get("onchain_threshold", 100))  # seuil propre à l'adresse s'il existe
                titre[w["id"]] = w.get("titre", "Sortie de bitcoins d'un grand détenteur")
        for eid, e in json.loads(oc.read_text(encoding="utf-8"))["entities"].items():
            h = e.get("history", [])
            if len(h) < 2:
                continue
            delta = h[-1]["btc"] - h[-2]["btc"]
            key = f"onchain:{eid}:{h[-1]['d']}"
            if delta <= -thr.get(eid, 100) and key not in sent:
                notify(titre.get(eid, "Sortie de bitcoins d'un grand détenteur"), f"{e['label']} : {delta:,.4f} BTC depuis le {h[-2]['d']} (reste {h[-1]['btc']:,.0f} BTC)".replace(",", " "))
                sent[key] = today
    # Récapitulatif des news « à la une » (data/news.json, champ top) : une notification par soir, titres pas encore envoyés
    nf_ = DATA / "news.json"
    if nf_.exists():
        recent = sorted({n["date"] for n in json.loads(nf_.read_text(encoding="utf-8"))["items"]}, reverse=True)[:2]
        tops = [n for n in json.loads(nf_.read_text(encoding="utf-8"))["items"]
                if n.get("top") and n["date"] in recent and f"news:{n['url']}" not in sent]
        if tops:
            body = "\n".join(f"• {n['title']}" for n in tops[:5]) + (f"\n… et {len(tops) - 5} autres" if len(tops) > 5 else "")
            notify_click(f"{len(tops)} nouvelle{'s' if len(tops) > 1 else ''} à la une", body,
                         "https://emileviardotfo.github.io/Invest/#/news")
            for n in tops:
                sent[f"news:{n['url']}"] = today
    SENT.write_text(json.dumps(sent, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

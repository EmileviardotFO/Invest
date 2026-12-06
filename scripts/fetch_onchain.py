"""Soldes d'adresses bitcoin publiques de grands détenteurs (explorateurs ouverts, sans clé).

Lit : data/veille/*.json (liste « onchain » : id, label, address, source), data/onchain.json (historique)
Écrit : data/onchain.json — un relevé par jour et par adresse. L'historique n'est jamais supprimé.
Source : API Esplora de mempool.space, puis blockstream.info en secours. La blockchain est publique ;
seule l'attribution d'une adresse à une entité vient de sources tierces, citées dans le fichier de veille.
"""
import json
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "onchain.json"
APIS = ["https://mempool.space/api/address/", "https://blockstream.info/api/address/"]


def balance(addr):
    """Solde confirmé en BTC et nombre de transactions, ou None si aucune source ne répond."""
    for base in APIS:
        try:
            req = urllib.request.Request(base + addr, headers={"User-Agent": "invest-outlook"})
            with urllib.request.urlopen(req, timeout=30) as r:
                s = json.load(r)["chain_stats"]
            return round((s["funded_txo_sum"] - s["spent_txo_sum"]) / 1e8, 4), s["tx_count"]
        except Exception as e:  # une source en panne ne doit pas bloquer l'autre
            print(f"{base} : échec ({e})")
    return None


def main():
    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"entities": {}}
    ents = out.setdefault("entities", {})
    today = date.today().isoformat()
    for vf in sorted((ROOT / "data" / "veille").glob("*.json")):
        for w in json.loads(vf.read_text(encoding="utf-8")).get("onchain", []):
            got = balance(w["address"])
            e = ents.setdefault(w["id"], {"history": []})
            e.update({"label": w["label"], "address": w["address"]})
            if got is None:
                print(f"{w['label']} : aucune donnée, historique conservé")
                continue
            hist = {h["d"]: h for h in e["history"]}
            hist[today] = {"d": today, "btc": got[0], "tx": got[1]}
            e["history"] = [hist[d] for d in sorted(hist)]
            print(f"{w['label']} : {got[0]} BTC, {got[1]} transactions")
    out["updated"] = today
    out["note"] = "Généré par scripts/fetch_onchain.py (mempool.space, blockstream.info). Soldes confirmés."
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

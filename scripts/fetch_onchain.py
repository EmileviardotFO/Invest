"""Soldes d'adresses bitcoin publiques de grands détenteurs (explorateurs ouverts, sans clé).

Lit : data/veille/*.json (liste « onchain » : id, label, address ou pubkey, source, seuil facultatif), data/onchain.json
Une entrée « pubkey » (clé publique en hexadécimal) suit une sortie P2PK des débuts du réseau, qui n'a pas d'adresse :
on interroge alors le « scripthash » (SHA-256 du script 41 <clé> ac, essayé dans les deux ordres d'octets).
Écrit : data/onchain.json — un relevé par jour et par adresse. L'historique n'est jamais supprimé.
Source : API Esplora de mempool.space, puis blockstream.info en secours. La blockchain est publique ;
seule l'attribution d'une adresse à une entité vient de sources tierces, citées dans le fichier de veille.
"""
import hashlib
import json
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "onchain.json"
HOSTS = ["https://mempool.space/api/", "https://blockstream.info/api/"]


def _stats(url):
    req = urllib.request.Request(url, headers={"User-Agent": "invest-outlook"})
    with urllib.request.urlopen(req, timeout=30) as r:
        s = json.load(r)["chain_stats"]
    return round((s["funded_txo_sum"] - s["spent_txo_sum"]) / 1e8, 4), s["tx_count"]


def balance(addr):
    """Solde confirmé en BTC et nombre de transactions d'une adresse, ou None si aucune source ne répond."""
    for host in HOSTS:
        try:
            return _stats(host + "address/" + addr)
        except Exception as e:  # une source en panne ne doit pas bloquer l'autre
            print(f"{host} : échec ({e})")
    return None


def balance_pubkey(pk):
    """Solde d'une sortie P2PK (script 41 <clé de 65 octets> ac) via le scripthash Esplora.
    L'ordre des octets attendu n'est pas documenté : on essaie les deux et l'on garde celui qui a un historique."""
    script = bytes([len(bytes.fromhex(pk))]) + bytes.fromhex(pk) + bytes([0xAC])
    h = hashlib.sha256(script).digest()
    for host in HOSTS:
        got = None
        for hx in (h.hex(), h[::-1].hex()):
            try:
                r = _stats(host + "scripthash/" + hx)
            except Exception as e:
                print(f"{host} scripthash : échec ({e})")
                continue
            if r[1]:
                return r
            got = got or r
        if got:
            return got
    return None


def main():
    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"entities": {}}
    ents = out.setdefault("entities", {})
    today = date.today().isoformat()
    for vf in sorted((ROOT / "data" / "veille").glob("*.json")):
        for w in json.loads(vf.read_text(encoding="utf-8")).get("onchain", []):
            ref = w.get("address") or w["pubkey"]
            got = balance(w["address"]) if w.get("address") else balance_pubkey(w["pubkey"])
            e = ents.setdefault(w["id"], {"history": []})
            e.update({"label": w["label"], "address": ref})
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

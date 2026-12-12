"""Logos des sociétés et ETF, pris sur leur SITE OFFICIEL, vérifiés avant d'être affichés.

Jamais de logo inventé : si l'une des vérifications échoue, l'app et le site affichent les initiales.

Lit : data/profiles.json et data/market.json (site officiel déclaré par la société, via Yahoo),
      data/marches/*.json (champ domain), data/logos_overrides.json (corrections à la main), data/logos.json (déjà fait)
Écrit : docs/logos/<valeur>.png (128 × 128), data/logos.json {valeur: {domain, src, status, w, h, d}}

Vérifications (statut « ok » seulement si toutes passent) :
  1. le domaine correspond au nom de la société (nom, sigle, symbole ou premier mot) — sinon « nom≠domaine » ;
  2. l'image vient du site officiel lui-même (apple-touch-icon ou icône déclarée dans la page d'accueil), à défaut de
     l'icône que Google a relevée sur CE domaine ;
  3. l'image se lit, fait au moins 48 px (32 px pour le relevé Google), n'est ni vide ni d'une seule couleur, et n'est pas
     l'icône générique de Google (globe) — sinon « image refusée ».
Lancer : python3 scripts/fetch_logos.py [--force] (workflow .github/workflows/logos.yml : à la demande et le 3 du mois)
"""
import hashlib
import io
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "docs" / "logos"
INDEX = DATA / "logos.json"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"}
SKIP_LABELS = {"www", "global", "corporate", "corp", "investors", "investor", "ir", "group", "en", "fr", "us", "home",
               "about", "company", "int", "inc", "the", "co", "com", "net", "org", "de", "uk"}
STOP = {"the", "inc", "corp", "corporation", "company", "co", "group", "holdings", "holding", "plc", "sa", "se", "ag", "nv",
        "spa", "asa", "ab", "ltd", "limited", "class", "a", "b", "c", "and", "de", "la", "le", "les", "et", "of", "international"}


def fname(tk):
    return "".join(c if c.isalnum() else "_" for c in tk)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)


def host_of(web):
    if not web:
        return None
    w = web if "://" in web else "https://" + web
    h = urllib.parse.urlparse(w).hostname or ""
    return h.lower().removeprefix("www.") or None


def labels(host):
    parts = host.split(".")
    core = parts[:-1] if len(parts) > 1 else parts
    if len(parts) >= 3 and len(parts[-2]) <= 3 and len(parts[-1]) == 2:  # co.uk, com.au
        core = parts[:-2]
    out = [p for p in core if p not in SKIP_LABELS]
    if not out and len(parts) > 1:
        out = [parts[-1]]  # global.abb → abb
    return out


def matches(name, sym, host):
    """Vérification 1 : le domaine doit correspondre à la société."""
    words = [w for w in norm(name).split() if w not in STOP]
    compact = "".join(words)
    initials = "".join(w[0] for w in words)
    sym = norm(sym).replace(" ", "")
    for lab in labels(host):
        lab = lab.replace("-", "")
        if len(lab) >= 3 and (lab in compact or (words and compact.startswith(lab))):
            return True
        if words and len(words[0]) >= 4 and lab.startswith(words[0][:5]):
            return True
        if lab == initials or (len(lab) >= 2 and initials.startswith(lab) and len(lab) >= len(initials) - 1):
            return True
        if sym and lab == sym:
            return True
    return False


class Icons(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []
        self.logos = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "img":
            # Logo affiché dans l'en-tête du site officiel (souvent un SVG) : src, alt ou classe contenant « logo »
            src = a.get("src") or a.get("data-src") or ""
            hint = " ".join([src, a.get("alt") or "", a.get("class") or "", a.get("id") or ""]).lower()
            if src and "logo" in hint and not src.startswith("data:") and len(self.logos) < 4:
                self.logos.append((src, hint))
            return
        if tag != "link":
            return
        rel = (a.get("rel") or "").lower()
        if "icon" in rel and a.get("href"):
            size = 0
            m = re.search(r"(\d+)x\d+", a.get("sizes") or "")
            if m:
                size = int(m.group(1))
            rank = 3 if "apple-touch" in rel else (1 if (a.get("href") or "").lower().endswith(".svg") else 2)
            self.found.append((rank, size, a["href"]))


def get(url, limit=3_000_000):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read(limit), r.geturl()


def load_image(data):
    head = data[:400].lstrip().lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in data[:2000].lower()):
        try:
            import cairosvg
            data = cairosvg.svg2png(bytestring=data, output_width=512)
        except Exception:
            return None
    try:
        im = Image.open(io.BytesIO(data))
        if getattr(im, "n_frames", 1) > 1:
            im.seek(im.n_frames - 1)  # .ico : la plus grande taille est souvent la dernière
        im = im.convert("RGBA")
        return im
    except Exception:
        return None


def plain(im):
    """Image vide, d'une seule couleur, ou presque sans encre (logo blanc prévu pour un fond sombre)."""
    im = im.convert("RGBA")
    ex = im.getextrema()
    alpha_max = ex[3][1]
    if alpha_max < 20:
        return True
    rgb = [hi - lo for lo, hi in ex[:3]]
    if max(rgb) < 12:
        return True
    small = im.copy()
    small.thumbnail((96, 96))
    px = list(small.getdata())
    opaque = [p for p in px if p[3] > 128]
    if not opaque:
        return True
    ink = sum(1 for r, g, b, a in opaque if min(r, g, b) < 215)
    return ink / len(opaque) < 0.012


GOOGLE = "https://www.google.com/s2/favicons?domain={d}&sz=128"
NOIMG = set()  # valeurs dont le logo d'en-tête s'est révélé faux à la revue (override "icone": true) : icônes seulement
PROVIDERS = [
    ("google", GOOGLE),
    ("gstatic", "https://t3.gstatic.com/faviconV2?client=SOCIAL&type=FAVICON&url=https://{d}&size=128"),
    ("ddg", "https://icons.duckduckgo.com/ip3/{d}.ico"),
]


def google_default_hash():
    """Empreinte de la réponse générique de chaque service (domaine inexistant)."""
    out = {}
    for src, tpl in PROVIDERS:
        try:
            data, _ = get(tpl.format(d="domaine-qui-nexiste-pas-invest-outlook.example"))
            out[src] = hashlib.sha1(data).hexdigest()
        except Exception:
            out[src] = None
    return out


def fetch_one(tk, name, sym, host, gdef):
    # Vérification 2 : d'abord les icônes déclarées par le site officiel
    cands = []
    svgs = []
    small = None
    for base in (f"https://{host}/", f"https://www.{host}/"):
        try:
            html, final = get(base, 800_000)
        except Exception:
            continue
        p = Icons()
        p.feed(html.decode("utf-8", "ignore"))
        for rank, size, href in sorted(p.found, key=lambda x: (-x[0], -x[1])):
            (svgs if href.lower().split("?")[0].endswith(".svg") else cands).append(("site", urllib.parse.urljoin(final, href)))
        cands.append(("site", urllib.parse.urljoin(final, "/apple-touch-icon.png")))
        # Logo d'en-tête : seulement si son adresse ou son texte porte le nom de la société (sinon photo, marque, réseau social)
        toks = [w for w in norm(name or "").split() if w not in STOP and len(w) >= 3]
        toks += [t for t in [norm(sym or "").replace(" ", "")] + [l.replace("-", "") for l in labels(host)] if len(t) >= 2]
        for src, hint in ([] if tk in NOIMG else p.logos):
            # le nom du FICHIER doit dire « logo » et porter le nom de la société (pas seulement le texte alternatif)
            path = urllib.parse.unquote(urllib.parse.urlparse(src).path).lower()
            h = norm(path).replace(" ", "").replace("-", "").replace("_", "")
            if "logo" in path and any(t.replace(" ", "") in h for t in toks):
                svgs.append(("site", urllib.parse.urljoin(final, src)))
        break
    cands.append(("site", f"https://{host}/apple-touch-icon.png"))
    cands.append(("site", f"https://www.{host}/apple-touch-icon.png"))
    # 1. icônes bitmap du site d'au moins 48 px ; 2. icônes et logos SVG du site (rendus en 256 px)
    for src, url in cands[:7] + svgs[:5]:
        try:
            data, _ = get(url)
        except Exception:
            continue
        im = load_image(data)
        if im and not plain(im):
            if min(im.size) >= 48:
                return src, url, im
            if small is None and min(im.size) >= 16:
                small = (src, url, im)
    # À défaut : l'icône relevée sur ce domaine précis par Google, son service d'images, puis DuckDuckGo
    # (jamais l'icône générique : chaque service est comparé à sa réponse pour un domaine qui n'existe pas)
    for src, tpl in PROVIDERS:
        for attempt in range(3):  # ces services limitent le débit : on réessaie posément
            try:
                data, _ = get(tpl.format(d=host))
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    break
                time.sleep(2 + 3 * attempt)
                continue
            except Exception:
                time.sleep(2 + 3 * attempt)
                continue
            if gdef.get(src) and hashlib.sha1(data).hexdigest() == gdef[src]:
                break
            im = load_image(data)
            if im and not plain(im):
                if min(im.size) >= 32:
                    return src, tpl.format(d=host), im
                if small is None and min(im.size) >= 16:
                    small = (src, tpl.format(d=host), im)
            break
    # Dernier recours : la petite icône (16 px) du site ou d'un service, plutôt que rien
    if small:
        return small
    return None, None, None


def trim(im):
    """Retire les marges vides (transparentes ou blanches) autour du dessin."""
    from PIL import ImageChops
    alpha = im.getchannel("A").point(lambda v: 255 if v > 16 else 0)
    ink = ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, (255, 255, 255))).convert("L").point(lambda v: 255 if v > 24 else 0)
    box = ImageChops.multiply(ink, alpha).getbbox() or alpha.getbbox()
    if not box:
        return im
    w, h = box[2] - box[0], box[3] - box[1]
    pad = max(1, int(max(w, h) * 0.06))
    box = (max(0, box[0] - pad), max(0, box[1] - pad), min(im.size[0], box[2] + pad), min(im.size[1], box[3] + pad))
    return im.crop(box)


def save(im, path):
    im = trim(im)
    scale = min(120 / im.size[0], 120 / im.size[1], 4.0)  # agrandit les petites icônes, au plus 4 fois
    im = im.resize((max(1, round(im.size[0] * scale)), max(1, round(im.size[1] * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (128, 128), (255, 255, 255, 0))
    canvas.paste(im, ((128 - im.size[0]) // 2, (128 - im.size[1]) // 2), im)
    canvas.save(path, "PNG", optimize=True)


WEB = DATA / "websites.json"
WEB_BUDGET = 900  # valeurs interrogées par passage (le cache évite de recommencer)


def websites(tks):
    """Site officiel déclaré à Yahoo (champ website de la fiche société), en cache dans data/websites.json.
    Une valeur sans site reste en cache avec "" et n'est relue qu'à la demande (--force)."""
    cache = json.loads(WEB.read_text(encoding="utf-8")) if WEB.exists() else {}
    todo = [t for t in tks if t not in cache and not t.startswith("^") and "=" not in t][:WEB_BUDGET]
    if todo:
        try:
            import yfinance as yf
        except ImportError:
            return cache

        def one(tk):
            for k in range(2):
                try:
                    return tk, (yf.Ticker(tk).info or {}).get("website") or ""
                except Exception:
                    time.sleep(2 + 3 * k)
            return tk, None

        with ThreadPoolExecutor(4) as ex:
            for tk, w in ex.map(one, todo):
                if w is not None:
                    cache[tk] = w
        WEB.write_text(json.dumps(dict(sorted(cache.items())), ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"Sites officiels : {len(todo)} interrogés, {sum(1 for t in todo if cache.get(t))} trouvés")
    return cache


def main():
    force = "--force" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    index = json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else {}
    over = json.loads((DATA / "logos_overrides.json").read_text(encoding="utf-8")) if (DATA / "logos_overrides.json").exists() else {}
    over = {k: v for k, v in over.items() if not k.startswith("_")}
    NOIMG.update(k for k, v in over.items() if v.get("icone"))
    # Valeurs et site officiel déclaré
    todo = {}
    prof = json.loads((DATA / "profiles.json").read_text(encoding="utf-8")) if (DATA / "profiles.json").exists() else {}
    market = json.loads((DATA / "market.json").read_text(encoding="utf-8")).get("t", {})
    for tk, p in prof.items():
        if isinstance(p, dict) and p.get("web"):
            todo[tk] = {"web": p["web"]}
    for tk, m in market.items():
        if m.get("web"):
            todo.setdefault(tk, {"web": m["web"]})
    names = {}
    for f in sorted((DATA / "marches").glob("*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        for i in c.get("companies", []) + c.get("etfs", []):
            names[i["tk"]] = (i.get("name", i["tk"]), i.get("sym", i["tk"]))
            if i.get("domain"):
                todo.setdefault(i["tk"], {"web": i["domain"]})
    cat = DATA / "catalogue.json"
    if cat.exists():
        for i in json.loads(cat.read_text(encoding="utf-8")).get("items", []):
            names.setdefault(i["tk"], (i.get("name", i["tk"]), i.get("sym", i["tk"])))
    # Sociétés du fichier (étage 1, SEC) et du catalogue sans site connu : site officiel déclaré à Yahoo, gardé en cache
    fich = ROOT / "docs" / "data" / "app" / "fichier.json"
    if fich.exists():
        for r in json.loads(fich.read_text(encoding="utf-8")).get("rows", []):
            names.setdefault(r["tk"], (r.get("name", r["tk"]), r["tk"]))
    for tk, w in websites([t for t in names if t not in todo]).items():
        if w:
            todo.setdefault(tk, {"web": w})
    for tk, o in over.items():
        if o.get("domain"):
            todo.setdefault(tk, {})["web"] = o["domain"]

    gdef = google_default_hash()
    jobs = []
    for tk, t in todo.items():
        if over.get(tk, {}).get("exclude"):
            index[tk] = {"status": "exclu", "d": date.today().isoformat()}
            continue
        host = host_of(over.get(tk, {}).get("domain") or t["web"])
        name, sym = names.get(tk, (prof.get(tk, {}).get("name") if isinstance(prof.get(tk), dict) else tk, tk))
        if not host:
            continue
        if not force and index.get(tk, {}).get("status") == "ok" and index[tk].get("domain") == host and (OUT / f"{fname(tk)}.png").exists():
            continue
        forced = bool(over.get(tk, {}).get("domain"))  # domaine confirmé à la main
        if not forced and not matches(name or tk, sym or tk, host):
            index[tk] = {"domain": host, "status": "nom≠domaine", "name": name, "d": date.today().isoformat()}
            continue
        jobs.append((tk, name, sym, host))

    def run(j):
        tk, name, sym, host = j
        try:
            src, url, im = fetch_one(tk, name, sym, host, gdef)
        except Exception:
            src, url, im = None, None, None
        if im is None:
            return tk, {"domain": host, "status": "image refusée", "name": name, "d": date.today().isoformat()}
        w, h = im.size
        save(im, OUT / f"{fname(tk)}.png")
        return tk, {"domain": host, "status": "ok", "src": src, "url": url, "w": w, "h": h, "name": name, "d": date.today().isoformat()}

    with ThreadPoolExecutor(4) as ex:
        for tk, r in ex.map(run, jobs):
            index[tk] = r
    INDEX.write_text(json.dumps(dict(sorted(index.items())), ensure_ascii=False, indent=1), encoding="utf-8")
    st = {}
    for r in index.values():
        st[r["status"]] = st.get(r["status"], 0) + 1
    print(f"Logos : {st}")


if __name__ == "__main__":
    main()

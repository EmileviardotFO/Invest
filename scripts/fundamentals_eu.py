"""Étage 1, Europe : nos ratios pour les sociétés cotées européennes, à partir de leurs rapports annuels au format ESEF.

Même logique et mêmes formules que scripts/fundamentals_us.py (dont on réutilise les fonctions de calcul) :
aucun ratio d'agrégateur, chiffres des seuls dépôts réglementaires, cours de clôture Yahoo (cours seulement),
taux de change de la BCE, tout le reste calculé ici. Un chiffre introuvable reste à null.

Sources (téléchargées dans GitHub Actions, jamais depuis le poste de Claude) :
  - filings.xbrl.org (XBRL International) : index des rapports ESEF collectés auprès des mécanismes officiels de
    stockage de chaque pays (AMF / info-financiere.fr, AFM, FSMA, CONSOB via 1INFO et eMarket Storage, CNMV, CMVM,
    Finansinspektionen, Nasdaq Helsinki, Virk, Oslo Børs, OeKB, LuxSE, PAP, Athex) et, pour le Royaume-Uni, de la FCA
    (même format, taxonomie IFRS). Faits lus au format xBRL-JSON (fichier json_url de chaque dépôt).
    Pas de source allemande ni irlandaise sur filings.xbrl.org, pas de dépôt ESEF en Suisse : data/hors_esef.json.
  - BCE (data-api.ecb.europa.eu) : taux de référence quotidiens et de fin de mois.
  - Yahoo Finance via yfinance : clôtures, devise de cotation, industrie des sociétés non classées à la main ;
    recherche Yahoo pour relier une société (LEI) à son symbole de cotation.
Écrit :
  - data/fundamentals/eu.json        : une ligne par société (ratios du moment), même schéma que us.json
  - data/fundamentals/eu_series.json : séries annuelles par société (comptes, PER et VE/EBIT historiques)
  - data/fundamentals/eu_map.json    : correspondance LEI -> symbole Yahoo (cache public ; entrées « manuel » à la main)
  - data/fundamentals_eu_meta.json   : balises retenues, formules, couverture par pays, contrôles, journal
  - data/hors_esef.json              : sociétés suivies sans comptes ESEF exploitables, et pourquoi
  - data/sectors.json                : ajoute les clés eu (Europe seule) et ensemble (États-Unis + Europe)
Le cache des faits extraits (EU_CACHE) est gardé d'une nuit sur l'autre par le workflow : un dépôt n'est
téléchargé qu'une fois ; chaque passage est borné dans le temps (DL_BUDGET_MIN) et reprend où le précédent s'est arrêté.
"""
import csv
import io
import json
import os
import re
import statistics
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fundamentals_us as US  # noqa: E402  (formules et agrégats communs)

# ---------------------------------------------------------------- paramètres (un seul endroit)
MIN_MCAP = US.MIN_MCAP          # 300 M$ : mêmes seuils que les États-Unis, convertis au taux BCE du jour
REF_MCAP = US.REF_MCAP          # 2 Md$
MIN_ADV_SMALL = US.MIN_ADV_SMALL
MIN_YEARS = 2                   # ESEF obligatoire depuis les exercices 2020-2021 : 2 exercices au moins (us : 3)
YEARS = US.YEARS
DL_BUDGET_MIN = float(os.environ.get("EU_BUDGET_MIN", "75"))   # minutes de téléchargement par passage
SEARCH_BUDGET = int(os.environ.get("EU_SEARCH_BUDGET", "2500"))  # recherches Yahoo par passage
INFO_BUDGET = int(os.environ.get("EU_INFO_BUDGET", "800"))       # fiches Yahoo (devise, industrie) par passage
WORKERS = 8                      # téléchargements simultanés (rester courtois envers filings.xbrl.org)
RETRY_DAYS = 60                  # une société introuvable chez Yahoo est recherchée de nouveau après ce délai
STEP_YEARS = 2                   # un rapport annuel donne deux exercices : on lit un rapport sur deux
MAX_FILINGS = 4                  # rapports lus par société (8 exercices au plus)
MAX_AGE_DAYS = 760               # dernier exercice lu de plus de ~25 mois : société écartée (rapport récent manquant)
PB_MAX = 40                      # cours / fonds propres au-delà duquel on cherche une erreur d'échelle des actions
LIMIT = int(os.environ.get("EU_LIMIT", "0"))  # essai : nombre maximal de sociétés (0 = toutes)

BASE = "https://filings.xbrl.org"
UA = "Invest Outlook (https://github.com/EmileviardotFO/Invest)"  # lien de contact demandé par filings.xbrl.org
URL_ECB_D = "https://data-api.ecb.europa.eu/service/data/EXR/D..EUR.SP00.A?lastNObservations=5&format=csvdata"
URL_ECB_M = "https://data-api.ecb.europa.eu/service/data/EXR/M..EUR.SP00.E?startPeriod={y}-01&format=csvdata"

# pays couverts : code ISO -> (nom, suffixes Yahoo de la place principale, puis places admises)
COUNTRIES = {
    "FR": ("France", [".PA"]), "NL": ("Pays-Bas", [".AS", ".PA", ".BR", ".MI"]), "BE": ("Belgique", [".BR", ".AS", ".PA"]),
    "IT": ("Italie", [".MI"]), "ES": ("Espagne", [".MC"]), "PT": ("Portugal", [".LS"]), "FI": ("Finlande", [".HE", ".ST"]),
    "SE": ("Suède", [".ST"]), "DK": ("Danemark", [".CO"]), "NO": ("Norvège", [".OL"]), "AT": ("Autriche", [".VI"]),
    "LU": ("Luxembourg", [".AS", ".PA", ".BR", ".MI", ".ST", ".OL", ".L", ".WA", ".MC"]), "GB": ("Royaume-Uni", [".L"]),
    "PL": ("Pologne", [".WA"]), "GR": ("Grèce", [".AT"]), "IE": ("Irlande", [".IR", ".L"]), "DE": ("Allemagne", [".DE"]),
}
SUFFIX_CUR = {".PA": "EUR", ".AS": "EUR", ".BR": "EUR", ".MI": "EUR", ".MC": "EUR", ".LS": "EUR", ".HE": "EUR",
              ".VI": "EUR", ".IR": "EUR", ".DE": "EUR", ".AT": "EUR", ".ST": "SEK", ".CO": "DKK", ".OL": "NOK",
              ".L": "GBp", ".WA": "PLN", ".SW": "CHF"}
HORS = {".DE": "Allemagne : aucun mécanisme officiel allemand n'alimente filings.xbrl.org (le registre fédéral, "
                "Unternehmensregister, n'offre pas d'accès gratuit en masse)",
        ".SW": "Suisse : pas d'obligation ESEF (hors Union européenne), rapports en PDF ou HTML seulement",
        ".IR": "Irlande : filings.xbrl.org n'a pas de source irlandaise fiable"}
FIN_TAGS = ("InterestRevenueCalculatedUsingEffectiveInterestMethod", "InsuranceRevenue", "InsuranceServiceResult")

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = Path(os.environ.get("EU_CACHE", "/tmp/eu"))
LOG = []

# ---------------------------------------------------------------- balises, par ordre de préférence
# Balises ifrs-full d'abord ; puis, faute de mieux, extensions propres à la société reconnues par leur nom local
# (expressions EXT_*), documentées dans fundamentals_eu_meta.json.
I = "ifrs-full"
DUR = {
    "ca": [(I, "Revenue"), (I, "RevenueFromContractsWithCustomers"), (I, "InsuranceRevenue"), (I, "RevenueFromSaleOfGoods"),
           (I, "RevenueAndOperatingIncome")],
    "svc": [(I, "RevenueFromRenderingOfServices")],
    "mb": [(I, "GrossProfit")],
    "cogs": [(I, "CostOfSales")],
    "ebit": [(I, "ProfitLossFromOperatingActivities")],
    "rn": [(I, "ProfitLossAttributableToOwnersOfParent"), (I, "ProfitLoss")],
    "pretax": [(I, "ProfitLossBeforeTax")],
    "tax": [(I, "IncomeTaxExpenseContinuingOperations")],
    "fcost": [(I, "FinanceCosts")],
    "fincome": [(I, "FinanceIncome")],
    "fnet": [(I, "FinanceIncomeCost")],
    "da": [(I, "DepreciationAndAmortisationExpense"),
           (I, "AdjustmentsForDepreciationAndAmortisationExpense"),
           (I, "DepreciationAmortisationAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss"),
           (I, "AdjustmentsForDepreciationAndAmortisationExpenseAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss")],
    "dep": [(I, "DepreciationExpense")],
    "amort": [(I, "AmortisationExpense")],
    "cfo": [(I, "CashFlowsFromUsedInOperatingActivities"), (I, "CashFlowsFromUsedInOperations")],
    "capex": [(I, "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities"),
              (I, "PurchaseOfPropertyPlantAndEquipment"),
              (I, "PurchaseOfPropertyPlantAndEquipmentIntangibleAssetsOtherThanGoodwillInvestmentPropertyAndOtherNoncurrentAssets")],
    "div": [(I, "DividendsPaidClassifiedAsFinancingActivities"), (I, "DividendsPaidToEquityHoldersOfParentClassifiedAsFinancingActivities"),
            (I, "DividendsPaid")],
    "rachats": [(I, "PaymentsToAcquireOrRedeemEntitysShares")],
    "sbc": [(I, "AdjustmentsForSharebasedPayments"), (I, "ExpenseFromSharebasedPaymentTransactionsWithEmployees")],
    "actd": [(I, "AdjustedWeightedAverageShares")],
    "actb": [(I, "WeightedAverageShares")],
    "epsb": [(I, "BasicEarningsLossPerShare"), (I, "BasicAndDilutedEarningsLossPerShare"),
             (I, "BasicEarningsLossPerShareFromContinuingOperations")],
    "epsd": [(I, "DilutedEarningsLossPerShare"), (I, "BasicAndDilutedEarningsLossPerShare"),
             (I, "DilutedEarningsLossPerShareFromContinuingOperations")],
}
INST = {
    "cash": [(I, "CashAndCashEquivalents")],
    "plac": [(I, "CurrentInvestments"), (I, "ShorttermDepositsNotClassifiedAsCashEquivalents")],
    "dlt_nc": [(I, "NoncurrentPortionOfNoncurrentBorrowings"), (I, "LongtermBorrowings"), (I, "NoncurrentBorrowings")],
    "dlt_c": [(I, "CurrentPortionOfNoncurrentBorrowings")],
    "dct": [(I, "CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings")],
    "dst": [(I, "ShorttermBorrowings")],
    "bor": [(I, "Borrowings")],
    "loyers": [(I, "LeaseLiabilities")],
    "loyers_nc": [(I, "NoncurrentLeaseLiabilities")],
    "loyers_c": [(I, "CurrentLeaseLiabilities")],
    "fp": [(I, "EquityAttributableToOwnersOfParent"), (I, "Equity")],
    "so": [(I, "NumberOfSharesOutstanding")],
    "fl_nc": [(I, "NoncurrentFinancialLiabilities")],
    "fl_c": [(I, "CurrentFinancialLiabilities")],
}
# composantes de la dette quand l'emprunt total n'est pas balisé : (non courant, courant)
DEBT_PARTS = [("NoncurrentPortionOfNoncurrentLoansReceived", "CurrentLoansReceivedAndCurrentPortionOfNoncurrentLoansReceived"),
              ("NoncurrentPortionOfNoncurrentBondsIssued", "CurrentBondsIssuedAndCurrentPortionOfNoncurrentBondsIssued"),
              ("NoncurrentPortionOfOtherNoncurrentBorrowings", "OtherCurrentBorrowingsAndCurrentPortionOfOtherNoncurrentBorrowings"),
              ("NoncurrentPortionOfNoncurrentSecuredBankLoansReceived",
               "CurrentSecuredBankLoansReceivedAndCurrentPortionOfNoncurrentSecuredBankLoansReceived"),
              ("NoncurrentPortionOfNoncurrentNotesAndDebenturesIssued",
               "CurrentNotesAndDebenturesIssuedAndCurrentPortionOfNoncurrentNotesAndDebenturesIssued"),
              (None, "CurrentCommercialPapersIssued")]
for _k, (_a, _b) in enumerate(DEBT_PARTS):
    if _a:
        INST[f"part{_k}_nc"] = [(I, _a)]
    INST[f"part{_k}_c"] = [(I, _b)]
# extensions (nom local, sans préfixe) : utilisées seulement quand aucune balise ifrs-full ne donne l'exercice
EXT = {
    "ca": r"^(Total)?(Net)?(Revenues?|Sales|NetSales|Turnover|NetBankingIncome|NetRevenues?|TotalRevenues?)$",
    "actb": r"^WeightedAverage(Number)?(Of)?(Ordinary)?Shares(Outstanding)?(Basic)?$",
    "actd": r"^(Diluted|Adjusted)WeightedAverage(Number)?(Of)?(Ordinary)?Shares(Outstanding)?(Diluted)?$",
    "epsb": r"^(Basic|BasicAndDiluted)EarningsLossPerShare(Total)?$",
    "ebit": (r"^(Operating(Profit|Income|Result)(Loss)?|ProfitLossFromOperations|OperatingProfitLoss|ProfitFromOperations|"
             r"IncomeFromOperations|ResultFromOperatingActivities|EBIT)$"),
}
SHARE_UNITS = ("xbrli:shares", "shares")

FORMULES = dict(US.FORMULES)
FORMULES.update({
    "source": "rapport financier annuel au format ESEF (ou format équivalent de la FCA), faits sans dimension, valeur du "
              "dépôt le plus récent pour chaque exercice (chiffres retraités)",
    "ttm": "pas de douze mois glissants : seuls les rapports annuels sont obligatoirement balisés (les rapports semestriels "
           "ne le sont pas) ; tous les ratios portent sur le dernier exercice publié (champ fye)",
    "mc": "capitalisation = dernier cours de clôture Yahoo (converti dans la devise des comptes au taux BCE du jour ; cours "
          "en pence divisés par 100) × actions en circulation : ifrs-full:NumberOfSharesOutstanding au dernier bilan ; "
          "sinon (ou si l'écart dépasse 0,6 à 3 fois) nombre moyen pondéré d'actions de base du dernier exercice "
          "(WeightedAverageShares) ; sinon résultat part du groupe / résultat de base par action",
    "dette": "dette financière = emprunts courants (CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings, sinon "
             "ShorttermBorrowings + CurrentPortionOfNoncurrentBorrowings) + emprunts non courants "
             "(NoncurrentPortionOfNoncurrentBorrowings, sinon LongtermBorrowings) ; sinon Borrowings ; loyers (IFRS 16) à part",
    "tres": "trésorerie = CashAndCashEquivalents + CurrentInvestments (sinon dépôts à court terme hors équivalents)",
    "ebit": "résultat d'exploitation = ifrs-full:ProfitLossFromOperatingActivities ; sinon extension de la société dont le "
            "nom local correspond à EXT['ebit'] ; sinon résultat avant impôt + charges financières − produits financiers",
    "actd": "actions diluées moyennes = AdjustedWeightedAverageShares ; sinon WeightedAverageShares ; sinon résultat part "
            "du groupe / résultat dilué (puis de base) par action",
    "devises": "montants en millions de la devise des comptes (champ cur) ; mc, ca_e, rn_e, ve_e en millions d'euros "
               "(taux BCE du jour) ; mc_usd en millions de dollars, pour les seuils et les médianes communes",
    "historique": "PER et VE/EBIT d'un exercice = clôture Yahoo du mois de fin d'exercice convertie au taux BCE de fin de "
                  "mois × actions diluées moyennes du premier rapport qui publie l'exercice (ramenées aux divisions "
                  "ultérieures) / résultat de l'exercice ; ESEF obligatoire depuis 2020-2021 : 5 à 7 exercices au plus",
    "fin": "financières (maillon financier de data/classification.json, ou, sans classement, comptes de banque ou "
           "d'assurance) : cours / fonds propres et rentabilité des fonds propres, pas de valeur d'entreprise",
})


def log(msg):
    print(msg, flush=True)
    LOG.append(msg)


# ---------------------------------------------------------------- réseau
def get(url, timeout=120, headers=None, tries=4, binary=False):
    h = {"User-Agent": UA, "Accept-Encoding": "identity"}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    last = None
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                b = r.read()
                return b if binary else b.decode("utf-8")
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (404, 410):
                return None
            time.sleep(5 * (attempt + 1))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(5 * (attempt + 1))
    log(f"Échec {url[:120]} ({last})")
    return None


def jload(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


# ---------------------------------------------------------------- 1. liste des rapports
def list_filings():
    """Tous les dépôts des pays couverts, avec le nom de la société. API paginée (include=entity) ; secours : index annuels."""
    filings, ents, by_country = [], {}, {}
    for cc in COUNTRIES:
        n = 0
        page = 1
        while True:
            q = urllib.parse.urlencode({"filter[country]": cc, "include": "entity", "page[size]": 1000,
                                        "page[number]": page, "sort": "period_end"})
            txt = get(f"{BASE}/api/filings?{q}", timeout=300)
            if not txt:
                break
            js = json.loads(txt)
            for e in js.get("included", []) or []:
                if e.get("type") == "entity":
                    ents[e["id"]] = e.get("attributes", {})
            data = js.get("data", []) or []
            for f in data:
                a = dict(f.get("attributes", {}))
                rel = ((f.get("relationships") or {}).get("entity") or {}).get("data") or {}
                a["_ent"] = rel.get("id")
                a["_id"] = f.get("id")
                filings.append(a)
                n += 1
            if not data or not (js.get("links") or {}).get("next") or len(data) < 1000:
                break
            page += 1
            time.sleep(1)
        by_country[cc] = n
    if not filings:  # secours : index annuels (sans les noms des sociétés : lus dans les rapports)
        log("API indisponible : lecture des index annuels")
        for y in range(2019, date.today().year + 1):
            txt = get(f"{BASE}/indexes/filings-{y}.json", timeout=600)
            if not txt:
                continue
            js = json.loads(txt)
            for e in js.get("included", []) or []:
                if e.get("type") == "entity":
                    ents[e["id"]] = e.get("attributes", {})
            for f in js.get("data", []):
                a = dict(f.get("attributes", {}))
                if a.get("country") not in COUNTRIES:
                    continue
                rel = ((f.get("relationships") or {}).get("entity") or {}).get("data") or {}
                a["_ent"], a["_id"] = rel.get("id"), f.get("id")
                filings.append(a)
                by_country[a["country"]] = by_country.get(a["country"], 0) + 1
    out = []
    for a in filings:
        if not a.get("json_url") or not a.get("period_end"):
            continue
        lei = (a.get("fxo_id") or "").split("-")[0] or a["json_url"].strip("/").split("/")[0]
        e = ents.get(a.get("_ent"), {})
        a["lei"] = e.get("identifier") or lei
        a["ename"] = e.get("name")
        out.append(a)
    log(f"Rapports listés : {len(out)} ({', '.join(f'{k} {v}' for k, v in by_country.items())})")
    return out


def by_entity(filings):
    """{LEI: {"name", "cc", "f": [rapport retenu par date de clôture, le plus récent d'abord]}}.
    Plusieurs rapports pour une même clôture (langues, corrections) : le moins d'erreurs, puis le plus récent."""
    E = {}
    for a in filings:
        e = E.setdefault(a["lei"], {"name": None, "cc": a.get("country"), "ccs": [], "per": {}})
        if a.get("country") and a["country"] not in e["ccs"]:
            e["ccs"].append(a["country"])  # une société peut déposer dans deux pays (AstraZeneca : Royaume-Uni et Suède)
        if a.get("ename"):
            e["name"] = a["ename"]
        k = a["period_end"]
        cur = e["per"].get(k)
        key = (-(a.get("error_count") or 0), a.get("processed") or a.get("date_added") or "")
        if cur is None or key > cur[0]:
            e["per"][k] = (key, a)
    for e in E.values():
        e["f"] = [v[1] for k, v in sorted(e["per"].items(), reverse=True)]
        del e["per"]
    return E


# ---------------------------------------------------------------- 2. LEI -> symbole Yahoo
STOP = set("""sa se nv n v ab publ asa as a s plc spa p ag oyj abp bv group groupe gruppo grupo holding holdings the de la le les
et and company co ltd limited sca scs societe europeenne anonima sociedad anonyme aktiebolag aktieselskab corp corporation
inc international ab oy ltd groep gruppe gruppen koncern aktiebolaget spolka akcyjna anonymi etaireia sgps s.a spa sicaf sicav ord shares class b a reit plc. nyrt ad dd d.d sab public""".split())


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = s.replace("&", " and ")
    toks = [t for t in re.split(r"[^a-z0-9]+", s) if t and t not in STOP]
    return toks


def sim(a, b):
    A, B = set(norm(a)), set(norm(b))
    if not A or not B:
        return 0.0
    if norm(a)[0] != norm(b)[0] and not (A <= B or B <= A):
        return 0.0
    if A <= B or B <= A:
        return 0.9 if min(len(A), len(B)) >= 1 else 0.0
    return len(A & B) / len(A | B)


def yahoo_search(q):
    """Résultats de la recherche Yahoo (actions seulement) : [(symbole, nom)]."""
    try:
        import yfinance as yf
        if hasattr(yf, "Search"):
            res = yf.Search(q, max_results=10, news_count=0).quotes
            return [(x.get("symbol"), x.get("longname") or x.get("shortname") or "") for x in res
                    if x.get("quoteType") == "EQUITY" and x.get("symbol")]
    except Exception:  # noqa: BLE001
        pass
    txt = get("https://query2.finance.yahoo.com/v1/finance/search?" + urllib.parse.urlencode(
        {"q": q, "quotesCount": 10, "newsCount": 0}), headers={"User-Agent": "Mozilla/5.0"}, tries=2, timeout=30)
    if not txt:
        return []
    try:
        res = json.loads(txt).get("quotes", [])
    except ValueError:
        return []
    return [(x.get("symbol"), x.get("longname") or x.get("shortname") or "") for x in res
            if x.get("quoteType") == "EQUITY" and x.get("symbol")]


def map_entities(E, hand, mp):
    """Complète mp (eu_map.json) : d'abord les sociétés classées à la main (nom et pays), puis la recherche Yahoo."""
    today = date.today()
    # 2a. classement à la main : pour chaque symbole, la société du même pays dont le nom contient tous les mots du nom
    #     retenu, avec le moins de mots en trop (écarte les filiales émettrices d'obligations : « … Home Loan SFH »)
    for lei in [l for l, v in mp.items() if v.get("how") == "main"]:
        del mp[lei]  # recalculé à chaque passage : le classement à la main peut avoir changé
    taken = {v["tk"]: k for k, v in mp.items() if v.get("tk")}
    by_cc = {}
    for lei, e in E.items():
        if e.get("name"):
            for cc in e["ccs"]:
                by_cc.setdefault(cc, []).append((lei, set(norm(e["name"]))))
    n_hand = 0
    for tk, h in hand.items():
        if tk in taken and (mp.get(taken[tk]) or {}).get("how") == "manuel":
            continue
        suf = "." + tk.rsplit(".", 1)[1]
        ccs = [cc for cc, (_, sufs) in COUNTRIES.items() if suf in sufs]
        want = set(norm(h["nom"]))
        if not want:
            continue
        best = None
        for strict, pool in ((False, ccs), (True, [c for c in by_cc if c not in ccs])):
            if best:
                break
            # second tour (autre pays de dépôt : Unilever, RELX déposent aux Pays-Bas) : nom identique exigé
            for cc in pool:
                for lei, toks in by_cc.get(cc, []):
                    m = mp.get(lei) or {}
                    if want <= toks and m.get("how") not in ("manuel", "main"):
                        k = (len(toks - want), len(E[lei]["name"]), lei)
                        if k[0] <= (0 if strict else 4) and (best is None or k < best):
                            best = k
        if best:
            lei = best[2]
            old = (mp.get(lei) or {}).get("tk")
            if old and taken.get(old) == lei:
                del taken[old]  # le classement à la main l'emporte sur la recherche Yahoo
            if tk in taken and taken[tk] != lei:
                mp[taken[tk]] = dict(mp[taken[tk]], tk=None, note=f"{tk} attribué à la main à {lei}")
            mp[lei] = {"tk": tk, "name": E[lei]["name"], "cc": E[lei]["cc"], "how": "main", "d": today.isoformat()}
            taken[tk] = lei
            n_hand += 1
    log(f"Correspondances par le classement à la main : {n_hand}")
    # 2b. recherche Yahoo sur le nom déposé
    todo = []
    for lei, e in E.items():
        m = mp.get(lei)
        if m and (m.get("tk") or m.get("how") == "manuel"):
            continue
        if m and m.get("d") and (today - date.fromisoformat(m["d"])).days < RETRY_DAYS:
            continue
        if not e.get("name") or not any(cc in COUNTRIES for cc in e["ccs"]):
            continue
        todo.append(lei)
    n_ok = n_try = 0
    t0 = time.time()
    for lei in todo[:SEARCH_BUDGET]:
        e = E[lei]
        q = " ".join(norm(e["name"])[:4])
        if not q:
            continue
        n_try += 1
        sufs = [x for cc in e["ccs"] if cc in COUNTRIES for x in COUNTRIES[cc][1]]
        cands = []
        for sym, nm in yahoo_search(q):
            suf = "." + sym.rsplit(".", 1)[1] if "." in sym else ""
            if suf not in sufs:
                continue
            s = sim(nm, e["name"])
            if s >= 0.5:
                cands.append((s, -sufs.index(suf), sym, nm))
                # déjà classé à la main sous un autre symbole de la même société ? (AZN.ST / AZN.L) : on garde la main
        if cands:
            s, _, sym, nm = max(cands)
            other = taken.get(sym)
            if other and other != lei:
                # symbole déjà pris : on garde la société dont le nom ressemble le plus
                if sim(nm, mp[other].get("name") or "") >= s:
                    mp[lei] = {"tk": None, "name": e["name"], "cc": e["cc"], "how": "yahoo", "d": today.isoformat(),
                               "note": f"{sym} déjà attribué à {other}"}
                    continue
                mp[other]["tk"] = None
                mp[other]["note"] = f"{sym} attribué à {lei}"
            mp[lei] = {"tk": sym, "name": e["name"], "cc": e["cc"], "how": "yahoo", "yname": nm, "sim": round(s, 2),
                       "d": today.isoformat()}
            taken[sym] = lei
            n_ok += 1
        else:
            mp[lei] = {"tk": None, "name": e["name"], "cc": e["cc"], "how": "yahoo", "d": today.isoformat()}
        time.sleep(0.3)
    log(f"Recherche Yahoo : {n_try} sociétés cherchées, {n_ok} trouvées ({time.time() - t0:.0f} s) ; "
        f"{max(0, len(todo) - SEARCH_BUDGET)} reportées au prochain passage")
    return mp


# ---------------------------------------------------------------- 3. faits XBRL (xBRL-JSON) -> extrait compact en cache
def parse_dt(s, end):
    """Date OIM : « 2024-01-01T00:00:00 » en fin de période = 31 décembre 2023 (minuit du lendemain)."""
    if "T" in s:
        dt = datetime.fromisoformat(s[:19])
        dd = dt.date()
        if end and dt.time() == datetime.min.time():
            dd -= timedelta(days=1)
        return dd.isoformat()
    return s[:10]


def extract(js):
    """Garde les faits numériques sans dimension : {concept: [[début|None, fin, unité, valeur]]} + quelques textes."""
    out, txt = {}, {}
    for f in (js.get("facts") or {}).values():
        dims = f.get("dimensions") or {}
        if any(k not in ("concept", "entity", "period", "unit", "language") for k in dims):
            continue
        c = dims.get("concept")
        per = dims.get("period")
        if not c or not per:
            continue
        v = f.get("value")
        if "unit" not in dims:
            if c in (f"{I}:NameOfReportingEntityOrOtherMeansOfIdentification", f"{I}:DomicileOfEntity",
                     f"{I}:CountryOfIncorporation", f"{I}:DescriptionOfPresentationCurrency") and v:
                txt[c] = str(v)[:200]
            continue
        try:
            x = float(v)
        except (TypeError, ValueError):
            continue
        if "/" in per:
            s, e = per.split("/")
            row = [parse_dt(s, False), parse_dt(e, True), dims["unit"], x]
        else:
            row = [None, parse_dt(per, True), dims["unit"], x]
        lst = out.setdefault(c, [])
        if row not in lst:
            lst.append(row)
    return {"facts": out, "txt": txt}


def fetch_filing(a):
    """Extrait compact d'un rapport, depuis le cache si possible. Renvoie (clé, extrait | None)."""
    key = (a.get("sha256") or a.get("fxo_id") or a["json_url"].replace("/", "_"))[:80]
    p = CACHE / "facts" / f"{key}.json"
    if p.exists():
        return key, jload(p)
    raw = get(BASE + a["json_url"], timeout=600, tries=3, binary=True)
    if not raw:
        ex = {"err": "téléchargement impossible"}
    else:
        try:
            ex = extract(json.loads(raw))
        except Exception as e:  # noqa: BLE001
            ex = {"err": f"lecture impossible ({e})"[:200]}
    ex["period_end"], ex["processed"] = a.get("period_end"), (a.get("processed") or a.get("date_added") or "")[:10]
    ex["fxo_id"] = a.get("fxo_id")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(ex, separators=(",", ":")), encoding="utf-8")
    return key, ex


def pick_filings(fl):
    """Rapports à lire pour une société : le plus récent, puis un tous les STEP_YEARS ans (chaque rapport donne 2 exercices)."""
    out, last = [], None
    for a in fl:
        y = int(a["period_end"][:4])
        if last is None or last - y >= STEP_YEARS:
            out.append(a)
            last = y
        if len(out) >= MAX_FILINGS:
            break
    return out


# ---------------------------------------------------------------- 4. comptes d'une société
def d(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


class Facts:
    """Faits fusionnés de plusieurs rapports, le plus récent l'emporte pour une même période."""

    def __init__(self, exs):
        self.rows = {}  # concept -> {(début, fin, unité): (valeur, rapport)}
        for ex in sorted(exs, key=lambda x: (x.get("period_end") or "", x.get("processed") or "")):
            for c, lst in (ex.get("facts") or {}).items():
                dct = self.rows.setdefault(c, {})
                for s, e, u, v in lst:
                    dct[(s, e, u)] = (v, ex)  # rapports lus du plus ancien au plus récent : le chiffre retraité l'emporte
        self.first = {}  # première publication d'un chiffre (actions avant divisions ultérieures)
        for ex in sorted(exs, key=lambda x: (x.get("period_end") or "", x.get("processed") or ""), reverse=True):
            for c, lst in (ex.get("facts") or {}).items():
                for s, e, u, v in lst:
                    self.first[(c, s, e, u)] = (v, ex)
        self.txt = {}
        for ex in exs:
            self.txt.update(ex.get("txt") or {})
        self.ext = {}  # nom local -> concepts d'extension
        for c in self.rows:
            if not c.startswith(I + ":") and ":" in c:
                self.ext.setdefault(c.split(":", 1)[1], []).append(c)

    def concepts(self, key, table):
        out = [f"{t}:{n}" for t, n in table.get(key, [])]
        if key in EXT and (table is DUR or key not in DUR):
            rx = re.compile(EXT[key])
            out += sorted(c for loc, cs in self.ext.items() if rx.match(loc) for c in cs)
        return out

    def currency(self):
        cnt = {}
        for key in ("rn", "ca"):
            for c in self.concepts(key, DUR):
                for (s, e, u), _ in self.rows.get(c, {}).items():
                    if u.startswith("iso4217:") and "/" not in u:
                        cnt[u[8:]] = cnt.get(u[8:], 0) + 1
        return max(cnt, key=cnt.get) if cnt else None

    def annual(self, key, cur, first=False):
        """{fin d'exercice: (valeur, balise, rapport)} : durées de 330 à 380 jours ; la balise de premier rang l'emporte."""
        out = {}
        per_share = key in ("epsb", "epsd")
        for c in self.concepts(key, DUR):
            for (s, e, u), (v, ex) in self.rows.get(c, {}).items():
                if s is None:
                    continue
                if key in ("actd", "actb"):
                    if u not in SHARE_UNITS and not u.endswith("shares"):
                        continue
                elif per_share:
                    # devise du BPA parfois mal balisée (Wolters Kluwer : AED pour EUR) : toute devise par action admise
                    if not (u.startswith("iso4217:") and "shares" in u):
                        continue
                elif u != f"iso4217:{cur}":
                    continue
                n = (d(e) - d(s)).days
                if not 330 <= n <= 380:
                    continue
                en = d(e)
                if en in out and out[en][1] != c:
                    continue
                if first:
                    v, ex = self.first.get((c, s, e, u), (v, ex))
                out[en] = (v, c, ex)
        return out

    def instant(self, key, cur, at=None):
        for c in self.concepts(key, INST):
            best = None
            for (s, e, u), (v, ex) in self.rows.get(c, {}).items():
                if s is not None:
                    continue
                if key == "so":
                    if "shares" not in u:
                        continue
                elif u != f"iso4217:{cur}":
                    continue
                en = d(e)
                if at and en != at:
                    continue
                if best is None or en > best[1]:
                    best = (v, en, c)
            if best:
                return best
        return None, None, None


def debt_at(F, cur, at):
    dct = F.instant("dct", cur, at)[0]
    dlc = F.instant("dlt_c", cur, at)[0]
    dst = F.instant("dst", cur, at)[0]
    dnc = F.instant("dlt_nc", cur, at)[0]
    bor = F.instant("bor", cur, at)[0]
    short = dct if dct is not None else ((dlc or 0) + (dst or 0) if (dlc is not None or dst is not None) else None)
    if short is not None or dnc is not None:
        return (short or 0) + (dnc or 0), "emprunts"
    if bor is not None:
        return bor, "emprunts"
    parts = [F.instant(k, cur, at)[0] for k in INST if k.startswith("part")]
    if any(x is not None for x in parts):
        return sum(x for x in parts if x is not None), "composantes"  # prêts + obligations + autres emprunts
    a, b = F.instant("fl_nc", cur, at)[0], F.instant("fl_c", cur, at)[0]
    if a is not None or b is not None:
        return (a or 0) + (b or 0), "passifs financiers"  # approché : comprend dérivés et autres passifs financiers
    return None, None


def cash_at(F, cur, at):
    c = F.instant("cash", cur, at)[0]
    p = F.instant("plac", cur, at)[0]
    if c is None and p is None:
        return None
    return (c or 0) + (p or 0)


def company(lei, exs):
    """Comptes annuels et éléments de bilan, au format attendu par US.finish (rows, T, dette, tres…)."""
    exs = [x for x in exs if x and not x.get("err")]
    if not exs:
        return None
    F = Facts(exs)
    cur = F.currency()
    if not cur:
        return None
    A = {k: F.annual(k, cur) for k in DUR}
    ends = sorted(set(A["ca"]) | set(A["rn"]))
    if len(ends) < MIN_YEARS:
        return None
    ends = ends[-(YEARS + 1):]
    act_first = F.annual("actd", cur, first=True)
    actb_first = F.annual("actb", cur, first=True)
    tags = {}

    def g(k, en):
        v = A[k].get(en)
        if v:
            tags.setdefault(k, {}).setdefault(v[1], 0)
            tags[k][v[1]] += 1
        return v[0] if v else None

    def ebit_of(en):
        e = g("ebit", en)
        if e is None and g("pretax", en) is not None:
            fc, fi, fn = g("fcost", en), g("fincome", en), g("fnet", en)
            lab = "calcul : avant impôt + charges − produits financiers"
            if fc is not None or fi is not None:
                e = g("pretax", en) + abs(fc or 0) - abs(fi or 0)
            elif fn is not None:
                e = g("pretax", en) - fn  # résultat financier net (négatif = charge)
            if e is not None:
                tags.setdefault("ebit", {}).setdefault(lab, 0)
                tags["ebit"][lab] += 1
        return e

    def implied(en, keys=("epsd", "epsb")):
        """Actions déduites du résultat par action publié : résultat part du groupe / BPA (contrôle d'échelle)."""
        rn = g("rn", en)
        for k in keys:
            eps = g(k, en)
            if rn and eps and rn / eps > 0:  # perte et BPA négatif : même calcul
                return rn / eps
        return None

    def shares_of(en, first=False):
        src_d = act_first if first else A["actd"]
        src_b = actb_first if first else A["actb"]
        v = src_d.get(en) or src_b.get(en)
        imp = implied(en)
        if v:
            # nombre d'actions publié à la mauvaise échelle (vu sur Alm. Brand : × 100) : le résultat par action fait foi
            if imp and not 0.5 <= v[0] / imp <= 2:
                return imp, None
            return v[0], v[2].get("processed") or v[2].get("period_end")
        return imp, None

    rows = []
    for en in ends:
        ca, rn = g("ca", en), g("rn", en)
        if A["ca"].get(en) and A["ca"][en][1] == f"{I}:RevenueFromSaleOfGoods":
            sv = A["svc"].get(en)
            if sv:
                ca += sv[0]
        ebit = ebit_of(en)
        mb = g("mb", en)
        if mb is None and ca is not None and g("cogs", en) is not None:
            mb = ca - abs(g("cogs", en))
        da = g("da", en)
        if da is None and g("dep", en) is not None:
            da = g("dep", en) + (g("amort", en) or 0)
        da = abs(da) if da is not None else None
        cfo, capex = g("cfo", en), g("capex", en)
        fcf = cfo - abs(capex) if cfo is not None and capex is not None else None
        sh0, filed0 = shares_of(en, first=True)
        sh, _ = shares_of(en)
        rows.append({"end": en, "y": US.fy_label(en), "ca": ca, "mb": mb, "ebit": ebit, "rn": rn, "da": da, "fcf": fcf,
                     "cfo": cfo, "div": abs(g("div", en)) if g("div", en) is not None else None, "actd": sh,
                     "actd0": (sh0, None, filed0 or en.isoformat()), "dette": debt_at(F, cur, en)[0],
                     "tres": cash_at(F, cur, en), "fp": F.instant("fp", cur, en)[0]})
    last = rows[-1]
    en = last["end"]
    dette_src = debt_at(F, cur, en)[1]
    T = {"end": en, "ca": last["ca"], "mb": last["mb"], "ebit": last["ebit"], "rn": last["rn"], "da": last["da"],
         "cfo": last["cfo"], "fcf": last["fcf"], "div": last["div"],
         "rachats": abs(g("rachats", en)) if g("rachats", en) is not None else None,
         "sbc": g("sbc", en), "tax": g("tax", en), "pretax": g("pretax", en), "cogs": None, "dep": None, "amort": None,
         "capex": g("capex", en)}
    T["ebitda"] = T["ebit"] + T["da"] if T["ebit"] is not None and T["da"] is not None else None
    loy = F.instant("loyers", cur, en)[0]
    if loy is None:
        a_, b_ = F.instant("loyers_nc", cur, en)[0], F.instant("loyers_c", cur, en)[0]
        loy = (a_ or 0) + (b_ or 0) if (a_ is not None or b_ is not None) else None
    so, so_d, _ = F.instant("so", cur)
    if so_d and so_d < en:
        so = None
    sd, _ = shares_of(en)
    si = implied(en, ("epsb", "epsd"))  # actions de base déduites du résultat par action
    if so and si and not 0.5 <= so / si <= 2:
        so = None  # page de garde absente en ESEF : un nombre d'actions incohérent avec le BPA est écarté
    fin_tags = any(f"{I}:{t}" in F.rows for t in FIN_TAGS) and not A["ca"]
    diag = {}
    if not sd and not so:
        cands = []
        for c, dct in F.rows.items():
            for (s_, e_, u_), (v_, _) in dct.items():
                if e_ == en.isoformat() and ("shares" in u_ or "PerShare" in c):
                    cands.append(f"{c}[{u_}]={v_:.4g}")
        diag["actions"] = sorted(set(cands))[:15]
    for key, rx, inst_ in (("dette", r"(Borrowing|Debt|Loan|Bond|FinancialLiabilit)", True),
                           ("ebit", r"(Operat|EBIT)", False), ("ca", r"(Revenue|Sales|Turnover)", False)):
        if (key == "dette" and last["dette"] is None) or (key == "ebit" and A["ebit"].get(en) is None) or \
                (key == "ca" and last["ca"] is None):
            cands = []
            for c, dct in F.rows.items():
                if not re.search(rx, c.split(":", 1)[-1]):
                    continue
                for (s_, e_, u_), (v_, _) in dct.items():
                    if e_ == en.isoformat() and u_ == f"iso4217:{cur}" and (s_ is None) == inst_:
                        cands.append(f"{c}={v_ / 1e6:.0f}")
            diag[key] = sorted(set(cands))[:12]
    return {"lei": lei, "cur": cur, "rows": rows, "T": T, "dette": last["dette"], "tres": last["tres"], "fp": last["fp"],
            "fp_d": en, "loyers": loy, "so": so, "so_d": so_d, "sd": sd, "tags": tags, "fin_tags": fin_tags, "diag": diag, "si": si,
            "dette_src": dette_src,
            "name_xbrl": F.txt.get(f"{I}:NameOfReportingEntityOrOtherMeansOfIdentification"),
            "n_rapports": len(exs)}


# ---------------------------------------------------------------- 5. change BCE
def ecb():
    """Taux BCE : {devise: unités pour 1 euro} du jour, et {(devise, AAAA-MM): taux de fin de mois}."""
    day, month = {"EUR": 1.0}, {}
    txt = get(URL_ECB_D, timeout=120)
    if txt:
        for x in csv.DictReader(io.StringIO(txt)):
            if x.get("OBS_VALUE"):
                c = x["CURRENCY"]
                if c not in day or x["TIME_PERIOD"] > day.get("_" + c, ""):
                    day[c], day["_" + c] = float(x["OBS_VALUE"]), x["TIME_PERIOD"]
    txt = get(URL_ECB_M.format(y=date.today().year - YEARS - 1), timeout=120)
    if txt:
        for x in csv.DictReader(io.StringIO(txt)):
            if x.get("OBS_VALUE"):
                month[(x["CURRENCY"], x["TIME_PERIOD"][:7])] = float(x["OBS_VALUE"])
    day = {k: v for k, v in day.items() if not k.startswith("_")}
    if "USD" not in day:
        sys.exit("Taux BCE introuvables : arrêt (aucune conversion possible).")
    log(f"BCE : {len(day)} devises ; EUR/USD {day['USD']}")
    return day, month


def conv(x, frm, to, rates):
    if x is None or frm is None or to is None:
        return None
    if frm == to:
        return x
    if frm not in rates or to not in rates:
        return None
    return x / rates[frm] * rates[to]


# ---------------------------------------------------------------- 6. devise de cotation et industrie (Yahoo)
def yahoo_meta(mp, tickers, need_industry):
    """Devise de cotation (fast_info) et industrie Yahoo, gardées dans eu_map.json."""
    import yfinance as yf
    by_tk = {v["tk"]: v for v in mp.values() if v.get("tk")}
    n = 0
    for tk in tickers:
        m = by_tk.get(tk)
        if not m or (m.get("pcur") and (m.get("ind") is not None or tk not in need_industry)):
            continue
        if n >= INFO_BUDGET:
            break
        n += 1
        try:
            t = yf.Ticker(tk)
            if not m.get("pcur"):
                fi = t.fast_info
                m["pcur"] = getattr(fi, "currency", None) or fi["currency"]
            if tk in need_industry and m.get("ind") is None:
                info = t.info or {}
                m["ind"] = info.get("industry") or ""
        except Exception as e:  # noqa: BLE001
            log(f"{tk} : fiche Yahoo illisible ({str(e)[:80]})")
        time.sleep(0.2)
    log(f"Fiches Yahoo lues : {n}")


def price_cur(tk, mp_tk):
    c = (mp_tk or {}).get("pcur")
    if not c:
        c = SUFFIX_CUR.get("." + tk.rsplit(".", 1)[1]) if "." in tk else None
    return c


def to_major(px, cur):
    """Cours en pence (GBp, GBX) ou en centimes -> unité principale."""
    if cur in ("GBp", "GBX", "GBx"):
        return px / 100, "GBP"
    if cur in ("ZAc", "ZAC"):
        return px / 100, "ZAR"
    if cur == "ILA":
        return px / 100, "ILS"
    return px, cur


# ---------------------------------------------------------------- programme
def main():
    t0 = time.time()
    CACHE.mkdir(parents=True, exist_ok=True)
    classify, maillons, _ = US.classifier()
    cls = jload(DATA / "classification.json")
    yahoo_ind = cls.get("yahoo", {})
    ovr = (jload(DATA / "classification_overrides.json", {}) or {}).get("tickers", {})
    hand = {tk: v for tk, v in ovr.items() if v.get("main") and "." in tk and "." + tk.rsplit(".", 1)[1] not in HORS}
    rates, mrates = ecb()

    filings = list_filings()
    E = by_entity(filings)
    cov_cc = {}
    for e in E.values():
        cov_cc.setdefault(e["cc"], {"societes": 0})["societes"] += 1
    mp_path = DATA / "fundamentals" / "eu_map.json"
    mpj = jload(mp_path, {}) or {}
    mp = mpj.get("lei", {})
    mp = map_entities(E, hand, mp)
    mpj = {"updated": date.today().isoformat(),
           "note": ("Correspondance LEI -> symbole Yahoo des sociétés européennes déposant des rapports ESEF. how : main "
                    "(nom et pays du classement à la main de classification_overrides.json), yahoo (recherche Yahoo sur le "
                    "nom déposé, sim = ressemblance des noms), manuel (correction à la main, jamais écrasée : mettre "
                    "\"how\": \"manuel\" et le bon \"tk\", ou \"tk\": null pour écarter). pcur = devise de cotation, ind = "
                    "industrie Yahoo. Écrit par scripts/fundamentals_eu.py."),
           "lei": mp}

    def save_map():
        mp_path.write_text("{" + json.dumps({k: v for k, v in mpj.items() if k != "lei"}, ensure_ascii=False)[1:-1]
                           + ',"lei":{\n' + ",\n".join(json.dumps(k) + ":" + json.dumps(v, ensure_ascii=False)
                                                       for k, v in sorted(mp.items())) + "\n}}\n", encoding="utf-8")
    save_map()

    # téléchargement des rapports (cache), sociétés classées à la main d'abord
    leis = [lei for lei, m in mp.items() if m.get("tk") and lei in E]
    leis.sort(key=lambda l: (0 if mp[l]["how"] in ("main", "manuel") else 1, mp[l]["tk"]))
    if LIMIT:
        leis = leis[:LIMIT]
    picks = {lei: pick_filings(E[lei]["f"]) for lei in leis}
    # d'abord le dernier rapport de chaque société (deux exercices : assez pour entrer), puis les plus anciens
    jobs = [(lei, picks[lei][k]) for k in range(MAX_FILINGS) for lei in leis if k < len(picks[lei])]
    exs, n_dl, n_cached = {}, 0, 0
    deadline = time.time() + DL_BUDGET_MIN * 60
    pending = []
    for lei, a in jobs:
        key = (a.get("sha256") or a.get("fxo_id") or a["json_url"].replace("/", "_"))[:80]
        p = CACHE / "facts" / f"{key}.json"
        if p.exists():
            exs.setdefault(lei, []).append(jload(p))
            n_cached += 1
        else:
            pending.append((lei, a))
    log(f"Rapports à lire : {len(jobs)} ({n_cached} déjà en cache, {len(pending)} à télécharger)")
    with ThreadPoolExecutor(WORKERS) as pool:
        it = iter(pending)
        futs = {}
        for _ in range(WORKERS * 2):
            nxt = next(it, None)
            if nxt:
                futs[pool.submit(fetch_filing, nxt[1])] = nxt[0]
        while futs:
            for fu in as_completed(list(futs)):
                lei = futs.pop(fu)
                try:
                    _, ex = fu.result()
                    exs.setdefault(lei, []).append(ex)
                    n_dl += 1
                except Exception as e:  # noqa: BLE001
                    log(f"{lei} : {e}")
                if time.time() < deadline:
                    nxt = next(it, None)
                    if nxt:
                        futs[pool.submit(fetch_filing, nxt[1])] = nxt[0]
                break
    left = len(pending) - n_dl
    n_err = sum(1 for v in exs.values() for x in v if x and x.get("err"))
    log(f"Rapports illisibles ou non téléchargés : {n_err}")
    log(f"Téléchargés : {n_dl} ; reportés au prochain passage (temps écoulé) : {left} ({time.time() - t0:.0f} s)")

    comps = {}
    for lei in leis:
        try:
            c = company(lei, exs.get(lei, []))
        except Exception as e:  # noqa: BLE001
            log(f"{mp[lei]['tk']} : erreur de lecture ({e})")
            continue
        if c:
            comps[lei] = c
    log(f"Sociétés avec au moins {MIN_YEARS} exercices lisibles : {len(comps)}")

    tks = {mp[l]["tk"]: l for l in comps}
    px = US.yahoo_prices(tks)
    log(f"Cours trouvés : {len(px)} sur {len(tks)}")
    by_tk = {v["tk"]: v for v in mp.values() if v.get("tk")}
    # industrie Yahoo (quoteSummary) refusée depuis GitHub Actions le 2026-12-14 (« Invalid Crumb ») : désactivée par défaut
    need_ind = {tk for tk in tks if not (ovr.get(tk) or {}).get("maillon")} if os.environ.get("EU_INDUSTRY") else set()
    yahoo_meta(mp, [tk for tk in tks if tk in px], need_ind)
    save_map()

    # univers : capitalisation >= 300 M$ ; petites capitalisations : échanges suffisants
    keep, info, perimes, why_out = [], {}, [], {}
    for tk, lei in tks.items():
        c, p = comps[lei], px.get(tk)
        if not p:
            why_out[tk] = "cours Yahoo introuvable"
            continue
        fye = c["rows"][-1]["end"]
        if (date.today() - fye).days > MAX_AGE_DAYS:
            perimes.append([tk, fye.isoformat()])  # dernier rapport lu trop ancien : écarté, pas de ratio périmé
            why_out[tk] = (f"dernier rapport ESEF disponible : exercice clos le {fye.isoformat()} (plus récent absent de "
                           "filings.xbrl.org ou illisible) ; écartée pour ne pas publier de ratio périmé")
            continue
        pc = price_cur(tk, by_tk.get(tk))
        last, pcm = to_major(p["last"], pc)
        sh = c["so"]
        src = "en circulation"
        if c["sd"] and (sh is None or sh < 0.6 * c["sd"] or sh > 3 * c["sd"]):
            sh, src = c["sd"], "moyenne pondérée"
        if (ovr.get(tk) or {}).get("exclu"):
            why_out[tk] = "exclue à la main (fonds coté, action de préférence, société rachetée)"
            continue
        # contrôle d'échelle du nombre d'actions (actions publiées × 10, × 100, × 1 000 : vu sur Alm. Brand, GVS, Bioton,
        # Polar Capital). 1) résultat par action publié : s'il existe, il fait foi ; 2) sinon cours / fonds propres : on
        # divise par la puissance de 10 qui rend le ratio plausible
        px_rep0 = conv(last, pcm, c["cur"], rates)
        scale = 1
        if sh and c.get("si") and not 0.5 <= sh / c["si"] <= 2:
            for k_ in (10, 100, 1000, 10000):
                if 0.5 <= sh / c["si"] / k_ <= 2:
                    scale = k_
                    break
            if scale == 1:
                sh, src = c["si"], "résultat / BPA"
        elif sh and not c.get("si") and px_rep0 and c["fp"] and c["fp"] > 0 and px_rep0 * sh / c["fp"] > PB_MAX:
            pb = px_rep0 * sh / c["fp"]
            for k_ in (10, 100, 1000, 10000):
                if 0.3 <= pb / k_ <= 15:
                    scale = k_
                    break
        ca_l = c["rows"][-1]["ca"]
        if scale == 1 and sh and not c.get("si") and not (c["fp"] and c["fp"] > 0) and px_rep0 and ca_l and ca_l > 0 \
                and px_rep0 * sh / ca_l > 100:
            # ni BPA ni fonds propres : cours / chiffre d'affaires au-delà de 100 = erreur d'échelle probable (GVS)
            for k_ in (10, 100, 1000, 10000):
                if 0.2 <= px_rep0 * sh / ca_l / k_ <= 15:
                    scale = k_
                    break
        if scale > 1:
            for row in c["rows"]:
                if row["actd"] and 0.3 <= row["actd"] / sh <= 3:
                    row["actd"] /= scale
                a0 = row["actd0"]
                if a0[0] and 0.3 <= a0[0] / sh <= 3:
                    row["actd0"] = (a0[0] / scale, a0[1], a0[2])
            sh /= scale
            src += f" ÷ {scale} (échelle corrigée)"
        mc_usd = conv(last * sh, pcm, "USD", rates) if sh else None
        if not mc_usd or mc_usd < MIN_MCAP:
            why_out[tk] = ("nombre d'actions introuvable" if not sh else "devise sans taux BCE" if mc_usd is None
                           else f"capitalisation calculée {mc_usd / 1e6:.0f} M$ < 300 M$")
            continue
        adv = conv(to_major(p["adv"], pc)[0], pcm, "USD", rates) if p.get("adv") else None
        if mc_usd < REF_MCAP and (adv or 0) < MIN_ADV_SMALL:
            why_out[tk] = "petite capitalisation trop peu échangée (moins de 1 M$ par jour)"
            continue
        keep.append(tk)
        info[tk] = {"pc": pc, "pcm": pcm, "last": last, "sh": sh, "src": src, "mc_usd": mc_usd, "adv": adv, "scale": scale}
    US.yahoo_months(px, keep)
    log(f"Univers (capitalisation ≥ {MIN_MCAP / 1e6:.0f} M$) : {len(keep)} sociétés")

    rows, series, hists, flagged, a_classer = [], {}, {}, [], []
    for tk in keep:
        lei = tks[tk]
        c, p, k = comps[lei], px[tk], info[tk]
        cur = c["cur"]
        px_rep = conv(k["last"], k["pcm"], cur, rates)  # cours dans la devise des comptes
        if px_rep is None:
            log(f"{tk} : pas de taux BCE pour {k['pcm']} -> {cur}")
            continue
        sec, mai, themes = classify(tk)
        how = "main" if (ovr.get(tk) or {}).get("maillon") else None
        if not mai:
            ind = (by_tk.get(tk) or {}).get("ind")
            m2 = yahoo_ind.get(ind or "")
            if m2:
                sec, mai, themes = maillons[m2]["secteur"], m2, maillons[m2]["themes"]
                how = "yahoo"
        fin = bool(maillons[mai]["fin"]) if mai else c["fin_tags"]
        # on réutilise US.finish : comptes en « USD » fictifs = devise des comptes, cours converti
        c2 = dict(c, cur="USD", so=k["sh"], sd=None, cik=None)
        meta = {"tk": tk, "name": (ovr.get(tk) or {}).get("nom") or (by_tk.get(tk) or {}).get("name") or c.get("name_xbrl") or tk, "exch": tk.rsplit(".", 1)[1],
                "sic": 6000 if fin else None}
        months = {}
        for ym, v in (p.get("months") or {}).items():
            vv, pcm = to_major(v, k["pc"])
            r_from = 1.0 if pcm == "EUR" else mrates.get((pcm, ym))
            r_to = 1.0 if cur == "EUR" else mrates.get((cur, ym))
            if pcm == cur:
                months[ym] = vv
            elif r_from and r_to:
                months[ym] = vv / r_from * r_to  # taux BCE de fin de mois
        p2 = {"last": px_rep, "d": p["d"], "hi52": conv(to_major(p["hi52"], k["pc"])[0], k["pcm"], cur, rates),
              "months": months, "splits": p.get("splits", [])}
        classify_fixed = (lambda _tk, _sic=None, _s=sec, _m=mai, _t=themes: (_s, _m, _t))
        try:
            US._OVR = {}  # actions déjà choisies ici : pas de correction ADR
            r, s, h = US.finish(c2, meta, p2, classify_fixed)
        except Exception as e:  # noqa: BLE001
            log(f"{tk} : erreur de calcul ({e})")
            continue
        r.pop("cik", None)
        r.pop("sic", None)
        r["lei"] = lei
        r["cur"] = cur
        cc_ = mp[lei].get("cc") or ""
        r["pays"] = COUNTRIES[cc_][0] if cc_ in COUNTRIES else cc_
        r["fin"] = fin
        r["exch"] = tk.rsplit(".", 1)[1]
        r["ttm"] = None
        r["px"] = US.r1(k["last"], 2)
        r["px_cur"] = k["pcm"]
        r["act"] = k["src"]
        r["actions"] = US.r1(k["sh"] / 1e6, 2)
        mc_lc = px_rep * k["sh"]
        r["mc_lc"] = US.r1(mc_lc / 1e6, 0)
        r["mc"] = US.r1(conv(mc_lc, cur, "EUR", rates) / 1e6, 0)
        r["mc_usd"] = US.r1(k["mc_usd"] / 1e6, 0)
        for f_ in ("ca", "rn", "ve"):
            if r.get(f_) is not None:
                r[f_ + "_e"] = US.r1(conv(r[f_], cur, "EUR", rates), 0)
        r["classe"] = how
        r["n_rapports"] = c["n_rapports"]
        r["balises"] = {kk: max(v, key=v.get) for kk, v in c["tags"].items() if kk in ("ca", "ebit", "rn", "actd", "actb")}
        r["petite"] = k["mc_usd"] < REF_MCAP
        r["adv"] = US.r1(k["adv"] / 1e6, 2) if k.get("adv") else None
        r.pop("note", None)
        if r.get("hi52") is not None:
            r["hi52"] = US.r1(r["hi52"], 2)
        f = US.sanity(r)
        if r.get("pe") and r["pe"] > 500:
            f.append("PER > 500 : résultat quasi nul ou nombre d'actions à vérifier")
        if k.get("scale", 1) > 1:
            f.append(f"nombre d'actions publié à corriger (÷ {k['scale']}) : vérifier le rapport")
        if not fin and c.get("dette_src") in ("composantes", "passifs financiers"):
            f.append(f"dette lue par {c['dette_src']} : à vérifier")
            r["dette_src"] = c["dette_src"]
        if not c["tags"].get("ebit") and not fin:
            f.append("résultat d'exploitation introuvable")
        if f:
            r["alerte"] = f
            flagged.append([tk, f])
        if not mai:
            a_classer.append([tk, r["name"], r["pays"], (by_tk.get(tk) or {}).get("ind") or "", r["mc"]])
        rows.append(r)
        series[tk] = s
        hists[tk] = h
    rows.sort(key=lambda r: -(r["mc"] or 0))
    today = date.today().isoformat()
    note = ("Étage 1 Europe : ratios calculés par nous à partir des rapports annuels ESEF (filings.xbrl.org) et du dernier "
            "cours de clôture Yahoo (cours seulement), change BCE. Montants (ca, rn, ve, dette, tres, loyers, mc_lc) en "
            "millions de la devise des comptes (cur) ; mc, ca_e, rn_e, ve_e en millions d'euros ; mc_usd en millions de "
            "dollars. Dernier exercice publié (pas de douze mois glissants). Formules et balises : "
            "data/fundamentals_eu_meta.json. Un chiffre introuvable reste à null.")
    US.write_rows(DATA / "fundamentals" / "eu.json", {"updated": today, "note": note, "n": len(rows)}, rows)
    US.write_map(DATA / "fundamentals" / "eu_series.json",
                 {"updated": today, "note": "Séries annuelles (rapports ESEF), millions dans la devise des comptes ; pe et "
                  "ev_ebit = multiples à la clôture de chaque exercice (voir fundamentals_eu_meta.json)."}, series)

    # ---------- secteurs : Europe seule et ensemble (États-Unis + Europe)
    sectors_merge(rows, hists, maillons, today)

    # ---------- hors ESEF
    present = {r["tk"] for r in rows}
    mapped_tk = {v["tk"]: l for l, v in mp.items() if v.get("tk")}
    hors = []
    man_dir = DATA / "manuel"
    for tk, v in ovr.items():
        if not v.get("main") or "." not in tk:
            continue
        suf = "." + tk.rsplit(".", 1)[1]
        if suf in HORS:
            why = HORS[suf]
        elif tk in present:
            continue
        elif tk not in mapped_tk:
            why = "aucun dépôt ESEF relié à ce symbole (société absente de filings.xbrl.org ou nom trop différent)"
        elif mapped_tk[tk] not in comps:
            why = "dépôts trouvés mais comptes illisibles ou moins de 2 exercices (ou rapports pas encore téléchargés)"
        else:
            why = why_out.get(tk, "erreur de calcul (voir le journal)")
        files = sorted(x.name for x in (man_dir / tk).glob("*")) if (man_dir / tk).is_dir() else []
        hors.append({"tk": tk, "nom": v.get("nom"), "pays": v.get("pays"), "maillon": v.get("maillon"), "raison": why,
                     "manuel": files or None})
    (DATA / "hors_esef.json").write_text(
        "{" + json.dumps({"updated": today, "note": (
            "Sociétés européennes classées à la main sans ratios calculés à partir des rapports ESEF, et pourquoi. "
            "Pour en couvrir une à la main : déposer son rapport annuel au format xBRL-JSON (ou le paquet ESEF .zip) "
            "dans data/manuel/<SYMBOLE>/ ; le champ manuel liste ce qui y a été trouvé. Lecture automatique des dépôts "
            "manuels : pas encore écrite (aucun dépôt à ce jour).")}, ensure_ascii=False)[1:-1]
        + ',"rows":[\n' + ",\n".join(json.dumps({k: v for k, v in h.items() if v is not None}, ensure_ascii=False)
                                     for h in hors) + "\n]}\n", encoding="utf-8")

    # ---------- méta
    for r in rows:
        cov_cc.setdefault(next((cc for cc, (nm, _) in COUNTRIES.items() if nm == r["pays"]), "?"),
                          {"societes": 0}).setdefault("couvertes", 0)
        cc = next((cc for cc, (nm, _) in COUNTRIES.items() if nm == r["pays"]), "?")
        cov_cc[cc]["couvertes"] = cov_cc[cc].get("couvertes", 0) + 1
    for cc in cov_cc:
        cov_cc[cc]["reliees"] = sum(1 for v in mp.values() if v.get("tk") and v.get("cc") == cc)
    checks = {}
    for tk in ("SU.PA", "ASML.AS", "MC.PA", "NOVO-B.CO", "SIE.DE", "TTE.PA", "SAN.PA", "AZN.L", "SHEL.L"):
        s = series.get(tk)
        r = next((x for x in rows if x["tk"] == tk), None)
        if s and r:
            checks[tk] = {"exercices": s["y"][-3:], "ca": s["ca"][-3:], "rn": s["rn"][-3:], "actd": s["actd"][-3:],
                          "actions_mc": r.get("actions"), "cur": r["cur"], "balises": r.get("balises")}
    tag_use = {}
    for c in comps.values():
        for k, v in c["tags"].items():
            for t, n in v.items():
                tag_use.setdefault(k, {}).setdefault(t, 0)
                tag_use[k][t] += 1
    metaj = {"updated": today,
             "parametres": {"MIN_MCAP": MIN_MCAP, "REF_MCAP": REF_MCAP, "MIN_ADV_SMALL": MIN_ADV_SMALL, "MIN_YEARS": MIN_YEARS,
                            "DL_BUDGET_MIN": DL_BUDGET_MIN, "SEARCH_BUDGET": SEARCH_BUDGET, "STEP_YEARS": STEP_YEARS,
                            "MAX_FILINGS": MAX_FILINGS, "pays": {k: v[0] for k, v in COUNTRIES.items()}},
             "sources": {"comptes": f"{BASE}/api/filings (include=entity), fichiers xBRL-JSON de chaque dépôt",
                         "change": [URL_ECB_D, URL_ECB_M],
                         "cours": "Yahoo Finance via yfinance : clôtures quotidiennes sur un an et mensuelles, devise de "
                                  "cotation ; aucun ratio Yahoo"},
             "couverture": cov_cc, "reste_a_telecharger": left,
             "balises_duree": {k: [f"{a}:{b}" for a, b in v] for k, v in DUR.items()},
             "balises_bilan": {k: [f"{a}:{b}" for a, b in v] for k, v in INST.items()},
             "extensions": EXT, "balises_retenues": tag_use, "formules": FORMULES, "controle": checks,
             "diagnostic": {mp[l]["tk"]: c["diag"] for l, c in list(comps.items()) if c.get("diag")},
             "perimes": perimes,
             "a_classer": sorted(a_classer, key=lambda x: -(x[4] or 0)), "alertes": flagged, "journal": LOG}
    (DATA / "fundamentals_eu_meta.json").write_text(json.dumps(metaj, ensure_ascii=False, indent=1, default=str),
                                                    encoding="utf-8")
    log(f"Terminé : {len(rows)} sociétés européennes, {len(a_classer)} à classer, {len(flagged)} alertes, "
        f"{time.time() - t0:.0f} s")


def sectors_merge(eu_rows, eu_hists, maillons, today):
    """Ajoute à data/sectors.json : eu (Europe seule) et ensemble (États-Unis + Europe), mêmes calculs que us."""
    path = DATA / "sectors.json"
    S = jload(path, {}) or {}
    us = (jload(DATA / "fundamentals" / "us.json", {}) or {}).get("rows", [])
    us_ser = (jload(DATA / "fundamentals" / "us_series.json", {}) or {}).get("t", {})
    us_hists = {tk: list(zip(s.get("y", []), s.get("pe", []), s.get("ev_ebit", []))) for tk, s in us_ser.items()}

    def agg(rows, hists, unit_key):
        ref = [dict(r, mc=r.get(unit_key)) for r in rows if not r.get("petite")]
        out = {"secteurs": US.aggregate(ref, hists, "secteur"), "maillons": US.aggregate(ref, hists, "maillon")}
        for key, grp in (("secteur", out["secteurs"]), ("maillon", out["maillons"])):
            for r in rows:
                if r.get("petite") and r.get(key) in grp:
                    grp[r[key]]["n_petites"] = grp[r[key]].get("n_petites", 0) + 1
        for k, v in out["maillons"].items():
            v["nom"] = maillons[k]["nom"]
            v["secteur"] = maillons[k]["secteur"]
        return out

    S["eu"] = agg(eu_rows, eu_hists, "mc")
    S["eu"]["note"] = ("Europe seule (data/fundamentals/eu.json) : mêmes médianes que les États-Unis ; mc = capitalisation "
                       "totale en Md€ ; historique court (rapports ESEF depuis 2020-2021) et biaisé par les survivants.")
    S["ensemble"] = agg([dict(r, zone="us") for r in us] + [dict(r, mc=r.get("mc_usd")) for r in eu_rows],
                        dict(us_hists, **eu_hists), "mc")
    S["ensemble"]["note"] = "États-Unis + Europe ; mc = capitalisation totale en Md$ (Europe convertie au taux BCE du jour)."
    ecart = {}
    for k, e in S["eu"]["maillons"].items():
        u = (S.get("maillons") or {}).get(k)
        if u and e.get("pe") and u.get("pe") and e["n"] >= 3:
            ecart[k] = {"pe_eu": e["pe"], "pe_us": u["pe"], "ecart_pe": US.r1((e["pe"] / u["pe"] - 1) * 100),
                        "ev_eu": e.get("ev_ebit"), "ev_us": u.get("ev_ebit"),
                        "ecart_ev": US.r1((e["ev_ebit"] / u["ev_ebit"] - 1) * 100) if e.get("ev_ebit") and u.get("ev_ebit") else None,
                        "n_eu": e["n"], "n_us": u["n"]}
    S["ecart_eu_us"] = ecart
    S["note_eu"] = (f"Clés eu, ensemble et ecart_eu_us ajoutées le {today} par scripts/fundamentals_eu.py (secteurs et "
                    "maillons des États-Unis seuls : clés secteurs et maillons). ecart_pe = PER médian européen / PER "
                    "médian américain du maillon − 1, en %.")
    path.write_text(json.dumps(S, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()

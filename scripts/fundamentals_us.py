"""Étage 1 de la couverture : nos ratios pour toutes les sociétés cotées américaines, à partir des comptes XBRL de la SEC.

Aucun ratio n'est repris d'un agrégateur : chiffres des dépôts SEC (10-K, 10-Q, 20-F), cours de clôture Yahoo
(cours seulement), tout le reste calculé ici. Un chiffre introuvable reste à null.

Lit (téléchargés à chaque passage, hors du dépôt, dans SEC_CACHE) :
  - companyfacts.zip  : tous les faits XBRL de chaque déposant (SEC, fichier en masse, mis à jour chaque nuit)
  - submissions.zip   : identité de chaque déposant (code SIC, nom, exercice, formulaires déposés)
  - company_tickers_exchange.json : symbole et place de cotation
  data/classification.json + data/classification_overrides.json (secteur, maillon, thèmes)
Écrit :
  - data/fundamentals/us.json        : une ligne par société (ratios du moment)
  - data/fundamentals/us_series.json : séries annuelles sur 10 ans par société (comptes, PER et VE/EBIT historiques)
  - data/sectors.json                : par secteur et par maillon, médianes et historique sur 10 ans
  - data/fundamentals_meta.json      : balises retenues, formules, paramètres, journal du passage
L'en-tête User-Agent exigé par la SEC est lu dans la variable d'environnement SEC_USER_AGENT (secret GitHub) :
il ne doit jamais apparaître dans le code.
"""
import io
import json
import math
import os
import statistics
import sys
import time
import urllib.request
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------- paramètres (un seul endroit)
MIN_MCAP = 3e8           # univers : capitalisation minimale en dollars (petites capitalisations incluses depuis le 2026-12-10)
REF_MCAP = 2e9           # au-dessus : sociétés de référence (médianes des maillons) ; en dessous : « petite capitalisation »
MIN_ADV_SMALL = 1e6      # petite capitalisation : échanges quotidiens moyens minimaux sur 3 mois, en dollars (liquidité)
MIN_YEARS = 3            # univers : nombre minimal d'exercices annuels avec chiffre d'affaires ou résultat
YEARS = 10               # profondeur des séries et de l'historique sectoriel
EXCHANGES = {"NYSE", "Nasdaq", "CBOE"}
FORMS_ANNUAL = {"10-K", "10-K/A", "10-KT", "20-F", "20-F/A", "40-F", "40-F/A"}
FORMS_ALL = FORMS_ANNUAL | {"10-Q", "10-Q/A"}
FIN_SIC = (6000, 6499)   # banques et assurances : pas de valeur d'entreprise
TAX_DEFAULT, TAX_MIN, TAX_MAX = 0.21, 0.0, 0.35   # taux d'impôt du ROIC : effectif, borné ; 21 % si introuvable
PRICE_BATCH = 150        # symboles par requête de cours
URL_FACTS = "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip"
URL_SUBS = "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"
URL_TICKERS = "https://www.sec.gov/files/company_tickers_exchange.json"

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = Path(os.environ.get("SEC_CACHE", "/tmp/sec"))
LOG = []

# ---------------------------------------------------------------- balises XBRL, par ordre de préférence
# durée (compte de résultat, flux de trésorerie)
DUR = {
    "ca": [("us-gaap", "Revenues"), ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"),
           ("us-gaap", "RevenueFromContractWithCustomerIncludingAssessedTax"), ("us-gaap", "SalesRevenueNet"),
           ("us-gaap", "SalesRevenueGoodsNet"), ("us-gaap", "RevenuesNetOfInterestExpense"),
           ("us-gaap", "RevenuesNetOfInterestExpenseAfterProvisionForLosses"), ("ifrs-full", "Revenue"),
           ("ifrs-full", "RevenueFromContractsWithCustomers")],
    "mb": [("us-gaap", "GrossProfit"), ("ifrs-full", "GrossProfit")],
    "cogs": [("us-gaap", "CostOfRevenue"), ("us-gaap", "CostOfGoodsAndServicesSold"), ("us-gaap", "CostOfGoodsSold"),
             ("ifrs-full", "CostOfSales")],
    "ebit": [("us-gaap", "OperatingIncomeLoss"), ("ifrs-full", "ProfitLossFromOperatingActivities")],
    "rn": [("us-gaap", "NetIncomeLoss"), ("us-gaap", "NetIncomeLossAvailableToCommonStockholdersBasic"),
           ("us-gaap", "ProfitLoss"), ("ifrs-full", "ProfitLossAttributableToOwnersOfParent"), ("ifrs-full", "ProfitLoss")],
    "pretax": [("us-gaap", "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"),
               ("us-gaap", "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"),
               ("ifrs-full", "ProfitLossBeforeTax")],
    "tax": [("us-gaap", "IncomeTaxExpenseBenefit"), ("ifrs-full", "IncomeTaxExpenseContinuingOperations")],
    "da": [("us-gaap", "DepreciationDepletionAndAmortization"), ("us-gaap", "DepreciationAndAmortization"),
           ("us-gaap", "DepreciationAmortizationAndAccretionNet"), ("ifrs-full", "DepreciationAndAmortisationExpense"),
           ("ifrs-full", "DepreciationAmortisationAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss")],
    "dep": [("us-gaap", "Depreciation")],
    "amort": [("us-gaap", "AmortizationOfIntangibleAssets")],
    "cfo": [("us-gaap", "NetCashProvidedByUsedInOperatingActivities"),
            ("us-gaap", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"),
            ("ifrs-full", "CashFlowsFromUsedInOperatingActivities")],
    "capex": [("us-gaap", "PaymentsToAcquirePropertyPlantAndEquipment"), ("us-gaap", "PaymentsToAcquireProductiveAssets"),
              ("ifrs-full", "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities")],
    "div": [("us-gaap", "PaymentsOfDividendsCommonStock"), ("us-gaap", "PaymentsOfDividends"),
            ("ifrs-full", "DividendsPaidClassifiedAsFinancingActivities")],
    "rachats": [("us-gaap", "PaymentsForRepurchaseOfCommonStock"), ("ifrs-full", "PaymentsToAcquireOrRedeemEntitysShares")],
    "sbc": [("us-gaap", "ShareBasedCompensation"), ("us-gaap", "AllocatedShareBasedCompensationExpense"),
            ("ifrs-full", "AdjustmentsForSharebasedPayments")],
    "actd": [("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"),
             ("ifrs-full", "AdjustedWeightedAverageShares")],
}
# instant (bilan)
INST = {
    "cash": [("us-gaap", "CashAndCashEquivalentsAtCarryingValue"),
             ("us-gaap", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"), ("us-gaap", "Cash"),
             ("ifrs-full", "CashAndCashEquivalents")],
    "plac": [("us-gaap", "ShortTermInvestments"), ("us-gaap", "MarketableSecuritiesCurrent"),
             ("us-gaap", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"), ("ifrs-full", "CurrentInvestments")],
    "dlt_nc": [("us-gaap", "LongTermDebtNoncurrent"), ("us-gaap", "LongTermDebtAndCapitalLeaseObligations"),
               ("ifrs-full", "NoncurrentPortionOfNoncurrentBorrowings"), ("ifrs-full", "NoncurrentBorrowings")],
    "dlt_tot": [("us-gaap", "LongTermDebt"), ("us-gaap", "DebtLongtermAndShorttermCombinedAmount")],
    "dlt_c": [("us-gaap", "LongTermDebtCurrent"), ("us-gaap", "LongTermDebtAndCapitalLeaseObligationsCurrent"),
              ("ifrs-full", "CurrentPortionOfNoncurrentBorrowings")],
    "dct": [("us-gaap", "DebtCurrent"), ("ifrs-full", "CurrentBorrowings")],
    "dst": [("us-gaap", "ShortTermBorrowings"), ("us-gaap", "CommercialPaper")],
    "bor": [("ifrs-full", "Borrowings")],
    "loyers": [("us-gaap", "OperatingLeaseLiability")],
    "loyers_nc": [("us-gaap", "OperatingLeaseLiabilityNoncurrent")],
    "loyers_c": [("us-gaap", "OperatingLeaseLiabilityCurrent")],
    "fp": [("us-gaap", "StockholdersEquity"), ("us-gaap", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"),
           ("ifrs-full", "EquityAttributableToOwnersOfParent"), ("ifrs-full", "Equity")],
}
SHARES_OUT = [("dei", "EntityCommonStockSharesOutstanding"), ("us-gaap", "CommonStockSharesOutstanding")]

FORMULES = {
    "mc": "capitalisation = dernier cours de clôture × actions en circulation (dei:EntityCommonStockSharesOutstanding de la "
          "page de garde du dernier dépôt ; si absente, ou inférieure à 60 % des actions diluées moyennes du dernier "
          "trimestre — plusieurs catégories d'actions —, actions diluées moyennes du dernier trimestre)",
    "dette": "dette financière = dette courante (DebtCurrent, sinon part courante de la dette longue + emprunts court terme + "
             "billets de trésorerie) + dette longue non courante (sinon LongTermDebt − part courante) ; loyers (IFRS 16 / "
             "ASC 842) à part, non compris",
    "tres": "trésorerie = trésorerie et équivalents + placements court terme",
    "ve": "valeur d'entreprise = capitalisation + dette financière − trésorerie (sans les loyers)",
    "ebitda": "EBITDA = résultat d'exploitation + amortissements (DepreciationDepletionAndAmortization, sinon dépréciation + "
              "amortissement des incorporels)",
    "fcf": "cash-flow libre = flux de trésorerie d'exploitation − investissements corporels",
    "pe": "PER = capitalisation / résultat net part du groupe sur douze mois glissants (null si résultat ≤ 0)",
    "ev_ebit": "VE / résultat d'exploitation sur douze mois glissants (null si ≤ 0)",
    "ev_ebitda": "VE / EBITDA sur douze mois glissants (null si ≤ 0)",
    "fcf_y": "rendement du cash-flow libre = cash-flow libre douze mois / capitalisation, en %",
    "nd_ebitda": "dette nette / EBITDA = (dette − trésorerie) / EBITDA douze mois (négatif = trésorerie nette)",
    "mb/mop/mn": "marges brute, opérationnelle, nette = poste / chiffre d'affaires douze mois, en % ; marge brute = GrossProfit, "
                 "sinon chiffre d'affaires − coût des ventes",
    "roic": "ROIC = résultat d'exploitation × (1 − taux d'impôt effectif borné entre 0 et 35 %, 21 % si introuvable) / "
            "(fonds propres + dette − trésorerie) au dernier bilan, en %",
    "g1/g3/g5": "croissance annuelle composée du chiffre d'affaires sur 1, 3 et 5 exercices, en %",
    "mop_sd": "stabilité : écart-type de la marge opérationnelle annuelle sur 10 exercices au plus, en points",
    "dil": "dilution annuelle = croissance composée des actions diluées moyennes sur 3 exercices, en % (négatif = rachats nets)",
    "payout": "taux de distribution = dividendes versés / résultat net, douze mois, en %",
    "rend_act": "rendement actionnaire = (dividendes + rachats) douze mois / capitalisation, en %",
    "sbc": "rémunération en actions / chiffre d'affaires, douze mois, en %",
    "pb/roe": "financières (SIC 6000-6499) : cours / fonds propres = capitalisation / fonds propres ; rentabilité des fonds "
              "propres = résultat net douze mois / fonds propres au dernier bilan, en %",
    "ttm": "douze mois glissants = dernier exercice + cumul de l'exercice en cours (10-Q) − même cumul un an plus tôt ; "
           "à défaut, dernier exercice (20-F : pas de comptes trimestriels en XBRL)",
    "dd": "baisse depuis le plus haut de 52 semaines = dernier cours / plus haut des clôtures sur 52 semaines − 1, en %",
    "historique": "PER et VE/EBIT d'un exercice = capitalisation à la clôture du mois de fin d'exercice (cours Yahoo, ajusté "
                  "des divisions d'actions) × actions diluées moyennes publiées dans le 10-K de l'exercice (ramenées aux "
                  "divisions postérieures au dépôt) / résultat de l'exercice ; dette et trésorerie au bilan de clôture",
    "exercice": "un exercice est daté par l'année de sa clôture, sauf clôture de janvier à mars, datée de l'année précédente",
}


def log(msg):
    print(msg, flush=True)
    LOG.append(msg)


# ---------------------------------------------------------------- téléchargements
def ua():
    v = os.environ.get("SEC_USER_AGENT", "").strip()
    if not v:
        sys.exit("SEC_USER_AGENT manquant : créer le secret GitHub SEC_USER_AGENT (Settings → Secrets and variables → "
                 "Actions), valeur « Invest Outlook prénom.nom@exemple.com ». Arrêt.")
    return v


def download(url, dest, max_age_h=20):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and time.time() - dest.stat().st_mtime < max_age_h * 3600:
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": ua(), "Accept-Encoding": "identity"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=600) as r, open(str(dest) + ".part", "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
            os.replace(str(dest) + ".part", dest)
            log(f"Téléchargé {url.rsplit('/', 1)[-1]} ({dest.stat().st_size / 1e6:.0f} Mo)")
            return dest
        except Exception as e:  # noqa: BLE001
            log(f"Échec {url} ({e}), nouvel essai")
            time.sleep(10 * (attempt + 1))
    sys.exit(f"Impossible de télécharger {url}")


# ---------------------------------------------------------------- lecture des faits
def d(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def fy_label(end):
    return end.year if end.month > 3 else end.year - 1


def entries(facts, tax, tag):
    node = facts.get(tax, {}).get(tag)
    if not node:
        return []
    units = node.get("units", {})
    if tag in ("WeightedAverageNumberOfDilutedSharesOutstanding", "AdjustedWeightedAverageShares",
               "EntityCommonStockSharesOutstanding", "CommonStockSharesOutstanding"):
        u = units.get("shares", [])
        return [(e, "shares") for e in u]
    # monnaie : USD en priorité, sinon la seule monnaie présente
    if "USD" in units:
        return [(e, "USD") for e in units["USD"]]
    money = [k for k in units if len(k) == 3 and k.isupper()]
    if len(money) == 1:
        return [(e, money[0]) for e in units[money[0]]]
    return []


def annual_dur(facts, concept, cur_pref=None):
    """{date de clôture: (valeur, balise, déposé le)} pour les exercices (durée 330 à 380 jours, formulaire annuel).
    Pour chaque exercice, la valeur du dépôt le plus récent (chiffres retraités), balise de premier rang disponible."""
    out, cur = {}, None
    for tax, tag in DUR[concept]:
        for e, unit in entries(facts, tax, tag):
            if "start" not in e or e.get("form") not in FORMS_ANNUAL:
                continue
            s, en = d(e["start"]), d(e["end"])
            if not 330 <= (en - s).days <= 380:
                continue
            if unit != "shares":
                if cur_pref and unit != cur_pref:
                    continue
                cur = cur or unit
                if unit != cur:
                    continue
            k = en
            if k in out and out[k][1] != tag:
                continue  # une balise de rang supérieur a déjà donné cet exercice
            if k not in out or e["filed"] > out[k][2]:
                out[k] = (e["val"], tag, e["filed"])
    return out, cur


def annual_first(facts, concept):
    """Comme annual_dur mais garde la valeur du PREMIER dépôt (actions : base d'origine, avant divisions ultérieures)."""
    out = {}
    for tax, tag in DUR[concept]:
        for e, _ in entries(facts, tax, tag):
            if "start" not in e or e.get("form") not in FORMS_ANNUAL:
                continue
            s, en = d(e["start"]), d(e["end"])
            if not 330 <= (en - s).days <= 380:
                continue
            if en in out and out[en][1] != tag:
                continue
            if en not in out or e["filed"] < out[en][2]:
                out[en] = (e["val"], tag, e["filed"])
    return out


def ttm(facts, concept, cur):
    """Douze mois glissants : dernier exercice + cumul en cours − même cumul un an plus tôt. Renvoie (valeur, fin, balise)."""
    best = None
    for rank, (tax, tag) in enumerate(DUR[concept]):
        ann, ytd = {}, []
        for e, unit in entries(facts, tax, tag):
            if "start" not in e or e.get("form") not in FORMS_ALL or (unit != "shares" and unit != cur):
                continue
            s, en = d(e["start"]), d(e["end"])
            n = (en - s).days
            if 330 <= n <= 380 and e["form"] in FORMS_ANNUAL:
                if en not in ann or e["filed"] > ann[en][1]:
                    ann[en] = (e["val"], e["filed"])
            elif 80 <= n < 330:
                ytd.append((s, en, n, e["val"], e["filed"]))
        if not ann:
            continue
        ea = max(ann)
        val, end = ann[ea][0], ea
        cands = [y for y in ytd if y[1] > ea and abs((y[0] - ea).days - 1) <= 10]
        if cands:
            s, en, n, v, _ = max(cands, key=lambda y: (y[1], y[4]))
            prior = [y for y in ytd if abs((en - y[1]).days - 365) <= 10 and abs(y[2] - n) <= 10]
            if prior:
                pv = max(prior, key=lambda y: y[4])[3]
                val, end = ann[ea][0] + v - pv, en
        if best is None or end > best[1]:
            best = (val, end, tag)
    return best or (None, None, None)


def ttm_shares(facts):
    """Actions diluées moyennes du dernier trimestre (durée 80 à 100 jours), sinon du dernier exercice."""
    q = []
    for tax, tag in DUR["actd"]:
        for e, _ in entries(facts, tax, tag):
            if "start" not in e or e.get("form") not in FORMS_ALL:
                continue
            n = (d(e["end"]) - d(e["start"])).days
            if 80 <= n <= 100 or 330 <= n <= 380:
                q.append((d(e["end"]), n < 330, e["filed"], e["val"]))
    if not q:
        return None
    return max(q)[3]


def instant(facts, concept, cur, at=None):
    """Valeur de bilan : à la date `at` si donnée, sinon la plus récente. Renvoie (valeur, date, balise)."""
    for tax, tag in INST[concept]:
        best = None
        for e, unit in entries(facts, tax, tag):
            if "start" in e or e.get("form") not in FORMS_ALL or unit != cur:
                continue
            en = d(e["end"])
            if at and en != at:
                continue
            if best is None or (en, e["filed"]) > (best[1], best[3]):
                best = (e["val"], en, tag, e["filed"])
        if best:
            return best[0], best[1], best[2]
    return None, None, None


def shares_out(facts):
    """Actions en circulation de la page de garde du dernier dépôt (somme des lignes de même date et même dépôt)."""
    for tax, tag in SHARES_OUT:
        rows = [e for e, _ in entries(facts, tax, tag) if e.get("form") in FORMS_ALL]
        if not rows:
            continue
        last = max(rows, key=lambda e: (e["end"], e["filed"]))
        same = {}
        for e in rows:
            if e["end"] == last["end"] and e["accn"] == last["accn"]:
                same[e.get("frame") or e["val"]] = e["val"]
        return sum(same.values()), d(last["end"])
    return None, None


def debt_at(facts, cur, at=None):
    dct, _, t1 = instant(facts, "dct", cur, at)
    dlc, _, _ = instant(facts, "dlt_c", cur, at)
    dst, _, _ = instant(facts, "dst", cur, at)
    dnc, _, t2 = instant(facts, "dlt_nc", cur, at)
    dtot, _, _ = instant(facts, "dlt_tot", cur, at)
    bor, _, _ = instant(facts, "bor", cur, at)
    short = dct if dct is not None else ((dlc or 0) + (dst or 0) if (dlc is not None or dst is not None) else None)
    if dnc is not None:
        longp = dnc
    elif dtot is not None:
        longp = dtot - (dlc or 0)
    else:
        longp = None
    if short is None and longp is None:
        return bor  # IFRS : emprunts totaux
    return (short or 0) + (longp or 0)


def cash_at(facts, cur, at=None):
    c, _, _ = instant(facts, "cash", cur, at)
    p, _, _ = instant(facts, "plac", cur, at)
    if c is None and p is None:
        return None
    return (c or 0) + (p or 0)


# ---------------------------------------------------------------- calculs
def r1(x, n=1):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else round(x, n)


def div(a, b, pos=True):
    if a is None or b is None or b == 0 or (pos and b < 0):
        return None
    return a / b


def cagr(a, b, n):
    if a is None or b is None or a <= 0 or b <= 0 or n <= 0:
        return None
    return ((b / a) ** (1 / n) - 1) * 100


def company(cik, meta, facts):
    """Toutes les mesures d'une société. Renvoie None si les comptes sont insuffisants."""
    ca_a, cur = annual_dur(facts, "ca")
    rn_a, cur2 = annual_dur(facts, "rn", cur)
    cur = cur or cur2
    if not cur:
        return None
    ends = sorted(set(ca_a) | set(rn_a))
    if len(ends) < MIN_YEARS:
        return None
    ends = ends[-(YEARS + 1):]
    A = {k: annual_dur(facts, k, cur)[0] for k in DUR if k not in ("ca", "rn", "actd")}
    A["ca"], A["rn"] = ca_a, rn_a
    A["actd"] = annual_dur(facts, "actd")[0]
    act_first = annual_first(facts, "actd")

    def g(k, en):
        v = A[k].get(en)
        return v[0] if v else None

    rows = []
    for en in ends:
        ca, ebit, rn = g("ca", en), g("ebit", en), g("rn", en)
        mb = g("mb", en)
        if mb is None and ca is not None and g("cogs", en) is not None:
            mb = ca - g("cogs", en)
        da = g("da", en)
        if da is None and g("dep", en) is not None:
            da = g("dep", en) + (g("amort", en) or 0)
        cfo, capex = g("cfo", en), g("capex", en)
        fcf = cfo - capex if cfo is not None and capex is not None else None
        rows.append({"end": en, "y": fy_label(en), "ca": ca, "mb": mb, "ebit": ebit, "rn": rn, "da": da, "fcf": fcf,
                     "cfo": cfo, "div": g("div", en), "actd": g("actd", en),
                     "actd0": act_first.get(en, (None, None, None)), "dette": debt_at(facts, cur, en),
                     "tres": cash_at(facts, cur, en), "fp": instant(facts, "fp", cur, en)[0]})
    # douze mois glissants
    T = {}
    tags = {}
    for k in ("ca", "mb", "cogs", "ebit", "rn", "da", "dep", "amort", "cfo", "capex", "div", "rachats", "sbc", "tax", "pretax"):
        v, en, tag = ttm(facts, k, cur)
        T[k], tags[k] = v, tag
        if k == "ca":
            T["end"] = en
    if T["mb"] is None and T["ca"] is not None and T["cogs"] is not None:
        T["mb"] = T["ca"] - T["cogs"]
    if T["da"] is None and T["dep"] is not None:
        T["da"] = T["dep"] + (T["amort"] or 0)
    T["ebitda"] = T["ebit"] + T["da"] if T["ebit"] is not None and T["da"] is not None else None
    T["fcf"] = T["cfo"] - T["capex"] if T["cfo"] is not None and T["capex"] is not None else None
    dette = debt_at(facts, cur)
    tres = cash_at(facts, cur)
    fp, fp_d, _ = instant(facts, "fp", cur)
    loy, _, _ = instant(facts, "loyers", cur)
    if loy is None:
        a, _, _ = instant(facts, "loyers_nc", cur)
        b, _, _ = instant(facts, "loyers_c", cur)
        loy = (a or 0) + (b or 0) if (a is not None or b is not None) else None
    so, so_d = shares_out(facts)
    sd = ttm_shares(facts)
    return {"cik": cik, "cur": cur, "rows": rows, "T": T, "dette": dette, "tres": tres, "fp": fp, "fp_d": fp_d,
            "loyers": loy, "so": so, "so_d": so_d, "sd": sd, "tags": {k: v for k, v in tags.items() if v}}


def _ovr(tk):
    """Corrections à la main (data/classification_overrides.json) pour un symbole."""
    global _OVR
    try:
        _OVR
    except NameError:
        try:
            _OVR = json.loads((DATA / "classification_overrides.json").read_text(encoding="utf-8")).get("tickers", {})
        except (OSError, ValueError):
            _OVR = {}
    return _OVR.get(tk, {})


def shares_used(c, tk):
    """Actions retenues pour la capitalisation : page de garde, sinon nombre dilué quand la page de garde est
    incohérente (moins de 0,6 fois ou plus de 3 fois le nombre dilué). Si le nombre dilué dépasse 50 fois la page de garde,
    c'est lui qui est faux (erreur d'échelle vue sur Repay, Taboola, Shattuck le 2026-12-09) et la page de garde est gardée. actions_par_titre (ADR) et exclu viennent des corrections à la main."""
    o = _ovr(tk)
    if o.get("exclu"):
        return None, "exclu"
    sh, src = c["so"], "garde"
    sd = c["sd"]
    if sd and sh and sd > 50 * sh:
        pass  # nombre dilué faux d'un facteur 100 ou 1 000 (erreur d'échelle du dépôt) : la page de garde fait foi
    elif sd and (sh is None or sh < 0.6 * sd or sh > 3 * sd):
        sh, src = sd, "diluees"  # plusieurs classes d'actions (Meta, Mastercard) ou page de garde aberrante
    if sh and o.get("actions_par_titre"):
        sh, src = sh / o["actions_par_titre"], src + "/adr"
    return sh, src


def finish(c, meta, px, classify):
    """Ratios du moment à partir des comptes et du cours. px = {last, d, hi52, months: {AAAA-MM: clôture}, splits}."""
    T, rows, cur = c["T"], c["rows"], c["cur"]
    fin = FIN_SIC[0] <= (meta.get("sic") or 0) <= FIN_SIC[1]
    secteur, maillon, themes = classify(meta["tk"], meta.get("sic"))
    shares, shares_src = shares_used(c, meta["tk"])
    last = px.get("last") if px else None
    usd = cur == "USD"
    mc = last * shares if last and shares else None  # en dollars (cours en dollars)
    if meta.get("fpi") and not meta.get("adr"):
        mc = None  # 20-F : souvent des ADR, ratio ADR / action ordinaire inconnu -> pas de capitalisation
    out = {"tk": meta["tk"], "cik": c["cik"], "name": meta["name"], "exch": meta.get("exch"), "sic": meta.get("sic"),
           "secteur": secteur, "maillon": maillon, "themes": themes or None, "fin": fin, "cur": cur,
           "fye": rows[-1]["end"].isoformat(), "ttm": T["end"].isoformat() if T.get("end") else None,
           "px": r1(last, 2), "px_d": px.get("d") if px else None, "mc": r1(mc / 1e6, 0) if mc else None,
           "act": shares_src}
    M = 1e6
    if usd:
        ve = mc + (c["dette"] or 0) - (c["tres"] or 0) if mc and not fin else None
        out.update({
            "ca": r1(T["ca"] / M, 0) if T["ca"] is not None else None,
            "rn": r1(T["rn"] / M, 0) if T["rn"] is not None else None,
            "ve": r1(ve / M, 0) if ve else None,
            "dette": r1(c["dette"] / M, 0) if c["dette"] is not None else None,
            "tres": r1(c["tres"] / M, 0) if c["tres"] is not None else None,
            "loyers": r1(c["loyers"] / M, 0) if c["loyers"] is not None else None,
            "pe": r1(div(mc, T["rn"])) if mc and T["rn"] and T["rn"] > 0 else None,
            "ev_ebit": None if fin else r1(div(ve, T["ebit"])) if ve and T["ebit"] and T["ebit"] > 0 else None,
            "ev_ebitda": None if fin else r1(div(ve, T["ebitda"])) if ve and T["ebitda"] and T["ebitda"] > 0 else None,
            "fcf_y": None if fin else r1(div(T["fcf"], mc) * 100) if mc and T["fcf"] is not None else None,
            "rend_act": r1(((T["div"] or 0) + (T["rachats"] or 0)) / mc * 100) if mc and (T["div"] or T["rachats"]) else None,
            "pb": r1(div(mc, c["fp"])) if fin and mc and c["fp"] else None,
        })
    else:
        out["note"] = (f"Comptes en {cur} : ratios de valorisation non calculés (cours en dollars, ratio des ADR inconnu) ; "
                       "marges, croissance et rentabilité valables")
    nd = (c["dette"] or 0) - (c["tres"] or 0) if (c["dette"] is not None or c["tres"] is not None) else None
    out["nd_ebitda"] = None if fin else r1(nd / T["ebitda"]) if nd is not None and T["ebitda"] and T["ebitda"] > 0 else None
    ca = T["ca"]
    out["mb"] = r1(div(T["mb"], ca) * 100) if ca and T["mb"] is not None and ca > 0 else None
    out["mop"] = r1(div(T["ebit"], ca) * 100) if ca and T["ebit"] is not None and ca > 0 else None
    out["mn"] = r1(div(T["rn"], ca) * 100) if ca and T["rn"] is not None and ca > 0 else None
    out["sbc"] = r1(T["sbc"] / ca * 100) if ca and ca > 0 and T["sbc"] is not None else None
    out["payout"] = r1(T["div"] / T["rn"] * 100) if T["div"] is not None and T["rn"] and T["rn"] > 0 else None
    if fin:
        out["roe"] = r1(T["rn"] / c["fp"] * 100) if T["rn"] is not None and c["fp"] and c["fp"] > 0 else None
    else:
        rate = TAX_DEFAULT
        if T["tax"] is not None and T["pretax"] and T["pretax"] > 0:
            rate = min(max(T["tax"] / T["pretax"], TAX_MIN), TAX_MAX)
        cap = (c["fp"] or 0) + (c["dette"] or 0) - (c["tres"] or 0) if c["fp"] is not None else None
        out["roic"] = r1(T["ebit"] * (1 - rate) / cap * 100) if T["ebit"] is not None and cap and cap > 0 else None
    cas = [r["ca"] for r in rows]
    n = len(cas)
    out["g1"] = r1(cagr(cas[-2], cas[-1], 1)) if n >= 2 else None
    out["g3"] = r1(cagr(cas[-4], cas[-1], 3)) if n >= 4 else None
    out["g5"] = r1(cagr(cas[-6], cas[-1], 5)) if n >= 6 else None
    mops = [r["ebit"] / r["ca"] * 100 for r in rows[-YEARS:] if r["ebit"] is not None and r["ca"] and r["ca"] > 0]
    out["mop_sd"] = r1(statistics.pstdev(mops)) if len(mops) >= 3 else None
    out["mop_moy"] = r1(statistics.mean(mops)) if len(mops) >= 3 else None
    acts = [r["actd"] for r in rows]
    out["dil"] = r1(cagr(acts[-4], acts[-1], 3)) if n >= 4 else None
    out["n_ans"] = n
    flags = []
    if not fin and c["dette"] is None:
        flags.append("dette introuvable : balise à vérifier")
    if not fin and nd is not None and nd < 0 and c["dette"] and T["ebitda"] and c["dette"] > 3 * T["ebitda"]:
        flags.append("trésorerie nette alors que dette > 3 fois l'EBITDA : balise trésorerie à vérifier")
    out["_flags"] = flags
    if px and px.get("hi52") and last:
        out["hi52"] = r1(px["hi52"], 2)
        out["dd"] = r1((last / px["hi52"] - 1) * 100)
    # historique annuel : PER et VE/EBIT à la clôture de chaque exercice
    hist = []
    for r in rows:
        pe_h = ev_h = None
        if usd and px and px.get("months"):
            p = px["months"].get(r["end"].strftime("%Y-%m"))
            act0 = r["actd0"]
            if p and act0[0]:
                filed = d(act0[2])
                fac = 1.0
                for sd_, ratio in px.get("splits", []):
                    if d(sd_) > max(filed, r["end"]) and ratio:
                        fac *= ratio
                mch = p * act0[0] * fac
                if r["rn"] and r["rn"] > 0:
                    pe_h = mch / r["rn"]
                if not fin and r["ebit"] and r["ebit"] > 0:
                    ev_h = (mch + (r["dette"] or 0) - (r["tres"] or 0)) / r["ebit"]
        hist.append((r["y"], pe_h, ev_h))
    pes = [h[1] for h in hist[:-1] if h[1]]
    out["pe_med10"] = r1(statistics.median(pes)) if len(pes) >= 3 else None
    evs = [h[2] for h in hist[:-1] if h[2]]
    out["ev_ebit_med10"] = r1(statistics.median(evs)) if len(evs) >= 3 else None
    series = {"y": [r["y"] for r in rows], "fin": [r["end"].isoformat() for r in rows],
              "ca": [r1(r["ca"] / M, 0) if r["ca"] is not None else None for r in rows],
              "mb": [r1(r["mb"] / M, 0) if r["mb"] is not None else None for r in rows],
              "ebit": [r1(r["ebit"] / M, 0) if r["ebit"] is not None else None for r in rows],
              "rn": [r1(r["rn"] / M, 0) if r["rn"] is not None else None for r in rows],
              "fcf": [r1(r["fcf"] / M, 0) if r["fcf"] is not None else None for r in rows],
              "actd": [r1(r["actd"] / M, 1) if r["actd"] is not None else None for r in rows],
              "pe": [r1(h[1]) for h in hist], "ev_ebit": [r1(h[2]) for h in hist]}
    return out, series, hist


# ---------------------------------------------------------------- cours (Yahoo : clôtures seulement)
def yahoo_prices(tickers):
    """Dernière clôture et plus haut des clôtures sur 52 semaines."""
    import yfinance as yf
    out = {}
    tks = list(tickers)
    for i in range(0, len(tks), PRICE_BATCH):
        batch = tks[i:i + PRICE_BATCH]
        for attempt in range(3):
            try:
                df = yf.download(batch, period="1y", interval="1d", auto_adjust=False, actions=False,
                                 progress=False, threads=True, group_by="column")
                break
            except Exception as e:  # noqa: BLE001
                log(f"Cours : échec du lot {i} ({e})")
                time.sleep(20)
                df = None
        if df is None or df.empty:
            continue
        close = df["Close"]
        vol = df["Volume"] if "Volume" in df else None
        for tk in batch:
            if tk not in close:
                continue
            s = close[tk].dropna()
            if s.empty:
                continue
            adv = None
            if vol is not None and tk in vol:
                dv = (close[tk] * vol[tk]).dropna().tail(63)
                adv = float(dv.mean()) if not dv.empty else None
            out[tk] = {"last": float(s.iloc[-1]), "d": s.index[-1].date().isoformat(), "hi52": float(s.max()), "adv": adv}
        time.sleep(1)
    return out


def yahoo_months(out, tickers):
    """Ajoute à `out` les clôtures mensuelles sur YEARS+1 ans et les divisions d'actions."""
    import yfinance as yf
    mf = [t for t in tickers if t in out]
    start = f"{date.today().year - YEARS - 1}-01-01"
    for i in range(0, len(mf), PRICE_BATCH):
        batch = mf[i:i + PRICE_BATCH]
        df = None
        for attempt in range(3):
            try:
                df = yf.download(batch, start=start, interval="1mo", auto_adjust=False, actions=True,
                                 progress=False, threads=True, group_by="column")
                break
            except Exception as e:  # noqa: BLE001
                log(f"Historique : échec du lot {i} ({e})")
                time.sleep(20)
        if df is None or df.empty:
            continue
        close = df["Close"]
        spl = df["Stock Splits"] if "Stock Splits" in df.columns.get_level_values(0) else None
        for tk in batch:
            if tk not in close:
                continue
            s = close[tk].dropna()
            out[tk]["months"] = {ix.strftime("%Y-%m"): float(v) for ix, v in s.items()}
            if spl is not None and tk in spl:
                sp = spl[tk].dropna()
                out[tk]["splits"] = [(ix.date().isoformat(), float(v)) for ix, v in sp.items() if v and v != 1]
        time.sleep(1)
    return out


# ---------------------------------------------------------------- classement
def classifier():
    c = json.loads((DATA / "classification.json").read_text(encoding="utf-8"))
    try:
        o = json.loads((DATA / "classification_overrides.json").read_text(encoding="utf-8")).get("tickers", {})
    except (OSError, ValueError):
        o = {}
    maillons = {m["id"]: m for m in c["maillons"]}

    def classify(tk, sic=None, industry=None):
        m = o.get(tk, {}).get("maillon")
        if not m and sic is not None:
            best = None
            for lo, hi, mm in c["sic"]:
                if lo <= sic <= hi and (best is None or hi - lo < best[0]):
                    best = (hi - lo, mm)
            m = best[1] if best else None
        if not m and industry:
            m = c["yahoo"].get(industry)
        if not m:
            return None, None, []
        themes = list(dict.fromkeys(maillons[m]["themes"] + o.get(tk, {}).get("themes", [])))
        return maillons[m]["secteur"], m, themes
    return classify, maillons, set(c.get("sic_exclus", []))


# ---------------------------------------------------------------- agrégats par secteur et maillon
RATIOS = ["pe", "ev_ebit", "ev_ebitda", "fcf_y", "nd_ebitda", "mb", "mop", "mn", "roic", "roe", "pb", "g1", "g3", "g5",
          "mop_sd", "dil", "payout", "sbc"]


def med(xs):
    xs = [x for x in xs if x is not None]
    return r1(statistics.median(xs)) if xs else None


def aggregate(rows, hists, key):
    groups = {}
    for r in rows:
        if r.get(key):
            groups.setdefault(r[key], []).append(r)
    out = {}
    this_year = date.today().year
    for g, rs in groups.items():
        o = {"n": len(rs), "mc": r1(sum(r["mc"] or 0 for r in rs) / 1e3, 0)}  # capitalisation totale en Md$
        for k in RATIOS:
            o[k] = med(r.get(k) for r in rs)
        h = {}
        for r in rs:
            for y, pe, ev in hists.get(r["tk"], []):
                if y < this_year - YEARS:
                    continue
                h.setdefault(y, ([], []))
                if pe and 0 < pe < 500:
                    h[y][0].append(pe)
                if ev and 0 < ev < 500:
                    h[y][1].append(ev)
        o["hist"] = [[y, med(h[y][0]), len(h[y][0]), med(h[y][1]), len(h[y][1])] for y in sorted(h)]
        past_pe = [x[1] for x in o["hist"] if x[1] is not None and x[2] >= 3 and x[0] < this_year - 1]
        past_ev = [x[3] for x in o["hist"] if x[3] is not None and x[4] >= 3 and x[0] < this_year - 1]
        o["pe_hist"] = med(past_pe)
        o["ev_ebit_hist"] = med(past_ev)
        o["prime_pe"] = r1((o["pe"] / o["pe_hist"] - 1) * 100) if o["pe"] and o["pe_hist"] else None
        o["prime_ev"] = r1((o["ev_ebit"] / o["ev_ebit_hist"] - 1) * 100) if o["ev_ebit"] and o["ev_ebit_hist"] else None
        out[g] = o
    return out


# ---------------------------------------------------------------- contrôles
CHECK = ["AAPL", "MSFT", "JNJ", "XOM", "JPM"]


def sanity(r):
    flags = r.pop("_flags", [])
    soft = r.get("maillon") in ("logiciels", "internet", "biotech", "pharma", "services-info", "paiements")
    if r.get("mb") is not None and r["mb"] > 90 and not soft:
        flags.append("marge brute > 90 % hors logiciel")
    if r.get("mb") is not None and (r["mb"] < -50 or r["mb"] > 100):
        flags.append("marge brute impossible")
    if r.get("mop") is not None and r["mop"] > 80:
        flags.append("marge opérationnelle > 80 %")
    if r.get("pe") is not None and r["pe"] < 2:
        flags.append("PER < 2")
    if r.get("roic") is not None and r["roic"] > 150:
        flags.append("ROIC > 150 %")
    return flags


# ---------------------------------------------------------------- programme
def main():
    t0 = time.time()
    classify, maillons, sic_excl = classifier()
    tick = json.loads(download(URL_TICKERS, CACHE / "tickers.json").read_text())
    fields = tick["fields"]
    by_cik = {}
    for row in tick["data"]:
        x = dict(zip(fields, row))
        if x.get("exchange") in EXCHANGES and x.get("ticker"):
            by_cik.setdefault(int(x["cik"]), x)  # premier symbole listé = symbole principal
    log(f"{len(by_cik)} déposants cotés sur {', '.join(sorted(EXCHANGES))}")

    subs = zipfile.ZipFile(download(URL_SUBS, CACHE / "submissions.zip"))
    names = set(subs.namelist())
    meta = {}
    for cik, x in by_cik.items():
        fn = f"CIK{cik:010d}.json"
        if fn not in names:
            continue
        s = json.loads(subs.read(fn))
        forms = set(s.get("filings", {}).get("recent", {}).get("form", []))
        if not forms & FORMS_ALL:
            continue
        try:
            sic = int(s.get("sic") or 0) or None
        except ValueError:
            sic = None
        if sic in sic_excl:
            continue
        meta[cik] = {"tk": x["ticker"].upper().replace(".", "-"), "name": s.get("name") or x["name"],
                     "exch": x["exchange"], "sic": sic, "sic_desc": s.get("sicDescription"),
                     "fye": s.get("fiscalYearEnd"),
                     "fpi": bool(forms & {"20-F", "20-F/A"}) and not forms & {"10-K", "10-Q"}}
    subs.close()
    log(f"{len(meta)} déposants avec 10-K, 10-Q ou 20-F")

    facts_zip = zipfile.ZipFile(download(URL_FACTS, CACHE / "companyfacts.zip"))
    fnames = set(facts_zip.namelist())
    comps = {}
    tag_use = {}
    for cik, m in meta.items():
        fn = f"CIK{cik:010d}.json"
        if fn not in fnames:
            continue
        try:
            facts = json.loads(facts_zip.read(fn)).get("facts", {})
            c = company(cik, m, facts)
        except Exception as e:  # noqa: BLE001
            log(f"{m['tk']} : erreur de lecture ({e})")
            continue
        if c:
            comps[cik] = c
            for k, t in c["tags"].items():
                tag_use.setdefault(k, {}).setdefault(t, 0)
                tag_use[k][t] += 1
    facts_zip.close()
    log(f"{len(comps)} sociétés avec au moins {MIN_YEARS} exercices ({time.time() - t0:.0f} s)")

    # cours : d'abord la dernière clôture de tous, puis l'historique mensuel des seules sociétés de l'univers
    tks = {meta[c]["tk"]: c for c in comps}
    px = yahoo_prices(tks)
    log(f"Cours trouvés : {len(px)} sur {len(tks)}")
    keep = []
    for tk, cik in tks.items():
        c, p = comps[cik], px.get(tk)
        if not p:
            continue
        sh, _ = shares_used(c, tk)
        if meta[cik].get("fpi"):
            continue
        if sh and p["last"] * sh >= MIN_MCAP:
            if p["last"] * sh < REF_MCAP and (p.get("adv") or 0) < MIN_ADV_SMALL:
                continue  # petite capitalisation trop peu échangée
            keep.append(tk)
    yahoo_months(px, keep)
    log(f"Univers (capitalisation ≥ {MIN_MCAP / 1e6:.0f} M$) : {len(keep)} sociétés")

    rows, series, hists, flagged = [], {}, {}, []
    for tk in keep:
        cik = tks[tk]
        try:
            r, s, h = finish(comps[cik], meta[cik], px.get(tk), classify)
        except Exception as e:  # noqa: BLE001
            log(f"{tk} : erreur de calcul ({e})")
            continue
        if r["mc"] is None or r["mc"] * 1e6 < MIN_MCAP:
            continue
        r["petite"] = r["mc"] * 1e6 < REF_MCAP
        p = px.get(tk) or {}
        r["adv"] = r1(p["adv"] / 1e6, 2) if p.get("adv") else None  # échanges quotidiens moyens, M$
        f = sanity(r)
        if f:
            r["alerte"] = f
            flagged.append([tk, f])
        rows.append(r)
        series[tk] = s
        hists[tk] = h
    rows.sort(key=lambda r: -(r["mc"] or 0))
    today = date.today().isoformat()
    (DATA / "fundamentals").mkdir(exist_ok=True)
    note = ("Étage 1 : ratios calculés par nous à partir des comptes XBRL de la SEC (10-K, 10-Q, 20-F) et du dernier cours "
            "de clôture Yahoo (cours seulement). Montants en millions de dollars ; ratios en fois ; marges, croissances, "
            "rendements en %. Formules et balises : data/fundamentals_meta.json. Un chiffre introuvable reste à null.")
    write_rows(DATA / "fundamentals" / "us.json", {"updated": today, "note": note, "n": len(rows)}, rows)
    write_map(DATA / "fundamentals" / "us_series.json",
              {"updated": today, "note": "Séries annuelles (10 exercices au plus), millions dans la devise des comptes ; "
               "pe et ev_ebit = multiples à la clôture de chaque exercice (voir fundamentals_meta.json)."}, series)

    ref_rows = [r for r in rows if not r.get("petite")]  # médianes : sociétés de référence (≥ REF_MCAP)
    sectors = {"updated": today,
               "note": ("Médianes par secteur et par maillon des sociétés de référence de data/fundamentals/us.json (capitalisation ≥ 2 Md$ ; n_petites = petites capitalisations du groupe, hors médianes). hist = [année, "
                        "PER médian, nombre, VE/EBIT médian, nombre], calculés avec les résultats annuels et les cours de "
                        "clôture d'exercice des sociétés d'aujourd'hui (biais du survivant : les sociétés disparues "
                        "manquent). pe_hist / ev_ebit_hist = médiane des médianes annuelles passées ; prime_pe / prime_ev = "
                        "écart du niveau actuel à cet historique, en %. mc = capitalisation totale en Md$."),
               "secteurs": aggregate(ref_rows, hists, "secteur"), "maillons": aggregate(ref_rows, hists, "maillon")}
    for key, grp in (("secteur", sectors["secteurs"]), ("maillon", sectors["maillons"])):
        for r in rows:
            if r.get("petite") and r.get(key) in grp:
                grp[r[key]]["n_petites"] = grp[r[key]].get("n_petites", 0) + 1
    for k, v in sectors["maillons"].items():
        v["nom"] = maillons[k]["nom"]
        v["secteur"] = maillons[k]["secteur"]
    (DATA / "sectors.json").write_text(json.dumps(sectors, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    checks = {}
    for tk in CHECK:
        s = series.get(tk)
        r = next((x for x in rows if x["tk"] == tk), None)
        if s and r:
            checks[tk] = {"exercices": s["y"][-3:], "ca": s["ca"][-3:], "rn": s["rn"][-3:], "actd": s["actd"][-3:],
                          "balises": comps[tks[tk]]["tags"]}
    by_sector = {}
    for r in rows:
        by_sector[r["secteur"]] = by_sector.get(r["secteur"], 0) + 1
    metaj = {"updated": today, "parametres": {"MIN_MCAP": MIN_MCAP, "REF_MCAP": REF_MCAP, "MIN_ADV_SMALL": MIN_ADV_SMALL, "MIN_YEARS": MIN_YEARS, "YEARS": YEARS,
                                              "EXCHANGES": sorted(EXCHANGES), "FIN_SIC": FIN_SIC,
                                              "TAX": [TAX_DEFAULT, TAX_MIN, TAX_MAX]},
             "sources": {"comptes": [URL_FACTS, URL_SUBS, URL_TICKERS],
                         "cours": "Yahoo Finance via yfinance : clôtures quotidiennes sur un an et mensuelles sur "
                                  f"{YEARS + 1} ans, non ajustées des dividendes, ajustées des divisions d'actions ; "
                                  "aucun autre champ Yahoo n'est utilisé"},
             "balises_duree": {k: [f"{a}:{b}" for a, b in v] for k, v in DUR.items()},
             "balises_bilan": {k: [f"{a}:{b}" for a, b in v] for k, v in INST.items()},
             "balises_actions": [f"{a}:{b}" for a, b in SHARES_OUT],
             "balises_retenues": tag_use, "formules": FORMULES, "controle_5": checks,
             "alertes": flagged, "par_secteur": by_sector, "journal": LOG}
    (DATA / "fundamentals_meta.json").write_text(json.dumps(metaj, ensure_ascii=False, indent=1, default=str),
                                                 encoding="utf-8")
    log(f"Terminé : {len(rows)} sociétés, {len(flagged)} alertes, {time.time() - t0:.0f} s")


def write_rows(path, head, rows):
    body = ",\n".join(json.dumps({k: v for k, v in r.items() if v is not None}, ensure_ascii=False, separators=(",", ":"))
                      for r in rows)
    h = json.dumps(head, ensure_ascii=False)[1:-1]
    path.write_text("{" + h + ',"rows":[\n' + body + "\n]}\n", encoding="utf-8")


def write_map(path, head, m):
    body = ",\n".join(json.dumps(k) + ":" + json.dumps(v, separators=(",", ":")) for k, v in m.items())
    h = json.dumps(head, ensure_ascii=False)[1:-1]
    path.write_text("{" + h + ',"t":{\n' + body + "\n}}\n", encoding="utf-8")


if __name__ == "__main__":
    main()

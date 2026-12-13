from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle,
                                PageBreak, KeepTogether, NextPageTemplate)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping

for n, f in [("Inter", "Inter"), ("Inter-Bold", "Inter-Bold"), ("Inter-Italic", "Inter-Italic"),
             ("Inter-SemiBold", "Inter-SemiBold"), ("Disp", "InterDisplay-Bold")]:
    pdfmetrics.registerFont(TTFont(n, f"fonts/{f}.ttf"))
addMapping("Inter", 0, 0, "Inter"); addMapping("Inter", 1, 0, "Inter-Bold")
addMapping("Inter", 0, 1, "Inter-Italic"); addMapping("Inter", 1, 1, "Inter-Bold")

INK = colors.HexColor("#1d4f6e"); SAND = colors.HexColor("#ebe4d6"); CARD = colors.HexColor("#f6f1e7")
RULE = colors.HexColor("#dbd0bd"); TXT = colors.HexColor("#22211e"); MUTE = colors.HexColor("#6b675e")
UP = colors.HexColor("#17754f"); DOWN = colors.HexColor("#a53f1a")

S = {}
S["body"] = ParagraphStyle("body", fontName="Inter", fontSize=10, leading=14.4, textColor=TXT, spaceAfter=6)
S["small"] = ParagraphStyle("small", parent=S["body"], fontSize=8.3, leading=11.2, textColor=MUTE, spaceAfter=3)
S["cell"] = ParagraphStyle("cell", parent=S["body"], fontSize=8.3, leading=11, spaceAfter=0)
S["cellb"] = ParagraphStyle("cellb", parent=S["cell"], fontName="Inter-SemiBold")
S["cellh"] = ParagraphStyle("cellh", parent=S["cell"], fontName="Inter-SemiBold", textColor=colors.white)
S["h1"] = ParagraphStyle("h1", fontName="Disp", fontSize=19, leading=23, textColor=INK, spaceBefore=4, spaceAfter=8)
S["h2"] = ParagraphStyle("h2", fontName="Inter-SemiBold", fontSize=12.2, leading=16, textColor=INK, spaceBefore=10, spaceAfter=4)
S["kick"] = ParagraphStyle("kick", fontName="Inter-SemiBold", fontSize=8, leading=10, textColor=MUTE, spaceAfter=2)
S["bul"] = ParagraphStyle("bul", parent=S["body"], leftIndent=12, bulletIndent=2, spaceAfter=3)
S["cap"] = ParagraphStyle("cap", parent=S["small"], spaceBefore=2, spaceAfter=10)
S["box"] = ParagraphStyle("box", parent=S["body"], fontSize=9.6, leading=13.6, spaceAfter=4)

def P(t, s="body"): return Paragraph(t, S[s])
def B(items): return [Paragraph(i, S["bul"], bulletText="•") for i in items]
def H1(t, k=None):
    out = []
    if k: out.append(P(k.upper(), "kick"))
    out.append(P(t, "h1")); return out
def H2(t): return P(t, "h2")
def IMG(n, cap, w=170):
    from reportlab.lib.utils import ImageReader
    ir = ImageReader(f"img/{n}.png"); iw, ih = ir.getSize(); h = w * ih / iw
    return KeepTogether([Image(f"img/{n}.png", width=w * mm, height=h * mm), P(cap, "cap")])
def BOX(title, paras, col=INK, bg=CARD):
    inner = [P(f"<font name='Inter-SemiBold' color='{col.hexval().replace('0x', '#')}'>{title}</font>", "box")] + \
            [p if not isinstance(p, str) else P(p, "box") for p in paras]
    t = Table([[inner]], colWidths=[170 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, col),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return KeepTogether([t, Spacer(1, 8)])
def TBL(rows, widths, head=True, zebra=True):
    data = [[c if not isinstance(c, str) else P(c, "cellh" if (head and i == 0) else ("cellb" if j == 0 else "cell"))
             for j, c in enumerate(r)] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if head else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), .4, RULE),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if head: st.append(("BACKGROUND", (0, 0), (-1, 0), INK))
    if zebra:
        for i in range(1 if head else 0, len(rows)):
            if i % 2 == 0: st.append(("BACKGROUND", (0, i), (-1, i), CARD))
    t.setStyle(TableStyle(st)); return t

# ---------- pages
def cover(c, d):
    c.saveState(); W, H = A4
    c.setFillColor(SAND); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(INK); c.rect(0, H - 92 * mm, W, 92 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white); c.setFont("Inter-SemiBold", 10); c.drawString(20 * mm, H - 22 * mm, "INVEST OUTLOOK · DOSSIER THÉMATIQUE")
    c.setFont("Disp", 34); c.drawString(20 * mm, H - 48 * mm, "La tokenisation")
    c.setFont("Disp", 34); c.drawString(20 * mm, H - 62 * mm, "des actifs réels")
    c.setFont("Inter", 12); c.drawString(20 * mm, H - 76 * mm, "Histoire, technologie, marché, concurrence, risques — et comment s'y exposer")
    c.setFillColor(TXT); c.setFont("Inter-SemiBold", 11); c.drawString(20 * mm, H - 108 * mm, "Édition n° 1 — 13 décembre 2026")
    c.setFont("Inter", 9.5); c.setFillColor(MUTE)
    lines = ["Mise à jour prévue tous les deux mois (prochaine : mi-février 2027, après les résultats annuels).",
             "Chaque chiffre est daté et sourcé ; les estimations [E], hypothèses [H], opinions [O] et points à vérifier [V]",
             "sont signalés. Ce dossier n'est pas un conseil en investissement et ne donne aucun montant à investir.",
             "Cours : derniers relevés au 3-11 décembre 2026. Change de référence BCE : 1,082 $/€ (11 décembre 2026)."]
    for i, l in enumerate(lines): c.drawString(20 * mm, H - 118 * mm - i * 5.2 * mm, l)
    # chiffres clés
    kp = [("42,9 Md$", "actifs réels tokenisés\n(9 déc. 2026, RWA.xyz)"), ("× 2,3", "en 12 mois environ\n(IOSCO, juil. 25 → juin 26)"),
          ("278 Md$", "stablecoins à côté\n(9 déc. 2026, DefiLlama)"), ("2 à 16 T$", "prévisions 2030\n(McKinsey → BCG/ADDX)")]
    x0, y0, w = 20 * mm, 70 * mm, 41.5 * mm
    for i, (a, b) in enumerate(kp):
        x = x0 + i * (w + 2 * mm)
        c.setFillColor(colors.HexColor("#fbf7ef")); c.roundRect(x, y0, w, 34 * mm, 3 * mm, stroke=0, fill=1)
        c.setFillColor(INK); c.setFont("Disp", 17); c.drawString(x + 4 * mm, y0 + 22 * mm, a)
        c.setFillColor(MUTE); c.setFont("Inter", 7.8)
        for j, l in enumerate(b.split("\n")): c.drawString(x + 4 * mm, y0 + 14 * mm - j * 4 * mm, l)
    c.setFillColor(MUTE); c.setFont("Inter", 8); c.drawString(20 * mm, 20 * mm, "Préparé pour Emile — projet « Investissement » · emileviardotfo.github.io/Invest")
    c.restoreState()

def later(c, d):
    c.saveState(); W, H = A4
    c.setStrokeColor(RULE); c.setLineWidth(.6); c.line(20 * mm, H - 14 * mm, W - 20 * mm, H - 14 * mm)
    c.setFont("Inter-SemiBold", 7.5); c.setFillColor(INK); c.drawString(20 * mm, H - 11.5 * mm, "INVEST OUTLOOK")
    c.setFont("Inter", 7.5); c.setFillColor(MUTE); c.drawRightString(W - 20 * mm, H - 11.5 * mm, "La tokenisation des actifs réels — édition du 13 décembre 2026")
    c.drawRightString(W - 20 * mm, 10 * mm, f"{d.page}")
    c.drawString(20 * mm, 10 * mm, "Pas un conseil en investissement. [E] estimation · [H] hypothèse · [O] opinion · [V] à vérifier")
    c.restoreState()

doc = BaseDocTemplate("Tokenisation-Invest-Outlook-2026-12-13.pdf", pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                      topMargin=20 * mm, bottomMargin=17 * mm, title="La tokenisation des actifs réels — Invest Outlook",
                      author="Invest Outlook (Claude)", subject="Dossier thématique, édition du 13 décembre 2026")
fr = Frame(20 * mm, 17 * mm, 170 * mm, A4[1] - 37 * mm, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate("cover", frames=[fr], onPage=cover), PageTemplate("later", frames=[fr], onPage=later)])

st = [NextPageTemplate("later"), PageBreak()]

# ---------- 1. Synthèse
st += H1("Ce qu'il faut retenir", "Synthèse")
st += B([
    "<b>Le phénomène est réel et rapide, mais encore minuscule.</b> Les actifs réels tokenisés (hors stablecoins) sont passés "
    "d'environ 16 Md$ en juillet 2025 à 37 Md$ fin juin 2026 (IOSCO), puis 42,9 Md$ le 9 décembre 2026 (RWA.xyz). C'est moins "
    "d'un dix-millième des quelque 241 000 Md€ d'actifs financiers mondiaux (BCE).",
    "<b>Le marché est aujourd'hui surtout du « cash amélioré ».</b> Plus d'un tiers est fait de fonds de bons du Trésor américain "
    "(BUIDL de BlackRock, USYC de Circle, USDY d'Ondo, BENJI de Franklin Templeton), servis comme placement et comme garantie "
    "dans l'écosystème crypto. Les actions tokenisées décollent (≈ 3,6 Md$ en novembre 2026).",
    "<b>2026 a fait basculer le sujet chez les acteurs historiques.</b> Le DTCC (dépositaire central américain, 114 000 Md$ en "
    "conservation) a ouvert son service de jetons à l'automne, la SEC a autorisé Nasdaq à négocier des titres tokenisés (18 mars), "
    "le NYSE développe sa plateforme. Cela valide le thème, mais crée le premier risque pour les spécialistes : être contournés.",
    "<b>La concurrence est vive et les barrières à l'entrée sont surtout des licences — qui s'achètent.</b> Ondo a racheté les "
    "siennes (Oasis Pro, 2025), Kraken a racheté xStocks, Bullish va racheter l'agent de transfert Equiniti pour 4,25 Md$. "
    "L'avantage durable vient des clients et de la distribution, pas de la technologie.",
    "<b>Les sociétés cotées du thème ont fortement baissé :</b> Securitize −71 % depuis son plus haut, Figure −67 %, le jeton ONDO −90 %. "
    "Le recul est en partie passager (marché crypto, sortie de SPAC) et en partie structurel (monétisation faible, concurrence).",
    "<b>Mon avis [O] :</b> thème à suivre de près, à pondérer petit. Pas de signal d'achat immédiat selon notre méthode : les deux "
    "prochains repères sont la fin du blocage des actions du sponsor de Securitize (janvier 2027) et les résultats annuels "
    "(Securitize vers le 20 février, Figure vers le 25 février, dates à confirmer).",
])
st.append(Spacer(1, 4))
st.append(IMG("croissance", "Actifs réels tokenisés distribués sur des blockchains publiques, hors stablecoins. Les méthodes diffèrent "
              "selon les sources (IOSCO, RWA.xyz) : l'ordre de grandeur et la pente comptent plus que la décimale."))

# ---------- 2. Définition
st += [PageBreak()]
st += H1("De quoi parle-t-on ?", "1. Définition")
st.append(P("Tokeniser un actif, c'est enregistrer la propriété de cet actif (une part de fonds, une obligation, une action, un "
            "lingot, un prêt) sous forme de <b>jeton</b> sur une blockchain, c'est-à-dire un registre partagé, horodaté et "
            "infalsifiable. Le jeton peut ensuite circuler de portefeuille numérique à portefeuille numérique, 24 heures sur 24, "
            "être fractionné en petites coupures, ou servir de garantie dans un programme automatique (contrat intelligent)."))
st.append(H2("Deux façons de faire, qui ne donnent pas les mêmes droits"))
st.append(TBL([
    ["", "Jeton « natif » (le jeton est le titre)", "Jeton « miroir » (jumeau numérique ou exposition)"],
    ["Principe", "L'émetteur inscrit directement le titre sur la blockchain ; le registre officiel est le jeton.",
     "Le titre existe ailleurs (chez un dépositaire) ; le jeton le représente ou en suit simplement le prix."],
    ["Exemples", "Parts de BUIDL (BlackRock), actions de Securitize émises en jetons (juillet 2026), jetons d'actions via "
                 "Computershare.", "xStocks (Kraken), Ondo Global Markets, « digital twins » du DTCC."],
    ["Droits", "Ceux du titre : vote, dividendes, recours contre l'émetteur.",
     "Variables : de droits complets (DTCC) à une simple exposition au prix sans droit d'actionnaire (certains « stock tokens »)."],
    ["Risque", "Risque de l'émetteur et de la technologie.", "S'ajoute le risque de l'intermédiaire qui détient le sous-jacent."],
], [30, 70, 70]))
st.append(Spacer(1, 8))
st.append(H2("Pourquoi les grandes institutions s'y intéressent"))
st += B([
    "<b>Règlement quasi instantané</b> et continu, au lieu de J+1 ou J+2 aux heures de bourse : moins de risque de contrepartie, "
    "moins de capital immobilisé.",
    "<b>Mobilité des garanties</b> : un fonds monétaire tokenisé peut servir de marge sur une plateforme de produits dérivés en "
    "quelques minutes (BUIDL accepté comme garantie par OKX en avril 2026). 52 % des firmes interrogées par l'IOSCO prévoient "
    "d'utiliser des garanties tokenisées d'ici fin 2026.",
    "<b>Distribution</b> : Larry Fink (BlackRock) insiste dans sa lettre de mars 2026 sur le portefeuille du téléphone, qui "
    "permettrait d'investir aussi simplement qu'on paie. Il y voit l'accès à des investisseurs hors des réseaux bancaires.",
    "<b>Coûts</b> : moins d'intermédiaires (agents de transfert, rapprochements, dépositaires en cascade), automatisation des "
    "opérations sur titres (dividendes, votes).",
    "<b>Fractionnement</b> d'actifs à gros tickets (fonds de capital-investissement, crédit privé) : un ticket de 2 M$ devient "
    "accessible par fractions.",
])
st.append(BOX("Ce que la tokenisation n'est pas", [
    "Ce n'est pas une crypto-monnaie : le jeton d'un fonds monétaire vaut ce que vaut le fonds. Ce n'est pas non plus une "
    "garantie de liquidité : la BCE note en avril 2026 qu'il y a encore peu d'échanges sur un marché secondaire. Enfin, la "
    "SEC le rappelle dans son approbation de Nasdaq : mettre un titre sur une blockchain ne change pas sa nature juridique."]))

# ---------- 3. Historique
st += [PageBreak()]
st += H1("Comment ça a commencé", "2. Historique")
st.append(P("L'idée est presque aussi vieille que le bitcoin. Elle a connu une première bulle (2017-2018), un long hiver, puis "
            "une renaissance portée par les fonds monétaires et, en 2026, par les grandes infrastructures de marché."))
st.append(TBL([
    ["Date", "Étape", "Pourquoi c'est important"],
    ["2012-2014", "« Colored coins » sur Bitcoin, puis Mastercoin / Omni (base de l'USDT).", "Premières tentatives de "
     "représenter un autre actif qu'un bitcoin sur une blockchain."],
    ["2015", "Lancement d'Ethereum et de ses contrats intelligents ; standard de jeton ERC-20 (2015-2017).", "Rend la création "
     "de jetons programmables triviale : base technique de tout le secteur."],
    ["2017", "Création de Securitize (Carlos Domingo, Jamie Finn) ; vague des ICO.", "La plupart des ICO échappent au droit "
     "des titres ; le marché s'effondre en 2018."],
    ["2018", "Les « STO » (offres de jetons-titres) : tZERO, Polymath ; standards ERC-1400 / ERC-1404.", "Les jetons intègrent "
     "les règles de conformité (liste blanche, blocage des transferts)."],
    ["2020", "Centrifuge lance Tinlake : premier crédit adossé à des actifs réels sur Ethereum.", "Naissance du crédit privé "
     "« on-chain »."],
    ["2021", "Franklin Templeton tient le registre de son fonds monétaire américain (BENJI / FOBXX) sur une blockchain publique ; "
     "standard ERC-3643 ; série B de Securitize (Morgan Stanley).", "Premier grand gestionnaire à faire le pas — et à le faire "
     "lui-même, sans plateforme tierce."],
    ["2022", "L. Fink : la prochaine génération des marchés sera la tokenisation ; hausse des taux.", "Les bons du Trésor "
     "rapportent à nouveau : il devient intéressant de les loger dans l'écosystème crypto."],
    ["2022-2023", "Ondo lance OUSG puis USDY ; Securitize tokenise des fonds KKR puis Hamilton Lane.", "Le « Trésor tokenisé » devient "
     "un produit."],
    ["mars 2024", "BlackRock lance BUIDL avec Securitize ; tour de 47 M$ mené par BlackRock.", "Caution du premier gestionnaire "
     "mondial : le marché change d'échelle."],
    ["2025", "Actions tokenisées : xStocks (Backed), Ondo Global Markets (sept.) ; loi GENIUS sur les stablecoins (juillet) ; "
     "Ondo rachète Oasis Pro (oct.) ; Kraken rachète Backed (déc.) ; lettre de non-objection de la SEC au DTCC (11 déc.).",
     "Cadre américain favorable ; les licences et les émetteurs se consolident."],
    ["1er sem. 2026", "Kraken rachète Magna (févr.) ; SEC : Nasdaq autorisé (18 mars) ; NYSE/ICE choisit Securitize (24 mars) ; "
     "Computershare s'allie à Securitize (29 avril) ; Bullish rachète Equiniti 4,25 Md$ (accord du 4 mai).",
     "Les infrastructures historiques entrent dans le jeu."],
    ["2e sem. 2026", "Securitize coté au NYSE (2 juillet) ; liquidation de RealT (immobilier tokenisé, 2 juillet) ; premiers "
     "échanges tokenisés du DTCC (15 juillet) ; « exemption d'innovation » de la SEC (17 sept.) ; service du DTCC lancé (automne) ; "
     "Ondo devient n° 1 (oct.-nov.).", "Le thème devient investissable en bourse… et montre ses premiers échecs."],
], [24, 78, 68]))
st.append(P("Sources principales : communiqués des sociétés (Securitize, Ondo, Kraken, DTCC, Computershare, Bullish), SEC, "
            "IOSCO (rapport de suivi, novembre 2026), presse spécialisée (The Block, CoinDesk, Cointelegraph). Les dates "
            "antérieures à 2020 relèvent de l'histoire générale du secteur.", "small"))

# ---------- 4. Technologie
st += [PageBreak()]
st += H1("Sur quoi ça repose", "3. Technologie")
st.append(P("Un actif tokenisé empile plusieurs couches. Chacune peut être une source de revenus pour un acteur différent — "
            "et une source de risque."))
st.append(TBL([
    ["Couche", "Rôle", "Qui l'occupe aujourd'hui"],
    ["1. Actif et émetteur", "Le fonds, l'obligation, l'action, le lingot ; le gestionnaire qui l'émet.",
     "BlackRock, Franklin Templeton, Apollo, KKR, Hamilton Lane, VanEck, ARK, WisdomTree, Circle, Paxos, Tether…"],
    ["2. Plateforme de tokenisation", "Structuration, émission du jeton, contrôle des investisseurs (KYC/AML), registre "
     "officiel (agent de transfert), opérations sur titres.", "Securitize, Ondo, Superstate, Libeara, Figure (Provenance), "
     "Centrifuge, tZERO ; demain le DTCC, Computershare, Equiniti/Bullish."],
    ["3. Réseau (blockchain)", "Enregistre et règle les transferts.", "Ethereum (≈ 43 % de la valeur distribuée selon RWA.xyz ; "
     "BlackRock cite plus de 65 % de tous les actifs tokenisés), BNB Chain (≈ 10 %), Solana, Avalanche, Stellar, Polygon, "
     "XRP Ledger ; réseaux privés : Canton, Provenance."],
    ["4. Données et passerelles", "Prix et valeurs liquidatives (« oracles »), ponts entre réseaux.",
     "Chainlink, RedStone, Wormhole…"],
    ["5. Conservation", "Garde des clés et des portefeuilles.", "BitGo, Fireblocks, BNY, Anchorage, Coinbase."],
    ["6. Distribution et liquidité", "Mise à disposition des investisseurs, marchés secondaires, usage comme garantie.",
     "Kraken, Coinbase, Robinhood, OKX, Bullish ; protocoles DeFi (Aave, Morpho) ; Nasdaq et NYSE demain."],
], [36, 64, 70]))
st.append(H2("Les briques techniques à connaître"))
st += B([
    "<b>Contrat intelligent</b> : programme déployé sur la blockchain qui crée le jeton et applique ses règles (qui peut le "
    "détenir, quand il peut être transféré, comment sont versés les intérêts).",
    "<b>Standards de jetons réglementés</b> : ERC-1400 et ERC-3643 ajoutent au simple ERC-20 une liste blanche d'investisseurs "
    "vérifiés et la possibilité de geler ou de récupérer un jeton (perte de clé, décision de justice). C'est ce qui rend "
    "compatible la blockchain publique et le droit des titres.",
    "<b>Blockchain publique ou privée</b> : publique (Ethereum, Solana) = liquidité et ouverture, mais exposition aux pannes et "
    "aux failles ; privée ou « permissionnée » (Canton, Provenance) = contrôle, mais îlots peu interopérables.",
    "<b>Le registre officiel reste un acteur régulé</b> : aux États-Unis, l'agent de transfert enregistré à la SEC fait foi. "
    "C'est pourquoi les licences d'agent de transfert, de courtier et de plateforme d'échange (ATS) sont le cœur du métier.",
])
st.append(BOX("Ce que la technologie ne règle pas", [
    "La blockchain garantit le registre, pas l'actif. Si l'immeuble est vétuste ou si l'intermédiaire qui détient l'action "
    "fait faillite, le jeton n'y change rien : la liquidation de RealT (≈ 140 M$ levés, environ 700 maisons à Detroit, "
    "14 000 à 22 000 investisseurs, dont environ 14 000 Français) en est l'illustration. Les détenteurs avaient des droits "
    "économiques sur des sociétés, pas les titres de propriété."], col=DOWN))

# ---------- 5. Le marché aujourd'hui
st += [PageBreak()]
st += H1("Comment le marché se compose aujourd'hui", "4. État des lieux")
st.append(IMG("composition", "Répartition des actifs réels tokenisés distribués au 3 novembre 2026 (RWA.xyz, relevé par "
              "23stud.io et Tokenizedpedia). « Autres » est calculé par différence [E]."))
st.append(P("<b>Les fonds de bons du Trésor dominent</b> parce qu'ils répondent à un besoin immédiat : rémunérer la trésorerie "
            "détenue en crypto et servir de garantie. Le <b>crédit privé</b> (Maple, Centrifuge, Apollo ACRED) vient ensuite ; "
            "si l'on compte aussi les prêts qui utilisent la blockchain seulement comme registre (Figure), RWA.xyz dépasse 42 Md$ "
            "de crédit « représenté ». L'<b>or</b> (PAXG de Paxos, XAUT de Tether) forme l'essentiel des matières premières. "
            "Les <b>actions</b> sont la catégorie qui grandit le plus vite : de 330 M$ à 1,7 Md$ entre juillet 2025 et juin 2026 "
            "selon l'IOSCO, ≈ 3,6 Md$ en novembre."))
st.append(IMG("tresor", "Les cinq premiers fonds tokenisés de bons du Trésor. Deux sont émis par Ondo, un par Securitize "
              "pour BlackRock ; Circle et Franklin Templeton tokenisent eux-mêmes."))
st.append(IMG("stablecoins", "À titre de comparaison : les stablecoins (USDT, USDC…) sont un marché six fois plus gros, mais "
              "en recul de 11 % depuis son sommet de mai 2026. Ils sont le « cash » qui achète les actifs tokenisés.", w=160))

# ---------- 6. Économie du secteur
st += [PageBreak()]
st += H1("Qui gagne de l'argent, et combien", "5. Modèle économique")
st.append(P("Le point clé pour un investisseur : <b>la valeur tokenisée grandit beaucoup plus vite que les revenus</b> des "
            "plateformes. Les commissions sont faibles (quelques points de base par an sur les fonds institutionnels, selon "
            "les estimations reprises par DefiLlama), et les grands clients négocient."))
st.append(TBL([
    ["Acteur", "Ce qu'il facture", "Ordre de grandeur publié"],
    ["Securitize (SECZ)", "Frais d'émission + commission sur l'actif (BUIDL : frais fixe initial + pourcentage trimestriel "
     "de l'actif, taux non publié) ; administration de fonds ; courtage.", "CA neuf mois 2026 : 52,5 M$ (+15 %) pour 4,8 Md$ "
     "tokenisés et 25,2 Md$ administrés ; EBITDA ajusté −2,0 M$ au T3."],
    ["Ondo Finance", "Écart de rendement sur ses propres fonds (USDY, OUSG), frais de création et de rachat des actions "
     "tokenisées.", "≈ 7,4 à 7,8 M$ de frais par mois d'août à novembre 2026 (DefiLlama) ; 0 $ reversé aux détenteurs du jeton ONDO."],
    ["Figure (FIGR)", "Commissions sur les prêts immobiliers (HELOC) originés et revendus via sa place de marché sur la "
     "blockchain Provenance.", "CA T3 2026 : 287 M$ (+84 %) ; EBITDA ajusté 164 M$ ; 5,8 Md$ de volume ; 1,59 Md$ de trésorerie."],
    ["Gestionnaires (BlackRock, Franklin…)", "Frais de gestion habituels du fonds ; la tokenisation est un canal de "
     "distribution.", "Pas de chiffre séparé publié."],
    ["Infrastructures (DTCC, Nasdaq)", "Frais de service et d'échange.", "Service du DTCC lancé à l'automne 2026 ; pas de chiffre."],
], [36, 72, 62]))
st.append(Spacer(1, 6))
st.append(BOX("Lecture [O]", [
    "Securitize génère environ 66 M$ de chiffre d'affaires sur douze mois [E] pour près de 5 Md$ d'actifs tokenisés, mais une "
    "bonne part vient de l'administration de fonds. Le revenu de la tokenisation pure reste mince. Figure est rentable, mais "
    "c'est d'abord un prêteur immobilier qui utilise la blockchain comme outil : son sort dépend du crédit immobilier américain. "
    "Ondo encaisse des frais, mais son jeton n'y donne aucun droit. <b>Le thème est prometteur ; la captation de valeur, elle, "
    "n'est pas encore démontrée.</b>"]))

# ---------- 7. Concurrence
st += [PageBreak()]
st += H1("La concurrence en détail", "6. Concurrence")
st.append(IMG("plateformes", "Taille des principales plateformes de tokenisation. Ondo est passé devant Securitize en octobre "
              "2026 ; BUIDL représente environ 47 % de la valeur comptée chez Securitize, USDY près de 60 % chez Ondo "
              "(Finance Magnates, d'après RWA.xyz)."))
st.append(H2("Les spécialistes"))
st.append(TBL([
    ["Acteur", "Statut, cotation", "Taille et chiffres (date)", "Forces", "Faiblesses"],
    ["Securitize", "Cotée NYSE (SECZ) depuis le 2 juil. 2026 ; 4,98 $ le 11 déc. ; capitalisation ≈ 814 M$ [calcul]",
     "4,8 Md$ tokenisés (30 sept.) ; 50 produits ; 669 fonds administrés", "Pile réglementée complète (agent de transfert, "
     "courtier, ATS, RIA, agrément UE) ; BlackRock, Apollo, KKR, Hamilton Lane, VanEck, ARK ; NYSE, Computershare",
     "Revenus qui ne suivent pas ; dépendance à BUIDL ; pertes ; aucun contrat de durée publié"],
    ["Ondo Finance", "Société privée ; jeton ONDO 0,22 $ (11 déc.), ≈ 1,06 Md$ ; plus haut 2,14 $", "> 4 Md$ sur 13 réseaux "
     "(11 déc.) ; 484 produits ; 565 000 détenteurs", "Gamme la plus large ; n° 1 des actions tokenisées (≈ 58 %) ; licences "
     "d'Oasis Pro ; agrément pour les 30 pays de l'EEE (via le Liechtenstein)", "Le jeton ne capte pas les revenus ; dépend "
     "d'USDY ; image crypto"],
    ["Figure", "Cotée Nasdaq (FIGR) ; 26,06 $ (3 déc.) ; ≈ 6 Md$ (source tierce)", "CA T3 287 M$, 5,8 Md$ de prêts au T3",
     "Rentable ; blockchain propre (Provenance) ; 246 partenaires ; première obligation AAA émise sur la chaîne (déc. 2026)",
     "Exposée au crédit immobilier ; tokenisation = outil interne, pas un service vendu"],
    ["Kraken / xStocks", "Privé (Payward), introduction en bourse déposée confidentiellement", "≈ 24 % des actions tokenisées ; "
     "> 10 Md$ échangés en six mois (2025)", "Distribution propre (plateforme d'échange)", "Jetons « miroir » : droits limités"],
    ["Superstate, Libeara, Centrifuge, Maple", "Privés (jetons CFG, SYRUP pour certains)", "0,6 à 1,2 Md$ chacun",
     "Spécialisation (Trésor, crédit) ; ancrage DeFi", "Taille ; dépendance au cycle crypto"],
], [24, 34, 34, 42, 36]))
st.append(Spacer(1, 6))
st.append(H2("Les gestionnaires qui tokenisent eux-mêmes"))
st.append(P("<b>Franklin Templeton</b> (BENJI) le fait en interne depuis 2021, <b>Circle</b> (USYC, coté : CRCL) et "
            "<b>WisdomTree</b> aussi. <b>BlackRock</b> passe par Securitize mais a annoncé développer sa propre technologie de "
            "tokenisation (Larry Fink, octobre 2025 : il faut tokeniser tous les actifs, en particulier ceux qui ont plusieurs "
            "niveaux d'intermédiaires). C'est la principale menace pour un prestataire comme Securitize."))
st.append(H2("Les infrastructures historiques — les vrais poids lourds"))
st += B([
    "<b>DTCC</b> : lettre de non-objection de la SEC (11 décembre 2025) pour tokeniser les actions du Russell 1000, les grands ETF "
    "et les bons du Trésor sur des réseaux présélectionnés pendant trois ans ; premiers échanges le 15 juillet 2026 avec plus "
    "de 30 firmes (BlackRock, Citadel Securities, BNP Paribas, Circle, Chainlink…) ; service lancé à l'automne. Plus de 50 "
    "membres dans son groupe de travail, dont Ondo et Kraken.",
    "<b>Nasdaq</b> : autorisé par la SEC le 18 mars 2026 à négocier des titres sous forme tokenisée, avec le même carnet d'ordres "
    "et les mêmes droits ; partenariat avec Kraken.",
    "<b>NYSE / ICE</b> : développe une plateforme de titres tokenisés ; Securitize choisi comme premier agent de transfert "
    "numérique et premier courtier connecté.",
    "<b>Agents de transfert</b> : Computershare (n° 1 mondial) et Continental travaillent avec Securitize ; Equiniti sera racheté "
    "par Bullish (bourse crypto cotée) pour 4,25 Md$.",
])

# ---------- 8. Rachats
st += [PageBreak()]
st += H1("BlackRock pourrait-il racheter un spécialiste ?", "7. Internaliser ou racheter")
st.append(P("Deux questions distinctes : un gestionnaire peut-il tokeniser lui-même ses fonds ? Et un grand acteur a-t-il "
            "intérêt à racheter une plateforme ?"))
st.append(H2("Internaliser : oui, c'est déjà le cas"))
st.append(P("Franklin Templeton et Circle le font ; BlackRock s'y prépare. La technologie est largement ouverte (standards "
            "publics, réseaux publics). Ce qu'il faut acquérir, ce sont les <b>licences</b> (agent de transfert, courtier, plateforme "
            "d'échange) et le <b>savoir-faire de conformité</b>. Pour un gestionnaire de 13 500 Md$, c'est à portée de main."))
st.append(H2("Racheter : les précédents existent"))
st.append(TBL([
    ["Date", "Acheteur → cible", "Logique", "Montant"],
    ["avril 2025", "Securitize → MG Stover", "Administration de fonds", "Non publié"],
    ["oct. 2025", "Ondo → Oasis Pro", "Licences de courtier, ATS et agent de transfert", "Non publié"],
    ["déc. 2025", "Kraken → Backed (xStocks)", "Émetteur d'actions tokenisées", "Non publié"],
    ["févr. 2026", "Kraken → Magna", "Plateforme de jetons et de conservation", "Non publié"],
    ["mai 2026", "Bullish → Equiniti", "Agent de transfert mondial + tokenisation", "≈ 4,25 Md$ (dette comprise)"],
    ["sept. 2026", "MoonPay → North Capital", "Infrastructure des marchés privés", "Non publié"],
    ["nov. 2026", "Securitize → River One", "Financement adossé à des actifs", "Non publié"],
], [24, 52, 64, 30]))
st.append(Spacer(1, 6))
st.append(H2("Et BlackRock sur Securitize ? [O]"))
st += B([
    "<b>Financièrement, c'est trivial</b> : la valeur d'entreprise de Securitize est d'environ 516 M$ [calcul], moins d'un "
    "trimestre de résultat de BlackRock. BlackRock détient déjà ≈ 1,7 % du capital et un siège au conseil depuis 2024.",
    "<b>Stratégiquement, c'est peu probable à court terme</b> : Securitize sert aussi Apollo, KKR, Hamilton Lane, VanEck, ARK. "
    "Racheté par BlackRock, il risquerait de perdre ces clients, qui ne confieront pas leurs registres à un concurrent. "
    "BlackRock préfère les partenariats et le développement interne, et le DTCC lui offre une voie neutre.",
    "<b>Les acheteurs les plus logiques</b> sont ceux pour qui la neutralité compte moins ou qui achètent de la distribution : "
    "plateformes d'échange (Kraken, Coinbase, Robinhood, Bullish), agents de transfert (Computershare), Bourses (ICE / NYSE, "
    "partenaire de Securitize), dépositaires (BNY, State Street).",
    "<b>Un point d'attention</b> : la prime de rachat dépend du cours. À 4,98 $, Securitize vaut deux fois et demie sa trésorerie ; "
    "son earnout (actions gratuites à 15, 20 et 25 $) montre où les fondateurs situaient la valeur.",
])
st.append(BOX("Conclusion de la section", [
    "Une OPA sur un spécialiste n'est pas une thèse d'investissement en soi. Le scénario le plus probable [O] est une "
    "consolidation entre acteurs moyens et des rachats de licences, pendant que les grands gestionnaires internalisent ou "
    "passent par le DTCC."]))

# ---------- 9. Barrières
st += [PageBreak()]
st += H1("Les barrières à l'entrée", "8. Barrières")
st.append(TBL([
    ["Barrière", "Hauteur", "Commentaire"],
    ["Licences (agent de transfert, courtier, ATS, conseiller ; MiFID et régime pilote DLT en Europe)", "Moyenne",
     "Longues à obtenir, mais elles s'achètent : Ondo (Oasis Pro), Bullish (Equiniti)."],
    ["Confiance et références clients", "Haute", "Un gestionnaire ne confie pas son registre à un inconnu ; BUIDL a fait la "
     "réputation de Securitize."],
    ["Distribution et liquidité (effets de réseau)", "Haute", "Les jetons vont là où sont les acheteurs : plateformes d'échange, "
     "protocoles DeFi, et demain le carnet d'ordres de Nasdaq."],
    ["Intégration aux infrastructures (DTCC, dépositaires, Bourses)", "Haute", "Avantage décisif aux acteurs historiques, qui "
     "ont déjà les clients (114 000 Md$ conservés au DTC)."],
    ["Technologie", "Faible", "Standards ouverts, réseaux publics, prestataires de conservation : n'importe quel acteur "
     "financé peut la reproduire."],
    ["Capital", "Faible à moyenne", "Quelques centaines de millions suffisent ; Securitize a levé ≈ 400 M$ à sa cotation."],
], [62, 22, 86]))
st.append(Spacer(1, 8))
st.append(BOX("En une phrase [O]", [
    "Les barrières protègent le secteur contre les nouveaux venus sans clients, pas contre les acteurs historiques qui ont déjà "
    "les clients et achètent les licences. Pour un spécialiste, la seule défense durable est de devenir indispensable "
    "à la distribution (être là où se trouvent les acheteurs) ou de se faire racheter."]))

# ---------- 10. Demain
st += [PageBreak()]
st += H1("Comment le marché pourrait se composer demain", "9. Perspectives")
st.append(IMG("previsions", "Prévisions de taille du marché en 2030 comparées à aujourd'hui (échelle logarithmique). "
              "La BCG va jusqu'à 46 à 88 000 Md$ en 2035 (IOSCO). Ces chiffres sont des opinions de banques et de cabinets.", w=160))
st.append(P("Pour passer de 43 Md$ à 2 000 Md$ en 2030, il faudrait une croissance de l'ordre de 160 % par an pendant quatre "
            "ans [calcul]. Le scénario le plus bas des prévisions suppose donc déjà une adoption massive."))
st.append(H2("Ce qui devrait changer [H]"))
st += B([
    "<b>Des Trésors vers les actions et les fonds</b> : avec le DTCC et Nasdaq, les actions du Russell 1000 et les grands ETF "
    "peuvent exister en jumeau numérique. Les volumes d'actions tokenisées pourraient vite dépasser ceux des fonds monétaires.",
    "<b>Du crédit privé et des fonds fermés</b> : la logique de fractionnement (Apollo, KKR, ARK Venture) pousse vers les actifs "
    "peu liquides. C'est aussi là que les risques sont les plus grands.",
    "<b>Des garanties</b> : les jetons de fonds monétaires et d'obligations deviennent une monnaie de marge pour les dérivés.",
    "<b>Le partage de la valeur</b> : une couche « tuyauterie » banalisée (DTCC, agents de transfert) et une couche "
    "« distribution » qui capte les marges (plateformes d'échange, néo-courtiers). Les spécialistes devront choisir.",
])
st.append(H2("Trois scénarios pour 2030 [O]"))
st.append(TBL([
    ["Scénario", "Probabilité", "Ce qui se passe", "Gagnants"],
    ["Adoption par les infrastructures", "45 %", "Le DTCC et les Bourses tokenisent les titres liquides ; les spécialistes "
     "deviennent des sous-traitants ou sont rachetés.", "DTCC, Nasdaq, ICE, gestionnaires, plateformes d'échange"],
    ["Écosystème ouvert", "30 %", "Les blockchains publiques deviennent la norme ; la distribution « on-chain » prime.",
     "Spécialistes (Securitize, Ondo), Ethereum, Solana, Chainlink"],
    ["Stagnation", "25 %", "Choc réglementaire, piratage majeur ou faillite marquante ; on reste sur les Trésors et l'or.",
     "Personne ; les acteurs historiques attendent"],
], [38, 20, 72, 40]))

# ---------- 11. Risques
st += [PageBreak()]
st += H1("Les risques", "10. Risques")
st.append(TBL([
    ["Risque", "Ce que c'est", "Exemple ou signal"],
    ["Droit de propriété incertain", "Le jeton peut ne donner qu'une exposition au prix, sans droit d'actionnaire ; validité "
     "incertaine en cas de faillite ou entre juridictions (IOSCO).", "Jetons « miroir » d'actions ; RealT : droits sur des "
     "sociétés, pas sur les maisons."],
    ["Faillite d'un intermédiaire", "L'actif sous-jacent est détenu par un tiers.", "RealT, liquidation volontaire du "
     "2 juillet 2026 ; séquestre d'environ 640 000 $."],
    ["Technologie", "Faille d'un contrat intelligent, perte de clés, panne d'un réseau, piratage d'un pont ou d'un oracle.",
     "Risque cité en premier par l'IOSCO pour les réseaux ouverts."],
    ["Liquidité", "Règlement instantané = besoin de préfinancement ; marchés secondaires minces.", "BCE (avril 2026) : peu "
     "d'échanges secondaires."],
    ["Concentration", "Quelques produits font l'essentiel des encours.", "BUIDL ≈ 47 % chez Securitize ; USDY ≈ 60 % chez Ondo."],
    ["Taux d'intérêt", "Les Trésors tokenisés attirent quand les taux sont élevés ; une baisse réduit leur intérêt.",
     "Rendement moyen sur 7 jours ≈ 3,5 % (sept. 2026)."],
    ["Réglementation", "Le cadre américain actuel est très favorable ; un changement politique peut le durcir.",
     "Exemption d'innovation de la SEC (17 sept. 2026) ; MiCA et régime pilote en Europe."],
    ["Banalisation", "Les infrastructures historiques captent l'essentiel de la valeur.", "Service du DTCC (automne 2026)."],
    ["Cycle crypto", "Les valeurs du thème suivent le sentiment crypto, même quand leurs fondamentaux progressent.",
     "ONDO −90 % depuis son plus haut ; Securitize −71 %."],
    ["Captation par le jeton", "Un jeton de gouvernance peut n'avoir aucun droit sur les revenus.", "ONDO : 0 $ reversé aux "
     "détenteurs (DefiLlama)."],
], [34, 76, 60]))

# ---------- 12. S'exposer
st += [PageBreak()]
st += H1("Comment s'exposer depuis la France", "11. Accès")
st.append(IMG("baisses", "Recul depuis le plus haut : les trois véhicules les plus « purs » du thème. Cours au 11 décembre "
              "(SECZ, ONDO) et au 3 décembre 2026 (FIGR, dernier relevé disponible).", w=160))
st.append(TBL([
    ["Véhicule", "Ce que c'est", "Pour", "Contre", "Accès"],
    ["Securitize (SECZ)", "Le spécialiste coté le plus pur", "Pile réglementée ; trésorerie ≈ 299 M$ sans dette (1,83 $ par "
     "action) ; clients de premier rang", "Pertes ; revenus qui ne suivent pas ; dépendance à BUIDL ; fin des blocages en "
     "janvier 2027", "NYSE, compte-titres ; pas PEA ; aussi à Tradegate (ISIN US81517B1017)"],
    ["Figure (FIGR)", "Prêteur immobilier sur blockchain", "Rentable, croissance forte (+84 %)", "Exposition au crédit "
     "immobilier US ; la tokenisation n'est qu'un outil", "Nasdaq, compte-titres ; pas PEA"],
    ["Jeton ONDO", "Gouvernance du protocole Ondo", "Le premier acteur en encours", "Aucun droit sur les revenus ; −90 % ; "
     "volatilité crypto", "Plateforme crypto agréée MiCA ; fiscalité des actifs numériques"],
    ["ETF TKNX (Global X)", "30 sociétés « stablecoins et tokenisation »", "Diversifié, UCITS", "≈ 1 M€ d'encours "
     "(risque de fermeture) ; surtout des fintechs (Nu, Block, Fiserv)", "Londres, Xetra ; pas PEA"],
    ["ARKF (ARK Fintech)", "ETF américain qui détient SECZ", "Gestion active", "Non UCITS : en principe non accessible "
     "aux particuliers européens [V]", "—"],
    ["Ether (ETH)", "Réseau principal du thème", "Profite de toute l'activité", "Ne dépend pas que de la tokenisation",
     "Déjà suivi (fiche ETH-EUR)"],
    ["Indirect", "Coinbase, Robinhood, Circle, Nasdaq, ICE", "Sociétés solides qui distribuent", "Le thème y pèse peu",
     "Compte-titres"],
], [26, 30, 40, 44, 30]))

# ---------- 13. Ta question
st += [PageBreak()]
st += H1("Faut-il y aller maintenant ?", "12. Ta question")
st.append(P("Tu te demandes s'il faut investir maintenant, faute d'ETF ciblé, en plaçant une petite somme sur le ou les "
            "deux acteurs principaux. Voici ce que je peux en dire, sans fixer de montant : la taille de la ligne est ta décision."))
st.append(H2("Qui sont « les deux acteurs principaux » ?"))
st.append(P("En encours, ce sont Ondo et Securitize. Mais seul Securitize est une action : acheter le jeton ONDO, ce n'est "
            "pas acheter une part de la société Ondo Finance, et ce jeton ne reçoit aucun revenu. Les deux véhicules cotés "
            "vraiment exposés sont donc <b>Securitize (SECZ)</b>, le plus pur mais déficitaire, et <b>Figure (FIGR)</b>, rentable "
            "mais d'abord prêteur immobilier."))
st.append(H2("Mon avis [O]"))
st += B([
    "<b>La thèse de long terme est solide</b> : les plus grandes institutions du monde investissent, la réglementation "
    "américaine s'est ouverte, la croissance des encours est forte.",
    "<b>La thèse « pure player » est fragile</b> : celui qui captera la valeur n'est pas encore désigné, et les acteurs "
    "historiques arrivent avec leurs clients. Notre analyse de Securitize conclut « à surveiller » (qualité 52, potentiel 59, "
    "valorisation 46 sur 100) et une espérance d'environ 3,5 % par an à cinq ans, avec une forte asymétrie (hausse possible ×3,6, "
    "baisse possible −64 %).",
    "<b>Le calendrier plaide pour attendre quelques semaines</b> : fin du blocage des actions du sponsor de Securitize vers "
    "janvier 2027 (possible pression vendeuse), puis résultats annuels vers le 20 février (SECZ) et le 25 février (FIGR). "
    "Ces deux événements diront si la baisse est passagère ou structurelle.",
    "<b>Si tu prends une ligne</b>, la logique cohérente avec ton profil est une ligne satellite : petite au regard du reste de "
    "ton épargne, une somme dont tu acceptes qu'elle puisse perdre la majeure partie de sa valeur, entrée en deux ou trois fois "
    "plutôt qu'en une seule. Ta stratégie prévoit d'ailleurs de distinguer une baisse passagère d'une baisse structurelle "
    "avant de renforcer.",
    "<b>Ce qui me ferait passer à l'achat</b> sur Securitize : deux trimestres au-dessus de 20 M$ de chiffre d'affaires avec "
    "un EBITDA ajusté positif, la part de BUIDL sous 35 % des encours, ou un contrat de durée publié avec un grand gestionnaire. "
    "Sur Figure : une thèse à part entière à analyser (crédit immobilier), pas seulement sous l'angle de la tokenisation.",
])
st.append(BOX("À retenir", [
    "Le thème mérite une place dans ta veille et, éventuellement, une petite ligne satellite. Le meilleur moment pour la "
    "décider est probablement après les publications de février 2027. D'ici là, je surveille les cours et les signaux "
    "ci-dessous pour toi."], col=UP))

# ---------- 14. Tableau de bord
st += [PageBreak()]
st += H1("Le tableau de bord des mises à jour", "13. Suivi tous les deux mois")
st.append(P("Chaque édition (tous les deux mois, la prochaine mi-février 2027) reprendra ces indicateurs, comparés à ceux de "
            "cette édition, et dira ce qui a changé dans la concurrence et dans les cours."))
st.append(TBL([
    ["Indicateur", "Valeur au 13 déc. 2026", "Signal à surveiller"],
    ["Actifs réels tokenisés (RWA.xyz)", "42,9 Md$ (9 déc.)", "Croissance > 10 % par bimestre = adoption qui accélère"],
    ["Actions tokenisées", "≈ 3,6 Md$ (nov.)", "Effet du DTCC et de Nasdaq"],
    ["Classement Ondo / Securitize", "4,04 / 3,81 Md$ (oct.)", "Écart qui se creuse ou se referme"],
    ["Taille de BUIDL", "≈ 1,8 Md$ (8 nov.)", "Moteur n° 1 de Securitize"],
    ["Cours SECZ", "4,98 $ (11 déc.)", "Sous 4 $ : la trésorerie dépasse 45 % du cours ; au-dessus de 10 $ : prix du PIPE"],
    ["CA trimestriel SECZ", "18,6 M$ (T3)", "> 20 M$ et EBITDA ajusté positif"],
    ["Cours FIGR", "26,06 $ (3 déc.)", "Volume de prêts du T4 : 6,2 à 6,7 Md$ annoncés"],
    ["Jeton ONDO", "0,22 $ (11 déc.)", "Un mécanisme de partage des revenus changerait la thèse"],
    ["Stablecoins", "278 Md$ (9 déc.)", "Reprise de la croissance = plus de liquidité pour les actifs tokenisés"],
    ["Rachats et alliances", "7 opérations depuis avril 2025", "Un rachat d'un spécialiste par un acteur historique"],
    ["Réglementation", "Exemption SEC (17 sept.) ; DTCC lancé", "Retour en arrière ou extension"],
], [50, 45, 75]))
st.append(Spacer(1, 8))
st.append(H2("Points à vérifier pour la prochaine édition [V]"))
st += B([
    "Présence de SECZ dans l'ETF TKNX ; dates exactes des fins de blocage et des résultats annuels.",
    "Chiffre d'affaires et coût du service de tokenisation du DTCC, premiers volumes négociés sur Nasdaq.",
    "Cours de clôture de FIGR à jour (dernier relevé : 3 décembre).",
    "Avancement du développement interne de BlackRock.",
])

# ---------- Sources
st += [PageBreak()]
st += H1("Sources", "Annexe")
src = [
    "IOSCO, <i>Tokenization of Financial Assets: 2026 Monitoring Report</i> (FR/06/26), novembre 2026.",
    "BCE, <i>Macroprudential Bulletin</i> n° 33, avril 2026 (tokenisation et marché de capitaux numérique).",
    "RWA.xyz, tableaux de bord (relevés du 15 septembre, 3 novembre et 9 décembre 2026, via gofaizen-sherle.com, 23stud.io, "
    "Tokenizedpedia, eco.com) ; DefiLlama (plateformes, Ondo, stablecoins, décembre 2026).",
    "Securitize : communiqués des 2e et 3e trimestres 2026 (8-K, 12 août et 9 novembre 2026), 10-Q, S-1 et 424B3 "
    "(juillet-août 2026) ; Computershare (29 avril 2026) ; Finance Magnates (10 novembre 2026).",
    "Ondo Finance : communiqués (5 novembre et 11 décembre 2026) ; The Block (6 octobre 2025, Oasis Pro) ; cours du jeton : "
    "MetaMask (11 décembre 2026), CoinGecko via Blockonomi (12 décembre 2026).",
    "Figure Technology Solutions : communiqué du 3e trimestre 2026 (12 novembre 2026) ; The Block (Bernstein) ; cours : MEXC "
    "(3 décembre 2026), The Block, Motley Fool (capitalisation).",
    "Kraken (blog, rachat de Backed, décembre 2025 ; Magna, Cointelegraph, 18 février 2026) ; Bullish / Equiniti (Crypto Times, "
    "5 mai 2026) ; MoonPay / North Capital (PYMNTS, 23 septembre 2026).",
    "DTCC (communiqués du 11 décembre 2025, 4 mai et 15 juillet 2026) ; SEC, approbation de la règle de Nasdaq (18 mars 2026) "
    "et Dechert ; The Block, Cointelegraph.",
    "BlackRock : lettre annuelle de Larry Fink (mars 2026, The Block, Markets Media) ; déclarations d'octobre 2025 "
    "(WatersTechnology, Bitcoin Magazine) ; perspectives 2026 (part d'Ethereum).",
    "RealT : Cryptoast, Crypto Briefing, RealOpen (juillet 2026).",
    "Prévisions : McKinsey, Citi, BCG/ADDX (via IOSCO et Blockonomi) ; Global X (TKNX : justETF, globalxetfs.eu).",
    "Taux de change : BCE, 1,082 $/€ le 11 décembre 2026.",
]
st += B(src)
st.append(Spacer(1, 6))
st.append(P("Jamais de Wikipédia. Les ratios (capitalisation, valeur d'entreprise, chiffre d'affaires sur douze mois de "
            "Securitize) sont calculés par Invest Outlook à partir des documents de la société ; la capitalisation de Figure "
            "est une donnée tierce, à recalculer à la prochaine édition.", "small"))

doc.build(st)
print("ok")

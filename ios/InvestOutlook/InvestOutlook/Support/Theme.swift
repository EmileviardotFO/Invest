import SwiftUI
import UIKit

/// Charte Invest Outlook (reprise de Salmon Outlook) : fond Sand, encre bleu pétrole, hausse verte, baisse brique.
extension Color {
    init(hex: UInt32, alpha: Double = 1) {
        self.init(.sRGB,
                  red: Double((hex >> 16) & 0xff) / 255,
                  green: Double((hex >> 8) & 0xff) / 255,
                  blue: Double(hex & 0xff) / 255,
                  opacity: alpha)
    }

    /// Couleur qui suit le mode clair / sombre du téléphone.
    static func dyn(_ light: UInt32, _ dark: UInt32, _ la: Double = 1, _ da: Double = 1) -> Color {
        func ui(_ h: UInt32, _ a: Double) -> UIColor {
            UIColor(red: CGFloat((h >> 16) & 0xff) / 255, green: CGFloat((h >> 8) & 0xff) / 255,
                    blue: CGFloat(h & 0xff) / 255, alpha: CGFloat(a))
        }
        return Color(UIColor { tc in tc.userInterfaceStyle == .dark ? ui(dark, da) : ui(light, la) })
    }

    // Clair : charte Sand. Sombre : fond presque noir, mêmes teintes éclaircies pour rester lisibles.
    static let sand = dyn(0xebe4d6, 0x0c0e10)
    static let cardBg = dyn(0xfbf7ef, 0x1a1d21, 0.96, 1)
    static let rule = dyn(0xdbd0bd, 0x2c3035)
    static let ink = dyn(0x16221c, 0xeef0f1)
    static let sec = dyn(0x5f5b50, 0x9aa0a6)
    static let deep = dyn(0x1d4f6e, 0x3f84b0)
    static let deep2 = dyn(0x6f97ad, 0x8fb5cc)
    static let up = dyn(0x17754f, 0x3fbf7f)
    static let down = dyn(0xa53f1a, 0xe8693f)
    static let flat = dyn(0x8a7b5c, 0xa69a80)
    static let tintCo = dyn(0x1d4f6e, 0x3f84b0, 0.10, 0.18)
    static let tintNews = dyn(0x17754f, 0x3fbf7f, 0.09, 0.15)
    static let tintCal = dyn(0xa53f1a, 0xe8693f, 0.08, 0.15)
    static let tintFx = dyn(0x966e28, 0xc89a4a, 0.12, 0.16)
    /// Vignette des ETF et fonds : noire en clair, gris anthracite en sombre (pour se détacher du fond noir).
    static let fundTile = dyn(0x111315, 0x26292e)
}

enum Fmt {
    private static var cache: [Int: NumberFormatter] = [:]

    private static func formatter(_ digits: Int) -> NumberFormatter {
        if let f = cache[digits] { return f }
        let f = NumberFormatter()
        f.locale = Locale(identifier: "fr_FR")
        f.numberStyle = .decimal
        f.minimumFractionDigits = digits
        f.maximumFractionDigits = digits
        cache[digits] = f
        return f
    }

    static func num(_ x: Double?, _ digits: Int = 2) -> String {
        guard let x = x, x.isFinite else { return "–" }
        return formatter(digits).string(from: NSNumber(value: x)) ?? "–"
    }

    static func pct(_ x: Double?, _ digits: Int = 1) -> String {
        guard let x = x, x.isFinite else { return "–" }
        let sign = x > 0.0001 ? "+" : (x < -0.0001 ? "−" : "")
        return sign + num(abs(x), digits) + " %"
    }

    static func symbol(_ cur: String?) -> String {
        let c = cur ?? ""
        switch c {
        case "EUR": return "€"
        case "USD": return "$"
        case "GBP": return "£"
        case "GBp": return "p"
        case "JPY": return "¥"
        default: return c
        }
    }

    static func money(_ x: Double?, _ cur: String?) -> String {
        guard let x = x else { return "–" }
        return num(x, abs(x) >= 1000 ? 0 : 2) + " " + symbol(cur)
    }

    /// Montant avec flèche : ▲ en hausse, ▼ en baisse (la couleur vient de Fmt.color).
    static func arrowEuros(_ x: Double?, _ digits: Int? = nil) -> String {
        guard let x = x, x.isFinite else { return "–" }
        let d = digits ?? (abs(x) >= 1000 ? 0 : 2)
        let a = x > 0.05 ? "▲ " : (x < -0.05 ? "▼ " : "")
        return a + num(abs(x), d) + " €"
    }

    /// Montant signé en euros : 2 décimales sous 1 000 €, sinon entier (ou digits imposé).
    static func signedEuros(_ x: Double?, _ digits: Int? = nil) -> String {
        guard let x = x, x.isFinite else { return "–" }
        let d = digits ?? (abs(x) >= 1000 ? 0 : 2)
        return (x >= 0 ? "+" : "−") + num(abs(x), d) + " €"
    }

    /// Quantité courte pour l'étiquette « ×… » (jusqu'à 6 décimales, sans zéros inutiles).
    static func qtyShort(_ l: Line) -> String {
        let q = l.q
        if l.isBond { return num(q, 0) + (l.isin.hasPrefix("US") ? " $" : " €") }
        let f = NumberFormatter()
        f.locale = Locale(identifier: "fr_FR")
        f.numberStyle = .decimal
        f.minimumFractionDigits = 0
        f.maximumFractionDigits = q < 1 ? 6 : (q < 100 ? 4 : 0)
        return f.string(from: NSNumber(value: q)) ?? num(q, 2)
    }

    /// Quantité détenue, dans l'unité de la ligne.
    static func quantity(_ l: Line) -> String {
        let q = l.q
        let d = q < 1 ? 5 : (q < 100 && q != q.rounded() ? 3 : 0)
        switch l.kind {
        case "Obligation": return num(q, 0) + (l.isin.hasPrefix("US") ? " $" : " €") + " de nominal"
        case "Crypto": return num(q, 5) + " BTC"
        case "Action": return num(q, d) + (q > 1 ? " actions" : " action")
        default: return num(q, d) + (q > 1 ? " parts" : " part")
        }
    }

    static func euros(_ x: Double?) -> String {
        guard let x = x else { return "–" }
        return num(x, 0) + " €"
    }

    static func big(_ x: Double?, _ cur: String?) -> String {
        guard let x = x else { return "–" }
        if x >= 1e12 { return num(x / 1e12, 2) + " T " + symbol(cur) }
        if x >= 1e9 { return num(x / 1e9, 1) + " Md " + symbol(cur) }
        return num(x / 1e6, 0) + " M " + symbol(cur)
    }

    /// Capitalisation en milliards d'euros
    static func cap(_ md: Double?) -> String {
        guard let md = md else { return "cap. –" }
        if md >= 1000 { return num(md / 1000, 1) + " T€" }
        return num(md, md >= 10 ? 0 : 1) + " Md€"
    }

    static let mois = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

    static func date(_ s: String?) -> String {
        guard let s = s else { return "" }
        let p = s.split(separator: "-").map(String.init)
        guard p.count >= 2, let m = Int(p[1]), m >= 1, m <= 12 else { return s }
        let year = Calendar.current.component(.year, from: Date())
        if p.count == 2 { return "\(mois[m - 1]) \(p[0])" }
        let d = Int(p[2]) ?? 0
        return "\(d) \(mois[m - 1])" + (p[0] != String(year) ? " \(p[0])" : "")
    }

    static let isoDay: DateFormatter = {
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.timeZone = TimeZone(identifier: "UTC")
        f.dateFormat = "yyyy-MM-dd"
        return f
    }()

    static func parse(_ s: String?) -> Date? {
        guard let s = s else { return nil }
        return isoDay.date(from: String(s.prefix(10)))
    }

    static func color(_ x: Double?) -> Color {
        guard let x = x else { return .flat }
        return x > 0.05 ? .up : (x < -0.05 ? .down : .flat)
    }

    static func noteColor(_ n: Double?) -> (Color, Color) {
        guard let n = n else { return (Color.sec.opacity(0.12), .sec) }
        if n >= 70 { return (Color.up.opacity(0.15), .up) }
        if n >= 50 { return (Color.flat.opacity(0.18), Color(hex: 0x6d5f3f)) }
        return (Color.down.opacity(0.13), .down)
    }
}

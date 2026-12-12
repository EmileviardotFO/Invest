import SwiftUI

/// Charte Invest Outlook (reprise de Salmon Outlook) : fond Sand, encre bleu pétrole, hausse verte, baisse brique.
extension Color {
    init(hex: UInt32, alpha: Double = 1) {
        self.init(.sRGB,
                  red: Double((hex >> 16) & 0xff) / 255,
                  green: Double((hex >> 8) & 0xff) / 255,
                  blue: Double(hex & 0xff) / 255,
                  opacity: alpha)
    }

    static let sand = Color(hex: 0xebe4d6)
    static let cardBg = Color(hex: 0xfbf7ef, alpha: 0.96)
    static let rule = Color(hex: 0xdbd0bd)
    static let ink = Color(hex: 0x16221c)
    static let sec = Color(hex: 0x5f5b50)
    static let deep = Color(hex: 0x1d4f6e)
    static let deep2 = Color(hex: 0x6f97ad)
    static let up = Color(hex: 0x17754f)
    static let down = Color(hex: 0xa53f1a)
    static let flat = Color(hex: 0x8a7b5c)
    static let tintCo = Color(hex: 0x1d4f6e, alpha: 0.10)
    static let tintNews = Color(hex: 0x17754f, alpha: 0.09)
    static let tintCal = Color(hex: 0xa53f1a, alpha: 0.08)
    static let tintFx = Color(hex: 0x966e28, alpha: 0.12)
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

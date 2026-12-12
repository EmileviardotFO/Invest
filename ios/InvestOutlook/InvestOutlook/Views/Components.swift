import SwiftUI
import UIKit

struct Card<Content: View>: View {
    var tint: Color?
    let content: Content

    init(tint: Color? = nil, @ViewBuilder content: () -> Content) {
        self.tint = tint
        self.content = content()
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) { content }
            .padding(16)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background {
                ZStack {
                    RoundedRectangle(cornerRadius: 22, style: .continuous).fill(Color.cardBg)
                    RoundedRectangle(cornerRadius: 22, style: .continuous).fill(tint ?? Color.clear)
                }
            }
            .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(Color.rule, lineWidth: 1))
    }
}

struct CardTitle: View {
    var title: String
    var note: String?

    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            Text(title).font(.system(size: 18, weight: .bold)).foregroundStyle(Color.ink)
            Spacer()
            if let note = note { Text(note).font(.caption).foregroundStyle(Color.sec) }
        }
    }
}

struct Eyebrow: View {
    var text: String
    var body: some View {
        Text(text.uppercased()).font(.system(size: 12, weight: .semibold)).kerning(0.7).foregroundStyle(Color.sec)
    }
}

struct ChangeBadge: View {
    var value: Double?
    var body: some View {
        Text(Fmt.pct(value))
            .font(.system(size: 13, weight: .bold).monospacedDigit())
            .foregroundStyle(.white)
            .padding(.horizontal, 7).padding(.vertical, 3)
            .frame(minWidth: 64)
            .background(RoundedRectangle(cornerRadius: 8).fill(Fmt.color(value)))
    }
}

struct NotePill: View {
    var value: Double?
    var body: some View {
        let c = Fmt.noteColor(value)
        Text(value.map { String(Int($0.rounded())) } ?? "–")
            .font(.system(size: 13, weight: .bold).monospacedDigit())
            .foregroundStyle(c.1)
            .frame(width: 34).padding(.vertical, 3)
            .background(RoundedRectangle(cornerRadius: 8).fill(c.0))
    }
}

struct Chip: View {
    var text: String
    var on: Bool = false
    var body: some View {
        Text(text)
            .font(.system(size: 12, weight: .medium))
            .padding(.horizontal, 10).padding(.vertical, 5)
            .foregroundStyle(on ? Color.white : Color.deep)
            .background(Capsule().fill(on ? Color.deep : Color.deep.opacity(0.09)))
    }
}

/// Logo vérifié (docs/logos, pris sur le site officiel et contrôlé par scripts/fetch_logos.py), sinon initiales.
/// Jamais de logo deviné ou générique. Images gardées en mémoire : pas de clignotement au défilement.
final class LogoCache {
    static let shared = NSCache<NSString, UIImage>()
}

struct Logo: View {
    @EnvironmentObject var store: Store
    @Environment(\.colorScheme) private var scheme
    var item: Item
    var domain: String? = nil
    var size: CGFloat = 34
    @State private var img: UIImage?

    var initials: String {
        String((item.sym.isEmpty ? item.name : item.sym).filter { $0.isLetter || $0.isNumber }.prefix(3)).uppercased()
    }

    var url: URL? {
        guard store.core.logos.contains(item.tk) else { return nil }
        let f = String(item.tk.map { $0.isLetter || $0.isNumber ? $0 : "_" })
        return Store.base.appendingPathComponent("logos/\(f).png")
    }

    var body: some View {
        ZStack {
            RoundedRectangle(cornerRadius: size * 0.24, style: .continuous).fill(Color.white)
            RoundedRectangle(cornerRadius: size * 0.24, style: .continuous)
                .stroke(scheme == .dark ? Color.white.opacity(0.18) : Color.rule.opacity(0.7), lineWidth: 0.6)
            if let img = img ?? url.flatMap({ LogoCache.shared.object(forKey: $0.absoluteString as NSString) }) {
                Image(uiImage: img).resizable().interpolation(.high).scaledToFit().padding(size * 0.12)
                    .transition(.opacity)
            } else {
                Text(initials).font(.system(size: size * 0.3, weight: .heavy)).foregroundStyle(Color.deep)
                    .minimumScaleFactor(0.6)
            }
        }
        .frame(width: size, height: size)
        .floating(scheme)
        .task(id: url) { await load() }
    }

    func load() async {
        guard let url = url else { return }
        let key = url.absoluteString as NSString
        if let c = LogoCache.shared.object(forKey: key) { img = c; return }
        guard let (data, resp) = try? await URLSession.shared.data(from: url),
              (resp as? HTTPURLResponse)?.statusCode == 200, let ui = UIImage(data: data) else { return }
        LogoCache.shared.setObject(ui, forKey: key)
        withAnimation(.easeOut(duration: 0.25)) { img = ui }
    }
}

struct ValueRow<Trailing: View>: View {
    @EnvironmentObject var store: Store
    var tk: String
    var sub: String?
    var dot: Color?
    let trailing: Trailing

    init(_ tk: String, sub: String? = nil, dot: Color? = nil, @ViewBuilder trailing: () -> Trailing) {
        self.tk = tk
        self.sub = sub
        self.dot = dot
        self.trailing = trailing()
    }

    var body: some View {
        let it = store.item(tk)
        HStack(spacing: 11) {
            Logo(item: it, domain: store.quote(tk)?.web, size: 40)
            VStack(alignment: .leading, spacing: 2) {
                Text(it.name).font(.system(size: 15, weight: .semibold)).foregroundStyle(Color.ink).lineLimit(1)
                HStack(spacing: 4) {
                    if let dot = dot { Circle().fill(dot).frame(width: 7, height: 7) }
                    Text(sub ?? [it.sym, it.sub.isEmpty ? it.pays : it.sub].filter { !$0.isEmpty }.joined(separator: " · "))
                        .font(.caption).foregroundStyle(Color.sec).lineLimit(1)
                }
            }
            Spacer(minLength: 6)
            trailing
        }
        .padding(.vertical, 6)
        .contentShape(Rectangle())
    }
}

extension ValueRow where Trailing == PriceChange {
    init(_ tk: String, sub: String? = nil, dot: Color? = nil) {
        self.init(tk, sub: sub, dot: dot) { PriceChange(tk: tk) }
    }
}

struct PriceChange: View {
    @EnvironmentObject var store: Store
    var tk: String
    var period: String = "d1"

    var body: some View {
        let p = store.lastPrice(tk)
        let ch: Double? = period == "d1" ? store.dayChange(tk) : store.quote(tk)?.perf[period]
        VStack(alignment: .trailing, spacing: 3) {
            Text(p.map { Fmt.money($0.0, $0.1) } ?? "–").font(.system(size: 15, weight: .bold).monospacedDigit()).foregroundStyle(Color.ink)
            ChangeBadge(value: ch)
        }
    }
}

struct Notes3: View {
    var q: Double?
    var p: Double?
    var v: Double?
    var body: some View {
        HStack(spacing: 3) { NotePill(value: q); NotePill(value: p); NotePill(value: v) }
    }
}

/// Barre signée centrée sur zéro (performances, sensibilités).
struct SignedBar: View {
    var label: String
    var value: Double?
    var maxAbs: Double
    var text: String
    var labelWidth: CGFloat = 46

    var body: some View {
        HStack(spacing: 8) {
            Text(label).font(.caption).foregroundStyle(Color.sec).frame(width: labelWidth, alignment: .leading).lineLimit(1)
            GeometryReader { g in
                let half = g.size.width / 2
                let w = value.map { min(half, abs($0) / max(maxAbs, 0.0001) * half) } ?? 0
                ZStack(alignment: .leading) {
                    RoundedRectangle(cornerRadius: 6).fill(Color.deep.opacity(0.06))
                    Rectangle().fill(Color.rule).frame(width: 1).offset(x: half)
                    if let v = value {
                        RoundedRectangle(cornerRadius: 6).fill(v >= 0 ? Color.up : Color.down)
                            .frame(width: w)
                            .offset(x: v >= 0 ? half : half - w)
                    }
                }
            }
            .frame(height: 12)
            Text(text).font(.system(size: 13, weight: .bold).monospacedDigit()).foregroundStyle(Fmt.color(value))
                .frame(width: 66, alignment: .trailing)
        }
    }
}

struct Bullets: View {
    var items: [String]
    var color: Color = .flat
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            ForEach(Array(items.enumerated()), id: \.offset) { _, t in
                HStack(alignment: .firstTextBaseline, spacing: 9) {
                    RoundedRectangle(cornerRadius: 2).fill(color).frame(width: 8, height: 8)
                    Text(t).font(.subheadline).foregroundStyle(Color.ink).fixedSize(horizontal: false, vertical: true)
                }
            }
        }
    }
}

extension View {
    /// Vignette « flottante » : ombre douce en clair, halo sombre plus marqué en mode sombre.
    func floating(_ scheme: ColorScheme) -> some View {
        self.shadow(color: Color.black.opacity(scheme == .dark ? 0.7 : 0.10), radius: scheme == .dark ? 3 : 1.5, x: 0, y: 1)
    }

    func sandBackground() -> some View {
        self.background(Color.sand.ignoresSafeArea())
    }
}

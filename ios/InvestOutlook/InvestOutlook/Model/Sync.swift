import Foundation
import Security

/// Jeton GitHub gardé dans le trousseau du téléphone.
enum Keychain {
    static func get(_ key: String) -> String? {
        let q: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
                                kSecAttrAccount as String: key,
                                kSecReturnData as String: true,
                                kSecMatchLimit as String: kSecMatchLimitOne]
        var out: AnyObject?
        guard SecItemCopyMatching(q as CFDictionary, &out) == errSecSuccess, let d = out as? Data else { return nil }
        return String(data: d, encoding: .utf8)
    }

    static func set(_ key: String, _ value: String?) {
        let base: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrAccount as String: key]
        SecItemDelete(base as CFDictionary)
        guard let v = value, !v.isEmpty else { return }
        var add = base
        add[kSecValueData as String] = Data(v.utf8)
        add[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlock
        SecItemAdd(add as CFDictionary, nil)
    }
}

/// Fichiers privés (listes, plus tard transactions) dans le dépôt GitHub PRIVÉ invest-prive, via l'API contents.
/// Même fichier listes.json que le site : les listes sont communes à l'app et au site.
enum GitHubSync {
    static let repo = "EmileviardotFO/invest-prive"

    enum SyncError: LocalizedError {
        case http(Int)
        var errorDescription: String? {
            switch self {
            case .http(let c):
                if c == 401 { return "jeton refusé ou expiré" }
                if c == 404 { return "dépôt invest-prive introuvable (ou jeton sans accès)" }
                if c == 409 || c == 422 { return "conflit, réessayer" }
                return "GitHub \(c)"
            }
        }
    }

    static func request(_ path: String, token: String) -> URLRequest {
        var r = URLRequest(url: URL(string: "https://api.github.com/repos/\(repo)/contents/\(path)")!)
        r.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        r.setValue("application/vnd.github+json", forHTTPHeaderField: "Accept")
        r.cachePolicy = .reloadIgnoringLocalCacheData
        r.timeoutInterval = 20
        return r
    }

    struct Remote {
        var data: Data
        var sha: String
    }

    static func get(_ path: String, token: String) async throws -> Remote? {
        let (d, resp) = try await URLSession.shared.data(for: request(path, token: token))
        let code = (resp as? HTTPURLResponse)?.statusCode ?? 0
        if code == 404 {
            // 404 = fichier absent si le dépôt répond ; on vérifie que le dépôt lui-même est joignable
            var r = URLRequest(url: URL(string: "https://api.github.com/repos/\(repo)")!)
            r.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
            let (_, rr) = try await URLSession.shared.data(for: r)
            if (rr as? HTTPURLResponse)?.statusCode == 200 { return nil }
            throw SyncError.http(404)
        }
        guard code == 200, let j = JSON.decode(d), let c = j["content"].str, let sha = j["sha"].str,
              let data = Data(base64Encoded: c, options: .ignoreUnknownCharacters) else { throw SyncError.http(code) }
        return Remote(data: data, sha: sha)
    }

    static func put(_ path: String, data: Data, sha: String?, token: String, message: String) async throws -> String {
        var r = request(path, token: token)
        r.httpMethod = "PUT"
        var body: [String: Any] = ["message": message, "content": data.base64EncodedString()]
        if let sha = sha { body["sha"] = sha }
        r.httpBody = try JSONSerialization.data(withJSONObject: body)
        let (d, resp) = try await URLSession.shared.data(for: r)
        let code = (resp as? HTTPURLResponse)?.statusCode ?? 0
        guard code == 200 || code == 201, let j = JSON.decode(d), let s = j["content"]["sha"].str else { throw SyncError.http(code) }
        return s
    }
}

struct ListsDoc: Codable {
    var updated: String
    var lists: [FollowList]
}

enum ISO {
    static let f: ISO8601DateFormatter = {
        let f = ISO8601DateFormatter()
        f.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        return f
    }()

    static func now() -> String { f.string(from: Date()) }
}

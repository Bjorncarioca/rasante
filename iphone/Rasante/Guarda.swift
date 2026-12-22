import Foundation
import Security

/// A senha deste aparelho fica nas Chaves do iPhone, e só neste aparelho; o endereço do servidor vem fixo no aplicativo.
enum Guarda {
    static let servidor = "https://admin.galdur.com.br/rasante/ws"
    private static let base: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: "com.rasante.app", kSecAttrAccount as String: "aparelho"]

    static var senha: String? {
        get {
            #if DEBUG
            if let s = UserDefaults.standard.string(forKey: "prova-senha") { return s }
            #endif
            var r: AnyObject?; let q = base.merging([kSecReturnData as String: true, kSecMatchLimit as String: kSecMatchLimitOne]) { $1 }
            guard SecItemCopyMatching(q as CFDictionary, &r) == errSecSuccess, let d = r as? Data else { return nil }
            return String(data: d, encoding: .utf8)
        }
        set {
            SecItemDelete(base as CFDictionary); guard let v = newValue else { return }
            SecItemAdd(base.merging([kSecValueData as String: Data(v.utf8), kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly]) { $1 } as CFDictionary, nil)
        }
    }

    /// O único endereço a que o aplicativo obedece; na montagem de prova, também o servidor da própria máquina.
    static func vale(_ s: String) -> Bool {
        #if DEBUG
        if s == "http://127.0.0.1:8790" { return true }
        #endif
        return s == servidor
    }

    static var endereco: URL {
        #if DEBUG
        if let s = UserDefaults.standard.string(forKey: "prova-servidor") { return URL(string: s)! }
        #endif
        return URL(string: servidor.replacingOccurrences(of: "https", with: "wss"))!
    }
}

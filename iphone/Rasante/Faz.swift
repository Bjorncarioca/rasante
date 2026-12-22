import Contacts
import EventKit
import UIKit

/// O que o iPhone deixa um aplicativo fazer por ela: abrir no lugar certo, deixar pronto, anotar. Quem confere o que chegou é daqui.
@MainActor
enum Faz {
    typealias Resposta = (erro: String?, diz: String?)
    static let atalhoMusica = "Rasante Música", atalhoBluetooth = "Rasante Bluetooth"
    private static let certo: Resposta = (nil, nil)
    private static func nao(_ t: String) -> Resposta { (t, nil) }
    private static var aberto: UIApplication { .shared }
    private static func tem(_ esquema: String) -> Bool { aberto.canOpenURL(URL(string: esquema + "://")!) }
    private static func guardado(_ k: String) -> Bool { UserDefaults.standard.bool(forKey: k) }

    /// O que há neste iPhone, para a IA saber com o que conta. Só nomes.
    static func tem() -> [String] {
        var l: [String] = []; for (e, n) in [("comgooglemaps", "gmaps"), ("waze", "waze"), ("spotify", "spotify"), ("whatsapp", "whatsapp")] where tem(e) { l.append(n) }
        for k in ["atalho_musica", "atalho_bluetooth"] where guardado(k) { l.append(k) }
        for k in ["casa", "trabalho"] where !(UserDefaults.standard.string(forKey: k) ?? "").isEmpty { l.append("endereco_" + k) }
        return l
    }

    static func faz(_ m: [String: Any]) async -> Resposta {
        let q = m["o_que"] as? String ?? "", x = (m["x"] as? String ?? "").trimmingCharacters(in: .whitespacesAndNewlines), texto = m["texto"] as? String ?? ""
        switch q {
        case "abrir":
            guard let u = URL(string: x), u.scheme == "https", u.host != nil else { return nao("Esse endereço não abre.") }
            return await abre(u)
        case "navegar", "rota": return await caminho(x, andando: q == "navegar", com: m["com"] as? String)
        case "procurar": return await abre(tem("comgooglemaps") ? link("comgooglemaps://", ["q": x]) : link("maps://", ["q": x]))
        case "mensagem":
            let t = await telefone(x); guard let numero = t.0 else { return nao(t.1) }
            return await abre(tem("whatsapp") ? link("whatsapp://send", ["phone": numero, "text": texto]) : URL(string: "sms:+\(numero)&body=" + limpo(texto)))
        case "ligar":
            let t = await telefone(x); guard let numero = t.0 else { return nao(t.1) }
            return await abre(URL(string: "tel:+" + numero))
        case "lembrete": return await lembrete(texto, m["quando"] as? String ?? "")
        case "evento": return await evento(texto, m["quando"] as? String ?? "", m["minutos"] as? Int ?? 60)
        case "musica":
            if !x.isEmpty { return await abre(tem("spotify") ? URL(string: "spotify:search:" + limpo(x)) : link("https://music.apple.com/br/search", ["term": x])) }
            if guardado("atalho_musica") { return await atalho(atalhoMusica) }
            return await abre(URL(string: tem("spotify") ? "spotify://" : "music://"))
        case "bluetooth": return guardado("atalho_bluetooth") ? await atalho(atalhoBluetooth) : nao("O iPhone só liga o Bluetooth por um atalho seu. Nos Ajustes do Rasante explico como criar, uma vez só.")
        case "atalho": return await atalho(x)
        default: return nao("Isso o iPhone não deixa fazer.")
        }
    }

    // MARK: endereços

    private static func limpo(_ t: String) -> String { t.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? "" }

    private static func link(_ base: String, _ q: KeyValuePairs<String, String>) -> URL? { URL(string: base + "?" + q.map { $0.key + "=" + limpo($0.value) }.joined(separator: "&")) }

    private static func abre(_ u: URL?) async -> Resposta {
        guard let u else { return nao("Esse endereço não abre.") }
        #if DEBUG
        print("PROVA abre", u.absoluteString)
        #endif
        return await aberto.open(u) ? certo : nao("O iPhone não abriu.")
    }

    private static func atalho(_ nome: String) async -> Resposta { await abre(link("shortcuts://x-callback-url/run-shortcut", ["name": nome, "x-success": "rasante://voltei", "x-cancel": "rasante://voltei", "x-error": "rasante://voltei"])) }

    private static func caminho(_ onde: String, andando: Bool, com: String?) async -> Resposta {
        var x = onde; let k = simples(onde)
        if k == "casa" || k == "trabalho" { x = UserDefaults.standard.string(forKey: k) ?? ""; if x.isEmpty { return nao("Ainda não sei o endereço \(k == "casa" ? "da sua casa" : "do seu trabalho"). Escreva nos Ajustes do Rasante.") } }
        if com == "waze", tem("waze") { return await abre(link("https://waze.com/ul", ["q": x, "navigate": andando ? "yes" : "no"])) }
        if tem("comgooglemaps") { return await abre(link("https://www.google.com/maps/dir/", andando ? ["api": "1", "travelmode": "driving", "destination": x, "dir_action": "navigate"] : ["api": "1", "travelmode": "driving", "destination": x])) }
        return await abre(link("maps://", ["daddr": x, "dirflg": "d"]))
    }

    // MARK: pessoas. O número não sai do iPhone: o servidor só conhece o nome que ela disse.

    private static func simples(_ t: String) -> String { t.folding(options: [.diacriticInsensitive, .caseInsensitive], locale: Locale(identifier: "pt-BR")).lowercased() }

    static func internacional(_ t: String) -> String? {
        var d = t.filter(\.isASCII).filter(\.isNumber); if t.trimmingCharacters(in: .whitespaces).hasPrefix("+") { return d.count >= 8 ? d : nil }
        while d.hasPrefix("0") { d.removeFirst() }
        return d.count == 10 || d.count == 11 ? "55" + d : d.count == 12 || d.count == 13 ? d : nil
    }

    private static func telefone(_ quem: String) async -> (String?, String) {
        if quem.filter(\.isNumber).count >= 8 { return (internacional(quem), "Esse número não parece completo: diga com o DDD.") }
        let loja = CNContactStore(); guard (try? await loja.requestAccess(for: .contacts)) == true else { return (nil, "Falta liberar os contatos nos Ajustes do iPhone, em Rasante.") }
        let nome = simples(quem).split(separator: " ").drop { ["o", "a", "meu", "minha", "pro", "pra"].contains($0) }.joined(separator: " "); guard !nome.isEmpty else { return (nil, "Para quem?") }
        let quer = [CNContactGivenNameKey, CNContactFamilyNameKey, CNContactNicknameKey, CNContactOrganizationNameKey, CNContactPhoneNumbersKey] as [CNKeyDescriptor], pedido = CNContactFetchRequest(keysToFetch: quer)
        let achados: [(Int, String, String)] = await Task.detached {
            var l: [(Int, String, String)] = []
            try? loja.enumerateContacts(with: pedido) { c, _ in
                let cheio = [c.givenName, c.familyName].filter { !$0.isEmpty }.joined(separator: " "), nomes = [cheio, c.givenName, c.nickname, c.organizationName].map { $0.folding(options: [.diacriticInsensitive, .caseInsensitive], locale: Locale(identifier: "pt-BR")).lowercased() }.filter { !$0.isEmpty }
                let nota = nomes.contains(nome) ? 2 : nomes.contains { (" " + $0 + " ").contains(" " + nome + " ") } ? 1 : 0; guard nota > 0 else { return }
                let celular = c.phoneNumbers.first { [CNLabelPhoneNumberMobile, CNLabelPhoneNumberiPhone].contains($0.label ?? "") } ?? c.phoneNumbers.first
                if let n = celular?.value.stringValue { l.append((nota, cheio.isEmpty ? c.organizationName : cheio, n)) }
            }
            return l
        }.value
        let melhor = achados.map(\.0).max() ?? 0, l = achados.filter { $0.0 == melhor }; var numeros: [String: String] = [:]; for (_, n, t) in l { if let i = internacional(t) { numeros[i] = n } }
        if numeros.count == 1 { return (numeros.first!.key, "") }
        return (nil, l.isEmpty ? "Não achei \(quem) nos seus contatos." : numeros.isEmpty ? "O número de \(quem) está sem o DDD na agenda." : "Há mais de um: \(Set(numeros.values).sorted().prefix(3).joined(separator: ", ")). Diga o nome inteiro.")
    }

    // MARK: agenda

    private static let loja = EKEventStore()
    private static let ler: DateFormatter = { let f = DateFormatter(); f.locale = Locale(identifier: "en_US_POSIX"); f.dateFormat = "yyyy-MM-dd HH:mm"; return f }()
    private static let dizer: DateFormatter = { let f = DateFormatter(); f.locale = Locale(identifier: "pt-BR"); f.setLocalizedDateFormatFromTemplate("EEEEdMMMMHHmm"); return f }()

    private static func lembrete(_ t: String, _ quando: String) async -> Resposta {
        guard let d = ler.date(from: quando) else { return nao("Não entendi a hora do lembrete.") }
        guard (try? await loja.requestFullAccessToReminders()) == true else { return nao("Falta liberar os lembretes nos Ajustes do iPhone, em Rasante.") }
        let r = EKReminder(eventStore: loja); r.title = t; r.calendar = loja.defaultCalendarForNewReminders(); r.dueDateComponents = Calendar.current.dateComponents([.year, .month, .day, .hour, .minute], from: d); r.addAlarm(EKAlarm(absoluteDate: d))
        do { try loja.save(r, commit: true); return (nil, "Lembrete para \(dizer.string(from: d)).") } catch { return nao("O iPhone não guardou o lembrete.") }
    }

    private static func evento(_ t: String, _ quando: String, _ minutos: Int) async -> Resposta {
        guard let d = ler.date(from: quando) else { return nao("Não entendi a hora do compromisso.") }
        guard (try? await loja.requestWriteOnlyAccessToEvents()) == true else { return nao("Falta liberar o calendário nos Ajustes do iPhone, em Rasante.") }
        let e = EKEvent(eventStore: loja); e.title = t; e.startDate = d; e.endDate = d.addingTimeInterval(Double(max(5, minutos)) * 60); e.calendar = loja.defaultCalendarForNewEvents
        do { try loja.save(e, span: .thisEvent); return (nil, "Na agenda: \(dizer.string(from: d)).") } catch { return nao("O iPhone não guardou o compromisso.") }
    }
}

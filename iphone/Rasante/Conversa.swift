import SwiftUI

/// A conversa com o servidor, e quem decide a hora de ouvir, falar e fazer.
@MainActor
final class Conversa: ObservableObject {
    static let eu = Conversa()
    @Published var pareado = Guarda.senha != nil
    @Published var parado = true
    @Published var convite: (servidor: String, codigo: String)?
    @Published var aviso = ""
    @Published var querDigitar = false

    /// A folha onde a ave voa. O que chega antes de ela ficar pronta espera na fila.
    var ave: (([String: Any]) -> Void)? { didSet { if ave != nil { fila.forEach { ave?($0) }; fila = [] } } }
    private var fila: [[String: Any]] = [], linha: URLSessionWebSocketTask?, ligado = false, vez = 0
    private var espera: [[String: Any]] = [], depois: [[String: Any]] = [], depoisEm = Date.distantPast, foiAoFundo = false, conversando = false, abriuAoChegar = false, chamadoEm = Date.distantPast
    private let ouvido = Ouvido(), boca = Boca()

    private init() {
        ouvido.comecou = { [weak self] in self?.parado = false; self?.mostra(["tipo": "estado", "estado": "ouvindo"]) }
        ouvido.parcial = { [weak self] t in self?.mostra(["tipo": "legenda", "texto": t, "fim": false]) }
        ouvido.volume = { [weak self] v in self?.mostra(["tipo": "voz", "volume": v, "graves": v * 0.8, "agudos": v * 0.5]) }
        ouvido.frase = { [weak self] t in
            guard let self else { return }
            if t.isEmpty { self.descansar(); return }
            self.mostra(["tipo": "legenda", "texto": t, "fim": true]); self.envia(["tipo": "fala", "texto": t])
        }
        ouvido.erro = { [weak self] t in self?.mostra(["tipo": "responder", "texto": t]); self?.descansar() }
        boca.acabou = { [weak self] in self?.ouvirDeNovo() }
    }

    func mostra(_ m: [String: Any]) { if let ave { ave(m) } else { fila.append(m); if fila.count > 40 { fila.removeFirst() } } }

    // MARK: chamar, pedir, parar

    func chamar() {
        guard pareado else { return }
        boca.calar(); conversando = true; parado = false; chamadoEm = Date(); mostra(["tipo": "estado", "estado": "chegando"]); liga()
        #if DEBUG
        if UserDefaults.standard.bool(forKey: "prova-mudo") { return }
        #endif
        Task { if let porque = await ouvido.permite() { mostra(["tipo": "responder", "texto": porque]); descansar() } else { ouvido.comecar() } }
    }

    func pedir(_ t: String) {
        guard pareado else { return }
        ouvido.parar(); boca.calar(); parado = false; mostra(["tipo": "legenda", "texto": t, "fim": true]); envia(["tipo": "pedido", "texto": t])
    }

    func parar() { ouvido.parar(); boca.calar(); depois = []; envia(["tipo": "acao", "acao": "parar"]); descansar() }

    private func descansar() { ouvido.parar(); conversando = false; parado = true; mostra(["tipo": "limpar", "so": "legenda"]); mostra(Self.quieto) }

    /// A etiqueta quando ele não está ouvindo: dizer «Ouvindo» seria mentira.
    static let quieto: [String: Any] = ["tipo": "estado", "estado": "pronto", "texto": "Pronto"]

    /// Respondeu, e ela ainda está aqui: ouve mais um pouco, sem precisar tocar de novo.
    private func ouvirDeNovo() { if conversando && UIApplication.shared.applicationState == .active { ouvido.comecar() } else { parado = true; mostra(Self.quieto) } }

    func acao(_ a: String) {
        switch a {
        case "digitar": querDigitar = true
        case "parar", "sair": parar()
        case "pode": envia(["tipo": "fala", "texto": "pode"])
        case "nao": envia(["tipo": "fala", "texto": "não"])
        case let p where p.hasPrefix("pedido:"): pedir(String(p.dropFirst(7)))
        default: break
        }
    }

    // MARK: o que muda por fora

    func mudou(_ f: ScenePhase) {
        if f == .background { foiAoFundo = true; ouvido.parar(); boca.calar(); return }
        guard f == .active else { return }
        #if DEBUG
        if !abriuAoChegar, let l = UserDefaults.standard.string(forKey: "prova-link"), let u = URL(string: l) { abriuAoChegar = true; chegou(u); print("PROVA convite", convite != nil, aviso); parear(); Task { try? await Task.sleep(for: .seconds(3)); print("PROVA pareado", pareado, aviso) }; return }
        if !abriuAoChegar, let p = UserDefaults.standard.string(forKey: "prova-pedido") { abriuAoChegar = true; pareado = true; Task { try? await Task.sleep(for: .seconds(2)); pedir(p) }; return }
        #endif
        if foiAoFundo, !depois.isEmpty, Date().timeIntervalSince(depoisEm) < 600 {
            foiAoFundo = false; let o = depois.removeFirst(); Task { try? await Task.sleep(for: .milliseconds(500)); if let e = await Faz.faz(o).erro { responde(e) } }; return
        }
        if foiAoFundo, Date().timeIntervalSince(chamadoEm) > 3 { descansar() }      // voltou de outro aplicativo: não sai ouvindo sozinho. Chamado pela Siri ou pelo botão, sim
        foiAoFundo = false
        if pareado { liga() }
    }

    func chegou(_ u: URL) {
        guard u.scheme == "rasante" else { return }
        guard u.host == "parear", let q = URLComponents(url: u, resolvingAgainstBaseURL: false)?.queryItems else { return }      // rasante://voltei: o Atalhos terminou, e nada mais
        let v = { (n: String) in q.first { $0.name == n }?.value ?? "" }
        guard Guarda.vale(v("servidor")), v("codigo").range(of: #"^[\w-]{8,64}$"#, options: .regularExpression) != nil else { aviso = "Este código não serve."; return }
        convite = (v("servidor"), v("codigo"))
    }

    func parear() {
        guard let c = convite else { return }
        convite = nil; aviso = "Pareando…"
        var r = URLRequest(url: URL(string: c.servidor.replacingOccurrences(of: "http", with: "ws") + (c.servidor.hasSuffix("/ws") ? "" : "/rasante/ws"))!); r.setValue("Codigo " + c.codigo, forHTTPHeaderField: "Authorization"); r.setValue(UIDevice.current.model, forHTTPHeaderField: "X-Aparelho")
        let w = URLSession.shared.webSocketTask(with: r); w.resume()
        Task {
            do {
                if case .string(let t) = try await w.receive(), let m = try JSONSerialization.jsonObject(with: Data(t.utf8)) as? [String: Any], let s = m["senha"] as? String { Guarda.senha = s; pareado = Guarda.senha != nil; aviso = pareado ? "" : "O iPhone não deixou guardar a senha."; if pareado { liga() } } else { aviso = "O código venceu. Peça outro." }
            } catch { aviso = "Não consegui falar com o servidor." }
            w.cancel(with: .normalClosure, reason: nil)
        }
    }

    func desparear() { desliga(); Guarda.senha = nil; pareado = false; descansar() }

    // MARK: a linha

    private func liga() {
        guard linha == nil, let s = Guarda.senha else { return }
        var r = URLRequest(url: Guarda.endereco); r.setValue("Bearer " + s, forHTTPHeaderField: "Authorization"); r.timeoutInterval = 12
        vez += 1; let esta = vez, w = URLSession.shared.webSocketTask(with: r); linha = w; w.resume(); manda(ola()); Task { await self.escuta(w, esta) }
    }

    private func desliga() { vez += 1; linha?.cancel(with: .goingAway, reason: nil); linha = nil; ligado = false }

    private func ola() -> [String: Any] { ["tipo": "ola", "sistema": "ios", "versao": Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "", "tem": Faz.tem()] }

    /// Mudou um ajuste: o servidor fica sabendo na próxima linha.
    func contarDeNovo() { if linha != nil { desliga(); liga() } }

    private func escuta(_ w: URLSessionWebSocketTask, _ esta: Int) async {
        do {
            while esta == vez {
                guard case .string(let t) = try await w.receive(), let m = try JSONSerialization.jsonObject(with: Data(t.utf8)) as? [String: Any] else { continue }
                if esta == vez { recebeu(m) }
            }
        } catch {
            guard esta == vez else { return }
            linha = nil; ligado = false
            if (w.response as? HTTPURLResponse)?.statusCode == 401 { Guarda.senha = nil; pareado = false; aviso = "Este iPhone foi despareado. Peça outro código."; return }
            if !espera.isEmpty { espera = []; responde("Sem internet agora. Tente de novo.") }
        }
    }

    private func manda(_ m: [String: Any]) {
        guard let d = try? JSONSerialization.data(withJSONObject: m), let t = String(data: d, encoding: .utf8) else { return }
        linha?.send(.string(t)) { _ in }
    }

    private static let relogio: DateFormatter = { let f = DateFormatter(); f.locale = Locale(identifier: "en_US_POSIX"); f.dateFormat = "yyyy-MM-dd HH:mm"; return f }()

    private func envia(_ m: [String: Any]) {
        let m = m.merging(["agora": Self.relogio.string(from: Date())]) { $1 }
        if ligado { manda(m) } else { espera.append(m); liga() }
    }

    private func responde(_ t: String) { mostra(["tipo": "responder", "texto": t]); fala(t) }

    private func fala(_ t: String) { ouvido.parar(); if UserDefaults.standard.object(forKey: "falar") as? Bool ?? true { boca.dizer(t) } else { ouvirDeNovo() } }

    private func recebeu(_ m: [String: Any]) {
        let tipo = m["tipo"] as? String ?? "", texto = m["texto"] as? String ?? ""
        switch tipo {
        case "estado":
            if !ligado { ligado = true; let l = espera; espera = []; l.forEach(manda) }
            mostra(m["estado"] as? String == "ouvindo" && !ouvido.ouvindo ? Self.quieto : m); if m["estado"] as? String == "pronto", !boca.falando { Task { try? await Task.sleep(for: .milliseconds(700)); if !boca.falando && !ouvido.ouvindo { ouvirDeNovo() } } }
        case "fazer":
            Task {
                let r = await Faz.faz(m); var v: [String: Any] = ["id": m["id"] ?? 0]
                if let e = r.erro { v["erro"] = e }; if let d = r.diz { v["diz"] = d }
                manda(v)
            }
        case "depois": depois = m["ordens"] as? [[String: Any]] ?? []; depoisEm = Date()
        case "responder": mostra(m); fala(texto)
        case "perguntar": conversando = true; mostra(["tipo": "responder", "texto": texto]); fala(texto)
        case "calar": boca.calar()
        case "fechar": if !texto.isEmpty { mostra(["tipo": "responder", "texto": texto]) }; desliga(); descansar()
        default: mostra(m)
        }
    }
}

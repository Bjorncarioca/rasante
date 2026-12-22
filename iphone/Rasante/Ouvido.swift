import AVFoundation
import Speech

/// Ouve uma frase e diz quando ela acabou. O som é transcrito pelo iPhone; ao servidor só vai o texto.
@MainActor
final class Ouvido {
    var comecou: () -> Void = {}, parcial: (String) -> Void = { _ in }, frase: (String) -> Void = { _ in }, volume: (Float) -> Void = { _ in }, erro: (String) -> Void = { _ in }
    private(set) var ouvindo = false
    private let motor = AVAudioEngine(), quem = SFSpeechRecognizer(locale: Locale(identifier: "pt-BR"))
    private var pedido: SFSpeechAudioBufferRecognitionRequest?, tarefa: SFSpeechRecognitionTask?, relogio: Task<Void, Never>?, texto = "", vez = 0
    private let pausa = 1.1, paciencia = 9.0                   // segundos de silêncio que fecham a frase; quanto espera ela começar

    /// Nulo: pode ouvir. Senão, o que falta, em palavras dela.
    func permite() async -> String? {
        let fala = await withCheckedContinuation { c in SFSpeechRecognizer.requestAuthorization { c.resume(returning: $0) } }
        guard fala == .authorized else { return "Falta liberar o reconhecimento de fala nos Ajustes do iPhone, em Rasante." }
        return await AVAudioApplication.requestRecordPermission() ? nil : "Falta liberar o microfone nos Ajustes do iPhone, em Rasante."
    }

    func comecar() {
        guard !ouvindo else { return }
        guard let quem, quem.isAvailable else { erro("O reconhecimento de fala não está disponível agora. Digite o pedido."); return }
        do {
            let s = AVAudioSession.sharedInstance(); try s.setCategory(.playAndRecord, mode: .default, options: [.duckOthers, .defaultToSpeaker, .allowBluetooth]); try s.setActive(true, options: .notifyOthersOnDeactivation)
            let entra = motor.inputNode, forma = entra.outputFormat(forBus: 0)
            guard forma.sampleRate > 0, forma.channelCount > 0 else { erro("Não achei o microfone."); return }
            let p = SFSpeechAudioBufferRecognitionRequest(); p.shouldReportPartialResults = true; p.addsPunctuation = true; p.contextualStrings = ["Rasante", "WhatsApp", "Waze", "Spotify", "Bluetooth"]; if quem.supportsOnDeviceRecognition { p.requiresOnDeviceRecognition = true }
            pedido = p; texto = ""; vez += 1; let esta = vez
            Self.grampear(entra, forma, p) { [weak self] v in Task { @MainActor in if self?.vez == esta { self?.volume(v) } } }
            motor.prepare(); try motor.start(); ouvindo = true; comecou(); contar(paciencia)
            tarefa = quem.recognitionTask(with: p) { [weak self] r, e in
                let t = r?.bestTranscription.formattedString, fim = r?.isFinal ?? false
                Task { @MainActor in self?.ouviu(t, fim, e != nil, esta) }
            }
        } catch { parar(); erro("Não consegui ligar o microfone. Digite o pedido.") }
    }

    /// Fora do ator principal: quem chama isto é a linha do som.
    private nonisolated static func grampear(_ n: AVAudioInputNode, _ f: AVAudioFormat, _ p: SFSpeechAudioBufferRecognitionRequest, _ conta: @escaping @Sendable (Float) -> Void) {
        n.removeTap(onBus: 0)
        n.installTap(onBus: 0, bufferSize: 2048, format: f) { b, _ in
            p.append(b); guard let x = b.floatChannelData?[0] else { return }
            var s: Float = 0; for i in 0..<Int(b.frameLength) { s += x[i] * x[i] }
            conta(min(1, (s / Float(max(1, b.frameLength))).squareRoot() * 9))
        }
    }

    private func ouviu(_ t: String?, _ fim: Bool, _ caiu: Bool, _ esta: Int) {
        guard esta == vez, ouvindo else { return }
        if let t, !t.isEmpty, t != texto { texto = t; parcial(t); contar(pausa) }
        if fim || caiu { fechar() }
    }

    private func contar(_ s: Double) { relogio?.cancel(); relogio = Task { try? await Task.sleep(for: .seconds(s)); if !Task.isCancelled { fechar() } } }

    private func fechar() { let t = texto; parar(); frase(t) }

    func parar() {
        relogio?.cancel(); relogio = nil; guard ouvindo || tarefa != nil else { return }
        ouvindo = false; vez += 1; motor.stop(); motor.inputNode.removeTap(onBus: 0); pedido?.endAudio(); tarefa?.cancel(); pedido = nil; tarefa = nil; texto = ""
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
    }
}

/// Fala a resposta, com a voz do próprio iPhone.
@MainActor
final class Boca: NSObject, AVSpeechSynthesizerDelegate {
    var acabou: () -> Void = {}
    private(set) var falando = false
    private let voz = AVSpeechSynthesizer()

    override init() { super.init(); voz.delegate = self }

    func dizer(_ t: String) {
        voz.stopSpeaking(at: .immediate); let u = AVSpeechUtterance(string: t); u.voice = Self.melhor; u.rate = 0.53; falando = true
        try? AVAudioSession.sharedInstance().setCategory(.playback, options: .duckOthers); try? AVAudioSession.sharedInstance().setActive(true); voz.speak(u)
    }

    private static let melhor = AVSpeechSynthesisVoice.speechVoices().filter { $0.language == "pt-BR" }.max { $0.quality.rawValue < $1.quality.rawValue } ?? AVSpeechSynthesisVoice(language: "pt-BR")

    func calar() { falando = false; voz.stopSpeaking(at: .immediate) }

    nonisolated func speechSynthesizer(_ s: AVSpeechSynthesizer, didFinish u: AVSpeechUtterance) { Task { @MainActor in if self.falando { self.falando = false; self.acabou() } } }
}

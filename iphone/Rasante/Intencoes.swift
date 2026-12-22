import AppIntents

/// «E aí Siri, chamar o Rasante», o botão de Ação e o toque atrás do iPhone passam por aqui.
struct ChamarRasante: AppIntent {
    static let title: LocalizedStringResource = "Chamar o Rasante"
    static let description = IntentDescription("Abre o Rasante já ouvindo você.")
    static let openAppWhenRun = true

    @MainActor func perform() async throws -> some IntentResult { Conversa.eu.chamar(); return .result() }
}

struct PedirAoRasante: AppIntent {
    static let title: LocalizedStringResource = "Pedir ao Rasante"
    static let description = IntentDescription("Diz um pedido ao Rasante, e ele faz.")
    static let openAppWhenRun = true
    @Parameter(title: "Pedido", requestValueDialog: "O que você quer?") var pedido: String

    @MainActor func perform() async throws -> some IntentResult { Conversa.eu.pedir(pedido); return .result() }
}

struct AtalhosDoRasante: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: ChamarRasante(), phrases: ["Chamar o \(.applicationName)", "Chama o \(.applicationName)", "Falar com o \(.applicationName)", "Abrir o \(.applicationName)"], shortTitle: "Chamar", systemImageName: "mic.fill")
        AppShortcut(intent: PedirAoRasante(), phrases: ["Pedir ao \(.applicationName)", "Pede ao \(.applicationName)"], shortTitle: "Pedir", systemImageName: "text.bubble.fill")
    }
}

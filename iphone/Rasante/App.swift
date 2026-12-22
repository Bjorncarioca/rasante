import SwiftUI

/// O Rasante no iPhone: ouve, fala e abre as coisas no lugar certo. No iPhone nenhum aplicativo vê nem toca a tela dos outros.
@main
struct RasanteApp: App {
    @StateObject private var c = Conversa.eu
    @Environment(\.scenePhase) private var fase

    var body: some Scene {
        WindowGroup {
            Tela().environmentObject(c).preferredColorScheme(.dark).onOpenURL { c.chegou($0) }
        }
        .onChange(of: fase) { _, f in c.mudou(f) }
    }
}

struct Tela: View {
    @EnvironmentObject private var c: Conversa
    @State private var texto = ""
    @State private var ajustes = false
    @FocusState private var digitando: Bool

    var body: some View {
        ZStack(alignment: .bottom) {
            LinearGradient(colors: [Color(red: 0.10, green: 0.05, blue: 0.18), Color(red: 0.03, green: 0.02, blue: 0.07)], startPoint: .top, endPoint: .bottom).ignoresSafeArea()
            Ave().ignoresSafeArea()
            VStack(spacing: 14) {
                HStack {
                    Spacer()
                    Button { ajustes = true } label: { Image(systemName: "gearshape.fill").font(.title3).foregroundStyle(.white.opacity(0.7)).frame(width: 44, height: 44) }.accessibilityLabel("Ajustes")
                }
                Spacer()
                if !c.pareado { semConta } else if c.parado { convite }
                if c.pareado { entrada }
            }
            .padding(.horizontal, 16).padding(.bottom, 8)
        }
        .sheet(isPresented: $ajustes) { Ajustes().environmentObject(c) }
        .alert("Parear este iPhone?", isPresented: Binding(get: { c.convite != nil }, set: { if !$0 { c.convite = nil } })) {
            Button("Não", role: .cancel) { c.convite = nil }
            Button("Parear") { c.parear() }
        } message: { Text("Ele passa a obedecer à conta de quem gerou o código. Só continue se foi você que pediu.") }
        .onChange(of: c.querDigitar) { _, quer in if quer { digitando = true; c.querDigitar = false } }
    }

    private var semConta: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Falta parear").font(.headline)
            Text("Abra neste iPhone o link de parear que você recebeu, ou cole aqui. Ele vale dez minutos.").font(.subheadline).foregroundStyle(.white.opacity(0.75))
            HStack {
                TextField("rasante://parear…", text: $texto).textInputAutocapitalization(.never).autocorrectionDisabled().padding(10).background(.white.opacity(0.10), in: RoundedRectangle(cornerRadius: 12))
                Button("Parear") { if let u = URL(string: texto.trimmingCharacters(in: .whitespacesAndNewlines)) { c.chegou(u) }; texto = "" }.buttonStyle(.borderedProminent)
            }
            if !c.aviso.isEmpty { Text(c.aviso).font(.footnote).foregroundStyle(.orange) }
        }
        .padding(18).background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 22))
    }

    private var convite: some View {
        Button { c.chamar() } label: {
            Label("Toque para falar", systemImage: "mic.fill").font(.headline).padding(.horizontal, 26).frame(height: 56).background(Color(red: 0.95, green: 0.35, blue: 0.45), in: Capsule()).foregroundStyle(.white)
        }
        .accessibilityHint("O Rasante começa a ouvir")
    }

    private var entrada: some View {
        HStack(spacing: 8) {
            TextField("Ou digite o pedido", text: $texto).focused($digitando).submitLabel(.send).onSubmit(mandar).padding(.horizontal, 16).frame(height: 48).background(.white.opacity(0.10), in: Capsule())
            if !texto.isEmpty { Button(action: mandar) { Image(systemName: "arrow.up.circle.fill").font(.system(size: 36)) }.accessibilityLabel("Enviar pedido") }
        }
    }

    private func mandar() { let t = texto.trimmingCharacters(in: .whitespacesAndNewlines); texto = ""; digitando = false; if !t.isEmpty { c.pedir(t) } }
}

struct Ajustes: View {
    @EnvironmentObject private var c: Conversa
    @Environment(\.dismiss) private var fechar
    @AppStorage("casa") private var casa = ""
    @AppStorage("trabalho") private var trabalho = ""
    @AppStorage("falar") private var falar = true
    @AppStorage("atalho_musica") private var musica = false
    @AppStorage("atalho_bluetooth") private var bluetooth = false

    var body: some View {
        NavigationStack {
            Form {
                Section("Lugares") { TextField("Endereço de casa", text: $casa); TextField("Endereço do trabalho", text: $trabalho) }
                Section("Voz") { Toggle("Responder falando", isOn: $falar) }
                Section {
                    Toggle("Criei o «\(Faz.atalhoMusica)»", isOn: $musica); Toggle("Criei o «\(Faz.atalhoBluetooth)»", isOn: $bluetooth)
                    Button("Abrir o aplicativo Atalhos") { UIApplication.shared.open(URL(string: "shortcuts://create-shortcut")!) }
                } header: { Text("Música e Bluetooth") } footer: {
                    Text("O iPhone só deixa ligar o Bluetooth e dar play por um atalho seu. No aplicativo Atalhos, crie um com o nome «\(Faz.atalhoMusica)» e a ação «Reproduzir/Pausar» em «Reproduzir», e outro com o nome «\(Faz.atalhoBluetooth)» e a ação «Definir Bluetooth» em «Ativado». Depois marque aqui.")
                }
                Section { Text("Diga «E aí Siri, chamar o Rasante», ou ponha o Rasante no botão de Ação: Ajustes do iPhone, Botão de Ação, Atalho, Chamar o Rasante.").font(.footnote) } header: { Text("Chamar sem abrir") }
                if c.pareado { Section { Button("Desparear este iPhone", role: .destructive) { c.desparear(); fechar() } } }
            }
            .navigationTitle("Ajustes").toolbar { Button("Pronto") { fechar() } }
        }
        .onDisappear { c.contarDeNovo() }
    }
}

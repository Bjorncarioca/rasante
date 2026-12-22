import SwiftUI
import WebKit

/// A ave: o mesmo desenho do computador e do Android, numa folha transparente.
struct Ave: UIViewRepresentable {
    func makeCoordinator() -> Ponte { Ponte() }

    func makeUIView(context: Context) -> WKWebView {
        let c = WKWebViewConfiguration(), topo = (UIApplication.shared.connectedScenes.first as? UIWindowScene)?.windows.first?.safeAreaInsets.top ?? 54
        c.userContentController.add(context.coordinator, name: "ave"); c.userContentController.addUserScript(WKUserScript(source: "window.Android={acao:a=>webkit.messageHandlers.ave.postMessage(String(a)),areas(){},topo:()=>\(Int(topo) + 6),pronta(){}};", injectionTime: .atDocumentStart, forMainFrameOnly: true))
        c.setValue(true, forKey: "allowUniversalAccessFromFileURLs")
        let w = WKWebView(frame: .zero, configuration: c); w.isOpaque = false; w.backgroundColor = .clear; w.scrollView.backgroundColor = .clear; w.scrollView.isScrollEnabled = false; w.scrollView.contentInsetAdjustmentBehavior = .never; w.navigationDelegate = context.coordinator
        if let pasta = Bundle.main.resourceURL?.appendingPathComponent("camada") { w.loadFileURL(pasta.appendingPathComponent("celular.html"), allowingReadAccessTo: pasta) }
        return w
    }

    func updateUIView(_ w: WKWebView, context: Context) {}

    final class Ponte: NSObject, WKScriptMessageHandler, WKNavigationDelegate {
        func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) { if let a = m.body as? String { Conversa.eu.acao(a) } }

        func webView(_ w: WKWebView, didFinish n: WKNavigation!) {
            Conversa.eu.ave = { [weak w] m in
                guard let d = try? JSONSerialization.data(withJSONObject: m), let t = String(data: d, encoding: .utf8) else { return }
                w?.evaluateJavaScript("window.receba && window.receba(\(t.replacingOccurrences(of: "\u{2028}", with: " ").replacingOccurrences(of: "\u{2029}", with: " ")))")
            }
            Conversa.eu.mostra(Conversa.quieto)
        }

        /// A folha só mostra a ave: nenhum link abre nela.
        func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction) async -> WKNavigationActionPolicy { a.request.url?.isFileURL == true ? .allow : .cancel }

        func webViewWebContentProcessDidTerminate(_ w: WKWebView) { Conversa.eu.ave = nil; w.reload() }
    }
}

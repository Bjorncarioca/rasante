// Entrar com o e-mail: o mesmo formulário no painel e na chegada. Primeiro o e-mail; depois o código de seis números que chega nele. Quem fala com o servidor é a casca, e a senha do aparelho fica no cofre dela.
const EMAIL_BOM = /^[^\s@,<>]+@[^\s@,<>]+\.[a-z]{2,}$/i;
function formEntrar({ aoEntrar, aoDizer = () => {}, email = '' } = {}) {
  const f = novo('form', 'entrar'), diz = novo('p', 'entrar-diz'); f.noValidate = true; diz.setAttribute('role', 'status'); let pedido = '', de = email, vez = 0, relogio = null;
  const fala = (t, ruim = false) => { diz.textContent = t; diz.classList.toggle('ruim', ruim); if (t && f.isConnected) aoDizer(de ? t.replaceAll(de, 'o seu e-mail') : t); };      // em voz alta, e para quem faz a voz, o e-mail não vai
  const campo = (a, rotulo) => { const l = novo('label', '', rotulo), i = novo('input'); for (const k in a) i.setAttribute(k, a[k]); l.append(i); return [l, i]; };
  const ocupa = async (b, texto, faz) => { const era = b.textContent, n = ++vez; b.disabled = true; b.textContent = texto; let r; try { r = await faz(); } catch { r = { erro: 'Não alcancei o servidor do Rasante. Confira a internet.' }; } if (b.isConnected) { b.disabled = false; b.textContent = era; } return n === vez ? r : null; };
  function etapaEmail() {
    clearInterval(relogio); const [l, i] = campo({ type: 'email', autocomplete: 'email', maxlength: '200', spellcheck: 'false', placeholder: 'voce@exemplo.com' }, 'Seu e-mail'), b = novo('button', 'b', 'Receber o código'); i.value = de; b.type = 'submit'; f.replaceChildren(l, b, diz);
    f.onsubmit = async (e) => {
      e.preventDefault(); de = i.value.trim(); if (!EMAIL_BOM.test(de)) { fala('Confira o e-mail: ele parece incompleto.', true); i.focus(); return; }
      const r = await ocupa(b, 'Mandando…', () => ponte.conta('codigo', { email: de })); if (!r) return; if (r.erro) { fala(r.erro, true); return; } pedido = r.id; etapaCodigo();
    }; setTimeout(() => i.isConnected && i.focus(), 40);
  }
  function etapaCodigo() {
    const [l, i] = campo({ type: 'text', inputmode: 'numeric', autocomplete: 'one-time-code', maxlength: '9', class: 'codigo', placeholder: '000000' }, 'Código de 6 números'), b = novo('button', 'b', 'Entrar'), linha = novo('div', 'entrar-linha'); l.className = 'curto'; b.type = 'submit'; let falta = 45;
    const outro = botao('t', '', async () => { const r = await ocupa(outro, 'Mandando…', () => ponte.conta('codigo', { email: de })); if (!r) return; if (r.erro) { fala(r.erro, true); return; } pedido = r.id; i.value = ''; i.focus(); espera(); fala(`Mandei outro código para ${de}. Digite o da carta mais nova.`); });
    const espera = () => { clearInterval(relogio); falta = 45; const pinta = () => { outro.disabled = falta > 0; outro.textContent = falta > 0 ? `Mandar outro em ${falta} s` : 'Mandar outro código'; }; pinta(); relogio = setInterval(() => { if (!outro.isConnected || --falta <= 0) clearInterval(relogio); if (outro.isConnected) pinta(); }, 1000); };
    linha.append(outro, botao('t', 'Trocar o e-mail', () => { vez++; fala(''); etapaEmail(); })); f.replaceChildren(l, b, linha, diz); espera(); fala(`Mandei um código para ${de}. Se não aparecer em um minuto, olhe no spam.`);
    const entra = async () => {
      const c = i.value.replace(/\D/g, ''); if (c.length !== 6) { fala('O código tem 6 números.', true); i.focus(); return; } const r = await ocupa(b, 'Conferindo…', () => ponte.conta('entrar', { id: pedido, codigo: c })); if (!r) return;
      if (r.erro) { fala(r.erro, true); i.select(); return; } clearInterval(relogio); fala(''); aoEntrar(r);
    };
    f.onsubmit = (e) => { e.preventDefault(); if (!b.disabled) entra(); }; i.oninput = () => { if (i.value.replace(/\D/g, '').length === 6 && !b.disabled) entra(); }; setTimeout(() => i.isConnected && i.focus(), 40);      // o sexto número já entra
  }
  etapaEmail(); return f;
}

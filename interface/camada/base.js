// O que o painel e a chegada usam: montar a tela sem misturar texto com página, e cortar palavras do mesmo jeito que o motor.
const $ = (i) => document.getElementById(i), TODOS = (s, d = document) => [...d.querySelectorAll(s)];
const novo = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const botao = (c, x, f, dica) => { const b = novo('button', c, x); b.type = 'button'; b.onclick = f; if (dica) b.setAttribute('aria-label', dica); return b; };
const svg = (t, a = {}) => { const e = document.createElementNS('http://www.w3.org/2000/svg', t); for (const k in a) e.setAttribute(k, a[k]); return e; };
const liso = (t) => String(t ?? '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), pal = (t) => (liso(t).match(/[a-z0-9]+/g) || []).join(' ');      // o mesmo corte de palavras do motor
const maiuscula = (t) => t.charAt(0).toUpperCase() + t.slice(1), plural = (n, um, mais) => `${n} ${n === 1 ? um : mais}`;
const FRASES_DA_VOZ = ['O céu amanheceu azul em cima da serra, e o café já está na mesa.', 'Ontem choveu a tarde inteira, mas a obra não parou por causa disso.', 'Rasante, abre o meu e-mail e mostra a agenda de hoje.', 'A reunião começa às nove e meia, na sala que fica no fim do corredor.', 'Quero uma passagem de ida e volta, saindo na sexta e voltando no domingo.', 'Esta é a minha voz, e é com ela que eu trabalho todos os dias.'];

// Tira do protótipo só a camada (o estilo e a classe) e põe na casca. A demonstração fica de fora.   node montar.mjs
import fs from 'fs';
const t = fs.readFileSync(new URL('./prototipo/index.html', import.meta.url), 'utf8');
const bloco = (tag) => { const m = t.match(new RegExp(`<${tag}[^>]*>([\\s\\S]*?)</${tag}>`)); if (!m) throw new Error('não achei ' + tag); return m[1]; };
const css = bloco('style'), js = bloco('script');
if (!/class Rasante\b/.test(js) || /#janelas|#controle/.test(js)) throw new Error('o primeiro <script> tem de ser só a classe da camada');
fs.writeFileSync(new URL('./camada/rasante.css', import.meta.url), css); fs.writeFileSync(new URL('./camada/rasante.js', import.meta.url), js + '\nwindow.Rasante = Rasante;\n');
console.log('camada montada:', Math.round(css.length / 1024), 'KB de estilo,', Math.round(js.length / 1024), 'KB de código');

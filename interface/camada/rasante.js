
/* CAMADA • coordenadas CSS da janela. O relógio opcional é monotônico, em ms. */
class Rasante {
 constructor(canvas, raiz, relogio = () => performance.now()){
  this.canvas=canvas;this.raiz=raiz;this.agora=relogio;this.ctx=canvas.getContext('2d')
  canvas.classList.add('r-arte');raiz.classList.add('r-raiz')
  this.aoResponder=()=>{}
  this.reduzir=matchMedia('(prefers-reduced-motion: reduce)')
  this.icone=d=>'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+d+'"/></svg>'
  raiz.innerHTML=`<button class="r-ave" aria-label="Configurar Rasante" title="Clique duas vezes para configurar" hidden></button>
   <div class="r-topo" hidden>
   <div class="r-tag r-vidro"><span class="r-led" aria-hidden="true"></span><span class="r-titulo" role="status"></span><span class="r-modo" hidden></span>
   <button class="r-tecla" aria-label="Digitar pedido" title="Digitar pedido">${this.icone('M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2ZM6 9h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1M6 12h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1M8 15h8')}</button>
   <form hidden><input aria-label="Pedido" autocomplete="off" placeholder="O que você quer fazer?"><button class="r-bola r-enviar" aria-label="Enviar pedido">${this.icone('M12 19V5m-6 6 6-6 6 6')}</button></form>
   <button class="r-bola r-parar" aria-label="Parar" title="Parar"></button></div>
   <div class="r-leg" hidden></div></div>
   <section class="r-folha r-vidro" aria-label="Texto do Rasante" hidden><div class="r-folha-texto" tabindex="-1"></div><div class="r-folha-pe" hidden><button class="r-copiar">Copiar</button><button class="r-fechar">Fechar</button></div></section>
   <section class="r-obra r-vidro" aria-label="Criado pelo Rasante" hidden><div class="r-obra-moldura"></div><div class="r-obra-pe"><span class="r-obra-dito"></span><button class="r-abrir">Abrir</button><button class="r-mandar" hidden>Compartilhar</button><button class="r-largar">Fechar</button></div></section>
   <section class="r-aviso r-vidro" role="status" hidden><div class="r-texto"></div>
   <div class="r-escolha" hidden><button class="r-pode">Pode</button><button class="r-meio" hidden></button><button class="r-nao">Não</button>
   <span class="r-tempo"><i></i><span></span></span></div></section>`
  const el=s=>raiz.querySelector(s)
  for(const s of ['topo','led','titulo','modo','tecla','parar','leg','aviso','texto','escolha','pode','meio','nao','tempo','folha','copiar','fechar','obra','abrir','mandar','largar'])this[s]=el('.r-'+s)
  this.moldura=el('.r-obra-moldura');this.obraDito=el('.r-obra-dito')
  this.abrir.onclick=()=>this.aoResponder('abrir-obra');this.mandar.onclick=()=>this.aoResponder('mandar-obra');this.largar.onclick=()=>{this.apagarObra();this.aoResponder('obra-fechada')}
  this.form=el('form');this.input=el('input')
  this.corpo=el('.r-ave');this.papel=el('.r-folha-texto');this.pe=el('.r-folha-pe')
  this.copiar.onclick=()=>{this.aoResponder('copiar-folha:'+this.escrito);this.copiar.textContent='Copiado';setTimeout(()=>this.copiar.textContent='Copiar',1600)}
  this.fechar.onclick=()=>{this.apagarFolha();this.aoResponder('folha-fechada')}
  this.corpo.ondblclick=()=>this.aoResponder('configurar')
  this.corpo.onclick=e=>{if(e.detail===0)this.aoResponder('configurar')}
  this.parar.onclick=()=>this.aoResponder('parar')
  this.tecla.onclick=()=>{
   this.aoResponder('digitar')
   this.receber({tipo:'estado',estado:'digitando'})
  }
  this.form.onsubmit=e=>{e.preventDefault();let t=this.input.value.trim();if(t){this.input.value='';this.receber({tipo:'estado',estado:'pensando',daqui:true});this.aoResponder('pedido:'+t)}}
  this.input.onkeydown=e=>{
   if(e.key!=='Escape'||e.isComposing)return
   e.preventDefault();e.stopPropagation()
   this.largarCaixa()
  }
  this.pode.onclick=()=>this.escolher('pode');this.nao.onclick=()=>this.escolher('nao');this.meio.onclick=()=>this.aoResponder('muda')
  this.marcas=[];this.efeitos=[];this.riscos=[];this.escrito='';this.mostrado=0;this.lento=0;this.pula=0;
  this.voz=[0,0,0];this.sinal=[0,0,0];this.ultimoSom=-Infinity
  this.veu=1;this.legenda=true;this.palavras=[];this.fimLeg=0;this.tarefa=''
  this.sujo=true;this.ultimo=this.agora();this.inicio=this.ultimo
  this.chegada=null;this.pos=null;this.saida=null
  this.redimensionar=()=>{
   this.w=innerWidth;this.h=innerHeight;this.dpr=Math.min(devicePixelRatio||1,2)
   canvas.width=Math.round(this.w*this.dpr);canvas.height=Math.round(this.h*this.dpr)
   this.ctx.setTransform(this.dpr,0,0,this.dpr,0,0)
   this.y=this.h<700?38:this.h<940?44:58;this.tam=this.h<700?48:this.h<940?55:65
   Object.assign(this.corpo.style,{top:this.y-this.tam/2+'px',width:this.tam+'px',height:this.tam+'px'})
   this.topo.style.setProperty('--topo',this.y+this.tam*.76+'px')
   this.sujo=true;this.posicionar()
  }
  this.redimensionar();addEventListener('resize',this.redimensionar)
  this.atualizar=()=>{this.quadro(this.agora());this.raf=requestAnimationFrame(this.atualizar)}
  this.raf=requestAnimationFrame(this.atualizar)
 }
 destruir(){cancelAnimationFrame(this.raf);removeEventListener('resize',this.redimensionar);this.raiz.replaceChildren();this.canvas.width=this.canvas.width;this.canvas.style.background=''}
 areasClicaveis(){
  return [...this.raiz.querySelectorAll('button,input,.r-folha,.r-obra,.r-aviso .r-texto')].filter(b=>b.getClientRects().length&&!b.disabled&&getComputedStyle(b).visibility==='visible').map(b=>{
   const {x,y,width,height}=b.getBoundingClientRect();return {x,y,width,height,l:width,a:height}
  })
 }
 // A caixa sai, o teclado volta para o programa dela, e a etiqueta mostra o que ele está fazendo agora.
 largarCaixa(){if(this.estado!=='digitando')return;this.receber({...(this.depois||{tipo:'estado',estado:'ouvindo'}),daqui:true});this.aoResponder('fim-digitar')}
 escolher(acao){
  if(!this.pergunta)return
  if(this.agora()>=this.pergunta.fim)acao='nao'
  this.pergunta=null;this.aviso.hidden=true;this.sujo=true;this.aoResponder(acao)
 }
 receber(m){
  const t=this.agora(),x=m.x,y=m.y
  const nomes={chegando:'Chegando',ouvindo:'Ouvindo',pensando:'Pensando',agindo:'Agindo',perguntando:'Aguardando você',pausado:'Você está no controle',digitando:'Digitar pedido',pronto:'Pronto',saindo:'Até logo'}
  if(m.tipo==='voz'){
   this.sinal=[m.volume,m.graves,m.agudos].map(v=>Math.max(0,Math.min(1,+v||0)));this.ultimoSom=t;return
  }
  this.sujo=true
  switch(m.tipo){
   case 'config':
    if(Number.isFinite(m.veu))this.veu=Math.max(0,Math.min(1.6,m.veu))
    if(typeof m.legenda==='boolean')this.legenda=m.legenda
    if(typeof m.gravar==='boolean'){this.led.parentElement.classList.toggle('r-gravavel',m.gravar);this.led.parentElement.title=m.gravar?'Visível em gravações de tela':''}
    if(!this.legenda)this.apagarFrase()
    break
   case 'estado':{
    let s=m.estado;if(!Object.hasOwn(nomes,s))return
    if(this.estado==='digitando'&&!m.daqui){if(['ouvindo','pensando','agindo','pronto','pausado'].includes(s)){this.depois=m;return}this.aoResponder('fim-digitar')}      // a caixa fica até ela mandar ou desistir; se uma pergunta a tira da tela, o teclado volta para o programa dela
    if(s==='digitando')this.depois=this.estado&&this.estado!=='digitando'?{tipo:'estado',estado:this.estado}:null
    const anterior=this.estado,ponto=this.posVoo(t)
    this.antes=this.opacidade??0;this.estado=s;this.inicio=t;this.topo.hidden=false;this.topo.style.visibility='visible'
    // A chegada é um voo à parte: o motor responde «ouvindo» na hora, e ela continua da esquerda até o meio enquanto ele já ouve e trabalha.
    if(s==='chegando')this.chegada=this.reduzir.matches?null:-1
    else if(s==='saindo'||s==='digitando'){this.saida=this.chegada!=null&&s==='saindo'?this.pos:null;this.chegada=null}
    this.corpo.hidden=s==='saindo'||s==='chegando'||this.chegada!=null
    this.aviso.hidden=true;this.pergunta=null
    if(s==='pensando'&&this.palavras.length){this.fimLeg=t+6000;this.legEmRepouso=false}
    else if(s==='agindo'&&this.palavras.length&&!this.reduzir.matches){
     this.recolher??=t;this.fimLeg=Infinity
    }
    else if(s!=='ouvindo'||anterior!==s)this.apagarFrase()
    if(!['agindo','perguntando'].includes(s)){
     this.efeitos=[];if(['chegando','saindo'].includes(s)){this.marcas=[];this.riscos=[];this.apagarFolha()}
     const perto={x:this.w/2+Math.min(155,this.w*.34),y:this.y+8}
     if(s==='pensando'){if(ponto&&!this.volta){this.voo=null;this.cursor=ponto}else this.deslizar(perto,t,{de:ponto})}
     else if(s==='pausado'){this.voo=null;this.cursor=ponto}
     else if(ponto&&!['chegando','saindo'].includes(s)){if(!this.volta){this.deslizar({x:this.w/2,y:this.y},t,{de:ponto});this.volta=true}}
     else this.cursor=this.voo=null
    }
    if(['agindo','perguntando'].includes(s)&&this.volta){this.volta=false;this.voo=null;this.cursor=ponto}
    if(anterior==='pausado'&&ponto&&['agindo','pensando','ouvindo'].includes(s)){
     this.cursor=ponto;this.acordar=t
    }
    if(anterior==='pensando'&&s==='agindo'&&ponto&&!this.voo)this.cursor=ponto
    if(s==='pensando')this.tarefa=this.tarefa||m.texto||''
    else if(s==='agindo')this.tarefa=m.texto||this.tarefa
    else if(s==='ouvindo')this.tarefa=m.texto||''
    else if(!['pensando','pausado','perguntando'].includes(s))this.tarefa=''
    this.titulo.textContent=(s==='pensando'||s==='agindo'?this.tarefa:'')||m.texto||(this.fala&&(s==='ouvindo'||s==='pronto')?'Falando':nomes[s])
    if(this.recado?.fim===Infinity)this.titulo.textContent=this.recado.texto;else this.recado=null
    this.form.hidden=s!=='digitando';if(this.form.hidden)this.input.value=''
    this.titulo.hidden=this.led.hidden=this.tecla.hidden=!this.form.hidden
    if(!this.form.hidden)this.input.focus({preventScroll:true})
    const icones={pronto:'m4 12 5 5L20 6',pausado:'M8 6v12M16 6v12',perguntando:'M8 8a4 4 0 1 1 6 3.5q-2 1-2 3M12 18h.01',agindo:'m5 4 15 7-7 2-3 7z',chegando:'M3 12h17m-6-6 6 6-6 6',saindo:'M3 12h17m-6-6 6 6-6 6'}
    this.led.innerHTML=icones[s]?this.icone(icones[s]):'<i></i>'.repeat(5)
    this.barras=Array.from(this.led.children).filter(b=>b.localName==='i');break
   }
   case 'fala':this.fala=m.ligada;if(this.fala||this.titulo.textContent==='Falando')this.titulo.textContent=this.fala?'Falando':this.tarefa||nomes[this.estado]||'';break
   case 'legenda':if(m.fim&&!this.input.value)this.largarCaixa();this.frase(m,t);break      // abriu a caixa e não escreveu nada: preferiu falar, e quem só tem a voz não fica preso nela
   case 'modos':this.modo.hidden=!(m.privado||m.professor);this.modo.textContent=[m.privado&&'Privado',m.professor&&'Professor'].filter(Boolean).join(' · ');this.modo.title=m.privado?'A IA só vê a janela da frente':'Eu só mostro: quem faz é você';break
   case 'voar':{
    this.voar(m,t);break
   }
   case 'clicar':case 'rolar':case 'digitar':
    this.deslizar(m.tipo==='digitar'?{x:x+m.l-13,y:y+m.a*.5}:{x,y},t,{rapido:m.tipo==='clicar'})
    this.efeitos.push({...m,t:m.tipo==='clicar'?t:t+(this.voo?this.voo.d*.8:0),d:m.tipo==='digitar'?1650:m.tipo==='rolar'?920:m.duplo?840:630});break
   case 'pousar':this.deslizar({x,y},t,{rapido:true});break
   case 'escrever':this.escrever(m,t);break
   case 'recado':this.recado=m.texto?{texto:m.texto,fim:m.fica?Infinity:t+1900}:null;this.titulo.textContent=m.texto||this.tarefa||nomes[this.estado]||'';break
   case 'perguntar':case 'responder':{
    const p=m.tipo==='perguntar',d=Math.max(1,m.segundos||10)*1000
    const o=m.opcoes||['Pode','Não'];this.pode.textContent=o[0];this.nao.textContent=o[o.length-1];this.meio.hidden=o.length<3;this.meio.textContent=o.length<3?'':o[1];this.tempo.hidden=d>90000
    this.pergunta=p?{fim:t+d,d}:null;this.escolha.hidden=!p;this.aviso.hidden=false
    this.texto.textContent=m.texto;this.alvo={x:x??this.cursor?.x??this.w/2,y:y??this.cursor?.y??this.y+115}
    this.inicioAviso=t;this.posicionar();break
   }
   case 'anotar':this.marcas.push({...m,t});break
   case 'criar':this.criar(m,t);break
   case 'segredo':{const i=this.raiz.querySelector('form input');i.type=m.sim?'password':'text';i.placeholder=m.sim?'A senha (só este aparelho vê)':'O que você quer fazer?';if(!m.sim){i.value='';this.largarCaixa()}break}      // acabou a espera da senha com ela digitando: se a caixa ficasse, o resto iria para a IA como um pedido
   case 'penas-chegaram':this.comemorar(m,t);break
   case 'limpar':if(m.so==='legenda'){this.apagarFrase();break}if(m.so==='folha'){this.apagarFolha();break}if(m.so==='obra'){this.apagarObra();break}this.marcas=[];if(m.so==='desenhos')break;this.efeitos=[];this.aviso.hidden=true;this.apagarFrase();this.pergunta=null;this.apagarFolha();this.apagarObra();if(this.posVoo(t)&&!this.volta){this.deslizar({x:this.w/2,y:this.y},t);this.volta=true}this.acordar=null;break
  }
 }
 // Leva a ave de onde ela está até `b`. Sem ave na tela, ela sai do corpo no alto.
 // De onde o cursor sai: do meio do topo, ou de onde ela estiver, se ainda vem chegando.
 casa(){return this.chegada!=null&&this.pos||{x:this.w/2,y:this.y}}
 deslizar(b,t,{de,rapido}={}){
  const a=de||this.posVoo(t)||this.casa(),d=Math.hypot(b.x-a.x,b.y-a.y);this.volta=false;this.cursor=b
  if(d<4||this.reduzir.matches){this.voo=null;return}
  this.voo=this.curva(a,b,t,rapido?Math.min(240,70+5*Math.sqrt(d)):Math.min(760,200+15*Math.sqrt(d)));this.voo.origem=a.ang??-2.47;this.voo.planando=a.planando
  if(rapido)this.riscar(this.voo)
 }
 // `pts` = [instante de 0 a 1, x, y] do mouse de verdade: a ave anda por cima dele. Se ela estava em outro lugar, junta-se ao caminho nos primeiros 60%.
 voar(m,t){
  const a=this.posVoo(t)||this.casa(),b={x:m.x,y:m.y};this.volta=false
  if(Array.isArray(m.pts)&&m.pts.length>1){
   const p0=m.pts[0];this.voo={pts:m.pts,fora:{x:a.x-p0[1],y:a.y-p0[2]},a,b,t,d:Math.max(1,m.ms||1)}
  }else this.voo=this.curva(a,b,t,m.ms??780)
  this.voo.origem=a.ang??-2.47;this.voo.planando=a.planando;this.cursor=b
  if(!m.calma&&Math.hypot(b.x-a.x,b.y-a.y)>90)this.riscar(this.voo)
 }
 // O clarão de um movimento rápido. No máximo dois na tela, e cada um some em até 1,3 s.
 riscar(f){if(!this.reduzir.matches){this.riscos.push({f,d:f.d+Math.min(1150,500+this.largo(f)*.7)});if(this.riscos.length>2)this.riscos.shift()}}
 largo(f){return Math.hypot(f.b.x-f.a.x,f.b.y-f.a.y)}
 // Imagem e vídeo feitos por IA. Enquanto o servidor trabalha, a moldura pulsa e a ave rabisca dentro dela, como lápis; quando a obra chega, ela se revela a partir de onde a ave está.
 criar(m,t){
  if(m.estado==='comecou'){
   const [a,b]=String(m.formato||'16:9').split(':').map(Number),r=a&&b?b/a:9/16,topo=this.y+this.tam*.9,cabe=Math.max(120,this.h-topo-110)
   const l=Math.min(this.larguraDaObra(),cabe/r,this.w-48),al=l*r
   this.apagarObra();this.arte={x:Math.round((this.w-l)/2),y:Math.round(topo+(this.h-topo-al-60)/2),l:Math.round(l),a:Math.round(al),t,riscos:[],prox:t+240,video:m.arte==='video'};this.sujo=true;return
  }
  if(m.estado==='falhou'){this.arte=null;this.sujo=true;if(m.texto){this.recado={texto:m.texto,fim:t+4200};this.titulo.textContent=m.texto}this.voltarAve(t);return}
  if(m.estado!=='pronta')return
  const f=this.arte||this.lugarDaObra(m.formato),p=this.posVoo(t)||{x:f.x+f.l/2,y:f.y+f.a/2};this.arte=null
  const el=document.createElement(m.arte==='video'?'video':'img')
  if(m.arte==='video'){el.autoplay=el.loop=el.playsInline=el.controls=true}else{el.alt=m.texto||'Imagem criada pelo Rasante';el.decoding='async'}
  el.src=m.src;this.moldura.replaceChildren(el)
  Object.assign(this.obra.style,{left:f.x-10+'px',top:f.y-10+'px',width:f.l+20+'px'});this.moldura.style.aspectRatio=f.l+' / '+f.a
  this.moldura.style.setProperty('--cx',Math.round(p.x-f.x)+'px');this.moldura.style.setProperty('--cy',Math.round(p.y-f.y)+'px')
  this.obraDito.textContent=m.penas?m.penas+(m.penas>1?' Penas':' Pena')+' · sobram '+m.saldo:m.por?'Pela sua assinatura do '+m.por:'';this.abrir.hidden=!m.arquivo;this.mandar.hidden=!m.mandar
  this.obra.classList.remove('r-revela');this.obra.hidden=false;void this.obra.offsetWidth;this.obra.classList.add('r-revela');this.sujo=true;this.voltarAve(t)
 }
 // As Penas chegaram: a ave vem ao meio, dá uma volta, e as penas explodem dela e caem como confete, com o número no meio.
 comemorar(m,t){
  const cx=this.w/2,cy=Math.max(this.y+this.tam+140,this.h*.42),r=Math.min(110,this.w*.12),leve=this.reduzir.matches,cores=['#ffb27a','#ff7a5c','#f249a9','#b45dff','#8c5bff','#ffc36b']
  this.festa={t,n:Number(m.n)||0,saldo:Number(m.saldo)||0,cx,cy,penas:leve?[]:Array.from({length:54},(_,i)=>{const a=Math.random()*Math.PI*2,v=.18+Math.random()*.42;return {a,vx:Math.cos(a)*v,vy:Math.sin(a)*v-.32,giro:(Math.random()-.5)*.012,ang:Math.random()*6.3,tam:9+Math.random()*13,cor:cores[i%cores.length],atraso:620+Math.random()*260,balanco:Math.random()*6.3}})}
  this.recado={texto:`Chegaram ${(Number(m.n)||0).toLocaleString('pt-BR')} Penas`,fim:t+4300};this.titulo.textContent=this.recado.texto
  if(!leve){const pts=[];for(let i=0;i<=44;i++){const k=i/44,a=-Math.PI/2+k*Math.PI*2.2;pts.push([k,cx+Math.cos(a)*r*(1-.25*k),cy+Math.sin(a)*r*(1-.25*k)])}this.voar({x:pts[44][1],y:pts[44][2],pts,ms:1300},t)}
  this.sujo=true
 }
 festejar(t){
  const f=this.festa,u=t-f.t,c=this.ctx,lim=x=>Math.max(0,Math.min(1,x)),suave=x=>lim(x)**2*(3-2*lim(x)),D=4300
  if(u>D){this.festa=null;this.voltarAve(t);this.sujo=true;return}
  c.save()
  const brilho=lim((u-560)/240)*(1-lim((u-D+700)/700));if(brilho>0)this.luz(f.cx,f.cy,170+40*Math.sin(u*.006),'#ffb27a'+Math.round(72*brilho).toString(16).padStart(2,'0'))
  for(const p of f.penas){
   const s=u-p.atraso;if(s<0)continue
   const x=f.cx+p.vx*s+Math.sin(s*.004+p.balanco)*18*lim(s/900),y=f.cy+p.vy*s+.00032*s*s,a=p.ang+p.giro*s,vida=1-lim((s-2400)/900)
   if(vida<=0||y>this.h+40)continue
   c.save();c.translate(x,y);c.rotate(a+Math.sin(s*.006+p.balanco)*.5);c.globalAlpha=vida*.95
   const L=p.tam,g=c.createLinearGradient(-L,0,L,0);g.addColorStop(0,p.cor);g.addColorStop(1,'#ffffff')
   const pena=new Path2D();pena.moveTo(-L,0);pena.quadraticCurveTo(-L*.1,-L*.55,L,0);pena.quadraticCurveTo(-L*.1,L*.38,-L,0);c.fillStyle=g;c.fill(pena)
   c.strokeStyle='#ffffffb3';c.lineWidth=1;c.beginPath();c.moveTo(-L*1.15,0);c.lineTo(L*.9,0);c.stroke();c.restore()
  }
  const k=suave((u-450)/380),fim=1-lim((u-D+650)/650),esc=.6+.4*k+.06*Math.sin(lim((u-450)/380)*Math.PI)
  if(k>0&&fim>0){
   c.globalAlpha=k*fim;c.textAlign='center';c.translate(f.cx,f.cy);c.scale(esc,esc)
   const g=this.degradado(c.createLinearGradient(-120,0,120,0),'#ffc36b','#ff7a5c','#e0479e','#8c5bff')
   c.font='800 76px Outfit, sans-serif';c.lineWidth=10;c.strokeStyle='#ffffffd9';c.lineJoin='round';const num='+'+f.n.toLocaleString('pt-BR');c.strokeText(num,0,18);c.fillStyle=g;c.fillText(num,0,18)
   c.font='600 22px Outfit, sans-serif';c.lineWidth=6;c.strokeText('Penas na sua conta',0,56);c.fillStyle='#3b1f63';c.fillText('Penas na sua conta',0,56)
   if(f.saldo){c.font='500 16px Outfit, sans-serif';c.lineWidth=5;const s='Agora são '+f.saldo.toLocaleString('pt-BR');c.strokeText(s,0,84);c.fillStyle='#5a3f80';c.fillText(s,0,84)}
  }
  c.restore();this.sujo=true
 }
 larguraDaObra(){return this.w<700?this.w-40:this.w*.5}      // no celular em pé, quase a largura toda
 lugarDaObra(formato){const [a,b]=String(formato||'16:9').split(':').map(Number),r=a&&b?b/a:9/16,l=Math.min(this.larguraDaObra(),(this.h-160)/r),al=l*r;return {x:Math.round((this.w-l)/2),y:Math.round((this.h-al)/2),l:Math.round(l),a:Math.round(al)}}
 voltarAve(t){if(this.posVoo(t)&&!this.volta){this.deslizar({x:this.w/2,y:this.y},t);this.volta=true}}
 apagarObra(){this.obra.hidden=true;this.obra.classList.remove('r-revela');this.moldura.replaceChildren();this.arte=null}
 // Um rabisco novo a cada 1,3 s: a ave voa por ele e o traço sai atrás dela. Ficam os cinco últimos, os velhos mais apagados.
 rabiscar(t){
  const f=this.arte,c=this.ctx,leve=this.reduzir.matches,u=t-f.t,pulso=leve?.5:.5+.5*Math.sin(u*.0042),m=Math.min(f.l,f.a)*.12
  if(!leve&&t>=f.prox){
   const n=7,pts=[],q=[];let x=f.x+m+Math.random()*(f.l-2*m),y=f.y+m+Math.random()*(f.a-2*m)
   for(let i=0;i<n;i++){q.push({x,y});x=Math.max(f.x+m,Math.min(f.x+f.l-m,x+(Math.random()-.5)*f.l*.55));y=Math.max(f.y+m,Math.min(f.y+f.a-m,y+(Math.random()-.5)*f.a*.6))}
   for(let i=0;i<n-1;i++){const p0=q[Math.max(0,i-1)],p1=q[i],p2=q[i+1],p3=q[Math.min(n-1,i+2)]
    for(let j=0;j<8;j++){const s=j/8,s2=s*s,s3=s2*s,k=(a,b,c2,d)=>.5*(2*b+(c2-a)*s+(2*a-5*b+4*c2-d)*s2+(3*b-a-3*c2+d)*s3);pts.push([0,k(p0.x,p1.x,p2.x,p3.x),k(p0.y,p1.y,p2.y,p3.y)])}}
   pts.push([1,q[n-1].x,q[n-1].y]);pts.forEach((p,i)=>p[0]=i/(pts.length-1))
   const d=1300;f.riscos.push({pts,t,d});if(f.riscos.length>5)f.riscos.shift();f.prox=t+d
   this.voar({x:q[n-1].x,y:q[n-1].y,pts,ms:d,calma:true},t)
  }
  c.save()
  const borda=new Path2D();borda.roundRect(f.x,f.y,f.l,f.a,16)
  c.globalAlpha=.16+.1*pulso;c.fillStyle='#ffffff';c.fill(borda)
  if(!leve){const b=f.x-f.l*.4+((u*.00045)%1.6)*f.l,g=c.createLinearGradient(b,f.y,b+f.l*.4,f.y+f.a);this.degradado(g,'#ffffff00','#ffe7f566','#ffffff00');c.save();c.clip(borda);c.globalAlpha=.9;c.fillStyle=g;c.fillRect(f.x,f.y,f.l,f.a);c.restore()}
  const g=this.degradado(c.createLinearGradient(f.x,f.y,f.x+f.l,f.y+f.a),'#ffb27a','#f249a9','#8c5bff')
  c.globalAlpha=.22+.25*pulso;this.traco(borda,g,9);c.globalAlpha=.9;this.traco(borda,g,2.2)
  f.riscos.forEach((r,i)=>{
   const p=Math.min(1,(t-r.t)/r.d),idade=f.riscos.length-1-i,path=new Path2D(),fim=Math.max(1,Math.floor(p*(r.pts.length-1)))
   for(let j=0;j<=fim;j++)path.lineTo(r.pts[j][1],r.pts[j][2])
   c.globalAlpha=[.95,.6,.38,.22,.12][idade]||.1;this.traco(path,g,7);c.globalAlpha*=.9;this.traco(path,'#fff6e8',1.6)
  })
  c.globalAlpha=.85;c.fillStyle='#3b1f63';c.font='600 15px Outfit, sans-serif';c.textAlign='center';c.fillText(f.video?'Criando o vídeo…':'Criando a imagem…',f.x+f.l/2,f.y+f.a+28)
  c.restore();this.sujo=true
 }
 apagarFolha(){this.folha.hidden=true;this.pe.hidden=true;this.papel.replaceChildren();this.escrito='';this.mostrado=0;this.escrevendo=false}
 // O cartão em que ele escreve. O texto chega aos pedaços; a ave vai na ponta da frase, como uma caneta.
 escrever(m,t){
  const novo=String(m.texto||'').replace(/\*\*/g,'')
  if(this.folha.hidden||!novo.startsWith(this.escrito.slice(0,24))){this.apagarFolha();this.folha.hidden=false;this.iniFolha=t}
  this.escrito=novo;this.fimFolha=!!m.fim;this.escrevendo=true
  if(this.reduzir.matches)this.mostrado=novo.length
 }
 redigir(t,dt){
  const falta=this.escrito.length-this.mostrado
  if(falta>0){
   this.mostrado=Math.min(this.escrito.length,this.mostrado+Math.max(dt*.11,falta*dt/650));const ate=this.escrito.slice(0,Math.round(this.mostrado)).split('\n').filter(l=>l.trim())
   ate.forEach((l,i)=>{let p=this.papel.children[i];const item=/^\s*[-•*] /.test(l),tit=/:$/.test(l.trim())&&l.length<60||/^#+ /.test(l);if(!p){p=document.createElement('p');this.papel.append(p)}const x=l.replace(/^\s*[-•*] |^#+ /,'');if(p.textContent!==x)p.textContent=x;p.className=item?'i':tit?'t':''})
   if(this.papel.matches(':not(:hover)'))this.papel.scrollTop=this.papel.scrollHeight
   const u=this.papel.lastChild?.firstChild;if(u){const r=document.createRange();r.setStart(u,Math.max(0,u.length-1));r.setEnd(u,u.length);const q=r.getBoundingClientRect(),c=this.folha.getBoundingClientRect(),b={x:Math.min(q.right,c.right-10)+4,y:Math.min(q.bottom,c.bottom-60)-4}
    if(!this.caneta){this.caneta=true;this.deslizar(b,t)}else if(this.voo&&t<this.voo.t+this.voo.d)this.voo.b=b,this.cursor=b
    else{const c0=this.cursor||b,k=1-Math.exp(-dt/55);this.voo=null;this.cursor={x:c0.x+(b.x-c0.x)*k,y:c0.y+(b.y-c0.y)*k}}}
  }else if(this.fimFolha&&this.escrevendo){
   this.escrevendo=this.caneta=false;this.pe.hidden=false;if(this.papel.matches(':not(:hover)'))this.papel.scrollTop=0
   if(this.cursor){this.deslizar({x:this.w/2,y:this.y},t);this.volta=true}
  }
 }
 apagarFrase(){
  this.leg.hidden=true;this.palavras=[];this.recolher=null;this.exibidas=0;this.leg.replaceChildren()
 }
 frase(m,t){
  if(!this.legenda)return
  const partes=m.texto?.trim().split(/\s+/)
  if(!partes?.[0]){this.apagarFrase();return}
  // Transcrições parciais podem corrigir o fim da frase. Preserve o início já lido.
  let i=0
  while(i<partes.length&&partes[i]===this.palavras[i]?.texto)i++
  this.palavras.length=i
  for(;i<partes.length;i++){
   const inicio=this.reduzir.matches?t:Math.max(t,(this.palavras[i-1]?.inicio??-Infinity)+105)
   this.palavras.push({texto:partes[i],inicio})
  }
  this.fimLeg=m.fim?Math.max(t,this.palavras.at(-1).inicio)+2000:Infinity
  this.exibidas=-1;this.leg.hidden=false;this.recolher=null
  this.mostrarFrase(t)
 }
 mostrarFrase(t){
  const leve=this.reduzir.matches,lista=this.palavras
  const p=this.recolher==null?0:Math.min(1,(t-this.recolher)/520)
  if(t>=this.fimLeg||p>=1||leve&&this.recolher!=null){this.apagarFrase();return}
  let n=lista.length
  while(n>1&&lista[n-1].inicio>t&&!leve&&!p)n--
  if(n!==this.exibidas){
   this.exibidas=n
   const atual=document.createElement('span')
   atual.textContent=lista[n-1].texto
   this.leg.replaceChildren(lista.slice(0,n-1).map(a=>a.texto+' ').join(''),atual)
   this.leg.scrollLeft=this.leg.scrollWidth
  }
  const k=leve?0:Math.max(0,1-(t-lista[n-1].inicio)/420),nova=this.leg.lastChild
  this.legEmRepouso=!k&&n===lista.length
  nova.style.color=k?'#fff5d9':''
  nova.style.textShadow=k?`0 0 7px rgba(255,174,91,${k}),0 0 14px rgba(255,101,187,${k})`:''
  nova.style.transform=k?`translateY(${3*k*k}px)`:''
  const q=p*p*(3-2*p)
  const desvio=-Math.min(178,this.w*.39)*Math.sin(Math.PI*q)
  this.leg.style.transform=p?`translate(${desvio}px,${-(this.tam*.76+78)*q}px) scale(${.04+.96*(1-q)**4})`:''
  this.leg.style.background=q>.28?'#ffcb88':''
  this.leg.style.boxShadow=q>.28?'0 0 40px 20px #ff956c,0 0 100px 42px #ec56ad':''
  this.leg.style.opacity=Math.min(1,(this.fimLeg-t)/400)*(1-q*q)
 }
 posicionar(){
  if(this.aviso.hidden)return
  const {x,y}=this.alvo,w=this.aviso.offsetWidth,h=this.aviso.offsetHeight
  const margem=Math.min(36,Math.max(9,(this.w-w)/4))
  this.aviso.style.left=Math.max(margem,Math.min(this.w-w-margem,x-w/2))+'px'
  const q=this.parar.getBoundingClientRect(),piso=Math.max(this.y+106,q.height?q.bottom+14:0)      // nunca por cima dos botões da ave: o de parar tem de estar sempre à mão. Medido, porque no celular a etiqueta é maior e fica mais embaixo
  this.aviso.style.top=Math.max(8,Math.min(this.h-h-8,y-h-34>piso?y-h-34:Math.max(y+34,piso)))+'px'
 }
 curva(a,b,t,d){
  const dx=b.x-a.x,dy=b.y-a.y,r=Math.min(184,Math.hypot(dx,dy)*.29)
  const alto=Math.min(a.y,b.y)>r+45?-r:r
  return {a,b,c:{x:a.x+dx*.28,y:a.y+dy*.15+alto},e:{x:b.x-dx*.25,y:b.y-dy*.12+alto*.65},t,d:Math.max(1,d)}
 }
 ponto(f,p){
  p=Math.min(1,Math.max(0,p))
  if(f.pts){
   const q=f.pts;let i=1;while(i<q.length-1&&q[i][0]<p)i++
   const [t0,x0,y0]=q[i-1],[t1,x1,y1]=q[i],k=t1>t0?Math.min(1,Math.max(0,(p-t0)/(t1-t0))):1,z=Math.min(1,p/.6),j=1-z*z*(3-2*z)
   return {x:x0+(x1-x0)*k+f.fora.x*j,y:y0+(y1-y0)*k+f.fora.y*j,ang:Math.atan2(y1-y0||.001,x1-x0||.001)}
  }
  const u=p*p*(3-2*p),v=1-u
  const calc=k=>v**3*f.a[k]+3*v*v*u*f.c[k]+3*v*u*u*f.e[k]+u**3*f.b[k]
  const tan=k=>v*v*(f.c[k]-f.a[k])+2*u*v*(f.e[k]-f.c[k])+u*u*(f.b[k]-f.e[k])
  return {x:calc('x'),y:calc('y'),ang:Math.atan2(tan('y'),tan('x'))}
 }
 posVoo(t){
  if(this.reduzir.matches)return this.cursor
  if(this.voo&&t<this.voo.t+this.voo.d)return this.ponto(this.voo,(t-this.voo.t)/this.voo.d)
  if(this.cursor&&!this.voo&&this.estado==='pensando'){
   const u=(t-this.inicio)*.00155
   return {x:this.cursor.x+Math.sin(u)*21,y:this.cursor.y+Math.sin(2*u)*7,ang:-.32+.47*Math.sin(2*u),planando:true}
  }
  if(this.volta){this.volta=false;this.cursor=this.voo=null}
  return this.cursor
 }
 degradado(g,...cores){cores.forEach((c,i)=>g.addColorStop(i/(cores.length-1),c));return g}
 luz(x,y,r,cor){const c=this.ctx;c.fillStyle=this.degradado(c.createRadialGradient(x,y,0,x,y,r),cor,cor.slice(0,7)+'00');c.fillRect(x-r,y-r,r*2,r*2)}
 traco(path,cor,largura){let c=this.ctx;c.lineWidth=largura;c.strokeStyle=cor;c.stroke(path)}
 ave(x,y,tam,ang,asa,cauda,brilho,chao){
  // Contorno Bézier e dobra do símbolo oficial, em unidades da prancheta 512.
  const c=this.ctx;c.save();c.translate(x,y);c.rotate(ang);c.scale(tam/384,tam/384);c.translate(-271,-239)
  const topo=82-asa,baixo=384+cauda
  const eixo=96+asa*.27,ponta=134+cauda*.25
  const corpo=new Path2D(`M454 261 C364 ${217-asa*.12} 258 ${153-asa*.6} ${eixo+8} ${topo-15}
   C${eixo-9} ${topo-24} ${eixo-24} ${topo-5} ${eixo-13} ${topo+11}
   C129 ${156-asa*.62} 160 208 176 264
   C152 296 131 ${334+cauda*.5} ${ponta-16} ${baixo-5}
   Q${ponta-23} ${baixo+23} ${ponta+5} ${baixo+16}
   C243 ${368+cauda*.7} 349 334 451 292 Q477 279 454 261Z`)
  c.lineJoin='round';c.lineCap='round'
  if(chao){
   c.save();c.globalAlpha*=.88;this.traco(new Path2D('M150 446 Q290 424 436 440'),this.degradado(c.createLinearGradient(150,0,436,0),'#ffb274','#ff8874','#ff9890'),13);c.restore()
  }
  this.luz(269,253,292,'#b463ff49')
  let base=this.degradado(c.createLinearGradient(212,topo,288,413),'#ffdd95','#ffac67','#ff6f76','#dc419e','#6a3ff0')
  c.fillStyle=base;c.fill(corpo)
  c.save();c.clip(corpo)
  this.luz(378,304,209,'#d527a4de');this.luz(185,topo+46,130,'#fff5cad9')
  const dobra=new Path2D(`M470 276 L194 268 L${120+cauda*.25} ${baixo+16} C238 ${352+cauda*.7} 344 318 470 276Z`)
  c.fillStyle=this.degradado(c.createLinearGradient(255,269,272,baixo),'#4b114a99','#401373bc','#3911a987');c.fill(dobra)
  this.traco(new Path2D('M194 268 L463 276'),'#ffdedc70',3)
  c.restore()
  const aro=this.degradado(c.createLinearGradient(192,topo,238,baixo+18),'#fffee9eb','#fff1d182','#ffc6df55','#d6c2ffb3')
  this.traco(corpo,aro,5)
  c.save();c.clip(corpo);c.globalAlpha*=.17+brilho*.12
  for(let l of [9,17,27,39,53]){this.traco(corpo,'#fff6ee',l);c.globalAlpha*=.76}c.restore()
  this.traco(new Path2D(`M${96+asa*.27} ${topo-11} Q169 ${108-asa*.83} 230 ${149-asa*.52}`),'#fffde9b0',5)
  c.restore()
 }
 // As duas frequências e a paleta são comuns à borda e à onda da ave.
 pulso(k,t,b,h,j=0){
  return Math.sin(k*7+t*.003+j*1.6)*(.48+b*.52)+Math.cos(k*17-t*.015+j)*h*.38
 }
 espectro(r,b,h,borda){
  const g=this.ctx.createLinearGradient(-r,0,r,0),meio=.5+.12*(b-h)
  g.addColorStop(0,borda?'#ff9c6940':'#ffc36b00')
  g.addColorStop(meio-.21,'#ffc36b');g.addColorStop(meio-.07,'#ff8066')
  g.addColorStop(meio+.07,'#ef58b2');g.addColorStop(meio+.21,'#9964ff')
  g.addColorStop(1,borda?'#9656ff40':'#9964ff00')
  return g
 }
 aurora(t,v,b,h,forca){
  const c=this.ctx,r=this.w/2,altura=this.h
  const ar=.5+.5*Math.sin(t*.0026),abertura=.10+.045*ar+.855*v
  const intensidade=forca*(.065+ar*.027+.91*v)
  c.save();c.translate(r,0);c.lineJoin='round'
  const g=this.espectro(r,b,h,true)
  for(let j=0;j<2;j++){
   const fita=new Path2D()
   for(let x=-r;x<r+10;x+=10){
    const k=x/r,centro=1-k*k
    const onda=this.pulso(k*2.6,t,b,h,j)+.24*Math.sin(k*8-t*.002+j)
    fita.lineTo(x,abertura*(5+centro*(14+onda*10+j*6)))
   }
   // Faixas concêntricas dão uma penumbra sem blur de tela inteira.
   for(const [l,a] of [[90,.012],[76,.018],[64,.025],[54,.03],[45,.036],[36,.044],[28,.05],[21,.057],[15,.069],[10,.082],[6,.10],[2,.20]]){
    c.globalAlpha=intensidade*a*(j?.42:1)
    this.traco(fita,'#fff',l*abertura)
   }
  }
  // Aplique a cor uma vez só. Sobrepor degradês tênues acumula o ruído da GPU.
  this.colorirFaixa(g,-r,this.w,90)
  c.restore()
  c.save();c.translate(r,altura)
  const base=new Path2D()
  for(let x=-r;x<r+18;x+=18)base.lineTo(x,-abertura*(1-(x/r)**2)*(4+3*this.pulso(x/r,t,b,h)))
  c.globalAlpha=intensidade*.035;this.traco(base,g,26*abertura)
  c.globalAlpha=intensidade*.055;this.traco(base,g,8*abertura)
  c.restore()
  for(let lado of [-1,1]){
   c.save();c.translate(lado<0?0:this.w,0);c.transform(0,1,-lado,0,0,0)
   const cor=lado<0?'#ff885f':'#9556ff',tom=lado<0?b:h
   const tinta=this.degradado(c.createLinearGradient(0,0,altura,0),cor,cor+'aa',cor+'55',cor+'07')
   const fio=new Path2D()
   for(let x=0;x<altura+12;x+=12){
    const k=x/altura
    fio.lineTo(x,abertura*(1-k)*(8+6*this.pulso(k*2*lado,t,b,h)))
   }
   for(const [l,a] of [[76,.016],[62,.022],[50,.038],[40,.045],[31,.05],[23,.065],[15,.067],[9,.08],[3,.12]]){
    c.globalAlpha=intensidade*a*(.44+.56*tom);this.traco(fio,'#fff',l*abertura)
   }
   this.colorirFaixa(tinta,0,altura,56)
   c.restore()
  }
 }
 colorirFaixa(cor,x,l,a){
  const c=this.ctx
  c.beginPath();c.rect(x,0,l,a);c.clip()
  c.globalAlpha=1;c.globalCompositeOperation='source-in';c.fillStyle=cor;c.fillRect(x,0,l,a)
 }
 ondas(x,y,t,v,b,h){
  const c=this.ctx;c.save();c.translate(x,y)
  const r=78+v*73
  this.luz(-20,-4,66+v*45,'#ff946433');this.luz(22,6,r*.88,'#db69ff36')
  const g=this.espectro(r,b,h,false)
  for(let j=0;j<4;j++){
   let p=new Path2D()
   for(let i=-r;i<=r;i+=2){
    const k=i/r,a=Math.sin(Math.PI*Math.abs(k))**1.6
    p.lineTo(i,5+a*this.pulso(k,t,b,h,j)*(5+v*21+b*6))
   }
   c.globalAlpha*=.82;this.traco(p,g,j?1:1.8)
  }
  c.restore()
 }
 rastro(f,t,tam){
  let c=this.ctx,u=(t-f.t)/f.d
  if(u<=0||u>1.32)return
  const fim=this.ponto(f,u),ini=this.ponto(f,u-.32)
  if(Math.hypot(ini.x-fim.x,ini.y-fim.y)<2)return
  const g=this.degradado(c.createLinearGradient(ini.x,ini.y,fim.x,fim.y),'#8c5bff00','#b45dff80','#f249a9dd','#ff967a','#ffe8a8')
  c.save();c.globalAlpha*=Math.min(1,(1.32-u)/.32)
  for(let [l,a] of [[.75,.08],[.46,.16],[.21,.44],[.088,.96],[.032,1]]){
   const p=new Path2D()
   for(let dir of [1,-1])for(let j=0;j<=30;j++){
    let k=dir===1?j/30:1-j/30,q=this.ponto(f,u-.32*(1-k)),r=dir*l*tam*k*.5
    p.lineTo(q.x-r*Math.sin(q.ang),q.y+r*Math.cos(q.ang))
   }
   c.save();c.globalAlpha*=a;c.fillStyle=l<.05?'#fff8d7':g;c.fill(p);c.restore()
  }c.restore()
 }
 risco(r,t){
  const c=this.ctx,{f}=r,idade=t-f.t;if(idade<=0)return
  const resta=Math.max(0,1-Math.max(0,idade-f.d)/(r.d-f.d)),cabeca=Math.min(1,idade/f.d),cauda=(1-resta)*.85,n=26
  if(cabeca-cauda<.02)return
  const ini=this.ponto(f,cauda),fim=this.ponto(f,cabeca),g=this.degradado(c.createLinearGradient(ini.x,ini.y,fim.x+.1,fim.y+.1),'#8c5bff00','#b45dff88','#f249a9cc','#ffb27a')
  c.save();c.globalAlpha*=.62*resta*resta
  for(const [l,a] of [[11,.13],[4.6,.42],[1.5,1]]){
   const p=new Path2D()
   for(const dir of [1,-1])for(let j=0;j<=n;j++){const k=dir===1?j/n:1-j/n,q=this.ponto(f,cauda+(cabeca-cauda)*k),w=dir*l*Math.sin(Math.PI*Math.min(1,k*.62+.02));p.lineTo(q.x-w*Math.sin(q.ang),q.y+w*Math.cos(q.ang))}
   c.save();c.globalAlpha*=a;c.fillStyle=l<2?'#fff3dc':g;c.fill(p);c.restore()
  }c.restore()
 }
 anotar(m,t){
  let c=this.ctx,{x,y,l=0,a=0,forma}=m,p=this.reduzir.matches?1:Math.min(1,(t-m.t)/560)
  c.save();c.lineCap='round';c.lineJoin='round'
  let g=this.degradado(c.createLinearGradient(x,y,x+(l||30),y+a),'#ff9655','#f34e87','#9540e3')
  let path=new Path2D()
  if(forma==='numero'){
   c.translate(x,y);c.scale(p,p);c.fillStyle='#793cce';c.beginPath();c.arc(0,0,15,0,7);c.fill()
   c.lineWidth=2;c.strokeStyle='#fff';c.stroke();c.fillStyle='white';c.textAlign='center';c.font='600 16px Outfit';c.fillText(m.texto||'1',0,5)
  }else{
   if(forma==='circulo')path.ellipse(x+l/2,y+a/2,Math.abs(l/2),Math.abs(a/2),-.035,-2,-2+6.59*p)
   if(forma==='sublinhado'){
    for(let i=0;i<=50*p;i++){const k=i/50;path.lineTo(x+l*k,y+a-3*Math.sin(k*2.9)+Math.sin(k*7))}
   }
   if(forma==='seta'){
    const q=Math.min(p*1.24,1),dx=.42*l+.23*a,dy=.42*a-.23*l
    path.moveTo(x,y);path.quadraticCurveTo(x+q*dx,y+q*dy,x+2*q*(1-q)*dx+l*q*q,y+2*q*(1-q)*dy+a*q*q)
    const r=Math.max(0,(p-.81)/.19)*17,ang=Math.atan2(a-dy,l-dx)
    for(let d of [-.52,.52]){path.moveTo(x+l,y+a);path.lineTo(x+l-r*Math.cos(ang+d),y+a-r*Math.sin(ang+d))}
   }
   c.globalAlpha=.17;this.traco(path,g,10);c.globalAlpha=.96;this.traco(path,g,3.1)
  }c.restore()
 }
 efeito(m,t){
  let c=this.ctx,p=(t-m.t)/m.d,{x,y,l,a}=m;c.save();c.lineCap='round'
  if(m.tipo==='clicar'){
   const aro=new Path2D()
   if(l&&a)aro.roundRect(x-l/2-2,y-a/2-2,l+4,a+4,10)
   else aro.arc(x,y,21,0,Math.PI*2)
   const raio=(l||46)/2
   const borda=this.degradado(c.createLinearGradient(x-raio,y,x+raio,y),'#ffc36b','#ff7a5c','#e0479e','#8862ff')
   for(const [largura,alfa] of [[13,.09],[7,.18],[2,.94]]){
    c.globalAlpha=alfa*(1-p)**2;this.traco(aro,borda,largura)
   }
   for(let i=0;i<=(m.duplo?1:0);i++){
    const u=p*(m.duplo?1.44:1)-i*.44;if(u<0||u>1)continue
    c.globalAlpha=(1-u)**1.4;let r=8+48*Math.sqrt(u);let path=new Path2D();path.arc(x,y,r,0,7)
    this.traco(path,'#ffffffaa',5);this.traco(path,this.degradado(c.createLinearGradient(x-r,y,x+r,y),'#ff9b54','#de438f','#784af6'),3)
   }
  }else if(m.tipo==='digitar'){
   let q=Math.sin(p*3*Math.PI)**2;c.globalAlpha=(.48+.52*q)*Math.min(1,(1-p)*8)
   let path=new Path2D();path.roundRect(x-3,y-3,l+6,a+6,11)
   this.traco(path,this.degradado(c.createLinearGradient(x,y,x+l,y),'#ffac66','#ee4c99','#8250eb'),2+q)
   this.luz(x+l-14,y+a/2,14+q*9,'#ba61ff7a')
   const fase=p*3%1,ext=Math.min(l*.4,106)
   c.translate(x+l-12,y+a/2)
   const fio=new Path2D()
   for(let i=0;i<=16;i++){
    const k=Math.max(0,fase-(1-i/16)*.42)
    fio.lineTo(-k*ext,-Math.sin(k*Math.PI)*Math.min(a*.28,14))
   }
   c.globalAlpha=Math.sin(fase*Math.PI)
   this.traco(fio,'#ff90ba55',5);this.traco(fio,'#ffb371',1.6)
   this.luz(-fase*ext,-Math.sin(fase*Math.PI)*Math.min(a*.28,14),6,'#fff2c4')
  }else{
   for(let i=-1;i<=1;i++){
    let dy=Math.sign(m.linhas)*Math.min(110,36+Math.abs(m.linhas)*9),k=p*(1-.16*Math.abs(i))
    const y0=y+k*dy,y1=y0+dy*(i?.23:.34),cor=i?'#e0479e':'#8153ef'
    c.globalAlpha=Math.sin(Math.PI*p)
    this.traco(new Path2D(`M${x+i*7} ${y0}V${y1}`),this.degradado(c.createLinearGradient(x,y0,x,y1),cor+'00',cor),1.7)
   }
  }c.restore()
 }
 quadro(t){
  if(!this.sujo&&t===this.ultimo)return
  // Só ouvindo, calado e sem nada voando: metade dos quadros basta. Numa placa fraca, um terço.
  const vao=t-this.ultimo;if(vao<120)this.lento+=((vao>24?1:0)-this.lento)*.02
  if(!this.sujo&&this.chegada==null&&this.estado==='ouvindo'&&!this.cursor&&!this.escrevendo&&!this.riscos.length&&!this.marcas.length&&this.leg.hidden&&this.voz[0]<.03&&t-this.ultimoSom<400&&this.sinal[0]<.05&&++this.pula%(this.lento>.3?3:2))return
  const c=this.ctx,w=this.w,h=this.h,s=this.estado,dt=Math.max(0,t-this.ultimo),u=t-this.inicio
  const leve=this.reduzir.matches,lim=x=>Math.max(0,Math.min(1,x)),suave=x=>lim(x)**2*(3-2*lim(x))
  const D=1350,leva=this.chegada
  if(leva!=null){
   if(leva<0){this.chegada=t+90;this.pos=null}
   else if(dt>70)this.chegada+=dt-16   // o computador engasgou: o voo espera, em vez de pular um pedaço
   if(t-this.chegada>D*1.32)this.chegada=null
  }
  const entra=this.chegada!=null,uc=t-this.chegada,voando=entra&&uc<D
  const fim=s==='saindo',pausa=s==='pausado',ouve=s==='ouvindo',pensa=s==='pensando'
  if(!this.sujo&&!this.arte&&!this.festa&&(!s&&!this.marcas.length&&!this.efeitos.length&&!this.cursor&&this.aviso.hidden||fim&&this.topo.hidden))return
  this.sujo=false;this.ultimo=t
  let alvo=this.posVoo(t);this.riscos=this.riscos.filter(r=>t-r.f.t<r.d)
  let alfa=s&&!pausa&&!fim?1:0
  this.opacidade=this.antes+(alfa-this.antes)*suave(u/400)||0
  let foco=alvo&&!leve&&s==='agindo',r=Math.max(250,Math.min(w,h)*.36)
  const forca=this.opacidade*this.veu
  const tom=`radial-gradient(ellipse 72% 88% at 50% 45%,rgba(230,147,168,${.052*forca}),rgba(164,99,221,${.078*forca}) 58%,rgba(102,53,204,${.138*forca}))`
  let fundo=!forca?'none':!foco?tom:`radial-gradient(circle ${r}px at ${Math.round(alvo.x)}px ${Math.round(alvo.y)}px,transparent 9%,rgba(203,127,194,${.044*forca}) 48%,rgba(133,77,218,${.102*forca}) 100%)`
  if(fundo!==this.fundo){this.canvas.style.background=fundo;this.fundo=fundo}
  if(this.recado&&t>this.recado.fim){this.recado=null;this.titulo.textContent=this.tarefa||{ouvindo:'Ouvindo',pronto:'Pronto',pensando:'Pensando',agindo:'Agindo',pausado:'Você está no controle',perguntando:'Aguardando você'}[s]||''}
  if(this.escrevendo)this.redigir(t,Math.min(dt,60))
  if(!this.folha.hidden)this.folha.style.opacity=leve?1:suave((t-this.iniFolha)/260)
  if(this.pergunta){
   const resta=this.pergunta.fim-t
   const contagem=Math.max(0,Math.ceil(resta/1000))+' s'
   if(this.tempo.lastChild.textContent!==contagem)this.tempo.lastChild.textContent=contagem
   this.tempo.firstChild.style.setProperty('--resto',lim(resta/this.pergunta.d)*100+'%')
   if(resta<=0)this.escolher('nao')
  }
  if(!this.aviso.hidden)this.aviso.style.opacity=leve?1:.15+.85*suave((t-this.inicioAviso)/210)
  if(!this.leg.hidden&&(!this.legEmRepouso||this.recolher!=null||t>=this.fimLeg-400))this.mostrarFrase(t)
  const tempo=leve?0:t,ba=tempo*.003
  this.voz=this.voz.map((v,i)=>{const a=t-this.ultimoSom<90?this.sinal[i]:0;return v+(a-v)*(1-Math.exp(-dt/(a>v?12:165)))})
  let [v,b,hf]=leve?[0,0,0]:this.voz
  this.barras?.forEach((bar,i)=>{
   let onda=(1+Math.sin(ba*2.8+i*1.7))*.5
   const altura=pensa?4+onda*4:4+(1-Math.abs(i-2)*.31)*(7+(v*17+5)*onda)
   bar.style.transform='scaleY('+altura/15+')'
  })
  const viagem=(voando||fim)&&!leve
  const aberto=fim?1-suave(u/280):entra?suave((uc-D*.6)/240):s==='chegando'&&leve?suave(u/240):1
  this.topo.style.opacity=aberto
  this.topo.style.visibility=aberto>.04?'visible':'hidden'
  if(entra||s==='chegando'||leva!=null&&!fim)this.corpo.hidden=voando
  if(fim&&u>=(leve?410:1210)){this.topo.hidden=true;c.clearRect(0,0,w,h);return}
  const cheio=!!(this.marcas.length||this.efeitos.length||this.riscos.length||alvo||viagem||entra||this.arte||this.festa),geral=this.grande||cheio
  this.grande=cheio
  if(geral)c.clearRect(0,0,w,h);else c.clearRect(w/2-180,0,360,242)
  const iluminar=ouve&&!this.fala&&!leve&&forca>0
  if(!geral&&(iluminar||this.iluminado)){
   c.clearRect(0,0,w,92);c.clearRect(0,92,56,h);c.clearRect(w-56,92,56,h);c.clearRect(0,h-24,w,24)
  }
  this.iluminado=iluminar
  if(iluminar)this.aurora(t,v,b,hf,forca)
  for(let m of this.marcas)this.anotar(m,t)
  if(this.arte)this.rabiscar(t)
  if(this.festa)this.festejar(t)
  this.efeitos=this.efeitos.filter(m=>t-m.t<m.d)
  if(!leve)for(let m of this.efeitos)if(t>=m.t)this.efeito(m,t)
  if(!leve)for(const r of this.riscos)this.risco(r,t)
  if(!s&&!alvo)return
  let x=w/2,y=this.y,tam=this.tam,ang=0,asa=0,cauda=0,chao=true
  c.save()
  const centro={x,y},chega={a:{x:-65,y:h*.32},c:{x:w*.2,y:h*.38},e:{x:w*.31,y:y-25},b:centro,t:this.chegada,d:D}
  if(entra&&!voando)this.rastro(chega,t,tam)   // já pousou: o rastro ainda se apaga
  if(viagem){
   const f=voando?chega:
    {a:this.saida||centro,c:{x:w*.69,y:y+6},e:{x:w*.81,y:h*.31},b:{x:w+95,y:h*.12},t:this.inicio+90,d:1050}
   const k=lim((t-f.t)/f.d),q=this.ponto(f,k)
   this.rastro(f,t,tam);x=q.x;y=q.y;ang=q.ang*(voando?1-suave((k-.74)*4):1);if(voando)this.pos={x,y}
   tam*=.62+.38*(voando?k:1-k);chao=voando&&k>.9;asa=Math.sin(k*13)*30;cauda=Math.sin(k*13+.6)*19
  }else{
   if(fim)c.globalAlpha=aberto
   if(!leve){
    y+=Math.sin(ba)*2.1;asa=8*Math.sin(ba+.6);cauda=6*Math.cos(ba)
    if(ouve||this.fala){asa+=v*33+b*18+hf*11*Math.sin(ba*6);cauda+=hf*27+b*9;tam*=1+v*.085;this.ondas(x,y,tempo,v,b,hf)}
    if(pensa){ang=-.11+Math.sin(ba*1.65)*.095;asa+=13*Math.cos(ba*1.6);this.luz(x,y,64,'#dba3ff40')}
    if(s==='pronto'){let q=Math.sin(Math.PI*lim(u/810));y-=q*10;ang=-q*.19;asa+=q*27;this.luz(x,y,76,'#ffb1753b')}
    if(pausa){y+=7*suave(u/370);asa=-31;cauda=-19;ang=.065;tam*=.88}
    if(s==='agindo'&&alvo)ang=Math.max(-.2,Math.min(.22,(alvo.x-x)/w*.54))
   }
  }
  if(s)this.ave(x,y,tam,ang,asa,cauda,v,chao);c.restore()
  if(alvo&&!leve&&(!pausa||u<520)){
   const f=this.voo,k=f?(t-f.t)/f.d:2
   if(f&&!this.riscos.some(r=>r.f===f))this.rastro(f,t,26)
   const virar=(a,b,p)=>a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*suave(p)
   const pouso=pausa?suave(u/320):0,acorda=this.acordar==null?1:suave((t-this.acordar)/310)
   const freio=Math.sin(Math.PI*lim((k-.74)/.32))
   let rot=-2.47
   if(alvo.planando)rot=pensa?virar(-2.47,alvo.ang,u/460):alvo.ang
   if(f&&k<1)rot=virar(virar(f.origem,alvo.ang,k/.16),-2.47,(k-.78)/.22)
   if(pausa)rot=virar(alvo.ang??-2.47,-.12,pouso)
   const desloc=f?20*((f.planando?0:1-suave(k/.18))+suave((k-.82)/.18)):
    alvo.planando?(pensa?20*(1-suave(u/460)):0):20
   c.save();c.globalAlpha=acorda*(pausa?1-suave((u-215)/305):1)*(this.volta&&f?1-suave((k-.72)/.28):1)
   this.ave(alvo.x-desloc*Math.cos(rot),alvo.y-desloc*Math.sin(rot)+9*pouso,
    34*(.76+.24*acorda),rot,Math.sin(ba*2)*10+freio*46-pouso*28,6+freio*24,freio,false)
   c.restore()
  }
 }
}
window.Rasante=Rasante

window.Rasante = Rasante;

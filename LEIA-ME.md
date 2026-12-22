# Rasante

[Vídeo](https://www.youtube.com/@rasanteapp) · [Demonstração no navegador](https://bjorncarioca.github.io/rasante/) · [Servidor próprio (Android)](docs/self-host.md) · [Segurança](SECURITY.md) · [Como contribuir](CONTRIBUTING.md) · [English](README.md)

Você fala, ele vê a tela e faz, enquanto você ainda está falando. Roda no seu computador, com a assinatura que você já tem (Claude ou ChatGPT), com uma IA local ou com a sua chave.

**Abrir:** Ctrl + Shift + Espaço, o ícone na bandeja, ou «Rasante, ativar» (ligue em Ajustes). **Interromper:** «para», Esc duas vezes, ou o botão da etiqueta. **Sair:** «Rasante, parar». **Assumir o controle:** mexa no mouse ou digite; quando você larga, ele olha de novo e continua.

## Como ele responde

| Você fala | Quem resolve | Até agir, no notebook (15/12/2026, noite) |
|---|---|---|
| «Abre o Maps e procura padaria na Savassi», «nova aba», «rola para baixo», «abre a calculadora», rota, pesquisa | atalho, sem IA | 0,34 a 0,87 s |
| «Abre o YouTube» com ele já aberto | vai para a aba que existe | 0,45 s |
| «Clica em Rotas» (o nome está na tela) | os nomes que o Windows dá aos botões | 0,8 s |
| «Clica em Oscar Niemeyer» (link fora da parte visível) | os links da página, lidos assim que ela abre | 1,0 s |
| «Clica na primeira padaria», «me mostra onde apaga» | a IA olha a tela | 1,5 a 1,7 s |
| «Acha a multa da rua tal» (está na página, fora da vista) | a IA lê a página inteira | 1,2 a 1,3 s |
| A mesma, três páginas adiante | a IA vira as páginas | 4,4 a 11 s |
| «Faz um resumo desta página» | a IA lê a página inteira e escreve num cartão | 1,9 s até começar a escrever |

A própria IA leva de 0,55 a 1,1 s para responder; abaixo disso não dá com a assinatura. Meça na sua máquina com `provas/cronometro.py`.

## O que ele faz além de clicar

- **Botões por número** (18/12/2026): junto com a foto, a IA recebe a lista numerada dos botões, links e campos da janela da frente (nome, papel e lugar) e responde «clicar #12». Antes de clicar, ele relê o item 12 na tela: o mesmo nome, o mesmo papel, o mesmo lugar. Mudou? Não clica às cegas: a IA olha de novo. O clique por ponto continua para o que não está na lista (imagem, mapa). No Windows.
- **Sem tirar o seu mouse** (18/12/2026, Ajustes → «Trabalhar sem mexer no meu mouse», ligado de fábrica): o item da lista que o próprio programa sabe apertar (botão, link, caixa de marcar, opção, aba, lista de escolha) é apertado por dentro, e o campo vazio recebe o texto do mesmo jeito; o seu ponteiro fica onde está e a ave vai até lá do mesmo jeito. Linha de lista, arquivo, dois cliques e o que não está na lista vão com o mouse, como sempre. Mexeu no mouse, ele para. No Windows.
- **Usa o que já está aberto:** a janela do programa, a aba do site, e a mesma aba para uma pesquisa nova. Outra, só com «nova» ou «outra».
- **Escreve na tela:** resumo, explicação, tradução da página inteira. «Copia isso» leva o texto; «fecha o cartão» limpa.
- **Procura de verdade:** lê a página inteira, rola até o achado e circula. Não está ali? Segue pelas próximas páginas, menus e busca do site antes de dizer que não achou, e diz onde olhou.
- **Tarefa longa:** anota o que já fez e o que falta, confere cada arquivo que chega em Downloads e não se fecha no meio. Até 250 passos; se ficar repetindo a mesma coisa, para e avisa. «Continua» retoma de onde parou.
- **Lembra da conversa:** o que você pediu e o que ele respondeu vale até fechar, mesmo quando a conversa com a IA é trocada por trás. Fechou, sumiu.
- **Desfaz a bagunça:** «fecha as abas que você abriu» fecha só as dele. Na dúvida (você mexeu enquanto abria, ou duas abas nasceram juntas), não conta como dele.
- **Modo professor** (18/12/2026): «modo professor» e o que a IA faria vira apontar: a ave voa até o botão, circula e escreve o que fazer («Clique em «Busca», digite «padaria» e aperte Enter»), um passo por pedido; quem faz é você. «E agora?» mostra o próximo. Nunca clica, digita nem aperta tecla, nem por atalho: as mãos ficam travadas por baixo também. «Sai do modo professor» (ou fechar o Rasante) volta ao normal; a etiqueta da ave mostra «Professor» enquanto vale.
- **Nota por programa** (18/12/2026): «No Gmail, sempre assina Abraço, Matheus» vira uma nota que só vale no Gmail; «esquece a nota do Gmail» apaga. Também se escrevem em Memória → «Notas por programa ou site». A nota vai para a IA junto com o pedido só quando aquele programa ou site está na frente (pelo nome no título da janela, sem o nome do navegador, ou pelo endereço na barra), como preferência sua: as regras de perguntar antes continuam. Sem «sempre», «nunca» ou «a partir de agora», «no Gmail, procura…» é pedido, não nota.
- **Rotinas:** «quando eu disser bom dia, abre o admin, o gmail e a agenda». Depois é só dizer «bom dia». Também se escrevem em Rotinas, e podem ter hora marcada. Passo que envia, paga, publica ou apaga é ignorado: rotina só abre e mostra.
- **Se preenche sozinho** (Ajustes → «Montar rotinas e sites pelo que eu uso»): lê o endereço, o título e a hora das páginas no histórico do navegador, só neste computador, dá nome aos sites que você mais usa e sugere rotinas pelo que se repete. Banco, página de senha e janela anônima ficam de fora.
- **Aprende caminhos:** o botão que a IA acertou duas vezes com as mesmas palavras, na terceira vai direto.
- **«Tira um print»** copia a foto da tela; **«mostra o diário»** abre o que você pediu e o que ele fez.

## Qual IA responde

Em Inteligência, o Rasante mostra o que já está instalado e conectado neste computador, prova cada IA com uma tela de mentira antes de deixar usar, e mostra o limite e o uso de cada uma.

| Onde | Quais | Como entra |
|---|---|---|
| Sua assinatura | Claude, Codex (ChatGPT) | o programa oficial, com a conta já conectada |
| Agentes | OpenCode, Hermes Agent | o programa instalado; nenhum deles pode usar ferramenta própria |
| Com a sua chave | OpenRouter, OpenAI, Google Gemini, Groq, Mistral, ou outro endereço compatível | a chave fica cifrada pelo Windows e nunca aparece em mensagem de erro |
| Neste computador | Ollama, LM Studio, llama.cpp | o servidor local, sem conta |
| Em preparo | Gemini CLI, Copilot, Cursor, Goose, Kiro, Grok | aparecem, mas ainda não se usam: falta provar que respondem só com texto |

- **Troca:** escolha outra em Inteligência. Se a preferida chegar ao limite, entra a próxima da sua lista, e a preferida volta quando o limite renova.
- **A IA só conversa.** Quem clica e digita é o Rasante, com as regras abaixo. As ferramentas do OpenCode e do Codex são desligadas na abertura; pedido de ferramenta interrompe a resposta.
- **Medido em 16/12/2026:** Claude 0,6 a 1,1 s, Codex 1,1 a 1,7 s, Qwen local 1,9 s com o modelo já carregado.

## Quem ele ouve

- **Só voz de gente** (Silero VAD, no próprio computador). Com ventilador forte, acertou 72 de 90 comandos; com a sala quieta, 72.
- **A sua voz**, depois de ler três frases em Ajustes → Minha voz (CAM++ da 3D-Speaker). Guarda uma assinatura de 192 números, nunca o som. Medido com uma voz real contra 18 outras (`provas/quem_fala.py`): em frase de 1,2 s ou mais, 98% das suas passam e 93% das outras são barradas (99% a partir de 2 s); em frase de 0,8 s, 67% das outras; abaixo disso não dá para saber, e ele ouve. Serve contra TV e conversa por perto; não é senha: uma gravação da sua voz passa.
- **O «pode» é mais rígido:** com uma pergunta na tela, até a palavra curta é conferida, e na dúvida não vale. 1 em cada 5 «pode» curtinhos seus é recusado: repita ou toque no botão. Só vale o que ninguém diz por dizer («pode», «sim», «confirmo»); com «beleza» ou «claro» ele pede o «pode». A pergunta vence em 1 minuto.
- **«Para» vale de qualquer voz**; o que vier emendado nele, só da sua.
- Sem cadastro, ele ouve quem estiver por perto, e um pedido emendado no «Rasante, ativar» só abre site ou programa conhecido.
- **Não ouve o ditado do Galdur Transcript:** ele acende um aviso do Windows enquanto grava (`rasante/convivio.py`).
- **Fechado, espera só «Rasante, ativar»**, se você ligar essa opção (vem desligada). O som é transcrito aqui e jogado fora; da conversa dos outros só se olha, de meio em meio segundo, se é a sua voz. Não escuta por fone sem fio, e para depois de 10 minutos sem uso na bateria, ou 4 horas na tomada. Desliga em Ajustes ou na bandeja.
- **Trocar de IA falando:** «usa o Opus com esforço alto», «esforço médio», «liga o modo rápido», «que modelo você está usando?». Vale no pedido seguinte, no computador e no celular. No painel, o botão do canto mostra provedor, modelo, esforço e velocidade; a lista vem do próprio provedor, na versão mais nova do programa dele que houver na máquina (`conexoes.achar_novo`).
- **Gente falando sem parar em volta** (17/12/2026): a frase não acaba em silêncio, e até aí nada do que se dizia valia. Agora ele acha, pela voz, onde você começou e onde parou, e transcreve só esse pedaço. Medido em `provas/conversa_em_volta.py`: o chamado foi de 2 para 20 de 22; comandos com ele aberto, de 0 para 11 de 12. Pausa entre «Rasante» e «ativar» também vale.
- **Cada microfone muda a sua voz.** Cadastrada no PC, no notebook passavam 8 de cada 100 falas (uma hora de conversa real, com mais gente na sala, inclusive o que ele falou de longe ou junto com os outros); cada «Rasante, ativar» ensina a voz naquele microfone, e passam 60. Das outras pessoas, de 0 a 2. Para pagar, enviar ou apagar só conta depois de quatro chamados.

## O que ele confere sozinho

- Enviar, pagar, publicar ou apagar sem você ter dito: pergunta antes. O que você pediu vale na hora.
- Enter numa caixa de mensagem de chat também envia: mesma regra. Em busca, lista ou e-mail, não.
- **O que você manda, ele faz,** sem perguntar: enviar, apagar, pagar, fechar programa. **«Não precisa me perguntar mais»** vale para tudo, em qualquer lugar, até fechar; só continua perguntando antes de pagar algo que você não pediu. Na página que já está aberta, troca de folha, busca ou filtro sem perguntar; para outro canto do site vai pelos links, que confere pelo nome. «Continua» segue o último pedido, mesmo terminado, sabendo o que já foi feito.
- Não escreve por cima nem apaga texto que já estava lá, a não ser que você peça.
- **Senha** (19/12/2026): «entra na minha conta» e ele preenche o e-mail e pede a senha. Você fala, soletra («maiúscula M, a, t, 7, exclamação») ou digita na caixa dele; quem preenche é o programa, e a IA, a legenda e o diário não recebem. Terminou com «e guarda», fica no cofre deste aparelho (DPAPI no Windows, Chaves no Mac, Keystore no Android), só para aquele site ou programa. «Quais senhas você guardou?», «esquece a senha do Gmail», «abre as minhas senhas». No painel, a aba **Senhas** mostra cada conta com o site e o login (várias por site), e deixa acrescentar, mudar, tirar, mostrar e copiar; a IA fica sabendo do site e do login, nunca da senha, e uma chave ali desliga isso. Mostrar pede rosto, digital ou PIN, se o computador tiver; com a senha à vista, o painel sai da foto da IA. Ele não aperta o olhinho que mostra a senha. No Linux, quem digita é você.
- **«Não sou um robô»**: com você ali e pedindo, ele resolve, até três tentativas. É para quem não usa as mãos, não para cadastro em série.
- Para voltar a um site aberto, confere o endereço na barra, não só o título da aba.
- Só abre site conhecido, site seu (painel → Sites) ou site que você disse o nome.
- Alt+F4, Win+L, Win+R, Shift+Delete e Ctrl+Shift+Esc ele só aperta se você mandar («fecha o Word», «bloqueia o computador»).
- O som é transcrito aqui mesmo e não vai para o disco. A foto da tela vai para a IA que você escolheu (com uma IA local, não sai do computador) e não vai para o disco. A camada que você vê não aparece na foto nem em gravação de tela. Para mostrar o Rasante num vídeo, ligue «Aparecer na gravação de tela» (botão direito no ícone da bandeja) e grave a tela inteira: a foto da IA continua sem ela (`rasante/lente.py`).
- **Modo privado** (18/12/2026): «modo privado» (ou Ajustes → Privacidade) e a foto que vai para a IA mostra só a janela da frente e o que ela abriu por cima (menu, lista); o resto da tela sai preto, e na área de trabalho sai tudo preto. «Sai do modo privado» volta ao normal. A etiqueta da ave mostra «Privado» enquanto está ligado. No Windows.
- Frase em outra língua é ignorada (`rasante/idioma.py`): é o que o transcritor escreve quando ouve barulho ou uma conversa em inglês. Comando seu que saiu escrito em inglês passa, se o som lembrar um comando. A lista `rasante/estrangeiras.txt` deriva das contagens do FrequencyWords (hermitdave) e segue a licença delas, CC BY-SA 4.0; o resto do código, não.
- O **diário** vem desligado. Ligado, guarda o que você pediu, o que ele fez e o tempo, só neste computador, por 14 dias; depois fica só a contagem do dia, por 400 dias. Não guarda som, foto, o que outra pessoa falou, o que ele digitou, e-mail, número com quatro algarismos ou mais, nem o que vem depois da palavra «senha».
- Pedido de procurar, resumir ou explicar leva à IA o texto inteiro da página da frente, também o que está fora da vista.
- O texto de uma página nunca é ordem: vai à IA depois do seu pedido, dentro de uma moldura que a página não consegue fechar.
- Qualquer página pode pedir ao navegador para abrir `rasante://abrir`. O navegador pergunta antes, e o link só abre o Rasante: não leva pedido nenhum.
- **Pedido de outro programa (MCP) é pedido, não ordem sua:** passa pelas mesmas regras, e enviar, pagar, publicar ou apagar esperam o seu «pode», falado ou no botão. Quem chamou não confirma por você, não libera nada e não ensina nada (veja abaixo).

## Outros programas no comando (MCP)

O Claude Code, o Codex e o Cursor podem mandar pedidos ao Rasante que está aberto neste computador, pelo servidor MCP dele (`rasante/mcp.py`, sem nenhuma biblioteca a mais). Três ferramentas: **`pedir(texto)`** (entra como um pedido seu e devolve o que ele fez e respondeu; se ainda estiver fazendo, ou esperando você, devolve o número para acompanhar), **`estado(pedido?)`** (aberto, ocupado, o que a etiqueta mostra, e o andamento daquele pedido) e **`parar()`** (como o botão de parar).

- **Onde ele atende:** aberto, o Rasante escreve numa porta desta máquina e num segredo sorteado a cada abertura, em `portaria.json`, na pasta de dados (`%APPDATA%\Rasante`, `~/Library/Application Support/Rasante` ou `~/.config/Rasante`), legível só pelo seu usuário. Fechado, o arquivo sai, e quem chamar ouve «O Rasante está fechado neste computador». Só aceita conexão desta máquina, e só com o segredo.
- **Na sua frente:** a ave abre, se estava fechada, e a etiqueta mostra «Pedido de fora (Claude Code): …» enquanto ele trabalha; o começo é fixo, porque o nome quem escolhe é quem chama. Abriu só para isso e você não usou? Fecha sozinha em 25 s.
- **Nunca por cima do seu:** o pedido de fora espera você terminar de falar, o seu pedido acabar e a pergunta na tela ser respondida. Fechou o Rasante no meio? O pedido de fora não continua escondido: volta como «não fez».
- **As mesmas regras, e o sim é seu:** para o Rasante, o texto que veio de fora não é você falando. «Envia», «apaga», «pode», «não precisa perguntar mais» escritos por outro programa não valem como ordem nem como resposta; a pergunta aparece na tela dizendo de quem é o pedido («Pedido de outro programa (Claude Code), não seu. …»), e só o seu «pode» (falado ou no botão) faz. O seu «não precisa me perguntar mais» vale para os SEUS pedidos, não para os de fora. Pedido de fora também não cria rotina, não guarda recado e não troca a IA.
- **Para confiar neles:** `"confiar_em_programas": true` no `config.json` (de fábrica, desligado). O pedido de fora passa a valer como seu, com a sua escolha de «Fazer sem me perguntar» e as suas senhas guardadas; só confirma pagamento que o pedido não mandou fazer. Continua sem responder por você a uma pergunta que está na tela, sem guardar recado e sem trocar a IA. Ligue só se confia em tudo que roda neste computador: uma IA enganada por um texto da internet passaria a agir na sua tela.
- **Para desligar:** `"outros_programas": false` no `config.json` da pasta de dados.

Para adicionar (troque o caminho pelo da sua instalação; o `PYTHONPATH` é a pasta do Rasante):

```powershell
# Claude Code, no Windows
claude mcp add rasante -e PYTHONPATH="$env:LOCALAPPDATA\Rasante" -- "$env:LOCALAPPDATA\Rasante\.venv\Scripts\python.exe" -m rasante.mcp
```

```bash
# Claude Code, no Mac
claude mcp add rasante -e PYTHONPATH=/Applications/Rasante.app/Contents/Resources/app -- /Applications/Rasante.app/Contents/Resources/app/python/bin/python3 -m rasante.mcp
# Claude Code, no Linux (a pasta do git clone)
claude mcp add rasante -e PYTHONPATH="$HOME/rasante" -- "$HOME/rasante/.venv/bin/python" -m rasante.mcp
```

Codex (`~/.codex/config.toml`):

```toml
[mcp_servers.rasante]
command = 'C:\Users\VOCE\AppData\Local\Rasante\.venv\Scripts\python.exe'
args = ["-m", "rasante.mcp"]
env = { PYTHONPATH = 'C:\Users\VOCE\AppData\Local\Rasante' }
tool_timeout_sec = 120
```

Cursor (`~/.cursor/mcp.json`):

```json
{ "mcpServers": { "rasante": { "command": "C:\\Users\\VOCE\\AppData\\Local\\Rasante\\.venv\\Scripts\\python.exe", "args": ["-m", "rasante.mcp"], "env": { "PYTHONPATH": "C:\\Users\\VOCE\\AppData\\Local\\Rasante" } } } }
```

Sem `PYTHONPATH`, também serve o caminho do arquivo: `<python> <pasta do Rasante>/rasante/mcp.py`. O `pedir` espera até 50 s pelo fim (`esperar_s` muda); demorou mais, `estado(pedido=…)` acompanha.

## No celular (Android)

Um aplicativo à parte (`celular/`), com a mesma ave. Ele ouve no próprio aparelho, vê a tela e toca; o motor (as mesmas regras, memória e IA daqui) fica num servidor seu (`rasante/celular.py`), para funcionar com o computador desligado.

- **Chamar:** «Rasante, ativar» (ligue no painel do aplicativo), o ícone, o botão «Rasante» nos atalhos da barra de cima, ou a tecla lateral (Ajustes → Funções avançadas). **Fechar:** o mesmo, o botão da etiqueta ou «Rasante, parar».
- **«Rasante, ativar» com ele fechado:** quatro peneiras, da mais barata para a mais cara (há som, é frase curta, é a voz dela, é o nome). Com a tela apagada e fora da tomada, para depois de dez minutos e volta quando a tela acende. O painel mostra o gasto de bateria medido no próprio aparelho.
- **No meio da conversa dos outros** ele também atende, pela mesma regra do computador. O Android encerrou a escuta para economizar? Aparece «Toque para eu voltar a ouvir»; em Ajustes do Rasante, «não dormir» evita isso.
- **Sem internet** (`Local.java`): abre aplicativo pelo nome, volta, vai para o início, mostra notificações e muda o volume. O resto fica guardado por 45 s e segue quando ela voltar. Internet lenta: avisa, e manda fotos menores.
- **O que houve com ele fechado** (só contas: frases, dúvidas, vezes em que o Android o encerrou) chega ao servidor na abertura seguinte, em `fechado.jsonl`, na pasta do aparelho.
- **Só a voz dela:** a conferência é no aparelho (`Voz.java`, o mesmo modelo do computador); o som não sai dele. O cadastro chega do servidor (`voz.json` na pasta do aparelho) ou se grava no painel.
- **Modo rascunho:** «modo rascunho» e ele mostra cada resposta antes; «manda», «pula» ou o que mudar. Também serve para um pedido só: «…mas me mostra antes».
- **Responde falando**, e para quando ela fala por cima. «Só escreve» desliga; no silencioso, só escreve.
- **Tarefas com nome** (`rasante/missoes.py`): «bom dia, Rasante», «faz a ronda», «manda a nota para o grupo da obra», «salva referências para o projeto X», «onde está mais barato». O que é de cada pessoa (painéis, grupos, projetos) fica em `missoes.json`, na pasta do aparelho no servidor, nunca no código.
- **Número não se inventa:** o que não apareceu em nenhuma tela, nem na fala dela, não entra em resumo nem em mensagem; soma e comparação quem faz é o programa.
- **Pedido de outro lugar:** `GET /rasante/gestao/pedir/<quem>/<texto em base64>` com o segredo da gestão. Aberto, faz na hora; fechado e ouvindo o nome, acorda; senão, espera até 12 horas.
- **O acesso à tela só fica ligado enquanto ele está aberto.** Os aplicativos de banco reclamam de acesso ligado; fechado, não há o que ver. Para isso, uma vez, pelo computador: `adb shell pm grant com.rasante.app android.permission.WRITE_SECURE_SETTINGS`.
- **Pôs o dedo na tela, ele para** e espera. A senha ela fala ou digita, e quem preenche é o aparelho: o servidor e a IA não recebem. Pagar o que ela não pediu, só com o dedo ou com «pode pagar».
- **Cada aparelho tem a sua senha**, criada por um código que vale uma vez, por dez minutos. Perdeu o celular? Tire o aparelho: a conversa cai na hora.
- **Atualiza sozinho** pelo Wi-Fi, quando está fechado, com a mesma assinatura (`rasante.apk` e `rasante.json` ao lado da pasta de dados).
- **Montar:** `RASANTE_MODELOS=…/modelos RASANTE_CHAVE=…/chave.properties ./gradlew assembleRelease` em `celular/` (Java 17 ou mais novo e o SDK 36). **Servidor:** `celular/servidor/instalar.sh`. **Aplicativos de mentira para provar no simulado:** `./gradlew :figurantes:assembleDebug`.
- **Rota, música e Bluetooth sem IA** (0.9.9): «coloca o Maps para a Rua Tal, 330, liga o Bluetooth no Uconnect e ativa a música» sai de uma vez, com a rota por cima no fim (`rasante/direto.py`). O que depende de olhar («esse endereço que ela mandou») segue com a IA.

## No iPhone (prévia)

Lá nenhum aplicativo vê nem toca a tela dos outros: ele ouve, responde e abre as coisas no lugar certo (rota, música, ligação, lembrete, agenda, a conversa do WhatsApp com o texto pronto). O aplicativo é `iphone/`, em Swift; o motor, `rasante/iphone.py`, sem foto nem lista de botões. Como instalar e o que ele não faz: [docs/iphone.md](docs/iphone.md). Prova no simulado: `.github/workflows/iphone.yml`.

## Peças

| Peça | Arquivo |
|---|---|
| Casca (janela transparente, bandeja, atalho, `rasante://abrir`) | `interface/camada/` (Electron) |
| Desenho da camada | `interface/prototipo/index.html`; depois de mexer, `node interface/montar.mjs` |
| Entrada do motor | `rasante/motor.py`; conversa com a casca por uma porta local com senha sorteada (`canal.py`) |
| Laço | `rasante/voo.py` |
| Ouvido (modelo aberto Parakeet, no processador) | `rasante/ouvidos.py`, `microfone.py`, `comandos.py` (reconhece comando curto pelo som), `vozes.py` (é gente? é ela?), `chamado.py` («Rasante, ativar»), `convivio.py` |
| Atalhos sem IA | `rasante/reflexos.py`; o que já está aberto, `abertos.py` |
| Diário e hábitos | `rasante/caderno.py` |
| Memória da conversa, notas da tarefa e Downloads | `rasante/memoria.py` |
| IA: duas sessões abertas, a que responde primeiro e a que confere | `rasante/cerebro.py` |
| As outras IAs: conversa com cada programa, escolha, troca no limite, prova e uso | `rasante/conexoes.py`, `rasante/provedores.py`; a lista é `interface/camada/provedores.json` |
| O que ele aprende com o uso (sites e rotinas) | `rasante/aprender.py` |
| Painel: início, inteligência, agenda, fluxo, rotinas, sites | `interface/camada/configurar.*`, `painel-*.js`, `agenda.js`; abertura, `abertura.js` |
| Mãos, olhos e nomes da tela | `rasante/telas_windows.py`, `rota.py`; a pessoa no controle, `pessoa.py`; no Mac, `telas_mac.py`; no Linux (prévia), `telas_linux.py` e `microfone_linux.py` (a escolha é em `rasante/__init__.py`) |
| O que pergunta antes | `rasante/travas.py` |
| Outros programas no comando (MCP) | `rasante/mcp.py` (o servidor, por stdio); `rasante/portaria.py` (onde o motor atende); o pedido de fora no laço, `voo.DeOutroPrograma` |

## Instalar

**Windows 10 ou 11 (64 bits):** abra o PowerShell e rode

```powershell
irm https://raw.githubusercontent.com/Bjorncarioca/rasante/main/instalar.ps1 | iex
```

Ele vai para `%LOCALAPPDATA%\Rasante` com um Python e um Electron só dele (não instala nada no sistema), baixa os modelos de voz
(uns 700 MB) da página de versões, confere cada download pela impressão digital (SHA-256), cria o `Rasante.exe` (o Electron com o
nome e a ave, `interface/batizar.py`), os atalhos na Área de Trabalho e no menu Iniciar e a abertura junto com o Windows. Depois,
no painel, em Inteligência, escolha a sua IA. Para tirar: `powershell -File $env:LOCALAPPDATA\Rasante\instalar.ps1 -remover` e
apague a pasta. Modelos: nemo-parakeet-tdt-0.6b-v3 int8 (CC BY 4.0), Silero VAD 6.2 (MIT), 3D-Speaker CAM++ (Apache 2.0).

**Mac (macOS 13 ou mais novo, chip Apple ou Intel):** abra o Terminal e rode

```bash
curl -fsSL https://github.com/Bjorncarioca/rasante/releases/latest/download/instalar.sh | bash
```

Ele escolhe o arquivo certo para o seu Mac, confere a impressão digital, instala em Aplicativos e deixa as vozes prontas. Depois a
ave pede as três licenças do Mac (Microfone, Gravação de Tela, Acessibilidade). Detalhes: `mac/COMO-INSTALAR.txt`.

**Linux (PRÉVIA, só X11; Wayland não entra):** de dentro da pasta (`git clone`), `bash linux/instalar.sh --conferir` diz o que falta
no sistema (`xdotool`, `xclip`…) e `bash linux/instalar.sh` monta tudo dentro da própria pasta, com cada download conferido. Ele vê
a tela, mexe o mouse e o teclado, ouve e pensa como no Windows, mas não lê o nome dos botões, o campo em foco, o texto da página nem
o endereço na barra: onde a regra depende disso, fica do lado seguro (pergunta antes de Enter num chat, não digita onde se fala de
senha, abre em outra aba). A ave aparece na foto da IA, e a casca (Electron) não foi provada no Linux. Tudo em `linux/COMO-INSTALAR.txt`.

## Provas

| Prova | O que garante |
|---|---|
| `provas/test_*.py` | regras, laço, motor, atalhos e ouvido, sem tela |
| `provas/test_mcp.py` | um cliente MCP de mentira abre `python -m rasante.mcp` e conversa com o motor inteiro: entra, o segredo errado cai, pedido de enviar sem o seu sim não passa, o «pode» de outro programa não vale, sem o Rasante aberto a resposta é clara |
| `provas/test_linux.py` | o Linux com um X de mentira (as mãos, Esc, a pessoa no controle, as teclas proibidas) e o laço do lado seguro; com X de verdade (ou Xvfb) e `xdotool`, clica, aperta tecla e escreve com acento numa janela do `xev` |
| `provas/conversa_por_perto.py` | com a IA de verdade: conversa alheia vira silêncio, pedido vira ação |
| `provas/test_celular.py` | o motor do celular com um aparelho de mentira ligado de verdade: quem entra, onde toca, o que pergunta, quando para |
| `provas/chegada.cjs` | a ave entra voando pela esquerda, pousa no meio e sai inteira pela direita, quadro a quadro |
| `provas/agenda.cjs`, `painel.cjs`, `painel_telas.cjs` | as telas do painel, num navegador sem janela (`PLAYWRIGHT` aponta para o pacote) |
| `provas/mutantes.py` | defeitos plantados, um por regra: todos têm de ser pegos |
| `provas/ao_vivo.py` | o programa inteiro com microfone de mentira: abre e fecha pela voz, obedece, não ouve o ditado, ignora conversa |
| `provas/conversa_em_volta.py` | gente falando sem parar em volta: o chamado e os comandos, com vozes do Windows |
| `provas/trava_codex.py`, `provas/trava_agentes.py` | as IAs de terminal não leem, não criam, não abrem e não navegam: rodar a cada versão nova do Codex ou do Antigravity |
| `celular/provas/ProvaLocal.java` | o nome e o que se faz sem internet, sem Android |
| `provas/procura_windows.py` | num portal e num e-mail de mentira: achar, virar páginas, baixar quatro arquivos, nenhuma pergunta à toa |
| `provas/navegar_windows.py` | trocar de endereço na mesma aba: cai na barra, nunca na página nem por cima do que você escrevia |
| `provas/botoes_windows.py` | numa página de prova: a lista numerada que a IA recebe, o item relido antes do clique, o número velho que não se clica depois que a página mudou, botão, link, caixa e campo apertados sem o ponteiro sair do lugar, a foto do modo privado só com a janela da frente, e o modo professor apontando sem apertar |
| `provas/quem_fala.py` | vozes de verdade: quanto da sua passa e quanto das outras é barrado |
| `provas/barulho.py` | comandos falados com ventilador, batidas e conversa ao fundo |
| `provas/comandos_voz.py` | comandos curtos falados: 60 de 90 certos sozinho, 79 com a segunda pergunta pelo som |
| `provas/seguranca_windows.py`, `camada_windows.py`, `pagina_windows.py` | na tela de verdade, só em janelas que a prova abriu |
| `provas/cronometro.py` | os tempos acima, com fala gravada e navegador de prova; para se houver gente usando a máquina ou som tocando nela |

Ainda não conferido: dois monitores de verdade; voz de gente em sala com barulho (as falas de `barulho.py` são sintéticas); o Linux numa
área de trabalho de verdade (provado no Xvfb do WSL, sem gerenciador de janelas, sem a casca e sem microfone de verdade); o MCP com
o Claude Code, o Codex e o Cursor de verdade (provado com um cliente MCP de mentira que fala o mesmo protocolo).

## Marcas

As logos dos provedores (`interface/camada/logos/`) são das empresas donas e aparecem só para identificar cada uma. Os arquivos vêm de `@lobehub/icons-static-svg` 1.107.0 (MIT) e do repositório do llama.cpp (MIT).

## Licença

Grátis para você: uso pessoal e uso no seu próprio trabalho, por você mesmo, no seu computador e no seu celular. Empresa ou equipe em que mais de uma pessoa usa, revenda, produto ou serviço hospedado: licença comercial. O nome «Rasante» e a ave são marca e não entram na licença. Texto completo em [LICENSE.md](LICENSE.md) (PolyForm Noncommercial 1.0.0 com uma permissão a mais, para o uso individual no trabalho).

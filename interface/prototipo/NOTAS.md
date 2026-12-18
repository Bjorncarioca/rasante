# Rasante

Abra [index.html](index.html) diretamente no navegador. O roteiro de 41,2 segundos se repete. As duas janelas são fictícias. Só **Pode** mostra o envio como concluído. Sem intervenção, a demonstração devolve o controle e mostra o cadastro.

## Como experimentar

- Use o seletor inferior para manter um estado ativo. Em **Agindo**, a sequência de ações se repete. O botão de reprodução pausa ou retoma o roteiro completo.
- Em **Ouvindo**, a fala simulada abre a luz nas bordas e revela a frase. **Usar meu microfone** troca a simulação pelo áudio local. O analisador lê volume, graves e agudos sem gravar nem transmitir. O protótipo não transcreve o microfone. A legenda depende de mensagens de texto.
- Dê **dois cliques na ave do alto** para ajustar a intensidade do véu e da aurora ou ocultar a legenda. O teclado da etiqueta abre o pedido. Enter envia e Esc volta à escuta.
- Para congelar um instante, abra [Ouvindo aos 4,63 s](index.html?estado=ouvindo&t=4.63), [a frase entrando na ave](index.html?estado=agindo&t=0.26), [o clique em Novo cliente](index.html?estado=agindo&t=4.18) ou [a digitação no fundo escuro](index.html?estado=agindo&t=7.89&tema=escuro). Com um estado, o tempo fica limitado ao último instante dele. Com apenas `?t=18.5`, conta desde o começo do ciclo.

## Integração

[Somente a camada](index.html?so-camada) começa transparente. O primeiro estilo e o primeiro script contêm a camada reutilizável. Os dois blocos seguintes contêm a demonstração. A fonte Outfit, sua licença e a paisagem estão no HTML. A classe não depende da demonstração.

~~~js
rasante.receber({tipo: "config", veu: 1, legenda: true})
rasante.receber({tipo: "estado", estado: "ouvindo"})
rasante.receber({tipo: "voz", volume: .8, graves: .6, agudos: .25})
rasante.receber({tipo: "legenda", texto: "Cadastre a Marina", fim: true})
~~~

- `veu` aceita de 0 a 1,6. Zero desliga o véu e a aurora. A onda junto da ave continua. Os ajustes são independentes e persistem entre estados. `legenda: false` também retira a frase visível.
- Envie o trecho acumulado em `legenda`. A camada preserva o início que não mudou e destaca cada palavra nova. A última linha acompanha o fim de frases longas. Ao entrar em **Agindo**, a frase encolhe em curva até a ave. **Ouvindo** aceita a ausência de texto e **Pensando** conserva o nome da tarefa em curso.
- As coordenadas são pixels CSS da janela. Em `clicar`, `x` e `y` indicam o ponto do clique. Se o alvo for um retângulo centrado nesse ponto, envie também `l` e `a` para iluminar o contorno. Sem dimensões, o brilho circunda o ponto. Em `digitar`, a origem continua no canto superior esquerdo do campo.
- `rasante.areasClicaveis()` retorna os retângulos dos botões, da ave e da entrada de texto, com `x`, `y`, `width`, `height` e os aliases `l` e `a`. A janela nativa deve deixar os demais cliques passarem. A chamada `rasante.destruir()` retira a instância.

Atribua uma função a `rasante.aoResponder` para receber os eventos.

| Evento | Comportamento |
| --- | --- |
| `parar` | A classe mantém o estado. O aplicativo decide se interrompe a tarefa ou fecha. Na demonstração, o botão inicia a saída. |
| `digitar` | Emitido antes de exibir e focar a caixa, para a janela habilitar o teclado. |
| `fim-digitar` | Esc na caixa volta à escuta e libera o teclado. |
| `pedido:<texto>` | Enter ou o botão de envio confirma o pedido preenchido. |
| `configurar` | Clique duplo no corpo da ave do alto. |
| `pode` e `nao` | Resposta à pergunta. Quando o prazo expira, a camada emite `nao`. |

## Desempenho da segunda rodada

Chrome 159.0.8154.59 sem janela, Windows, 2560 × 1080, escala 1, movimento normal. Usei Playwright com `--use-angle=d3d11` e `--enable-gpu`. O Chrome confirmou composição por GPU e ANGLE Direct3D 11 na NVIDIA GeForce RTX 4060 Ti. A amostra incluiu o desktop claro, a camada inteira em **Ouvindo**, a frase, 401 mensagens de voz simulada e nenhuma captura durante a medição.

Após 1,7 s de aquecimento, a amostra final registrou **60,00 quadros/s em 10,016 s**. Nenhum dos 601 intervalos de animação ultrapassou 25 ms, limite usado para identificar um salto a 60 Hz. A aurora foi desenhada na resolução da janela, com limpeza restrita às bordas e à região da ave durante a escuta.

| Medida em ms | Média | Mediana | P95 | P99 | Máximo |
| --- | ---: | ---: | ---: | ---: | ---: |
| Relógio de animação, 601 intervalos | 16,666 | 16,7 | 17,0 | 17,1 | 17,9 |
| Entre inícios de desenho, 600 intervalos | 16,666 | 16,7 | 17,2 | 18,0 | 19,3 |
| Execução síncrona da camada, 601 chamadas | 0,279 | 0,3 | 0,5 | 0,7 | 1,0 |
| Da mensagem de voz ao fim do desenho, 401 amostras | 0,293 | 0,3 | 0,5 | 0,7 | 0,8 |

O primeiro relógio usa os tempos de `requestAnimationFrame`. Os demais usam `performance.now()`. Em outra amostra da mesma versão, houve um intervalo de 31,4 ms entre chamadas reais, com 600 intervalos de animação em 10 s e nenhum salto nesse relógio. O agendamento pode variar. Esses testes não medem a apresentação física no monitor.

## Verificações e limites

- Revisei os [18 PNGs](capturas/) em 1920 × 1080, um par claro e escuro por estado. Os tempos locais em segundos, na ordem dos arquivos, foram 0,63 · 4,63 · 1,32 · 3,44 · 2,15 · 1,54 · 2,42 · 1,58 · 0,64. Conferi também a escuta, o voo da frase, o formulário e a confirmação em 1366 × 768. Ajustei o trajeto da frase para contornar os botões, a posição inicial da miniatura e a granulação do brilho.
- Testei os eventos, o foco do teclado, a expiração da pergunta, a passagem de cliques, os ajustes, a correção de frases, os quatro traços de anotação, a limpeza, a retomada no último ponto, os temas e o movimento reduzido. Não houve requisições HTTP ou HTTPS.
- O microfone sintético do Chrome passou pela permissão simulada, pelo Web Audio e pelo desligamento. O analisador usa 512 amostras e lê o áudio antes do desenho. Num teste de degrau, a resposta alcançou 75% do volume em 16,67 ms. A meta de até 60 ms da voz humana à imagem ainda precisa de medição com microfone e monitor físicos.
- A camada desenha a interação. O controle de aplicativos, o reconhecimento de fala e o envio real ficam com o aplicativo hospedeiro. A janela nativa, outras GPUs e escalas altas não foram medidas nesta rodada.

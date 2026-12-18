# Rasante em quatro telas de Windows

## 1. [Ouvindo](1-ouvindo.png) · Cadastro de clientes

**O que funcionou** — A onda passa pelos dois lados da ave e deixa a silhueta livre. A faixa escura destaca “Mostre os clientes de Recife” sobre o fundo claro. Dá para conferir se o Rasante entendeu a cidade enquanto a lista continua visível.

**Para o protótipo** — Manter a etiqueta e o botão de parar no mesmo lugar. Variar a altura da onda com o volume da fala, suavizar as pausas e revelar a legenda palavra por palavra. Em frases longas, mostrar o trecho mais recente em uma linha.

## 2. [Agindo](2-agindo.png) · Lançamento de despesa

**O que funcionou** — A curva liga “Lançando o gasto” a “Salvar”. A ponta da miniatura toca a margem esquerda do botão e deixa o texto livre. O foco suave permite conferir o valor e a data até o clique.

**Para o protótipo** — Usar a ponta direita da ave como ponto de clique. Frear na aproximação, apagar o rastro a partir da origem e emitir uma única ondulação no clique. Reservar o traço coral de chão para a ave que permanece no alto.

## 3. [Perguntando](3-perguntando.png) · Envio de e-mail

**O que funcionou** — A ponta do balão liga “Isso envia a mensagem. Posso?” ao botão “Enviar”. Destinatário, texto e anexo ficam à vista para a última conferência.

**Para o protótipo** — Posicionar a pergunta no lado do botão que tiver mais espaço. Só enviar após “Pode”. Com “Não”, Esc ou o fim da contagem, preservar o rascunho e deixar o envio pendente.

## 4. [Anotando](4-anotando.png) · Mapa

**O que funcionou** — A seta parte de “Clique em Rotas” e termina junto ao círculo. O degradê se destaca das ruas claras e do botão azul. O pino continua visível, mas fica claro que o clique é em “Rotas”.

**Para o protótipo** — Desenhar a seta e depois o círculo, com folga ao redor do botão. Deixar o clique atravessar a anotação até o mapa. Se o painel mudar de posição, acompanhar o botão ou retirar a marca.

## O que manter em comum

Usar o [símbolo original](../referencia/rasante-simbolo.svg) a cerca de 64 px no topo. O tamanho e o brilho variam um pouco entre as imagens. Padronizar ambos e usar a primeira tela como referência de alinhamento. Testar o véu também sobre um aplicativo escuro, já que os quatro exemplos usam tema claro.

Separar texto e controles em HTML dos efeitos de luz e movimento no canvas. Com redução de movimento ativa, manter a etiqueta, o foco e as marcações estáticas, sem voo, onda ou ondulação.

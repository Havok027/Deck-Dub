# 0.8.1

- **Atalho de botão com plano B:** se o Steam não entregar os botões ao plugin, grave um atalho alternativo em "Atalho de botão" (lido direto do aparelho, só quando há atalho gravado). Os dois passam pelo mesmo bloqueio de repetição (3 s).
- **Ação do atalho à sua escolha:** traduzir a tela agora ou ligar/desligar a tradução automática.
- **Tradução por cima do jogo (com a automática ligada):** Fase A desenha sobre as áreas marcadas; Fase B tenta uma camada do sistema que não captura toque e, se não subir, volta sozinha para a Fase A. Liga/desliga em "Tradução automática".
- **MangoHud:** o plugin acha e lê o log do MangoHud sozinho (FPS, CPU, GPU), sem gastar tokens. Se não achar, mostra o comando de inicialização do jogo para gerar o log.
- Economia mantida: leitura só quando há palavras, cache em disco, limite por minuto e pausa com bateria baixa. O overlay só usa texto já traduzido (nenhuma chamada extra).

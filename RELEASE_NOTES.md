# 0.7.0

- Tradução automática: nova tela com ligar/desligar, estado de cada área, texto original, tradução e contadores. Também há o botão "Traduzir agora" por área (modo manual).
- O texto só vai para a tradução quando o leitor encontra palavras. Sem legenda, nada é enviado e nenhum token é gasto.
- Leitor de texto persistente: o modelo fica carregado entre leituras, sai da memória após 60 s parado e o processo se encerra após 5 min sem uso.
- Foto só do recorte (reduzida se for larga), em vez da tela inteira. Se o recorte falhar, o plugin usa a foto inteira.
- Verificação de mudança: só lê quando a área mudou e parou de mudar. Cena parada aumenta o intervalo (1x, 2x, 4x).
- Cache de traduções (300 frases, salvo em disco), frases repetidas ou quase iguais não são traduzidas de novo.
- Limite de 10 traduções por minuto e pausa automática com bateria em 15% ou menos (se não estiver carregando).
- Fluxo "Configurar este jogo" ganhou o passo "Modo" (manual ou automático), com o custo estimado.
- Menu rápido mostra se a tradução automática está ligada.

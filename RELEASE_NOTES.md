# 0.8.9.1

Sub-release a partir do teste real da 0.8.9 no Legion Go S. Atalho gravável continua fora (pedido do Mauro: não ajustar por hora) e o medidor de consumo saiu do escopo.

**Teste da 0.8.9:** pegou — boxes de volta. Dois problemas restantes: o botão ligar funcionava, mas era preciso apertar 3x ou aguardar (sem retorno visual da transição); e em outro jogo, numa tela de diário de missões com muito texto pequeno bege sobre marrom e parágrafo longo, o Automático não identificou nenhum texto.

**Diagnóstico do diário:** o Automático só lia a tela inteira sem regiões salvas — com regiões do Manual, ficava preso a elas quando a tela mudava. A foto larga era reduzida para 1280 px antes do OCR e não havia segunda passada, então o texto pequeno sumia no detector. O filtro final (0,6) era mais duro que o motor (0,5) e o teto de 12 boxes cortava tela densa.

**Mudanças:**
- **LIGANDO…/DESLIGANDO…:** pill âmbar imediata ao apertar, botão desabilitado durante a transição e só muda para LIGADO/DESLIGADO quando o backend confirma pelo status; erro ou timeout (15 s) volta ao estado real com mensagem. No backend, uma transição por vez (`starting`/`stopping` no status): pedido repetido é ignorado, não enfileirado — apertar de novo não alterna o estado. Sair do jogo durante o Ligando… não se perde: desliga ao concluir. Anti-congelamento mantido.
- **Automático sempre tela inteira:** regiões salvas valem só no Manual; no Automático as boxes se adaptam a cada tela, com gating por mudança, cache, limite/min e tempo de captura do usuário segurando o consumo.
- **2ª passada em quadrantes:** a foto da tela inteira não é mais reduzida a 1280 px. Se a primeira leitura achar zero ou pouquíssimas linhas boas, o OCR relê 4 quadrantes sobrepostos na resolução original, deduplica as linhas repetidas nas bordas e devolve as coordenadas na tela. Limiar de linha alinhado ao motor (0,5), parágrafo longo agrupado em box própria e teto de 20 boxes por leitura (cache + limite/min seguram o custo).
- **Não testado no aparelho:** o estado intermediário, a tela do diário com boxes e o custo da 2ª passada precisam do teste no Legion Go S. A versão vai como `0.8.9.1` no package.json (string; não é semver de 3 partes — se o Decky estranhar, o painel mostra a versão pelo ping).

# 0.8.9

Correção a partir do teste real da 0.8.8 no Legion Go S, mais o pedido do Mauro de desativar ao sair do jogo.

**Teste da 0.8.8:** interface aprovada (painel nativo dentro do QAM), mas as boxes das traduções não apareciam mais em nenhuma configuração.

**Causa raiz:** na 0.8.8 o controlador do overlay passou a consultar `helper.alive` para saber se o helper X11 estava vivo — mas o `Helper` real só tinha a propriedade `running`; `alive` existia apenas no fake dos testes. No aparelho, ligar o tradutor levantava `AttributeError` dentro de `on_auto_start`, a exibição nunca ligava (fase presa em "off") e toda box traduzida era descartada. Os testes passavam porque o fake espelhava a API errada.

**Mudanças:**
- **Boxes de volta:** controlador usa `helper.running` (com `alive` como alias no Helper real) e o fake dos testes agora espelha a API real, com teste de regressão usando o Helper de verdade. Auto-cura de fase: aviso de composição que chega com o QAM aberto não é mais ignorado (antes a fase ficava presa em "ui" sem hook — invisível sem QAM e sem retry); fase "ui" sem composição cai para o helper no próximo push; evento de tradução com a exibição desligada religa a exibição em vez de descartar as boxes; ligar com o ciclo já rodando religa o overlay se ele tiver caído, e uma falha ao ligar a exibição é registrada sem quebrar o botão. Mantidos o anti-congelamento e o toggle responsivo da 0.8.8 (envio ao helper com lock de prazo curto; kill do helper mata o grupo de processos inteiro).
- **Desativar ao sair do jogo (pedido do Mauro):** o front escuta o fim de vida do app (`SteamClient.GameSessions.RegisterForAppLifetimeNotifications`) para o jogo principal e, como reserva, confere o `MainRunningApp` a cada 4 s — se o jogo some ou troca, avisa o backend (`game_exited`), que só desliga se o app que saiu é o do tradutor ligado (fechar ferramenta/outro app não desliga; ligado sem jogo, sair de qualquer jogo desativa). Desligar limpa boxes, helper e composição, e o painel volta a mostrar DESLIGADO no próximo poll. Fechar o QAM, suspender o aparelho ou trocar de aba não desativam. Se o sinal do Steam não existir neste SteamOS, fica só a reserva espaçada — sem polling agressivo.
- **Linha de status no painel:** com o tradutor ligado, o painel mostra fase, leituras, boxes e erro numa linha discreta, para diagnosticar por foto em vez de caçar log.
- **Não testado no aparelho:** boxes reais nas duas camadas (React com composição e Fase B/helper), o sinal de saída do jogo neste SteamOS e a linha de status precisam do teste no Legion Go S.

# 0.8.8

Correções a partir do teste real da 0.8.7 no Legion Go S, que quebrou no manual e impediu os demais testes.

**Teste da 0.8.7:** bordas ainda cortadas na lateral direita do QAM (dropdown "English", sliders, "Grande" cortado e botões Branco/Amarelo quebrando de linha); o print do manual falhou duas vezes ("Falha ao capturar a tela" às 17:06 e 17:08) e ao pressionar de novo aparecia captura já em andamento; também travava para ligar e desligar, e o Legion inteiro congelou (reset forçado).

**Causas encontradas:** o painel lutava com CSS global contra o Field/SliderField/DropdownItem do Steam (larguras forçadas e overrides de classes internas), empurrando o conteúdo para fora do QAM. A captura tentava até 3 voltas × 3 alvos × 10 s mais sondagens de 8 s — um print que falhava segurava o "em andamento" por mais de um minuto, sem watchdog. Ligar esperava o helper X11 (deadline de 8 s segurando o lock) e desligar esperava o ciclo preso em captura/OCR (join de 8 s), com o botão desabilitado até o backend responder.

**Mudanças:**
- **Painel nativo do Decky:** reconstruído com PanelSection/PanelSectionRow/ButtonItem/SliderField/DropdownItem/Field, que já nascem na largura do QAM; removidos os overrides CSS de Field/Dropdown do painel. Mesmo desenho aprovado (topo + atalho LB+R3, LIGADO/DESLIGADO, Manual/Automático + tempo de captura, idioma do jogo + download, ajuste das legendas, chave API); modo e cores lado a lado em grade que encolhe.
- **Ligar/desligar responsivo:** botão otimista (responde na hora, reconcilia com o estado do backend, erro reverte com mensagem). No backend, o helper sobe em segundo plano (graça curta, Fase A cobre até a Fase B ficar pronta), desligar destaca o ciclo preso em vez de esperar o join, e parar o helper não espera lock de start travado.
- **Print manual que destrava:** orçamento total curto (~14 s), cada alvo PipeWire tentado uma vez, `gamescopectl screenshot` primeiro no print manual e como reserva nas demais capturas, automático suspenso durante a foto, watchdog que cancela job travado e libera tentar de novo, e erro com detalhe visível no guia/editor (não só no toast), com voltar/tentar de novo sempre disponíveis.
- **Anti-congelamento:** na 0.8.7 o aparelho inteiro travou e o Mauro forçou reset. Causa mais provável: processos de captura (gst) pendurados eram mortos só no processo principal — filhos ficavam órfãos segurando PipeWire/GPU — enquanto novas capturas/OCR/helper eram tentados em ritmo alto sem circuit-breaker, saturando o aparelho. Agora todo filho (gst, gamescopectl, helper, worker OCR, instalador) roda em grupo próprio morto por inteiro no timeout/unload; captura automática tem orçamento de 10 s e falhas repetidas espaçam 5→10→20→40→80→120 s; worker OCR que morre/trava 3 vezes pausa 15–120 s em vez de recriar em loop; helper com 6 falhas seguidas para de tentar até religar; o tradutor nunca liga sozinho no boot/carregar; unload mata ciclo/helper/OCR/watcher com prazo de 4 s.
- **Não testado no aparelho:** enquadramento real do painel nativo, gamescopectl no SteamOS do aparelho, tempos reais de ligar/desligar e o fluxo manual completo precisam do teste no Legion Go S.

# 0.8.7

Correções a partir do teste real da 0.8.6 no Legion Go S e do pedido de escolher o idioma do jogo no painel.

**Teste da 0.8.6:** o painel não ficou igual ao mockup e o enquadramento estava cortado na janela do QAM; opacidade, cor e margem funcionaram, mas o **tamanho do texto não funcionou**; no modo manual caía direto na janela de ajustar regiões, sem conseguir pegar o print da tela; assinatura duplicada no fim do QAM. O atalho LB+R3 segue fixo por ora (configurável depois).

**Mudanças:**
- **Painel enquadrado no QAM:** largura contida (`box-sizing`, `minmax(0,…)`, sem overflow horizontal) e o Field/SliderField/DropdownItem do Steam sem empurrar o conteúdo para fora da janela. Assinatura removida do fim do painel (continua no topo, com a versão).
- **Idioma do jogo no painel:** seletor com as famílias do RapidOCR (English padrão, Latin, 中文/日本語/English, 한국어, Кириллица, Ελληνικά, ไทย), resgatando a janela de download por idioma das releases iniciais — idioma não instalado mostra "Baixar modelo (MB)" com estado baixando/erro. O idioma vale para o automático (inclusive tela inteira sem áreas) e para regiões manuais novas; regiões existentes mantêm o idioma delas. Ligar o automático com modelo não baixado dá erro claro no painel, sem loop de download nem de captura. Não gasta tokens.
- **Tamanho do texto corrigido:** a causa era a fonte core bitmap do X11 no helper — só existe em poucos tamanhos no XWayland, então quase todo valor do slider caía na mesma fonte de reserva e nada mudava na tela. Agora o helper desenha com fonte escalável (Xft/fontconfig, tamanho exato e UTF-8), com a fonte core como reserva se a libXft não existir. Mudar o estilo com o QAM aberto já empurra o estado novo, para valer ao fechar sem retraduzir.
- **Manual com print primeiro:** entrar pelo Manual do painel abre o guia no passo de tirar a foto da tela (contagem de 5 s, volte ao jogo), só depois ajustar as regiões sobre o print. O editor de áreas sem print oferece tirar a foto ou voltar ao guia, em vez de beco sem saída. Boxes continuam ocultas ao configurar.
- **Não testado no aparelho:** enquadramento real do painel no QAM, download/aplicação do idioma, tamanho real da fonte Xft na Fase B e o fluxo manual com print precisam do teste no Legion Go S.

# 0.8.6

Painel único no QAM e boxes legíveis, a partir do teste real da 0.8.5 no Legion Go S (Divinum) e da foto de referência do painel aprovada pelo Mauro.

**Teste da 0.8.5:** funcionou — Leituras 14, 4 boxes do cache e as traduções se sobrepuseram aos botões do jogo sem o QAM. Quem desenhou foi a **Fase B** (helper X11, já sem o segfault), não a camada `ui`. Problemas restantes: boxes bem pequenas, sem fundo e difíceis de ler; e exibidas também com o QAM aberto, sobrepondo as configurações.

**Mudanças:**
- **Painel único no QAM** igual à referência: topo "Deck-Dub" com versão/autor e badge de atalho LB+R3; botão Tradutor Ativo com pill verde LIGADO / vermelho DESLIGADO; MODO DE TRADUÇÃO Manual (Legendas fixas, com acesso a Ajustar áreas) / Automático (Legendas ao vivo) com slider de Tempo de captura ("Menos atraso ↔ Mais bateria", padrão 1,5 s equilibrado); AJUSTE DAS LEGENDAS com opacidade do fundo (padrão 85%), tamanho do texto (padrão 16px, Pequeno/Médio/Grande), cor do texto Branco/Amarelo (padrão Amarelo) e margem da caixa (padrão 12px); CONFIGURAÇÃO com Configurar Chave API (Gemini / OpenRouter). Itens técnicos (diagnóstico, leituras, fase, OCR, atalho) saíram do fluxo principal e continuam nas sub-rotas existentes.
- **Boxes ocultas com o QAM aberto:** o front avisa o backend ao montar/desmontar o painel e as páginas do plugin (sem `alwaysRender`, o Decky desmonta o conteúdo ao fechar o QAM). Com a UI na frente, as boxes somem nas duas camadas (React e helper) e as checagens pausam — nada de capturar/traduzir a própria tela de configurações. Ao fechar, as boxes voltam com leitura nova. Limitação conhecida: abrir o QAM em outra aba/plugin não é detectado por esse sinal.
- **Estilo nas duas camadas:** opacidade/cor/tamanho/margem valem para as boxes React e para o helper X11. Tamanho e margem são px na escala lógica de 1280 e escalados para a resolução real (16px viram 24px em 1920 de largura — era a fonte fixa pequena da 0.8.5). Fundo preto com a opacidade configurada (alfa pré-multiplicado no helper), caixa cresce para a tradução caber sem cortar e nunca sai da tela (clamp nas bordas).
- **Modos:** Manual usa as regiões fixas salvas, cada uma com seu intervalo. Automático adapta as boxes a cada tela com o tempo de captura do painel (0,5–5 s: maior = menos checagens/consumo, menor = menos atraso); sem nenhuma área marcada, lê a tela inteira. Economia mantida: gating OCR (só traduz se achar palavras), cache em disco, limite de 30 traduções/min, pausa em bateria baixa e leitura local do log do MangoHud — ajustes da UI não geram chamadas de tradução.
- **Não testado no aparelho:** o painel novo, a ocultação ao abrir/fechar o QAM (sinal de montar/desmontar), o tamanho/opacidade reais das boxes da Fase B e o modo automático de tela cheia precisam do teste no Legion Go S.

# 0.8.5

Correção a partir do teste real da 0.8.4 no Legion Go S (Divinum) e da comparação com os dois plugins de referência que o Mauro enviou (Decky Translator 0.9.1 e Gamu Translator 0.6.0).

**Teste da 0.8.4:** o automático funcionou — Leituras 43, Traduções 0, Do cache 4, Área 1 com 4 boxes separadas e corretas (PLAY→JOGAR, OPTIONS→OPÇÕES, EXTRAS→EXTRAS, QUIT→SAIR) sobrepondo os botões com o QAM aberto. Ao fechar o QAM, nenhuma tradução apareceu sobre o jogo, e a tela do automático continuava em "Fase A" com motivo **`(exit -11)`**: o helper X11 morre com SIGSEGV no aparelho, sem texto de stderr visível.

**O que as referências fazem (evidência no código):**
- **Decky Translator 0.9.1:** não desenha janela própria. O overlay é React na camada global do Steam (`routerHook.addGlobalComponent`) e, enquanto visível, um componente segura um pedido de composição mínima do Steam no nível **Notification** (hook interno `useUIComposition`, localizado pela assinatura `AddMinimumCompositionStateRequest` etc. em `src/Overlay.tsx`/`src/ActivationIndicator.tsx`). É esse pedido que mantém a camada do Steam composta acima do jogo com o QAM fechado.
- **Gamu Translator 0.6.0:** idem. O daemon Rust (`bin/gamu-daemon`) só captura (gamescopectl/PipeWire), lê OCR e traduz — sem layer-shell nem janela X11 de overlay (strings do binário confirmam). Quem desenha é o front (`dist/index.js`): regiões em React + o mesmo pedido de composição Notification enquanto há regiões visíveis, com comentário de verificação no SteamOS 3.9.8. Se o hook não é encontrado, ele avisa "Overlay unavailable" no painel.
- **Nosso erro até a 0.8.4:** o `OverlayLayer` desenhava as boxes na camada global **sem pedir composição nenhuma** — por isso só aparecia com o QAM aberto — e apostávamos tudo no helper X11 (`GAMESCOPE_EXTERNAL_OVERLAY`), que nenhuma das referências usa para isso.

**Mudanças:**
- **Caminho principal novo:** enquanto há boxes visíveis (e fora da configuração), o front segura o pedido de composição Notification e desenha as boxes; o input continua no jogo. Sem boxes, o pedido é liberado (nada de camada presa sobre o jogo).
- **Segfault do helper auditado:** faltavam `argtypes` na maioria das funções X11 chamadas via ctypes — sem eles, XID (Window/Atom/Colormap/Font/região, `unsigned long`) e ponteiros passados como int do Python são convertidos para C int de 32 bits e truncados, receita de SIGSEGV. Agora todas as assinaturas são declaradas, retornos são validados, cada sub-etapa da janela emite STAGE (`window/colormap`, `window/create`, `window/properties`, `window/shape`, `window/gc`, `window/map`) e o `faulthandler` registra a linha de um eventual novo crash. Se ainda cair, a tela do automático mostra erro + etapa (ex.: `exit -11 @window/create: ... line N`), localizável por foto.
- **Helper X11 vira reserva:** o front avisa o backend se achou o hook do Steam. Se não achou, o backend tenta o helper (Fase B) como antes; se o helper também falhar, Fase A com o motivo real na tela do automático (agora deixando claro que faltou a composição do Steam e qual foi o erro do helper). Com o hook presente, o helper nem sobe — sem boxes duplas e sem processo extra.
- A tela do automático mostra a nova fase "Camada do Steam por cima do jogo (sem QAM)" quando o caminho principal está ativo.
- Mantidos: boxes por item rentes às escritas, pausa/limpeza ao configurar áreas/guia, exibição sempre ligada, erro real exposto, baixo consumo (tradução só com palavras + cache).

# 0.8.4

Correções a partir do teste real da 0.8.3 no Legion Go S (Divinum): as traduções saíram separadas e corretas (JOGAR/OPÇÕES/EXTRAS/SAIR), mas a "Tela por cima do jogo" estava **Desligada** na configuração salva e, ao ligar, caiu na **Fase A com "(timeout)"** — o helper da Fase B não respondeu em 3 s e ninguém sabia por quê. As boxes também ficavam na tela durante a configuração das áreas/botões, e o automático chegou a ficar com Leituras 0/1 e Traduções 0.

- **Helper da Fase B sobe ou diz por quê:** o stderr e o código de saída do helper agora são capturados — crash antes do READY vira o motivo real (ex.: `exit 3: OSError: libX11...`), não "timeout" genérico. Cada etapa da subida é anunciada (libs/display/visual/fonte/janela), então um timeout de verdade diz onde travou, ex.: `timeout@display :0 auth=no`. A sondagem de DISPLAY ficou rápida e determinística: só displays com socket existente, o display do Steam (`:0`, de onde o Gamescope tira o external overlay) primeiro, poucas combinações de autorização e cada tentativa num processo sondador com timeout, para um `XOpenDisplay` bloqueado não travar a subida. O helper roda com o Python do sistema (`/usr/bin/python3 -I`), marca a janela com `GAMESCOPE_EXTERNAL_OVERLAY=1` + `GAMESCOPE_NO_FOCUS=1` antes do map e com opacidade máxima.
- **Exibição sempre ligada:** sem botão de ligar/desligar; configuração antiga desligada é migrada para ligada. A tela do automático só mostra a fase (A/B) e o aviso com o erro quando estiver na Fase A, e atualiza a fase ao vivo durante as novas tentativas.
- **Boxes não ficam na tela ao configurar:** ao abrir "Áreas de texto" ou o guia "Configurar este jogo", as boxes são pausadas e limpas (Fase A e Fase B) e só retomam ao sair, com leitura forçada para republicar boxes frescas. Salvar regiões também limpa as boxes antigas.
- **Automático lê e traduz:** leitura forçada ao ligar o automático e ao sair da configuração; re-leitura periódica (20 s) enquanto não houver boxes, para a primeira leitura na tela errada não travar o ciclo no "sem mudança"; e leitura mesmo assim se a cena animada ficar "mudando" por mais de 8 s. Tradução continua só com palavras encontradas e com cache, então re-ler não gasta tokens.

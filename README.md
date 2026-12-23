# Deck-Dub

![Deck Dub — Traduza jogos para PT-BR](capa-deck-dub.webp)

Plugin do Decky Loader que traduz legendas de jogos para **português do Brasil (pt-BR)**.

Status (0.9.1): tradução de texto, captura de tela, leitor de texto local (OCR) por idioma, regiões rentes às escritas por jogo, fluxo guiado "Configurar este jogo" e **tradução automática por região/box**, exibida **por cima do jogo** sem abrir o menu rápido; **atalho gravável de 2 botões**, **fechamento do OCR ao desligar/sair do jogo** e **leitura do MangoHud**. Painel único no QAM desde a 0.8.6: ligar/desligar, modo Manual (legendas fixas) ou Automático (legendas ao vivo, tempo de captura ajustável), idioma do jogo com download do modelo RapidOCR por idioma, ajuste das legendas (opacidade, tamanho, cor, margem) e chave de API. Boxes ocultas com o QAM aberto. A legenda ao vivo ainda está em teste no aparelho.

## Ordem de tradução
1. Gemini, do modelo mais inteligente ao mais leve (só os gratuitos). Se a cota de um acabar, o próximo assume.
2. OpenRouter, modelos gratuitos (opcional, precisa de chave).
3. Google grátis, como último recurso.

## Primeiros passos
1. Instale o `.zip` da release: Decky → Modo desenvolvedor → Instalar plugin de ZIP.
2. Abra o Deck-Dub no menu rápido, toque em **Configurar Chave API**, depois em **Obter chave**, entre com sua conta Google, crie a chave, toque em **Colar e salvar** e em **Testar**. Sem chave, o Google grátis é usado.
3. Com o jogo aberto, toque em **Configurar este jogo** e siga os 4 passos: preparar, foto da tela, textos (cada escrita vira uma box rente ao texto) e testar.

## Tradução automática
Menu rápido → botão **Tradutor Ativo** (pill verde LIGADO / vermelho DESLIGADO). No modo **Manual**, as regiões fixas marcadas são lidas (legendas fixas); no **Automático**, as boxes se adaptam a cada tela com o **Tempo de captura** escolhido (0,5–5 s: maior = menos consumo, menor = menos atraso; lê sempre a tela inteira e adapta as boxes a cada tela). Cada box é traduzida e exibida separadamente, rente à escrita, com opacidade/tamanho/cor/margem ajustáveis em **Ajuste das legendas**. Com o QAM aberto as boxes ficam ocultas e as checagens pausam. Para economizar bateria e tokens:
- a foto é só do recorte de cada região;
- o leitor só lê quando a região muda e para de mudar;
- o texto só vai para a tradução quando o leitor encontra palavras;
- frases repetidas ou já traduzidas vêm do cache;
- no máximo 30 traduções por minuto (uma cena pode ter várias boxes);
- pausa com bateria em 15% ou menos (se não estiver carregando).

## Atalho, tela por cima e MangoHud
- **Atalho de botão (0.9.0):** toque no badge do painel e grave exatamente 2 botões. A combinação liga/desliga o tradutor; em jogo, o backend lê evdev/hidraw e deduplica contra a interface. Combinações sem cobertura conhecida em jogo (ex.: L3/R3) são salvas com aviso para gravar outra.
- **Por cima do jogo:** sempre ligada com o automático (sem botão). Desde a 0.8.5 o caminho principal é o próprio front pedir ao Steam uma composição mínima "Notification" enquanto há boxes — é isso que faz o Gamescope compôr a camada do Steam acima do jogo com o QAM fechado, sem roubar o input (mecanismo confirmado no Decky Translator e no Gamu Translator). Se o Steam não expuser esse hook, o plugin tenta a camada do sistema (helper X11 click-through, Fase B) e, se ela também falhar, cai na Fase A (só com o QAM aberto), mostrando o motivo real na tela do automático. Ao configurar áreas ou usar o guia, as boxes são pausadas/limpas e retomam ao sair.
- **MangoHud:** o plugin lê o log que o MangoHud já grava (sem tokens). Sem log, use nas opções de inicialização do jogo: `MANGOHUD_CONFIG=output_folder=/tmp/MangoHud,autostart_log=1,log_interval=1000 mangohud %command%` (crie antes a pasta: `mkdir -p /tmp/MangoHud`).

## Captura de tela (0.8.2)
- Usa o PipeWire/GStreamer do Gamescope (modo Jogo), como o Decky Translator: 5 quadros pedidos, 1 gravado, até 3 tentativas se o quadro vier vazio.
- A página da tela traduzida mostra a foto em JPEG; se a conversão falhar, usa o PNG original e, sem imagem, lista as traduções em texto.
- Se algo falhar, veja o log do Decky (`tela traduzida: ... captura {...}`) e o **Teste de captura** em Avançado.

## Telas avançadas
Em **Avançado**: **Áreas de texto** (editor de posição, tamanho, idioma e intervalo das boxes) e **Teste de captura** (diagnóstico, instalar ou remover o leitor de texto).

## Roadmap
- [x] 0.2–0.3 Tradução com Gemini/Google/OpenRouter e troca automática por cota.
- [x] 0.4 Captura de tela e diagnóstico.
- [x] 0.5–0.6 Leitor de texto local por idioma e editor de áreas.
- [x] 0.6.3 Fluxo guiado "Configurar este jogo".
- [x] 0.7.0 Tradução automática: leitor persistente, foto do recorte, verificação de mudança, cache, limites.
- [x] 0.7.1 Achar todos os textos da tela com um botão e editor de áreas em grupos (Posição e tamanho, Quando ler, Idioma).
- [x] 0.7.2 Agrupamento de textos mais esperto e botões Unir áreas / Unir todas.
- [x] 0.7.3 "Achar textos" igual no guia e no editor, substituindo as áreas anteriores (sem duplicar).
- [x] 0.8.0 Atalho de botão (opcional) e "Traduzir tela agora" pelo menu rápido.
- [x] 0.8.1 Atalho com plano B (/dev/input), ação à escolha, overlay Fase A/B e leitura do MangoHud (a validar no aparelho).
- [x] 0.8.0 Exibição da tradução sobre a tela congelada.
- [ ] Legenda ao vivo estável sobre o jogo (validar a composição Notification no Gamescope/Legion Go S e ajustar).
- [x] 0.8.2 Correção da captura da tela e da imagem na tradução congelada (a validar no aparelho).
- [x] 0.8.3 Sem modo manual; regiões/boxes rentes às escritas, captura e tradução por box, Fase B sempre tentada com retry. Teste no aparelho (Divinum): traduções separadas e corretas, mas a tela por cima do jogo estava desligada na configuração salva e, ao ligar, caiu na Fase A com "(timeout)" do helper; boxes ficavam sobre a tela de configuração.
- [x] 0.8.4 Helper da Fase B com diagnóstico real (stderr/exit code/etapa, sondagem de display rápida e limitada, display do Steam primeiro), exibição sempre ligada sem botão, boxes pausadas ao configurar e leitura forçada/re-leitura do automático. Teste no aparelho (Divinum): automático lendo e traduzindo (Leituras 43, 4 boxes do cache, separadas e corretas), mas exibição ainda só com o QAM aberto (Fase A, helper X11 morto com `exit -11`/SIGSEGV).
- [x] 0.8.5 Exibição pelo caminho das referências: front pede composição "Notification" ao Steam enquanto há boxes (Decky Translator e Gamu Translator fazem o mesmo; nenhum dos dois desenha com janela X11/layer-shell própria). Helper X11 vira reserva. Teste no aparelho (Divinum): funcionou sem QAM via Fase B (Leituras 14, 4 boxes do cache), mas boxes pequenas/sem fundo e visíveis com o QAM aberto sobre as configurações.
- [x] 0.8.6 Painel único no QAM (ligar/desligar, Manual/Automático com tempo de captura, ajuste das legendas, chave de API), boxes ocultas com o QAM aberto e estilo (opacidade 85%, 16px, amarelo, margem 12px) aplicado nas duas camadas com escala pela resolução (a validar no aparelho).
- [x] 0.8.7 Painel enquadrado no QAM, seletor de idioma do jogo com download do modelo por idioma, tamanho do texto com fonte escalável (Xft) no helper e Manual começando pelo print da tela (quebrou no aparelho: painel cortado na direita, print falhou e travou, ligar/desligar travando).
- [x] 0.8.8 Painel reconstruído com componentes nativos do Decky (sem overrides CSS que vazam), ligar/desligar otimista e sem bloquear no helper/ciclo, print manual com orçamento curto + gamescopectl + watchdog que libera tentar de novo e erro detalhado no guia. Teste no aparelho: interface aprovada, mas nenhuma box aparecia.
- [x] 0.8.9 Boxes de volta (causa: controlador consultava `helper.alive`, inexistente no Helper real — AttributeError ao ligar; fake dos testes agora espelha a API real), auto-cura de fase do overlay, desativar automaticamente ao sair/trocar de jogo e linha de status (fase/leituras/boxes/erro) no painel (a validar no aparelho).
- [x] 0.8.9.1 Estado intermediário LIGANDO…/DESLIGANDO… com botão travado na transição (uma por vez no backend, repetido ignorado) e identificação ao vivo mais sensível: Automático sempre lê a tela inteira (regiões salvas só no Manual), foto sem redução, 2ª passada em quadrantes sobrepostos quando a 1ª acha pouco/nada, limiar 0,5 e parágrafo longo agrupado (a validar no aparelho, tela do diário de missões). Medidor de consumo fora do escopo (não compensa).
- [x] 0.8.9.2 Limitador de largura das boxes calibrado (1,15x parágrafo / 1,45x rótulo, teto de 92% da tela) com quebra de texto nas duas camadas, âncora superior esquerda em várias linhas, deduplicação de boxes sobrepostas, segunda passada de OCR com contraste reforçado para campo translúcido e limpeza de boxes antigas em mudança sustentada de cena (a validar no aparelho).
- [x] 0.8.10 Calibração de blocos por tamanho da letra e assinatura visual genérica (contraste, traço e contorno provável, sem regra de cor específica), sem fusão em cadeia; fonte/altura das boxes calibradas pela escrita original nas duas camadas; pacote/release compatíveis com o Direct Updater (SemVer de 3 partes, ZIP único validado com SHA-256) (a validar no aparelho).
- [x] 0.9.0 Atalho gravável de exatamente 2 botões: badge clicável no painel, gravação pela interface do Steam, leitura em jogo por evdev/hidraw, deduplicação interface × backend, migração dos formatos antigos e aviso quando a combinação não tem cobertura em jogo; ao desligar a tradução ou sair do jogo, os processos de leitura OCR são encerrados para não restar consumo (a validar no aparelho).
- [x] 0.9.1 Capa própria do Deck Dub na vitrine do plugin e no README, substituindo a imagem genérica anterior.


## Créditos
- Leitura dos botões do controle baseada no modelo do [Steamcord](https://github.com/Necrosiak/Steamcord), de Necrosiak, sob licença BSD-3-Clause.

# Deck-Dub

Plugin do Decky Loader que traduz legendas de jogos para **português do Brasil (pt-BR)**.

Status (0.8.0): tradução de texto, captura de tela, leitor de texto local (OCR) por idioma, áreas de texto por jogo, fluxo guiado "Configurar este jogo" e **tradução automática** e **tradução sobre a tela congelada** (menu rápido ou atalho de botão); a legenda ao vivo sobre o jogo ainda não existe.

## Ordem de tradução
1. Gemini, do modelo mais inteligente ao mais leve (só os gratuitos). Se a cota de um acabar, o próximo assume.
2. OpenRouter, modelos gratuitos (opcional, precisa de chave).
3. Google grátis, como último recurso.

## Primeiros passos
1. Instale o `.zip` da release: Decky → Modo desenvolvedor → Instalar plugin de ZIP.
2. Abra o Deck-Dub, toque em **Chaves e modelo** (em Avançado), depois em **Obter chave**, entre com sua conta Google, crie a chave, toque em **Colar e salvar** e em **Testar**. Sem chave, o Google grátis é usado.
3. Com o jogo aberto, toque em **Configurar este jogo** e siga os 5 passos: preparar, foto da tela, legenda, modo (manual ou automático) e testar.

## Tradução automática
Menu rápido → **Tradução automática** → **Ligar**. Só áreas em modo automático rodam sozinhas. Para economizar bateria e tokens:
- a foto é só do recorte da área;
- o leitor só lê quando a área muda e para de mudar;
- o texto só vai para a tradução quando o leitor encontra palavras;
- frases repetidas ou já traduzidas vêm do cache;
- no máximo 10 traduções por minuto;
- pausa com bateria em 15% ou menos (se não estiver carregando).

No modo manual, use **Traduzir agora** na mesma tela.

## Telas avançadas
Em **Avançado**: **Áreas de texto** (editor de posição, tamanho, idioma, modo e intervalo) e **Teste de captura** (diagnóstico, instalar ou remover o leitor de texto).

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
- [ ] 0.8.1 Ajustes pelo teste no aparelho (atalho, tela por cima do jogo, legenda ao vivo).
- [x] 0.8.0 Exibição da tradução sobre a tela congelada.
- [ ] Legenda ao vivo sobre o jogo (depende de como desenhar por cima do jogo no Gamescope).
- [ ] Melhoria futura: revisão geral da interface do frontend.
- [ ] Melhoria futura: leitura de coreano e outros idiomas com qualidade melhor.

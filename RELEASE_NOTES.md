# 0.8.3

Nova estratégia depois do teste da 0.8.2 no aparelho (a imagem só aparecia com o QAM aberto e as traduções saíam incorretas e unidas):

- **Sem modo manual:** interface simplificada, centrada no automático. Regiões salvas em modo manual são migradas para automático; o atalho de botão só liga/desliga o automático.
- **Regiões rentes às escritas:** "Achar textos" cria uma box rente a cada escrita (até 12 regiões), sem unir áreas nem menu inteiro numa área só.
- **Captura e tradução por região/box:** cada região é capturada separadamente e cada box é traduzida e exibida separadamente, no seu lugar — como nas releases que capturavam 7 legendas na mesma cena. Linhas só se juntam quando são claramente o mesmo bloco de legenda.
- **Exibição sem QAM:** a Fase B (camada do sistema, por cima do jogo) é sempre tentada e retentada com espera crescente; a Fase A (camada do Steam) é só plano B temporário e a tela do automático avisa quando estiver nela, porque ela só aparece com o menu rápido aberto. O helper também passou a descobrir DISPLAY/Xauthority sozinho no ambiente do Decky.
- **Coordenadas das boxes:** corrigida a conversão das caixas do OCR do recorte da região para a tela inteira (antes a exibição usava a região inteira e isso não aparecia).
- Limite de traduções por minuto subiu para 30 (7 boxes numa cena precisam caber; o cache continua evitando gasto repetido). O medidor de consumo do MangoHud ficou para depois.

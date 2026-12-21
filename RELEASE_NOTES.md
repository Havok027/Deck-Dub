# 0.9.0

- **Atalho gravável:** o badge do painel agora abre a gravação e mostra a combinação salva. Grave exatamente 2 botões, com cancelar, tempo limite, limpar e ativar/desativar.
- **Uso em jogo:** além da interface do Steam, o backend lê o controle por evdev/hidraw e traduz os eventos para os mesmos IDs de botão. A mesma apertada é deduplicada para não ligar e desligar de uma vez.
- **Cobertura avisada:** combinações sem leitura conhecida em jogo, como L3/R3, podem ser salvas, mas o painel avisa para gravar outra combinação para usar durante o jogo.
- **Migração segura:** combinações antigas em máscara ou códigos evdev só são aproveitadas quando representam exatamente 2 botões; formatos inválidos são descartados sem quebrar a instalação.
- **Transições respeitadas:** o atalho não dispara durante a gravação nem durante Ligando…/Desligando…, e sair do jogo continua desativando o tradutor.
- **OCR sem consumo residual:** ao desligar a tradução pelo painel/atalho ou sair do jogo, os processos de leitura OCR são encerrados pelo grupo inteiro, inclusive se uma leitura estiver em andamento. Ao religar ou usar uma leitura manual depois, o OCR sobe limpo sob demanda. Instalação e download de modelos em andamento não são cancelados.

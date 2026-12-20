# 0.8.2

- **Captura da tela corrigida:** a foto agora pede 5 quadros ao PipeWire, grava um só (`snapshot`), fecha o GStreamer direito (`-e` + SIGINT no tempo esgotado) e confere o tamanho; se vier um quadro vazio ou pequeno demais, refaz até 3 vezes (método do Decky Translator).
- **Imagem na página da tela traduzida:** se a miniatura JPEG falhar, tenta de novo com o decodificador explícito e, por último, envia o PNG original (limite de 12 MB). Antes, a falha deixava a tela cinza, sem imagem.
- **Plano B sem imagem:** se mesmo assim não houver imagem, a página mostra a lista "original → tradução" em vez de ficar vazia.
- **Diagnóstico no log:** cada tradução de tela registra bytes, método, tentativas e se a imagem foi preparada.

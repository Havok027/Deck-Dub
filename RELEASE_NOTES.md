# 0.3.0

- Correção: o Gemini e o Google grátis falhavam com erro de certificado SSL no SteamOS. Agora o plugin usa os certificados do sistema, com o `curl` como reserva.
- Lista de modelos do Gemini (só Flash e Flash-Lite grátis, do mais inteligente ao mais leve) com modo Automático.
- Troca automática de modelo quando a cota acaba. O modelo esgotado descansa e volta sozinho depois.
- OpenRouter opcional: usa modelos gratuitos para ganhar cotas extras.
- Botões "Obter chave" (abre o site no navegador do Steam) e "Colar e salvar" para o Gemini e o OpenRouter.
- Google grátis passa a ser o último recurso.

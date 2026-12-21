# 0.8.10

- **Diferenciação de blocos calibrada:** o agrupamento passou a considerar, junto de posição, alinhamento, espaçamento e pontuação, o tamanho estimado da letra e uma assinatura visual genérica de cada linha (largura média por caractere, espessura/densidade do traço, contraste e presença provável de contorno). Nenhuma cor específica é regra; tons só entram como distância relativa entre linhas vizinhas.
- **Sem fusão em cadeia:** uma linha só entra num bloco se for compatível com todos os membros dele, evitando que título, parágrafo e itens de lista virem uma box só por transitividade.
- **Fonte e altura pela escrita original:** as boxes preservam altura da letra, número de linhas e espaçamento originais. Nas duas camadas de exibição, o tamanho escolhido no painel vira teto, há mínimo legível e a fonte diminui antes de a box crescer sobre outro bloco.
- **Direct Updater:** versão em formato SemVer de três partes e sincronizada entre os manifestos; a release publica um único `Deck-Dub.zip` com pasta raiz única e arquivos obrigatórios, validado antes e depois da publicação, incluindo conferência do SHA-256 do download.
- **Não testado no aparelho:** a calibração de blocos/fonte e a atualização pelo Direct Updater precisam de validação no Legion Go S.

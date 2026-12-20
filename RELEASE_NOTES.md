# 0.8.9.2

- **Limitador de largura calibrado:** a largura máxima da box passou a ser a da escrita original com folga — 1,15x para parágrafo/texto longo e 1,45x para rótulo curto, com teto de 92% da tela — nas duas camadas de exibição (React e helper). O texto traduzido quebra em várias linhas dentro desse limite, em vez de virar uma linha só atravessando a tela; palavra mais larga que o limite também é partida.
- **Âncora das boxes:** box de várias linhas ancora no canto superior esquerdo do texto original e cresce para baixo, sem invadir a coluna vizinha; box de uma linha continua centrada. Clamp nas bordas da tela mantido.
- **Boxes sobrepostas:** a mesma escrita lida duas vezes não duplica o texto dentro da box, e boxes quase no mesmo lugar (ou o mesmo texto contido em outra) são deduplicadas antes do teto de 20 boxes, ficando a de maior confiança.
- **Campo translúcido:** quando a leitura comum acha pouquíssimo ou nenhum texto, a segunda passada em quadrantes agora usa imagem com contraste reforçado (autocontraste, contraste e nitidez), para identificar legenda clara sobre fundo translúcido. Continua sendo só OCR local, sem gasto de tradução.
- **Box antiga:** em mudança sustentada de cena, as boxes da cena anterior são limpas enquanto a nova leitura não chega, sem piscar em animação normal.
- **Não testado no aparelho:** a quebra do parágrafo na largura original, a leitura do campo translúcido e a limpeza da box antiga precisam de validação no Legion Go S.

# 0.3.1

- Correção: "tempo esgotado" em um modelo não derruba mais a tradução. O modelo lento descansa por 5 minutos e a lista segue para o próximo (Gemini, OpenRouter, Google).
- Tempo máximo de 8 s por tentativa e de 25 s no total.
- O teste agora mostra cada tentativa (modelo, resultado e tempo) para facilitar o diagnóstico.

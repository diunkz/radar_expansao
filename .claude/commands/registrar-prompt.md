---
description: Registra o prompt da etapa atual em prompts/ seguindo o template do squad
argument-hint: "<etapa_assunto, ex.: gold_ranking>"
---

Registre o processo com IA desta etapa. Nome sugerido: $ARGUMENTS

1. Veja o maior número em `prompts/` e use o próximo (`NNN`, 3 dígitos). Arquivo: `prompts/NNN_$ARGUMENTS.md`.
2. Use a estrutura de `prompts/000_TEMPLATE.md`.
3. Em **Prompt**, cole **literalmente** os prompts principais desta conversa (o pedido inicial e os ajustes mais importantes). Não resuma nem melhore o texto.
4. Em **O que a IA entregou**, liste arquivos criados/alterados e comandos rodados com o resultado real.
5. Em **O que precisamos ajustar**, deixe marcadores `<preencher pelo squad>` quando você não souber o que o humano corrigiu; não invente.
6. Inclua os hashes dos commits relacionados, se já existirem (`git log --oneline -5`).
7. Atualize a tabela de índice em `prompts/README.md`.
8. Nunca inclua senhas, tokens, URLs com senha ou o conteúdo do `.env`.

Mostre o arquivo criado e a linha nova do índice.

# 001 — Etapa 1: entendimento do desafio e kit inicial de planejamento

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 1 – Planejamento com IA |
| **Ferramenta** | Claude (chat no painel do Claude in Chrome, com a página do desafio aberta) |
| **Quem conduziu** | `<preencher pelo squad>` |
| **Commits relacionados** | `b560b43` `b9c5007` `513e1dc` |

## Prompt
```text
Claude preciso que entenda perfeitamente o data challenge, o nosso tema escolhido foi Farmacia, gere markdowns completos, não vamos deixar nada passar nenhum detalhe..

A partir do markdown que você gerar vou iniciar a atividade.
```

### Prompt de ajuste (enviado enquanto a IA trabalhava)
```text
Como vou criar um novo projeto no claude, e de pois com claude code, mande já o descritivo, .md inicial, etc...pronto para donwload, vamos fazer nosso melhor
```

## O que a IA entregou
- Leitura completa da página do desafio e da pasta de apoio (a pasta tem só o áudio `Datacast.m4a`, que **não** foi transcrito).
- **Teste real das APIs** (13/12/2026): períodos disponíveis dos agregados 6579, 5938 e 7060; metadados; limite de volume (`periodos/all` × `N6[all]` → HTTP 500); valores `"..."`; município novo 5101837 com `microrregiao: null`; 5.571 × 5.570 municípios; categorias do IPCA de Produtos farmacêuticos (7662) e de idade do Censo 2022 (9514); séries BCB 432 (datas futuras) e 10813 (cotação de compra); erros HTTP 406 do BCB sem data ou com janela > 10 anos; 27 códigos de capitais conferidos.
- Kit de arquivos:
  - Projeto no Claude: descrição, instruções e lista de arquivos de conhecimento.
  - Conhecimento: `DESAFIO_COMPLETO.md`, `REFERENCIA_APIS.md`, `PLANO_EXECUCAO.md`, `PITCH_6_SLIDES.md`.
  - Repositório: `prd.md`, `spec.md`, `agents.md`, `CLAUDE.md`, `.claude/` (settings + comandos `/registrar-prompt` e `/checar-aderencia`), `prompts/`, `README.md` (esqueleto), `.env.example`, `.gitignore`, `requirements.txt`.
  - Claude Code: sequência de prompts por etapa (`KICKOFF_PROMPTS.md`).

## O que precisamos ajustar
> [preencher pelo squad após a revisão — exemplos do que conferir:]
> - Nome e história do cliente fictício (Vitalis Farma) — manter ou trocar?
> - Faixa de elegibilidade 50–500 mil habitantes — manter?
> - Pesos 30/25/25/20 — o squad concorda com a justificativa?
> - Limites do semáforo macro e a meta de inflação vigente.
> - Escolha n8n Cloud × self-hosted.

## Aprendizado
- Testar as APIs **antes** de escrever o spec evitou pelo menos quatro erros que só apareceriam no código (limite do IBGE, município novo, Selic com datas futuras, série 10813 ser cotação de compra).

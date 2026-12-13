# docs/negocio — Base de conhecimento de negócio

> O código responde **como**. Esta pasta responde **por quê** e **para quem**. Ela existe para que a IA (e quem entrar no squad) raciocine como a consultoria, e não só como engenharia.

## O que tem aqui

| Arquivo | Para quê | Quando ler |
|---|---|---|
| `principios_negocio.md` | 14 princípios verificáveis (PN-01 a PN-14), respostas às 3 provocações, decisões do squad, glossário | **Sempre** antes de mexer em ranking, semáforo, textos do app ou pitch |
| `datacast_citacoes.md` | Frases do áudio conferidas nas duas transcrições, com o bloco de tempo | Antes de pôr qualquer frase do Datacast entre aspas |
| `datacast_transcricao.md` | Transcrição revisada completa (TurboScribe conferida com Whisper) | Quando precisar do contexto de uma ideia |
| `contexto_varejo_farma.md` | Como farmácia de proximidade ganha dinheiro; CMED, IFAs, perfis | Ao justificar critério, peso ou sinal |

## Como trabalhamos com o Datacast e a IA (decisão de 13/12/2026)

**1. Uma base, várias formas de usar.** O conhecimento de negócio fica **aqui, em arquivos versionados**, e não espalhado em prompts. PRD, spec e app apontam para os princípios por número (PN-xx). Mudou a regra? Muda primeiro o `prd.md`, depois este arquivo.

**2. Contexto enxuto para o Claude Code.** O `CLAUDE.md` **não** carrega a transcrição inteira (custaria contexto em toda tarefa de código). Ele aponta para esta pasta. Quem lê tudo é o subagente.

**3. Subagente de revisão de negócio** (`.claude/agents/analista-negocio-farma.md`). Roda num contexto separado, **só lê** (não edita código), e revisa ranking, textos do app e pitch contra os princípios. Como não escreveu o código, não fica "ancorado" na implementação. Use:
- no D4, quando sair o primeiro Top 10 ("o ranking faz sentido para uma farmácia de proximidade?");
- no D6, nas frases do app ("o diretor entende em 30 s?");
- no D7, no pitch ("as citações estão corretas? a narrativa segue PN-12?").

Chamada no Claude Code: *"Use o subagente analista-negocio-farma para revisar <arquivo ou saída>"*.

**4. Portão antes do PR: `/checar-aderencia`.** O comando confere PRD ↔ spec ↔ código **e** os princípios de negócio (pesos, penalidade, Cautela, citações). Delegar a parte de negócio ao subagente.

**5. No Projeto do Claude (claude.ai).** Subir `principios_negocio.md`, `datacast_citacoes.md` e a transcrição revisada como conhecimento (ver `docs/PROJETO_CLAUDE.md` §3).

**6. Registro.** Toda revisão de negócio que mudar algo vira prompt em `prompts/` (o avaliador olha o processo com IA).

### O que avaliamos e não adotamos (por ora)
| Alternativa | Por que não agora |
|---|---|
| Colar a transcrição inteira no `CLAUDE.md` ou no `agents.md` | Ocupa contexto em toda tarefa de código e dilui as regras técnicas |
| *Skill* do Claude Code para negócio | Útil quando o conhecimento precisa entrar no meio do trabalho de código; aqui o uso é **revisão pontual**, e o subagente faz isso com contexto separado. Reavaliar se o squad repetir a mesma consulta muitas vezes |
| RAG / banco vetorial com o áudio | 20 minutos de áudio cabem num arquivo; sem ganho para o prazo |
| Um subagente que também escreve código | Mistura papéis; o revisor deve ser independente de quem implementa |

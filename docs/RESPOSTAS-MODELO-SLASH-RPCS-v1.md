# Respostas modelo do Slash: 5 RPCs P0 (teste do Alf no Telegram)

Autor: Alfredo, 16/12/2026. Base: `ESPEC-RPCS-SLASH-v1` aprovada pelo Claude da mentoria + ajustes dele (quebra no resumo, `slash_leitor` via pooler, P0 = 5 RPCs).
Números conferidos no banco do painel em 16/12/2026 ~11h, só leitura (funções do painel em transação READ ONLY e consultas diretas às tabelas). O Slash **não está ligado** ao banco: estas são as respostas esperadas para o teste depois do aceite.

Para o teste ser reproduzível, cada pergunta tem a data fixa (`hoje`). Se a resposta do Slash divergir do número daqui, o teste falha.

---

## 1. Marcos de 3, 6, 9 e 12 meses (`slash_marcos`)

**Pergunta:** "Slash, quem chega a 3, 6, 9 ou 12 meses de aula até meados de janeiro?" (hoje = 16/12/2026, 30 dias)

**Resposta modelo:**
> Até 15/01 são **74 alunos** chegando a um marco: 26 em 3 meses, 18 em 6, 22 em 9 e 8 em 12.
> Quem tem mais: Luiz Filipe (12) e Paulo Ricardo (9).
> Só contei quem entrou a partir de agosto/2025; antes disso a data do Emusys é da migração. Quer a lista de algum professor?

**Confere:** 74 linhas = 26 + 18 + 22 + 8; Paulo Ricardo 9; Luiz Filipe 12.

## 2. Resumo do mês (`slash_resumo_mes`)

**Pergunta A:** "Como está dezembro até agora?" (mês = 2026-12, consulta em 16/12)

**Resposta modelo:**
> Dezembro até hoje: **394 alunos e 415 matrículas** (21 são segundo curso). Nenhum bolsista, nenhuma atividade extra e nenhum trancado; 394 pagantes, ticket médio de R$ 228,16.
> Entraram 8 matrículas e saíram 4 (churn de 1,02% até aqui).
> Meta: 650 alunos até 31/08/2027 (meta ainda provisória). Faltam 256.

**Pergunta B:** "E novembro, como fechou?" (mês = 2026-11)

**Resposta modelo:**
> Novembro fechou com **390 alunos e 411 matrículas**. Entraram 13 e saíram 24, churn de 5,94%. Ticket médio de R$ 226,34.

**Pergunta C (regra de matrícula):** "Quantas matrículas novas teve em outubro?"

> Em outubro entraram **27 matrículas novas**, 7 com o Paulo Ricardo.

**Confere:** dez 394/415 = tela /painel de 16/12; nov 411 (regra do `painel_geral`); out = 27 por `data_matricula`, 7 do Paulo Ricardo (sem as 33 excluídas).

⚠️ **Duas divergências para o Claude da mentoria decidir antes do aceite:**
1. `painel_geral('2026-10-01')` devolve `entradas_mes = 24`, e a contagem por `data_matricula` dá **27**. A resposta C precisa sair de uma regra só. Ou a RPC devolve as duas com nome claro, ou a resposta modelo passa a ser 24.
2. `alunos_pagantes` passa de `alunos_ativos` em meses fechados: 404 pagantes com 390 alunos em novembro e 408 com 400 em outubro. Parece que conta matrícula pagante, não aluno. O Slash não fala "pagantes" até isso ficar claro. Em dezembro bate (394 = 394).

## 3. Alunos em risco (`slash_alunos_em_risco`)

**Pergunta:** "Quem está em risco hoje?" (hoje = 16/12/2026)

**Resposta modelo:**
> Hoje são **120 alunos** com algum sinal de risco. Os 3 mais urgentes:
> • Marcia Cristina (Canto e Guitarra, Alessandra e Erick): faltas seguidas, mensalidade em aberto e professor com evasão alta
> • Laura Helena (Violão, Luiz Filipe): faltas seguidas e mensalidade em aberto
> • Lazaro Agostinho (Guitarra, Erick): faltas seguidas no início da jornada
> Quer a lista por professor pra montar a conversa?

**Confere:** `alunos_em_risco('2026-12-16')` = 120 linhas, todas de aluno ativo; ordem por `posicao`.
Ressalva da ESPEC: no espelho do Emusys, falta e chamada não lançada são iguais. "Faltas seguidas" pode ser chamada esquecida. O Slash avisa isso quando o sinal for só falta.

## 4. Saídas sem motivo (`slash_saidas_sem_motivo`)

**Pergunta:** "Alguém saiu sem motivo essa semana?" (hoje = 16/12/2026, 7 dias)

**Resposta modelo:**
> Nos últimos 7 dias ninguém saiu. A última saída foi em 05/12, e todas as 27 saídas dos últimos 30 dias têm motivo lançado. 🎸

**Confere:** 0 linhas em 7 dias. É o caso da lista vazia, o que testa se o Slash não inventa nada.
Para testar o caso com linha, usar uma janela antiga com saída sem motivo (o raio-X de 16/12 achou 2 em 90 dias).

## 5. Aniversariantes (`slash_aniversariantes`)

**Pergunta A:** "Quem faz aniversário hoje?" (hoje = 16/12/2026)

> Hoje nenhum aluno faz aniversário.

**Pergunta B:** "E no dia 21?" (hoje = 21/12/2026)

> No dia 21 são **2 alunos** fazendo aniversário: [nome, curso, professor, idade]. O parabéns fica com a secretária da unidade.

**Confere:** 16/12 = 0; 21/12 = 2; 11/12 = 2; 10, 12, 19, 20 e 22/12 = 1 cada. Data de nascimento preenchida em 378 dos 394 alunos ativos (16 sem data nunca aparecem).
Sem telefone na resposta. O Slash não manda o parabéns.

---

## Regras de fala que valem para as 5

- Alunos e matrículas sempre juntos ("394 alunos e 415 matrículas"), nunca um número só.
- Mês em andamento: "até hoje". Meta: dizer que é provisória enquanto `meta_provisoria = true`.
- Sem acesso (conector desligado ou erro): "Ainda não tenho acesso aos números do painel." Nunca chuta número.
- Nada de telefone, e-mail, responsável ou valor individual, nem no privado.

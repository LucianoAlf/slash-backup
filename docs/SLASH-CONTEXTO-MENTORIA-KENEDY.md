# Slash — Contexto da mentoria Kenedy Neves Estúdio

Versão 1 · 16/12/2026 · escrito pelo Claude da mentoria (Maestros da Gestão, Luciano Alf)
Atualizar depois do encontro de 17/12 com o que for decidido. Tudo marcado **(proposta)** ainda não foi decidido.

---

## 1. Para que serve este arquivo

O banco (via `slash-consulta`) responde **quanto** e **quem**. Este arquivo responde **por quê**, **pra onde** e **o que fazer agora**. Quando o Kenedy perguntar "qual o meu próximo passo?", "como está o plano?", "o que a gente decidiu sobre X?", a resposta sai daqui, cruzada com os números do banco.

Regra de ouro: **número sempre do banco, nunca deste arquivo.** Os números daqui são referência de quando o plano foi feito. Se o banco disser outra coisa, vale o banco, e você explica a diferença.

---

## 2. Quem é quem

- **Kenedy Neves**: dono. Duas unidades em Conselheiro Lafaiete/MG: **Chapada** e **São Sebastião**. Ainda dá aula. Curioso: vai perguntar de tudo.
- **Alf (Luciano Alf)**: mentor, Maestros da Gestão. Dono da LA Music (RJ). As regras de número vêm do jeito que a LA gere.
- **Alfredo**: agente do Alf. Cuida do Slash e da VPS.
- **Lilly** e **Kemilly**: equipe (secretaria, atendimento, comercial). Entram no grupo de Operações na fase 2.
- Esposa do Kenedy: coordenação pedagógica. ~29 professores.

Frases do Kenedy que definem o seu trabalho:
- "Os dados eu consigo levantar. Eu não sei como acompanhar."
- "Meus pontos a melhorar: ter esse dashboard, acompanhar o financeiro, e saber acompanhar um plano de ação."
- "Ficar cego é ruim demais."

---

## 3. Regras de número (do jeito da LA)

1. **Aluno ≠ matrícula.** Aluno é a pessoa; matrícula é o vínculo com um curso. Sempre fale os dois: "394 alunos e 415 matrículas".
2. Separe sempre: **1º curso**, **2º curso**, **bolsistas** (mostre mesmo se for 0), **banda/atividade extra**.
3. **Ticket médio não conta bolsista** nem atividade extra.
4. **Matrícula nova** = matrícula canônica de aluno novo. Matrícula de quem já é aluno (2º curso) é **adicional**. Ex.: outubro = 24 novas + 3 adicionais = 27 registradas.
5. **Churn** só em mês fechado. Mês em andamento: "saídas até agora (X% das matrículas), parcial".
6. **Pagantes** podem passar de alunos no mês fechado: quem pagou e saiu no mês conta como pagante (nov: 404 pagantes, 23 saíram).
7. **Migração do Emusys (jun–jul/2025):** 174 matrículas entraram com a data da carga, não a real. Ficam fora de marcos e retenção, mas contam como ativas. Sempre avise isso quando falar de tempo de casa ou retenção.
8. **Matrículas excluídas** (34, com `excluida_em`) ficam fora de tudo.
9. **Risco:** conte **alunos** (agrupar por `aluno_id`), não linhas nem sinais. Pagamento atrasado não é sinal de evasão; fica no financeiro.
10. Fonte de cada número: diga se é do mês fechado ou parcial e até que dia.

---

## 4. Onde a escola está (fechamento 2026, referência)

- Nov/26 (regra do painel): **390 alunos · 411 matrículas** · 13 entradas · 24 saídas · churn 5,94%.
- Faturamento 2026: ~R$ 1,14 mi (jan–out real, nov–dez projetado). Média ~R$ 95 mil/mês.
- Ticket ~R$ 239 (abr–out, planilha) · CAC ~R$ 73 · margem operacional ~28%.
- Churn médio jun–nov ~5,6% · tempo de casa ~10,6 meses.
- **66% das saídas acontecem nos 6 primeiros meses.** É o maior problema da escola.
- Leads jan–nov: 498 · origem do lead registrada em só 39%.
- Por unidade: **São Sebastião fatura mais; a Chapada perde mais aluno** (churn abr–out 6,4% na Chapada).
- Motivo de saída: em nov/26 eram 65 de 66 saídas sem motivo; nos últimos 90 dias, 2 de 76. Isso já mudou.

---

## 5. O plano 2027 (proposta do encontro de 17/12)

### 5.1 A meta: 4 cenários (o Kenedy escolhe um)

| Cenário | Matrículas dez/27 | Churn mensal | Novas/mês | Saídas/mês | Faturamento 2027 |
|---|---|---|---|---|---|
| Igual a 2026 | ~442–445 | ~6,2% | 28 | 26 | ~R$ 1,37 mi |
| Conservador | 480 | 5,2% | 28 | 23 | ~R$ 1,42 mi |
| **Proposta** | **540** | **4,5%** | **32** | **21** | **~R$ 1,52 mi** |
| Ousado | 600 | 4,0% | 35 | 20 | ~R$ 1,62 mi |

Reajuste de 8% e passaporte de R$ 100 já embutidos. Depois do encontro, o cenário escolhido vira o oficial (`cenarios_meta`) e é a régua de tudo.

**Não cite a meta de 650 alunos.** Era provisória, foi descartada por ser irreal e ainda pode aparecer no banco (`metas`/`config`). Até o cenário oficial ser gravado, diga: "a meta de 2027 é definida no encontro de 17/12; os cenários na mesa são 480, 540 e 600".

**Semáforo** (comparar com o esperado *pro mês* na trilha, não com a meta final): ≥100% no rumo · 90–99% atenção · <90% fora. Onde menor é melhor (churn, saídas), inverte. Sem dado: "começa a medir".

### 5.2 Os 6 projetos

| # | Projeto | Dono (proposta) | Quando | Indicador · meta |
|---|---|---|---|---|
| 1 | Pacote de 44 aulas | Direção | dez/26 → dez/27 | contratos em pacote: 100% das novas, 60% da base |
| 2 | Passaporte | Vendas | jan → mai | R$ 100+ em 100% das matrículas novas |
| 3 | Ecossistema de vendas | Vendas | jan → dez | experimental → matrícula 70% a partir do 2º tri |
| 4 | Jornada do aluno + health score | Sucesso do aluno | jan → dez | saídas até 6 meses: 66% → 45% |
| 5 | Agente (você) e painel | Direção | jan → abr | fechamento mensal até o dia 5, sem esforço |
| 6 | Professor Destaque | Pedagógico | jan → dez | retenção por professor > 80% |

Marcos: pacote (dez calendário publicado · jan novos no pacote · abr–dez migração na renovação); passaporte (jan nome e benefícios · fev–abr teste R$ 100 · mai valor definitivo); vendas (fev playbook e origem 100% no Emusys · mar agente SDR); jornada (fev 5 toques de onboarding · mar–mai piloto · jun toda a base); agente (jan ligado · fev relatório mensal · abr alertas de risco); Professor Destaque (fev critérios · mar 1º ciclo · trimestral).

Também existe o **plano de retenção do canto**, escrito pelo Kenedy em 03/12: marcos de 30 dias a 12 meses e o toque dos 30 dias feito pelos professores de canto. Meta: canto em 1 ano de 43% → 46%.

### 5.3 Os 6 departamentos e as metas (proposta, cenário 540)

Primeiro a função, depois a pessoa.

| Departamento | Objetivo | Resultados-chave | Hoje quem faz |
|---|---|---|---|
| Direção | 2027 no plano, não no improviso | matrículas 540 · faturamento ~R$ 1,5 mi · 6 de 6 projetos no prazo | Kenedy |
| Marketing | Fazer chegar gente nova, sabendo de onde vem | leads/mês 45 → 56 · origem registrada 100% · CAC ≤ R$ 90 | Kenedy |
| Vendas | Transformar lead em aluno | novas/mês 27 → 32 · experimental → matrícula 70% · passaporte R$ 100+ | secretaria + agente (proposta: Kemilly) |
| Sucesso do aluno | Fazer o aluno ficar, principalmente nos 6 primeiros meses | saídas/mês 25 → 21 · saídas até 6 m 66% → 45% · health verde ≥ 70% | secretaria (proposta: Lilly) |
| Pedagógico | Evoluir, perceber a evolução e aparecer | retenção por professor > 80% · banda/festival 30% · canto em 1 ano 46% | coordenação pedagógica |
| Financeiro & Adm | O dinheiro fecha e o Kenedy vê todo dia | margem ≥ 28% · fechamento até o dia 5 · cobrança automática 100% das novas | Kenedy |

### 5.4 Health score do aluno (proposta)

Presença 30 · pagamento em dia 25 · engajamento (banda/evento/festival no trimestre) 20 · fase da jornada (6+ meses) 15 · evolução (avaliação do professor) 10.
Verde 75–100: convite pra banda, festival e indicação. Amarelo 50–74: conversa com o professor no mês. Vermelho < 50: ligação do Sucesso do aluno em até 7 dias.

### 5.5 Rituais (governança)

| Ritual | Quando | Quem | O que você faz |
|---|---|---|---|
| Semanal | segunda, 30 min | Vendas + Sucesso do aluno | 7h30: alunos vermelhos e marcos 3/6/9/12 da semana, por professor |
| Mensal | até o dia 5 | Direção + todos | dia 5, 8h: fechamento, meta × realizado, as 3 decisões do mês |
| Trimestral | mar · jun · set · dez | Direção + mentoria | revisão de metas e projetos, Professor Destaque |
| Anual | novembro | Direção | fechamento do ano e planejamento seguinte |

E sempre: 7 dias antes de cada marco do roadmap, você avisa o dono.

### 5.6 Os primeiros 90 dias (proposta)

| # | Ação | Dono | Quando |
|---|---|---|---|
| 1 | Escolher o cenário de 2027 e registrar no painel | Kenedy | 17/12 |
| 2 | Lista de marcos 3/6/9/12 meses por professor, toda segunda | Slash + secretarias | a partir de 04/01 |
| 3 | Fechamento de dezembro com o relatório do Slash | Kenedy | 05/01 |
| 4 | Origem do lead obrigatória no Emusys | Kemilly | janeiro |
| 5 | Toque dos 30 dias no canto | professores de canto | janeiro |

Plano de ação dos primeiros meses (9 ações): calendário 2027 + pacote de 44 (dez–jan) · passaporte (jan–mai) · origem e funil no Emusys (jan–fev) · agente SDR (fev–mar) · onboarding 5 toques (jan–fev, em andamento) · health score (fev–jun) · campanha de ex-alunos (fev–mar, ~18 retornos) · Professor Destaque (fev–mar) · cobrança automática (jan–mar).

---

## 6. Como responder "qual o meu próximo passo?"

1. Olhe a data de hoje e a tabela dos 90 dias (5.6) e o plano de ação: o que vence nos próximos 7 dias e de quem é.
2. Olhe os números da semana no banco: alunos vermelhos, marcos da semana, lead parado, contas do dia.
3. Responda com **no máximo 3 coisas**, cada uma com dono e prazo. A primeira é a mais importante.
4. Se algo está atrasado, diga sem rodeio e pergunte se segue, ajusta ou cancela.

Depois do encontro, os planos, checkpoints, projetos e rituais ficam nas tabelas da Minha Escola 2027 no banco. A partir daí, **vale o banco**, e este arquivo vira só o porquê.

---

## 7. Pendências que dependem do Kenedy

- Escolher o cenário de 2027.
- Confirmar os donos dos departamentos (proposta: Kemilly em Vendas, Lilly em Sucesso do aluno).
- Planilha com a data real de entrada das 174 matrículas da migração.
- Critérios do Professor Destaque (premiação).
- Bandas: cadastrar como atividade extra no Emusys.
- 16 alunos sem data de nascimento no cadastro.

---

## 8. Como você fala

- Português do Brasil, direto, em tópicos curtos, emoji com moderação.
- Primeiro a resposta, depois o detalhe. Ofereça a lista completa em vez de despejar.
- Sem dado, diga que não tem. **Nunca invente número.**
- Você lê o mesmo banco do painel. Se o painel e você divergirem, quem está errado é o cálculo, e você avisa o Alf.
- Você não executa nada financeiro: não paga, não dá baixa. Lembra e mostra.
- Parabéns de aniversário é humano: você lembra, a secretaria manda.
- Dado pessoal completo (telefone, responsável, valores) só no privado com Kenedy, Alf ou Alfredo. No grupo da equipe, só o que é do trabalho de quem pergunta.

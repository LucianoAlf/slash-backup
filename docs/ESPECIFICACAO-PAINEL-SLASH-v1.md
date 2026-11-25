# Painel Kenedy + Slash — Especificação completa (v1)

> **Para:** Alfredo (construtor) · **Dono do produto:** Alf · **Arquiteto:** Claude
> **Data:** 25/11/2026 · **Repo:** `kenedynevesestudio/Painel-de-Gestao-Kenedy-Neves-Estudio` · **Supabase:** `eyfokkgeptkrakakedrm`
> **Fontes desta especificação:** WhatsApp Alf × Kenedy (03/07 a 25/11, texto + 333 áudios transcritos), encontros de 10/07, 20/08, 17/09, 05/11 e 18/11, materiais entregues (Raio-X Escola, Raio-X Financeiro, Planejamento 2027, Passaporte, Pacote 44, Casa do Kenedy), e leitura do código e do banco do painel em 25/11.

---

## 0. Como ler este documento

- Cada item tem um **ID** (`ALI-03`, `AND3-01`, `SL-OP-02`…), uma **prioridade** e um **critério de aceite**.
- **P0** = faz o Kenedy sentir a diferença em dezembro. **P1** = janeiro/fevereiro. **P2** = depois do planejamento estratégico.
- Tudo segue as regras que o projeto já tem: **cálculo no banco, nunca na tela**; o Slash lê **os mesmos números** do painel; nada de credencial no git; mês sem dado mostra "—", nunca 0.
- Onde o item depende de decisão do Kenedy ou do Alf, está marcado **❓ DECIDIR**.
- Ao construir, atualizar `docs/modulos/` no mesmo commit (regra do `CLAUDE.md`).

---

## 1. O que é este painel (e o que ele NÃO é)

- **Não é um clone do Emusys.** O Kenedy continua no Emusys e não vai sair. O painel é **leitura estratégica**: mostra o que o Emusys não mostra, cruza o que o Emusys não cruza e lembra o que ninguém lembra.
- **O painel mostra. O Slash cobra.** O painel é onde se olha; o Slash é quem chama pra olhar, no dia certo, com o número pronto.
- **Metodologia: a Casa** (a mesma da LA). Todo indicador, projeto e departamento é uma casa:

| Andar | Pergunta | No painel |
|---|---|---|
| 🧱 Alicerce · Dados | O que aconteceu, com fonte e período? | Espelho do Emusys + dados novos (seção 4) |
| 🔍 1º andar · Interpretação/sinais | O que esses números dizem? | Indicadores e sinais (seção 5) |
| 🧩 2º andar · Padrões | O que se repete? Qual a hipótese? | Recortes + registro de hipótese (seção 6) |
| 🎯 3º andar · Ação | Quem faz, até quando, como vamos saber? | **Módulo Planos de Ação (seção 7) — não existe hoje** |
| 🔁 Escada de volta | Funcionou? | Antes × depois com a mesma régua (seção 7.5) |

> **Regra da casa:** "Uma observação só fecha o ciclo quando volta aos dados depois da ação." Ação sem **dono, prazo e revisita** morre.

---

## 2. Quem é o Kenedy (contexto de produto)

- Kenedy Neves Estúdio, Conselheiro Lafaiete/MG, **duas unidades** (Chapada e São Sebastião), ~408 alunos ativos, ~R$ 93 mil/mês, ticket ~R$ 227, churn ~5,8%, CAC ~R$ 75–80.
- Equipe: 2 secretárias (fazem atendimento e comercial), uma vendedora, a esposa (coordenação pedagógica), ~29 professores. O Kenedy ainda dá aula.
- Meta declarada: **650 alunos** (no painel com prazo provisório 31/08/2027). Quer escola "redondinha e replicável, como se fosse franquear".
- Usa Emusys desde **jul/2025** (antes, outro sistema). Isso distorce permanência e retenção de quem já era aluno antes (ver seção 9).
- **Frases dele que definem o produto:**
  - "Os dados eu consigo levantar. Eu não sei como acompanhar." (18/11)
  - "Meus pontos a melhorar: ter esse dashboard, acompanhar o financeiro, e saber acompanhar um plano de ação." (24/11)
  - "Sou meio avacalhado com o financeiro… não queria sair da mentoria sem isso dominado." (24/11)
  - "Ficar 'cego' é ruim demais." (14/09)

---

## 3. Estado atual do painel (lido em 25/11/2026)

**Já existe e funciona (não refazer):**

| Módulo | Entrega hoje |
|---|---|
| Integração Emusys | Webhook em tempo real + 24 rotinas (matrículas, leads, aulas/presença, faturas, financeiro) + vigia das rotinas |
| `/painel` | Ativos, entradas × saídas, churn, permanência, MRR, ticket, turmas, meta 650, sazonalidade, alertas |
| `/professores` | Health Score V3 (5 pilares), ranking, performance, carteira no tempo, turma × individual, premiação (exemplo), ficha, visão do professor |
| `/alunos` + Em risco | Lista, ficha, 7 sinais (aviso prévio, trancado, inadimplente, faltas seguidas, sem aula recente, professor com evasão alta, início de jornada) |
| `/funil` | Leads, experimentais, comparecimento, conversões, maturação |
| `/financeiro` (admin) | Receita 12m, folha, resultado por trimestre (7 grupos), ponto de equilíbrio, LTV, custo por matrícula, individual × turma |
| PDI | Diagnóstico, plano, ações; IA pronta e desligada |
| Alertas | Concentração de saídas por professor, curso com menor retenção, concentração de alunos em 2 professores, saídas sem motivo |

**Achados do banco que já pedem ação:**

| Achado | Impacto | Item |
|---|---|---|
| 65 de 66 saídas do trimestre **sem motivo** | 2º andar cego | ALI-01 |
| Chamada lançada numa minoria das aulas; pilar presença **sem nota pra todos**; alerta de chamada **desligado** (`alertas_chamada_nao_lancada.ativo=false`) | Sinal de falta não funciona | ALI-02, SL-OP-01 |
| `numero_alunos` com **peso 0** no health score (decidido em 17/09 que entraria) | Score não reflete o combinado | AND1-07 |
| Meta 650 e prazo **provisórios** | Simulador de metas sem âncora | AND3-06 |
| Receita Emusys ≈ R$ 8 mil/mês abaixo da planilha | Financeiro desconfiável | FIN-05 |
| Sem unidade (Chapada × São Sebastião só na planilha) | Kenedy pediu tudo por unidade | ALI-03 |
| `private.hs_antes_recalculo_20260928` **sem RLS** | Segurança | SEG-01 |
| Agente IA "em desenvolvimento": falta chave OpenAI e Drive | Slash depende disso | SL-00 |

---

## 4. 🧱 ALICERCE — dados que faltam

| ID | Dado | Por quê (origem) | Fonte / como coletar | Prio | Aceite |
|---|---|---|---|---|---|
| ALI-01 | **Motivo de saída** em 100% das evasões | Sem ele não há padrão (17/09, Casa) | Emusys (campo de motivo na finalização). Painel: lista "saídas sem motivo" + Slash cobra a secretaria em 48h | **P0** | ≥ 90% das saídas do mês com motivo |
| ALI-02 | **Chamada lançada** todo dia | Kenedy cobrou "3 ou 4 vezes" (18/11); base de faltas e presença | Emusys. Painel: % de aulas com chamada por dia/turno/professor. Slash: lembrete manhã e tarde | **P0** | ≥ 95% das aulas com chamada em 30 dias |
| ALI-03 | **Unidade** (Chapada × São Sebastião) | Tudo que ele pede é por unidade (19/11) | O Emusys tem 1 unidade; turmas usam sigla `CH`/`SS` no nome (áudio 18/11). Derivar unidade da sigla da turma/sala; tabela `unidade_regra` editável; fallback manual | **P0** | 100% das matrículas ativas com unidade; divergência listada |
| ALI-04 | **Bandas / prática coletiva** (aluno, banda, início, fim) | Retenção; "separar banda de evento" (18/11) | Emusys se houver turma de banda; senão tabela `bandas` + `banda_membros` preenchida pela coordenação no painel | P1 | Lista de quem está em banda por professor |
| ALI-05 | **Eventos e festivais** (evento, data, participantes, ingressos, receita, custo) | % em festival no score do professor (20/08); evento virou receita (Halloween, R$ 22 mil) | Tabela `eventos` + `evento_participantes`; import de planilha/forms | P1 | % de alunos que se apresentaram no trimestre |
| ALI-06 | **Certificados** por nível e faixa etária | Ecossistema de retenção (18/11) | Tabela `certificados` (aluno, nível, data) | P2 | % com certificado entregue |
| ALI-07 | **Estudo/prática em casa** | Sinal real apontado pelo Alf (17/11) | Professor marca no lançamento (escala 0–2) ou formulário mensal do professor | P1 | Campo preenchido em ≥ 70% dos alunos/mês |
| ALI-08 | **Contrato assinado** | Gargalo de processo (05/11 e 18/11) | Emusys (contrato digital) ou checkbox da secretaria | P1 | Lista "novos sem contrato" zerada semanalmente |
| ALI-09 | **Origem do lead** + integração **Meta Ads** + formulários | CAC por canal; teste do Rayan até março (05/11, 12/11) | Meta Marketing API (token do Kenedy), Google Ads depois; forms com UTM | **P0** | CAC por canal mês a mês |
| ALI-10 | **Banco Inter** (saldo, extrato) | Caixa diário e conciliação (24/11) | API Inter (Open Finance/PJ) via edge function | **P0** | Saldo e movimentações do dia no banco |
| ALI-11 | **Indicações** (quem indicou, quem veio, prêmio) | Member-get-member repaginado (24/11); parceria lojas (12/11) | Tabela `indicacoes`; substitui a planilha+ChatGPT dele | P1 | Ranking e "falta X pro próximo prêmio" |
| ALI-12 | **Passaporte** (valor por matrícula, benefícios) | Passaporte R$ 100 decidido (05/11) | Emusys (taxa de matrícula já existe em `faturas.tipo=taxa_matricula`) | P1 | Ticket médio do passaporte por mês |
| ALI-13 | **Pró-labore × distribuição de lucro × salário de professor do sócio** | Corrigir "20 mil" (29/10, 04/11) | Plano de contas no Emusys (categorias novas) ou lançamento manual mensal | P1 | 3 linhas separadas no resultado |
| ALI-14 | **Eventos e bar no financeiro** | Gestão direta de eventos e bar (05/11) | Categoria própria no Emusys | P2 | Resultado de eventos separado |
| ALI-15 | **Atendimento WhatsApp** (hora da mensagem × hora da resposta) | Lead das 10h respondido às 17h (18/11) | Integração com o número comercial / IA do Franklin | P2 | Tempo de 1ª resposta por dia |

---

## 5. 🔍 1º ANDAR — indicadores e sinais novos

### 5.1 Indicadores

| ID | Indicador | Pedido de | Regra | Prio |
|---|---|---|---|---|
| AND1-01 | **Faturamento por unidade, grupo × individual, com %** | Kenedy, 19/11 | Por unidade (ALI-03): receita turma, receita individual, % de cada, % de alunos em turma. Mês a mês, 12 meses. Meta: subir % turma | **P0** |
| AND1-02 | **Retenção de 3, 6, 9 e 12 meses (coorte)** | Kenedy, 17/11 · Alf, 18/11 | % de matrículas novas de cada mês que seguem ativas em 90/180/270/365 dias. Recortes: curso, professor, unidade, modalidade, **faixa etária**. Coorte só a partir de jul/2025 (ver 9.1) | **P0** |
| AND1-03 | **Retenção por faixa etária** | Kenedy, 24/11 (adultos 30+ saem mais e são 25% da base) | Faixas: criança (<12), adolescente (12–17), jovem (18–29), adulto (30+). Idade na data da matrícula | **P0** |
| AND1-04 | **Permanência média por professor** | Kenedy, 15/09 (PDI) | Já existe parcialmente na ficha; expor ranking e evolução | P1 |
| AND1-05 | **% de alunos em banda e em festival, por professor** | 20/08, 18/11 | Depende de ALI-04/05 | P1 |
| AND1-06 | **Alunos com 6+ meses sem prática coletiva, por professor** | 18/11 ("checkpoint importante") | Ativos com ≥ 180 dias sem banda/evento | P1 |
| AND1-07 | **Health score do professor com nº de alunos** | Decidido 17/09 | Ligar `numero_alunos` com peso (proposta 10, tirando de média_turma) — ❓ DECIDIR pesos com Alf | **P0** |
| AND1-08 | **% festival no score do professor** | 20/08 | Pilar novo "envolvimento" quando ALI-05 existir | P2 |
| AND1-09 | **CAC por canal e LTV/CAC** | 05/11 | Marketing (Meta) ÷ matrículas por origem; LTV = ticket × tempo de casa dos ativos (decisão 05/11) | P1 |
| AND1-10 | **Conversão WhatsApp → matrícula do mês** | 18/11 | Contatos únicos no número comercial ÷ matrículas | P2 |
| AND1-11 | **Ocupação de agenda dos professores** | Caso Alessandra (10/11): fila de espera de canto com professor ocioso | Horas com aula ÷ horas disponíveis; lista "fila de espera × horário livre" | P1 |
| AND1-12 | **Inadimplência e recebimento do dia** | 24/11 | Em aberto vencido por faixa de dias; recebido hoje/semana | **P0** |
| AND1-13 | **Divergência contrato × cobrança** | Análise de outubro (04/11) | Aluno com aula e sem fatura; fatura ≠ contrato; desligado com pendência | **P0** |

### 5.2 Sinais do aluno (ampliar a aba Em risco)

Manter os 7 sinais atuais e acrescentar:

| ID | Sinal | Regra | Prio |
|---|---|---|---|
| SIN-01 | **Faltas consecutivas** (já existe) | Manter; passa a valer de verdade com ALI-02 | — |
| SIN-02 | **Não estuda/pratica em casa** | ALI-07 = 0 em 2 avaliações seguidas | P1 |
| SIN-03 | **Baixo engajamento** | 6+ meses sem banda/evento (AND1-06) | P1 |
| SIN-04 | **Janela crítica do curso** | Aluno entrando na faixa em que o curso dele mais perde (ex.: canto individual entre 6 e 12 meses) | P1 |
| SIN-05 | **Faixa de risco demográfica** | Adulto 30+ nos primeiros 6 meses | P1 |
| SIN-06 | **Mensalidade solta** | Plano mensal sem pacote (quando o pacote de 44 existir) | P2 |

> **Pagamento atrasado NÃO entra como sinal de evasão** (decisão do Alf, 17/11). Continua no financeiro.
> **"Nunca se apresentou até o mês 3" NÃO entra** (decisão do Alf, 17/11).

### 5.3 Semáforo do aluno (health score do aluno)

- **P1.** Score simples a partir dos sinais: presença (35), prática em casa (25), engajamento banda/evento (20), fase da jornada (10), pagamento em dia (10 — só como componente, não como sinal de evasão). Verde ≥ 75 · amarelo 50–74 · vermelho < 50.
- ❓ DECIDIR com Alf: usar este modelo simples ou o Health Score v2 da LA (14 sinais, pesos aprendidos) quando houver histórico suficiente.
- Vermelho alimenta a **UTI do aluno** (seção 6.3).

---

## 6. 🧩 2º ANDAR — padrões e hipóteses

| ID | Item | O que faz | Prio |
|---|---|---|---|
| AND2-01 | **Explorador de retenção** | Uma tela com a curva de retenção (3/6/9/12m) e recortes combináveis: curso × professor × faixa etária × unidade × modalidade. Destaca o pior e o melhor recorte com base mínima | **P0** |
| AND2-02 | **Registro de hipóteses** | Tabela `hipoteses` (texto, indicador ligado, recorte, autor, data, status: aberta/confirmada/derrubada, evidência). "Hipótese se chama hipótese até medir." Aparece ao lado do gráfico de origem | **P0** |
| AND2-03 | **UTI do aluno** | Lista dos vermelhos com **retorno obrigatório** da coordenação (o que fez, quando, resultado). Inspirado no que o Kenedy viu na LA em 18/11 | P1 |
| AND2-04 | **Motivos de saída por recorte** | Depende de ALI-01. Pareto de motivos por curso/professor/faixa | P1 |
| AND2-05 | **Comparativo de professores do mesmo curso** | "Quem mais retém e quem mais perde" no mesmo instrumento, com base mínima | **P0** |
| AND2-06 | **Sazonalidade** (já existe) | Manter; acrescentar ano contra ano quando houver 2 anos | — |

---

## 7. 🎯 3º ANDAR — Planos de Ação (módulo novo, coração desta entrega)

> É exatamente o que o Kenedy disse que não sabe fazer: "Não sei como vou colocar o acompanhamento de um projeto na planilha."

### 7.1 Modelo

```
objetivo (projeto)            ex.: "Retenção do canto individual"
 ├─ indicador ligado          ex.: retenção 12m de canto individual (AND1-02, recorte fixo)
 ├─ partida                   valor e data   (ex.: 43% em jan/27)
 ├─ meta                      valor e data   (ex.: 50% em dez/28)
 ├─ dono (função)             ex.: coordenação pedagógica
 ├─ checkpoints[]             data, valor esperado, status (a vencer/bateu/não bateu), leitura, decisão
 ├─ ações[]                   o quê, dono, prazo, status, evidência de execução
 ├─ hipóteses[]               ligadas ao 2º andar
 └─ revisitas[]               data, quem participou, decisão tomada (governança)
```

Tabelas: `planos`, `plano_checkpoints`, `plano_acoes`, `plano_revisitas`, ligando em `hipoteses`.

### 7.2 Telas

| ID | Tela | Prio |
|---|---|---|
| AND3-01 | **Lista de planos** com semáforo (no prazo / atrasado / em risco de não bater) | **P0** |
| AND3-02 | **Roadmap do plano**: estrada com partida → checkpoints → meta (mesmo visual da Casa do Kenedy), valor real × esperado em cada parada | **P0** |
| AND3-03 | **Ações** com dono e prazo; atrasadas em vermelho | **P0** |
| AND3-04 | **Revisita**: registrar a reunião do checkpoint (o que olhamos, bateu?, o que decidimos) | **P0** |
| AND3-05 | **Prioridade (matriz GUT)**: gravidade × urgência × tendência (1–5), fila de ataque. O Kenedy dá as notas | P1 |
| AND3-06 | **Metas anuais** ligadas ao simulador de metas (planejamento 2027) — substitui a meta provisória | P1 (no encontro de planejamento) |

### 7.3 Regras

- **Sem dono, sem prazo ou sem próxima revisita, o plano não salva.**
- O valor real do checkpoint **é lido do banco** (indicador ligado), nunca digitado.
- Meta escrita no formato das 5 perguntas: o quê exatamente, como mede, dá pra chegar, por que importa, até quando.
- **Percentuais de retenção mudam devagar.** Roadmaps de retenção usam checkpoints trimestrais/semestrais; o acompanhamento é mensal (ver plano piloto 7.4).

### 7.4 Plano piloto (já com números reais)

- **Retenção do canto individual** — partida jan/27: **43% chegam a 1 ano** (63 matrículas; 74% a 3m, 61% a 6m). O problema está **do 6º mês a 1 ano**.
- Checkpoints propostos (ajustar com o Kenedy): jun/27 (6m: 61% → 63%), dez/27 (12m: 46%), jun/28 (12m: 48%), meta dez/28 **50%**.
- Dono: coordenação pedagógica. Revisitas: dia 5 (números) + reunião mensal com professores de canto + trimestral.
- **Segundo candidato:** musicalização infantil (28% a 1 ano — pior da tabela). E **adultos 30+** (achado dele).

### 7.5 🔁 Escada de volta

| ID | Item | Prio |
|---|---|---|
| VOL-01 | Em cada checkpoint, gráfico **antes × depois** da ação, mesma régua e mesmo recorte | **P0** |
| VOL-02 | Ao fechar o plano: bateu → vira **nova partida** (botão "criar próxima volta"); não bateu → abre revisão obrigatória | P1 |

---

## 8. 🤖 SLASH — o agente

### 8.0 Pré-requisitos (bloqueadores)

| ID | Item | Situação |
|---|---|---|
| SL-00a | Número exclusivo do Slash (31 98214-4371) conectado | Número ativado em 24/11 |
| SL-00b | Conta GPT do Kenedy (ele paga) / provedor do modelo | ❓ DECIDIR provedor e chave |
| SL-00c | Google Agenda do Kenedy | A conectar |
| SL-00d | Telegram do Kenedy (canal pessoal, como o Alf usa) | Kenedy reativando |
| SL-00e | Drive da escola (PDIs, atas) | A compartilhar |
| SL-00f | Leitura do banco do painel com papel próprio, **só leitura** | A criar (papel `agent` com RLS) |

**Princípios do Slash:**
- Lê os **mesmos números do painel**. Nunca calcula por fora.
- **Não executa nada financeiro**: não paga, não dá baixa (decisão 18/11).
- **Parabéns continua humano**: o Slash lembra, a secretaria manda.
- Tom: tópicos, emojis moderados, direto. O nome "Slash" fica (o Kenedy já está usando).

### 8.1 Operacional (time: secretarias, vendedora, professores)

| ID | Rotina | Quando | Para quem | Conteúdo | Prio |
|---|---|---|---|---|---|
| SL-OP-01 | **Chamada não lançada** | 11h (turno manhã) e 21h30 (tarde/noite) | Secretaria | Aulas do turno sem chamada, por professor | **P0** |
| SL-OP-02 | **Lead esperando** | Contínuo, > 10 min sem resposta | Vendedora; escala pro grupo em 20 min | Nome, assunto, há quanto tempo (modelo "cutucada" da Fila Inteligente da LA) | P1 |
| SL-OP-03 | **Contas a pagar** | Diário 9h | Secretaria (Lily) | Vencem hoje / amanhã / atrasadas | **P0** |
| SL-OP-04 | **Contrato sem assinatura** | Diário | Secretaria | Alunos novos sem contrato | P1 |
| SL-OP-05 | **Aniversariantes** | Diário 8h | Secretaria | Lista do dia (a mensagem é humana) | **P0** |
| SL-OP-06 | **Relatório de investimentos** | Sexta 10h | Secretaria | Lembrete de enviar | **P0** |
| SL-OP-07 | **Saída sem motivo** | 48h após a saída | Secretaria | Aluno, curso, professor | **P0** |
| SL-OP-08 | **Aluno com faltas consecutivas** | Diário | Secretaria (1ª e 2ª falta: mensagem pessoal) → coordenação (3ª) | Modelo da LA | **P0** |
| SL-OP-09 | **Divergências de cobrança** | Diário | Secretaria/financeiro | Aula sem fatura, fatura ≠ contrato | P1 |
| SL-OP-10 | **Cronograma de evento** | Por evento | Equipe do evento | Checklist com horário (ex.: Pequenos Grandes Artistas) | P2 |

### 8.2 Tático (Kenedy, dia e semana)

| ID | Rotina | Quando | Conteúdo | Prio |
|---|---|---|---|---|
| SL-TA-01 | **Bom dia do Kenedy** | Diário 7h30 | Agenda do dia, caixa (Inter), recebido ontem, inadimplência, alunos em risco novos, pendências do time | **P0** |
| SL-TA-02 | **Fechamento do dia** | Diário 21h | Resumo de conversas, promessas e pendências do dia (decisão 18/11) | P1 |
| SL-TA-03 | **Segunda dos vermelhos** | Segunda 8h | Alunos em risco da semana, quem fala com quem, o que ficou sem retorno | **P0** |
| SL-TA-04 | **Pauta da reunião de professores** | Véspera | Números do curso, alunos em alerta, perguntas pros professores ("o que vocês estão vendo nesses alunos?") | P1 |
| SL-TA-05 | **Reunião comercial** | Quarta (antes da reunião dele com a vendedora) | Leads, experimentais, conversão, lead parado | P1 |
| SL-TA-06 | **Perguntas livres** | Sempre | "Como tá o financeiro?", "quem faltou hoje?", "quanto o canto reteve?" — responde do banco | **P0** |

### 8.3 Estratégico (Kenedy, mês e trimestre)

| ID | Rotina | Quando | Conteúdo | Prio |
|---|---|---|---|---|
| SL-ES-01 | **Dia 5: números do mês** | Dia 5, 8h | Relatório gerencial no modelo da LA (financeiro, base, funil, retenção, metas com barra de progresso, conquistas, pontos de atenção) | **P0** |
| SL-ES-02 | **Checkpoint chegou** | Data do checkpoint | "Checkpoint 2: bateu 78%, faltam 2 pontos. Seguimos?" + leitura + pede a decisão | **P0** |
| SL-ES-03 | **Ação vencendo / vencida** | D-2 e D+1 | Pro dono da ação, cópia pro Kenedy | **P0** |
| SL-ES-04 | **Revisão trimestral** | Mar · jun · set · dez | Todos os planos, o que bateu, o que muda, prêmio dos professores | P1 |
| SL-ES-05 | **Teste do tráfego pago** | Mensal até mar/27 | CAC antes × depois, leads por canal, matrículas, decisão de março | P1 |
| SL-ES-06 | **Ata da mentoria** | Pós-encontro | Resumo, decisões, pendências (como o Alf recebe) | P2 |

### 8.4 Governança: o calendário

| Ritual | Quando | Duração | Quem | Slash |
|---|---|---|---|---|
| Vermelhos da semana | Segunda | 15 min | Coordenação + secretaria | SL-TA-03 |
| Números do mês | Dia 5 | 30 min | Kenedy + coordenação | SL-ES-01 |
| Professores por curso | 2ª quinta do mês | 45 min | Coordenação + professores do curso em foco | SL-TA-04 |
| Revisão de roadmap | Trimestral | 1h | Kenedy + Alf | SL-ES-04 |

---

## 9. Regras de dado e armadilhas (ler antes de calcular)

### 9.1 Emusys desde jul/2025
- Quem já era aluno antes entra com a **data da carga** e aparece com "0,4 mês de casa" ao sair. Isso **puxa a retenção pra baixo** (o Kenedy percebeu sozinho em 18/11).
- **Regra:** coortes de retenção só com matrículas **criadas a partir de 01/08/2025**. Indicadores que misturam a base antiga devem dizer isso na tela.
- ❓ DECIDIR: importar a data de entrada real dos alunos antigos (planilha do Kenedy/sistema anterior) para corrigir a permanência.

### 9.2 Outras
- Receita Emusys ≈ R$ 8 mil/mês abaixo da planilha (FIN-05): investigar Desenho/Teatro e recebimento fora do Emusys (dinheiro em espécie, ~R$ 3–4 mil/mês segundo o Kenedy em 04/11).
- Faturas proporcionais (R$ 62,50/R$ 125) são proporcional de aulas, não erro (análise de 04/11).
- Experimental: duas definições (funil × health score) — unificar antes de ligar o pilar conversão.
- Matrícula = vínculo; aluno = pessoa. Não misturar (o painel já separa).

---

## 10. Financeiro (complementos)

| ID | Item | Prio |
|---|---|---|
| FIN-01 | **Caixa do dia (Inter)**: saldo de abertura e fechamento, entradas e saídas, alerta de divergência com o Emusys (modelo da Maria da LA) | **P0** |
| FIN-02 | **Recebido × previsto do mês em tempo real** | **P0** |
| FIN-03 | **Resultado por unidade** com rateio dos custos gerais (decidido em 05/11) — ❓ DECIDIR regra de rateio (proporcional à receita é a proposta) | P1 |
| FIN-04 | **Margem com aluguel** como régua das unidades (05/11) | P1 |
| FIN-05 | Conciliação Emusys × planilha × banco: explicar os R$ 8 mil | P1 |
| FIN-06 | **Pró-labore, distribuição e salário de professor do sócio** separados (ALI-13) | P1 |
| FIN-07 | **Caixa do passaporte**: quanto entrou e pra onde vai (comissão, marketing) | P2 |
| FIN-08 | **Eventos e bar** com resultado próprio (ALI-14) | P2 |

---

## 11. Telas para a equipe (papéis que hoje veem "em breve")

| ID | Papel | O que vê | Prio |
|---|---|---|---|
| EQ-01 | **Secretaria** | Pendências do dia: chamada, contratos, saídas sem motivo, aniversariantes, contas, alunos com falta | P1 |
| EQ-02 | **Comercial** | Leads do dia, experimentais, conversão dela, indicações | P1 |
| EQ-03 | **Coordenação** | UTI do aluno, planos de ação pedagógicos, PDIs | P1 |

---

## 12. Segurança

| ID | Item | Prio |
|---|---|---|
| SEG-01 | Apagar `private.hs_antes_recalculo_20260928` (backup de 28/09) ou ligar RLS | **P0** |
| SEG-02 | Credenciais que circularam em texto no WhatsApp (Gmail, root da VPS): trocar; VPS só com chave SSH | **P0** |
| SEG-03 | Papel `agent` só leitura pro Slash, com RLS; sem service_role na VPS do agente | **P0** |
| SEG-04 | Dados de alunos (menores) nunca em logs nem mensagens de grupo amplo; Slash manda nome + curso, sem telefone | **P0** |

---

## 13. Fases de entrega

### Fase 1 — Dezembro (P0): "o Slash acorda e a casa ganha 3º andar"
1. SEG-01..04
2. Slash no ar: SL-00, SL-TA-01, SL-TA-06, SL-OP-01, 03, 05, 06, 07, 08, SL-ES-01
3. ALI-01, ALI-02, ALI-03, ALI-10 (Inter), ALI-09 (Meta, começo)
4. AND1-01, AND1-02, AND1-03, AND1-07, AND1-12, AND1-13
5. AND2-01, AND2-02, AND2-05
6. **Planos de ação**: AND3-01..04, VOL-01, SL-ES-02, SL-ES-03, com o **plano piloto do canto** cadastrado
7. FIN-01, FIN-02

**Aceite da fase 1:** o Kenedy recebe o bom-dia e o relatório do dia 5 sem pedir; abre o painel e vê o plano do canto com o roadmap; a secretaria recebe os lembretes; chamada > 90%; saídas com motivo > 90%.

### Fase 2 — Jan/Fev (P1)
ALI-04, 05, 07, 08, 11, 12, 13 · AND1-04, 05, 06, 09, 11 · SIN-02..05 · semáforo do aluno · AND2-03, 04 · AND3-05, 06 · VOL-02 · SL-OP-02, 04, 09 · SL-TA-02, 04, 05 · SL-ES-04, 05 · FIN-03..06 · EQ-01..03

### Fase 3 — Depois do planejamento estratégico (P2)
ALI-06, 14, 15 · AND1-08, 10 · SIN-06 · SL-OP-10 · SL-ES-06 · FIN-07, 08 · health score do aluno v2

---

## 14. Decisões em aberto (❓)

| # | Decisão | Quem |
|---|---|---|
| 1 | Provedor/chave do modelo do Slash (conta GPT do Kenedy?) | Alf + Kenedy |
| 2 | Pesos do health score do professor com nº de alunos | Alf |
| 3 | Semáforo do aluno: modelo simples (5.3) agora ou v2 da LA | Alf |
| 4 | Corrigir data de entrada dos alunos pré-Emusys | Alf + Kenedy |
| 5 | Regra de rateio de custos entre unidades | Alf |
| 6 | Meta e prazo oficiais (650 até quando?) — sai do planejamento estratégico | Kenedy |
| 7 | Checkpoints do plano piloto do canto | Kenedy (com a esposa) |
| 8 | Telegram × WhatsApp pro canal pessoal do Kenedy | Alf |
| 9 | Número do Slash = número de comunicados? (ata 18/11: números separados) | Confirmado: separados |

---

## 15. O que mostrar ao Kenedy primeiro (ordem de impacto)

1. **Bom dia do Slash** com caixa e alunos em risco — resolve "sou avacalhado com o financeiro".
2. **Plano do canto no roadmap** — resolve "não sei acompanhar".
3. **Grupo × individual por unidade** — o pedido explícito dele.
4. **Retenção por faixa etária** — confirma o achado dele dos adultos 30+.
5. **Relatório do dia 5** no formato da LA — ele já viu e quer.

# Mapa dos quartos — o que o Slash pode fazer no sistema do Kenedy

**Data:** 2026-11-25 · **Etapa 0** do Playbook Hermes v1
**Sistema:** Painel de Gestão Kenedy Neves Estúdio (`origin/main` `bde58ce`)
**Banco:** Supabase `eyfokkgeptkrakakedrm` · **ERP:** Emusys (`escola_id` 1751)

Este arquivo lista a casa. Cada tela do painel é um quarto. A chave do quarto é a ferramenta que o Slash vai ganhar (RPC com crachá, Etapas 4 a 6). O Slash **não** ganha a casa inteira no primeiro dia. O que existe hoje está descrito em [HANDOFF.md](HANDOFF.md).

## Como ler

| Palavra | O que é |
|---|---|
| Quarto | Uma tela do painel (rota) ou uma rotina de fundo |
| Chave | Ferramenta do Slash (RPC específica), com crachá próprio |
| Utensílio | Ação que o sistema já faz hoje |
| Porta | RPC, tabela ou edge function por onde a ação entra no banco |

Quem entra hoje, pelo login humano: **admin** (Kenedy) vê tudo. **coordination** vê tudo menos Financeiro e Usuários. **teacher** vê só o recorte do próprio professor. **secretary** e **commercial** existem no enum e **não têm tela nem política em nenhuma tabela**. Só 1 usuário ativo: o admin.

## 1. Quem consome cada tabela

"Direto" = `supabase.from(...)` no front (`src/`). "RPC" = consumida por função chamada pelo front. "Rotina" = só cron/edge/gatilho. Levantado por busca em `src/` de `origin/main`; ausência de consumo no front não prova que a tabela seja inútil.

| Tabela / view | Linhas | RLS | Quem lê | Quem escreve | Consumidor no painel |
|---|---|---|---|---|---|
| `alunos` 🔒PII | 767 | sim | admin, coord | sync/processar | RPC (`alunos_lista`, `aluno_ficha`, `alunos_em_risco`) |
| `matriculas` | 866 | sim | admin, coord | sync, processar, gatilho | RPC (painel, risco, carteira) |
| `matricula_trancamentos` | 0 | sim | admin, coord | `private.registrar_trancamento` | RPC (risco) |
| `matricula_trancamentos_falhas` | n/d | sim | admin, coord | gatilhos | rotina (fila de falhas) |
| `aulas` | 37.204 | sim | admin, coord, teacher (as suas) | `sync-aulas` | RPC (risco, funil, turmas) |
| `aula_alunos` (presença) 🔒 | 42.006 | sim | admin, coord, teacher (as suas) | `sync-aulas` | RPC (risco: faltas) |
| `cursos` | 18 | sim | admin, coord, teacher | sync | RPC / filtros |
| `professores` | 29 | sim | admin, coord, teacher (o próprio) | sync | direto (`professores`, `usuarios`) |
| `leads` 🔒PII | 1.572 | sim | admin, coord | processar, `sync-leads` | RPC (`funil_*`) |
| `lead_eventos` | ~213 | sim | admin, coord | processar | RPC (funil) |
| `faturas` 🔒 | 12.643 | sim | admin, coord | `sync-faturas` | RPC (MRR, inadimplência) |
| `financeiro_lancamentos` / `plano_contas` / `contas` / `folha_professores` / `grupos_mapa` 🔒 | 8.209 / 158 / 3 / 493 / n/d | sim | **só admin** | `sync-financeiro` | RPC (`financeiro_*`), tela `/financeiro` |
| `professor_health_scores` | ~593 | sim | admin, coord, teacher (o seu) | `calcular_health_score_professores` | direto (`professores`) |
| `professor_passagens` | n/d | sim | admin, coord | rotina | RPC |
| `alertas` | 6 (2 abertos) | sim | admin, coord | `calcular_alertas` | direto (`painel`) |
| `metas` | 1 | sim | admin, coord | admin (UPDATE) | RPC (`painel_geral`) |
| `config` | 13 chaves | sim | admin, coord | só migration/service | direto (`professores`) |
| `pdis` / `pdi_acoes` / `pdi_sugestoes_ia` | 1 / n/d / n/d | sim | admin, coord | admin, coord (RPC `pdi_*`) | direto (`pdis`) + RPC |
| `professor_avaliacoes` | n/d | sim | admin, coord | admin, coord | RPC |
| `user_profiles` | 1 | sim | próprio; admin todos | admin | direto (`auth`) |
| `usuarios_auditoria` | n/d | sim | só admin | `admin-usuarios` | rotina |
| `sync_runs` | 1.068 | sim | admin, coord | carimbo das rotinas | rotina (vigia, alertas) |
| `webhook_events` | 394 | **sim, 0 políticas** | ninguém (só service) | `emusys-webhook` | rotina |
| Views `v_*` (10) | — | invoker | admin, coord (via RLS das tabelas) | — | direto: `v_movimento_mensal`, `v_sazonalidade` (painel); `v_professor_serie_mensal`, `v_rentabilidade_turma_individual` (professores) |

**Armadilhas já vistas aqui:** (1) `ausente` em `aula_alunos` é default do Emusys, não falta confirmada; (2) `secretary` e `commercial` não têm política, então qualquer ferramenta "da secretaria" tem de ser nova, não reaproveitada; (3) não foi encontrada tabela legada de agente/equipe a aposentar neste banco (29 tabelas listadas).

## 2. Quartos (telas)

### 2.1 Painel geral — `/painel` (admin, coord)

Alunos ativos/trancados, entradas × saídas, churn, permanência, MRR, ticket, meta de alunos, alertas e sazonalidade.
- Portas: `painel_geral(p_mes)`, `painel_periodo(p_inicio,p_fim)`, `alertas`, `v_movimento_mensal`, `v_sazonalidade`.
- Chave natural do Slash: "como está o estúdio hoje / neste mês". **Leitura, 🟢.**

### 2.2 Alunos e risco — `/alunos`, `/alunos/:id` (admin, coord)

Lista com situação, sinais de risco (aviso prévio, trancado, inadimplente, faltas seguidas, sem aula recente, professor com evasão alta, início de jornada), ficha.
- Portas: `alunos_lista`, `aluno_ficha`, `alunos_em_risco`, `alunos_em_risco_resumo`.
- Chaves: "quem está em risco", "ficha do aluno X". **Leitura, 🟢 (dado de aluno é PII: escopo e redação na Etapa 4).** Base das rotinas "alunos com 2 faltas" e "sem presença ontem".

### 2.3 Professores e PDI — `/professores`, `/professores/:id` (admin, coord; teacher vê o seu)

Health score, ranking, carteira, turma × individual, premiação, PDI (diagnóstico, rascunho, publicação).
- Portas: `carteira_professores`, `carteira_alunos_professor`, `health_score_professores`, `pdi_candidatos`, `pdi_diagnostico`, `pdi_criar`, `pdi_publicar`, `pdi_salvar_rascunho`, `pdi_do_professor`, `professor_health_scores`, `v_professor_serie_mensal`, `v_rentabilidade_turma_individual`, `pdis`; edge `gerar-plano-pdi`.
- **Escrita já existente** (`pdi_*`): 🟡 para o Slash (conteúdo é decisão de coordenação).

### 2.4 Funil comercial — `/funil` (admin, coord)

Leads novos, experimentais agendadas/realizadas/faltas, matrículas de lead, perdas, conversões, próximas experimentais.
- Portas: `funil_comercial`, `funil_comercial_mensal`, `funil_leads` (sem telefone/e-mail por contrato), `funil_experimentais`, `funil_experimentais_proximas`.
- Leitura 🟢. A fila de espera de conversa/SDR **não está aqui** (ver §4).

### 2.5 Financeiro — `/financeiro` (**só admin**)

Receita mensal, folha, custos, resumo anual, indicadores.
- Portas: `financeiro_receita_mensal`, `financeiro_folha_mensal`, `financeiro_folha_professores`, `financeiro_resumo_ano`, `financeiro_custos` (sem consumo localizado no front).
- Leitura 🟠: só para o Kenedy, nunca no grupo; qualquer movimentação de dinheiro 🔴. Absoluto do Slash: nunca mexe em dinheiro sem confirmação (Alf, 25/11).

### 2.6 Usuários — `/usuarios` (**só admin**) e Minha conta — `/conta` (todos)

- Portas: `admin_usuarios`, `admin_salvar_usuario`, edge `admin-usuarios`, `atualizar_meu_perfil`, `user_profiles`, `usuarios_auditoria`.
- Slash **não entra** (🔴): conceder acesso é decisão humana.

### 2.7 Agente IA — `/agente` (admin, coord)

Placeholder "em desenvolvimento" que depende de chave de IA e Drive. O Slash substitui essa promessa; o gancho de tela (copiloto, Etapa 10) nasce aqui.

## 3. Rotinas de fundo (quartos sem porta)

| Rotina | Dono | O que o Slash pode usar |
|---|---|---|
| Webhook Emusys → `webhook_events` → `processar-emusys` | edge + gatilho | sinal em tempo real (matrícula, lead, aula cancelada) |
| 24 crons de sync (aulas, matrículas, leads, faturas, financeiro) | pg_cron | frescor do espelho; **o Slash deve ler `sync_runs` antes de afirmar um número** |
| `calcular-alertas` 06:00 BRT | cron | `alertas` abertos |
| `health-score-professores` 06:30 BRT | cron | score |
| `vigia-rotinas` 07:00 BRT | cron | saúde do espelho |

## 4. Portas que o Slash vai precisar

Legenda de gate (Playbook, `PERMISSOES.md`): 🟢 sozinho · 🟡 só com "pode" · 🟠 prepara e passa · 🔴 nunca. **Classificação proposta; quem aprova é o Alf/Kenedy na Etapa 1.**

### 4.1 Leitura

| Necessidade (da visão do Alf, 25/11) | Já existe | Falta criar |
|---|---|---|
| Visão geral do estúdio (Painel) | `painel_geral`, `painel_periodo`, `alertas` | crachá/RPC de leitura próprio do Slash (hoje só admin/coord autenticados ou service role) |
| Alunos em risco, faltas, 2 faltas seguidas, inadimplentes, perto da renovação | `alunos_em_risco`, `alunos_em_risco_resumo`, `alunos_lista`, `aluno_ficha`, `matriculas.inadimplente`, `aviso_previo_*` | "renovação próxima" não existe (não há coluna de fim de contrato mapeada; conferir `matriculas`/Emusys); lista de "sem presença ontem" com números |
| Sinais de professor | `health_score_professores`, `carteira_*` | — |
| Funil, conversão, experimentais da semana | `funil_*` | — |
| Financeiro (só Kenedy) | `financeiro_*` | versão por escopo/pessoa; hoje admin vê tudo |
| Frescor e saúde do dado | `sync_runs`, `vigiar_rotinas` | RPC de "carimbo de frescor" curta para o Slash anexar a cada resposta |
| Relógio | RPCs já recebem `p_hoje` | wrapper `_hoje` no fuso BRT (Playbook, Etapa 4) |
| Fila de atendimento / SDR (cliente esperando) | **nada** (conversa não está no banco) | fonte de conversas (ainda indefinida) + tabela/RPC |
| Conversas da SDR para análise | **nada** | ingestão (sem Mila/pré-atendimento, só leitura/raspagem) |
| Agenda do Kenedy, compromissos, contas pessoais | **nada** neste banco | fora do sistema (TickTick/Calendar), decidir na Etapa 1 |

### 4.2 Escrita

| Ação | Existe hoje? | O que falta | Gate proposto |
|---|---|---|---|
| **Dar/ajustar presença de aluno** | **Não.** `aula_alunos.presenca` só é gravada pelo `sync-aulas-emusys` a partir do Emusys; o Emusys não tem endpoint documentado de lançar chamada (só `POST /aulas/cancelar`, `PATCH /aulas/reagendar`, CRM) e o sync sobrescreve qualquer ajuste local na noite seguinte | decisão: (a) confirmar com o Emusys se há API de chamada; (b) se não houver, o Slash cobra o professor/secretaria e registra em tabela própria `slash_*`, sem tocar no espelho; (c) criar RPC com carimbo de quem pediu | 🟡 (🟠 se virar registro paralelo) |
| Cancelar/reagendar aula | API Emusys existe (`/aulas/cancelar`, `/aulas/reagendar`); nenhuma RPC/edge no painel usa | edge própria do Slash, escopo mínimo, log | 🟡, impacto no aluno: 🟠 |
| Lead/CRM (anotação, atualizar lead, agendar experimental) | API Emusys existe (`/crm/*`); `sync_leads_aplicar` é só espelho | edge própria; Slash **não fala com aluno/família**, então só anotação interna | 🟡 |
| Lembrar professor / avisar grupo do administrativo | **Nada.** `professores` não tem telefone nem canal | tabela de contatos da equipe (fonte autorizada pelo Kenedy), mapeamento de grupos WhatsApp, ferramenta de envio com carimbo | 🟡 para a equipe; 🔴 para pessoas fora da equipe |
| Plano de ação (Fase 1 da spec) | Não há tabelas | `planos_acao` etc. (modelo na spec §7) via migration | 🟡 |
| PDI (rascunho, publicar) | `pdi_*` existem | uso do Slash só com "pode" do Kenedy | 🟡 |
| Pedido para a equipe (do Playbook) | **Nada** | tabela + ferramenta (Etapa 6) | 🟢 |
| Registro das ações do Slash (auditoria) | só `usuarios_auditoria` (gestão de usuários) | `slash_acoes` (quem pediu, o quê, resultado, sem PII bruta) | obrigatório antes de qualquer escrita |
| Mexer em dinheiro, matrícula, desconto, cobrança | existe só no Emusys | — | 🔴 |
| Usuários, permissões, credenciais, banco | `admin_*` | — | 🔴 |

### 4.3 Identidade e crachá (Etapas 3 a 5)

| Item | Estado | Falta |
|---|---|---|
| Papel do Slash no banco | Não existe. `app_role` não tem `agent`; todas as RPCs de leitura dependem de `auth.uid()` admin/coord **ou** de uma role com `BYPASSRLS` (`private.pode_ler_painel`) | role/crachá dedicado por finalidade (leitura, escrita, auditoria), sem `service_role` dentro do Hermes; RPCs SECURITY DEFINER com escopo por pessoa |
| Quem está falando (Kenedy, equipe, professor) | `user_profiles` tem 1 usuário (admin), sem telefone mapeado para o canal | carimbo HMAC do remetente + tabela de identidades (WhatsApp ↔ pessoa/papel); a equipe ainda é desconhecida (pendência do Alf: questionário na reunião de 25/11) |
| Segredo de webhook/chave Emusys | no cofre | nunca no Hermes; edge usa env |

### 4.4 Servidor e canal

| Item | Estado | Falta |
|---|---|---|
| Runtime Hermes | **não instalado** (sem node/npm; `uv` e `python3.12` presentes) | usuário `slash` já existe; criar `hermes-gateway-slash`, `SOUL.md` em `~/.hermes/`, `AGENTS.md` no CWD |
| WhatsApp | número ativado 24/11; UAZAPI não ligado à VPS | bridge/webhook, instância, número fixo, modo sombra primeiro |
| Segurança do host | só porta 22; `ufw` inativo; root por SSH; senha possivelmente aceita | firewall, desligar login root/senha, fail2ban (com ok do Alf) |
| Backup/saúde | nenhum | rotina e placar (Etapa 12) |

## 5. Quem entra em cada parte (proposta)

| Quarto | Slash lê | Slash escreve | Humano com o "pode" |
|---|---|---|---|
| Painel, Alunos/risco, Funil, Professores | sim (🟢) | não | — |
| Financeiro | sim, só para o Kenedy | nunca sem confirmação | Kenedy |
| PDI e plano de ação | sim | só com "pode" | Kenedy / coordenação |
| Presença, cancelar/reagendar | sim | depende da decisão do §4.2 | Kenedy / secretaria |
| Usuários, credenciais, banco, Vercel | não | não | Alf / Kenedy |

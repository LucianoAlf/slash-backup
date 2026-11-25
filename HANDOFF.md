# Handoff — Alfredo assume o Slash (Hermes)

**Data:** 2026-11-25 · **Etapa:** 0 do Playbook Hermes v1 ("Mapa da casa")
**Para:** Alfredo · **De:** Alf (via worker de auditoria)
**Frente:** agente Slash, braço direito do Kenedy (Kenedy Neves Estúdio)
**Natureza:** auditoria somente leitura. Nada foi alterado em banco, repo, VPS ou Emusys.

Não tem senha, token, service role nem segredo de webhook neste arquivo. Credenciais ficam no cofre.
Quem entra em cada parte: [MAPA-QUARTOS.md](MAPA-QUARTOS.md). Produto/visão: [docs/ESPECIFICACAO-PAINEL-SLASH-v1.md](docs/ESPECIFICACAO-PAINEL-SLASH-v1.md).

## Como foi conferido

| Fonte | Como | Estado |
|---|---|---|
| Repo do painel | `git fetch` + leitura de `origin/main` (HEAD `bde58ce`, 475 arquivos). Clone local estava 1 commit atrás (só `AGENTS.md`); não foi tocado | ok |
| Banco `eyfokkgeptkrakakedrm` | Management API `database/query/read-only`, token carregado em processo no PC do Alf. Só catálogo (`pg_class`, `pg_proc`, `pg_policies`, `pg_trigger`, `cron.job`, `information_schema`) e contagens agregadas. Nenhuma linha de aluno, lead ou fatura lida | ok |
| Edge functions | `GET /v1/projects/{ref}/functions` | ok |
| VPS | `tools/kenedy_ssh.sh`, só `uname`, `df`, `free`, `ls`, `systemctl`, `which`, `ss` | ok |
| Emusys | só a skill `emusys-api` e a documentação do repo; API não chamada | não testado ao vivo |

Cada afirmação abaixo vem do banco vivo (B), do repo (R), da VPS (V) ou da skill/doc (D). Onde só há doc, está dito.

## 1. As casas

| Casa | O que é | Onde |
|---|---|---|
| Sistema | Painel de Gestão do Kenedy Neves Estúdio: React 19 + Vite + TypeScript, React Router 7, TanStack Query, `supabase-js` | Repo `kenedynevesestudio/Painel-de-Gestao-Kenedy-Neves-Estudio` (conta pessoal do Kenedy; clone do Alfredo via alias SSH da LucianoAlf). Deploy: Vercel, projeto `painel-kenedy-neves-estudio` |
| Banco | Um projeto Supabase: `eyfokkgeptkrakakedrm`. Postgres + Auth + pg_cron + pg_net + Vault | Não é LA Report, Super Folha nem outro projeto |
| ERP da escola | Emusys, `escola_id = 1751`. Fonte de verdade de aluno, matrícula, aula, lead, fatura | API REST com header `token` |
| Agente | Slash. Repo provisório `LucianoAlf/slash-backup` (privado; transferir ao Kenedy quando ele quiser) | Este repo |
| VPS | `srv2174707`, Ubuntu 24.04.5, 2 vCPU, 7,9 GB RAM, 95 GB livres. IP fora do repo | Cofre, item `VPS Kenedy`; helper `tools/kenedy_ssh.sh` |

O painel **não digita nada**: todo dado de aluno/matrícula/aula vem do Emusys e o banco é um espelho com cálculos. Os cálculos moram no banco (RPCs), nunca na tela, para o futuro agente ler os mesmos números (R: `docs/modulos/README.md`).

## 2. Banco (B)

### 2.1 Tabelas e views (schema `public`)

**29 tabelas, todas com RLS ligado. 10 views, todas `security_invoker=true`.** Nenhuma tabela sem RLS. Bucket de storage: 0. Usuários no Auth: 1.

Grupos (linhas = contagem exata, ou estimativa do planner quando marcada com `~`):

| Grupo | Tabelas | Linhas |
|---|---|---|
| Espelho Emusys · pessoas | `alunos` (767) · `leads` (1.572) · `lead_eventos` (213~) · `professores` (29) · `cursos` (18) | |
| Espelho Emusys · contratos | `matriculas` (866: 463 ativas, 403 inativas) · `matricula_trancamentos` (0) · `matricula_trancamentos_falhas` | |
| Espelho Emusys · agenda | `aulas` (37.204; 2025-06-12 a 2026-12-23) · `aula_alunos` (42.006) | |
| Espelho Emusys · dinheiro | `faturas` (12.643) · `financeiro_lancamentos` (8.209) · `financeiro_plano_contas` (158) · `financeiro_contas` (3) · `financeiro_folha_professores` (493) · `financeiro_grupos_mapa` | |
| Cálculo | `professor_health_scores` (593~) · `professor_passagens` · `alertas` (6; 2 abertos) | |
| Gestão | `metas` (1) · `config` (13 chaves) · `pdis` (1) · `pdi_acoes` · `pdi_sugestoes_ia` · `professor_avaliacoes` | |
| Plataforma | `user_profiles` (1, papel admin) · `usuarios_auditoria` · `sync_runs` (1.068) · `webhook_events` (394) | |

Views: `v_alunos_em_risco`, `v_alunos_lista`, `v_carteira_professores`, `v_funil_experimentais_proximas`, `v_movimento_mensal`, `v_painel_geral`, `v_professor_serie_mensal`, `v_rentabilidade_turma_individual`, `v_sazonalidade`, `v_turmas`.

Colunas relevantes para o Slash (só nomes; nenhum valor lido):
- `alunos`: `emusys_id, nome, data_nascimento, telefone, email, responsavel_nome, responsavel_telefone, lead_emusys_id` — **PII**.
- `leads`: `nome, telefone, email, curso_interesse, origem, etapa, etapa_atualizada_em, motivo/arquivamento…` — **PII**.
- `professores`: só `emusys_id, nome, ativo` + timestamps. **Sem telefone nem canal de contato.**
- `aulas`: `emusys_id, data_hora_inicio/fim, tipo, categoria, curso_id, professor_id, sala_nome, turma_nome, cancelada, reagendada`.
- `aula_alunos`: `aula_id, aluno_chave, aluno_id, lead_id, presenca`.
- `matriculas`: `status, data_matricula, data_saida, motivo_saida, valor_mensalidade, bolsa, inadimplente, trancamento_*, aviso_previo_*, curso_id, professor_id, aluno_id`.
- `alertas`: `tipo, severidade, titulo, detalhe, entidade, chave_dedup, run_id, resolvido_em`.

**Presença (B):** `aula_alunos.presenca` — `presente` 16.278 · `ausente` 23.568 · `NULL` 2.160 (aula ainda não terminada). `ausente` é o default da API do Emusys até a chamada ser lançada; **não equivale a falta confirmada** (R: `sync-aulas-emusys/README.md`, medido pelo time do painel).

### 2.2 RLS e grants

- Papéis do app (`app_role`): `admin`, `coordination`, `secretary`, `commercial`, `teacher`. Só existe 1 usuário ativo: um `admin`.
- As 36 políticas usam `private.has_role(...)` (SECURITY DEFINER, lê `user_profiles` por `auth.uid()` e `is_active`).
- **`admin` + `coordination`** leem tudo, exceto financeiro; **`admin`** sozinho lê as 5 tabelas `financeiro_*`, `usuarios_auditoria` e gerencia `user_profiles`; **`teacher`** lê só o próprio recorte (aulas, aula_alunos, professores, health score) e `cursos`; **`secretary` e `commercial` não têm política em nenhuma tabela** (veem nada; coincide com o doc "Telas para secretaria e comercial não existem").
- Escrita por política: `metas` (UPDATE admin), `pdis`/`pdi_acoes`/`professor_avaliacoes` (ALL admin+coordenação), `pdi_sugestoes_ia` (INSERT admin+coordenação com `criado_por` = o próprio), `user_profiles` (admin). Mais: gatilhos `pdis_trava` e `pdi_acoes_trava`.
- **`webhook_events`: RLS ligado e 0 políticas.** Fechada para `anon`/`authenticated`; só service role (edge functions) acessa.
- `anon` não tem SELECT em nenhuma tabela nem view e **0 funções públicas executáveis por `anon` ou `PUBLIC`**. `authenticated` tem SELECT nas 28 tabelas (o filtro é a política) e nas 10 views.
- Várias RPCs são SECURITY INVOKER: respeitam a RLS do chamador. `private.pode_ler_painel()` libera admin/coordenação **ou qualquer role Postgres com `BYPASSRLS`** (ou seja, a service role lê tudo pelas RPCs).

### 2.3 Funções

- `public`: **45** (43 em `private`). Todas com `search_path=""`.
- **SECURITY DEFINER chamáveis por `authenticated`:** `admin_salvar_usuario`, `admin_usuarios`, `atualizar_meu_perfil`, `eventos_matricula`, `matriculas_do_professor`, `pdi_do_professor`.
- **Só `service_role`:** `calcular_alertas`, `calcular_health_score_professores`, `carimbo_iniciar`, `carimbo_finalizar`, `emusys_reivindicar_evento`, `reprocessar_eventos_emusys`, `sync_leads_aplicar`, `vigiar_rotinas`.
- **Leitura (INVOKER, `authenticated` + `service_role`), com `p_hoje` explícito na maioria:** `painel_geral`, `painel_periodo`, `alunos_lista`, `aluno_ficha`, `alunos_em_risco`, `alunos_em_risco_resumo`, `carteira_professores`, `carteira_alunos_professor`, `health_score_professores`, `funil_comercial`, `funil_comercial_mensal`, `funil_leads`, `funil_experimentais`, `funil_experimentais_proximas`, `movimento_mensal`, `rentabilidade_turma_individual`, `turmas_periodo`, `financeiro_receita_mensal`, `financeiro_folha_mensal`, `financeiro_folha_professores`, `financeiro_custos`, `financeiro_resumo_ano`, `pdi_candidatos`, `pdi_diagnostico`.
- **Escrita de produto (INVOKER):** `pdi_criar`, `pdi_publicar`, `pdi_salvar_rascunho`.
- Gatilho/auxiliares: `fn_disparar_processar_emusys`, `set_atualizado_em`, `set_updated_at`, `hook_bloquear_email_auth` (hook de Auth: bloqueia cadastro por e-mail).
- Versionamento: **89 migrations no banco = 89 arquivos em `supabase/migrations/`; última `20261106190648`**. Zero divergência (B×R).

### 2.4 Crons (pg_cron, UTC; BRT = UTC−3) — 24 jobs, todos ativos

| Job | UTC | BRT | Faz |
|---|---|---|---|
| `emusys-aulas-passado` | 00:00 | 21:00 | sync de aulas/presença (janela passada) |
| `emusys-aulas-futuro` | 00:10 | 21:10 | sync de aulas (janela futura) |
| `emusys-matriculas-diaria` | 08:30 | 05:30 | varredura completa de matrículas |
| `emusys-leads-diaria` | 08:45 | 05:45 | sync de leads |
| `calcular-alertas` | 09:00 | 06:00 | gera `alertas` |
| `emusys-faturas-recente` | 09:10 | 06:10 | faturas recentes |
| `health-score-professores` | 09:30 | 06:30 | health score |
| `emusys-financeiro-recente` | 09:40 | 06:40 | financeiro recente |
| `vigia-rotinas` | 10:00 | 07:00 | confere se cada rotina rodou |
| `emusys-faturas-completa-1..5` | dom 06:00–06:24 | dom 03:00 | faturas completas (5 pedaços) |
| `emusys-financeiro-completa-1..10` | dom 06:30–07:24 | dom 03:30 | financeiro completo (10 pedaços) |

Últimos 7 dias em `sync_runs`: todas as rotinas com `status=ok` (`processar-emusys` 20×, `sync-aulas` 14×, `sync-financeiro` 17×, `sync-faturas` 12×, demais 7×). Última execução de `processar-emusys` em 25/11 (UTC 18:33).

### 2.5 Gatilhos

`trg_processar_emusys` (AFTER INSERT em `webhook_events` → pg_net → edge `processar-emusys`, bearer no Vault `service_role_bearer`), `webhook_events_trancamento`, `matriculas_trancamento_sync`, `pdis_trava`, `pdi_acoes_trava`, e 19 gatilhos `*_set_atualizado_em`/`updated_at`.

### 2.6 Extensões e Vault

`pg_cron 1.6.4`, `pg_net 0.20.4`, `supabase_vault 0.3.1`, `pgcrypto`, `uuid-ossp`, `pg_stat_statements`. Vault: 1 segredo (nome `service_role_bearer`; valor não lido).

## 3. Edge functions publicadas (9, todas ACTIVE) × repo (9 pastas) (B×R)

| Função | JWT | Versão | Papel |
|---|---|---|---|
| `emusys-webhook` | **não** (segredo compartilhado em `?secret=` ou `x-emusys-secret`; 401 se errado) | 2 | grava o payload bruto em `webhook_events` (idempotência por SHA-256; 500 se falha) |
| `processar-emusys` | sim | 12 | processa os eventos do webhook (lead, matrícula, aula experimental, aviso prévio, trancamento, exclusão) |
| `sync-matriculas-emusys` | sim | 6 | pull `/matriculas` |
| `sync-aulas-emusys` | sim | 7 | pull `/aulas` dia a dia + presença + etapa do lead |
| `sync-leads-emusys` | sim | 1 | pull de leads |
| `sync-faturas-emusys` | sim | 2 | pull `/faturas` |
| `sync-financeiro-emusys` | sim | 1 | pull financeiro (lançamentos, plano de contas, folha) |
| `gerar-plano-pdi` | sim | 1 | sugestão de plano de PDI por IA (doc: desligada por falta de chave; secrets não verificados) |
| `admin-usuarios` | sim | 1 | criar/editar usuário do painel (Auth + `user_profiles` + auditoria) |

## 4. Emusys (D + B)

- Webhook "Kenedy Report" ativo desde 24/09/2026, 17 eventos cadastrados (doc). Recebidos até hoje (B, `webhook_events`, 394, **todos `processed`**): `matricula_alterada` 113 · `matricula_nova` 76 · `lead_editado` 71 · `matricula_finalizacao` 49 · `lead_criado` 42 · `aula_experimental_criada` 18 · `matricula_renovacao` 14 · `aula_cancelada` 7 · `lead_arquivado` 2 · `aula_experimental_reagendada` 1 · `contrato_excluido` 1. **Nunca chegaram:** trancamento, aviso prévio (3 tipos), `matricula_excluida`, `aula_experimental_cancelada`.
- Pull diário: matrículas, leads, aulas, faturas, financeiro (cron acima).
- Endpoints da API que o Slash poderia chamar (D, skill `emusys-api`): **escrita** só `POST /aulas/cancelar`, `PATCH /aulas/reagendar` e o CRM (`/crm/leads`, anotações, `/crm/aula_experimental`). **Não há endpoint documentado para lançar presença/chamada.** A chamada é lançada pelo professor dentro do Emusys.
- Chave de API válida no cofre (`GET /v1/cursos` = 200, 25/11, memória do projeto); header em minúsculo `token`.

## 5. O painel (R, `origin/main` `bde58ce`)

Rotas: `/painel`, `/professores`, `/professores/:id`, `/alunos`, `/alunos/:id`, `/funil`, `/agente` (em breve), `/financeiro` (admin), `/usuarios` (admin), `/conta`, `/em-breve`, `/login`, `/definir-senha`. Menu e guarda por papel em `src/app/routes.tsx` e `menu.tsx`. Detalhe de quem consome o quê no [MAPA-QUARTOS.md](MAPA-QUARTOS.md).

Regras do repo que o Slash herda (R, `AGENTS.md`/`CLAUDE.md`): banco só muda por migration versionada; nenhuma credencial no Git; nenhuma RPC/policy sem autenticação e RLS; `supabase/tests/*.sql` são destrutivos, nunca em produção. Testes SQL: 17 arquivos.

## 6. VPS e canais (V)

| Item | Estado em 25/11/2026 |
|---|---|
| SO | Ubuntu 24.04.5 LTS, kernel 6.8.0-147, UTC |
| Recursos | 2 vCPU, 7,9 GB RAM (7,4 GB disponíveis), 95 GB livres de 96 (2%) |
| Serviços ativos | cron, ssh, rsyslog, systemd-*, unattended-upgrades, qemu-guest-agent, `monarx-agent` (antimalware do provedor) |
| Portas | só 22 (0.0.0.0 e ::). `127.0.0.1:65529` = monarx |
| Firewall | `ufw` instalado, **inativo** |
| SSH | `PermitRootLogin yes`; senha: `50-cloud-init.conf` diz `yes`, `60-cloudimg-settings.conf` diz `no` (o arquivo de ordem menor prevalece, ou seja, senha provavelmente ativa; não testado) |
| Instalado | `python3`, `git`, `curl`, **`uv 0.13.10`** (instalado em 24/11, `/usr/local/bin`) |
| Não instalado | node, npm, docker, pip3, nginx, fail2ban, **Hermes** |
| Usuário Linux | **`slash` (uid 1000) já existe**, home criada em 25/11 18:52 UTC (15:52 BRT) com `~/.hermes/` (1 subpasta). Linger não confirmado. Não foi criado por este trabalho |
| Root | `~/.config` modificado em 25/11 18:52 (idem; origem não investigada) |
| Canais | WhatsApp do Slash ativado em 24/11 (número no cofre/memória, não neste repo). **Nenhum canal está ligado**: sem bridge, sem gateway, sem webhook apontando para a VPS |

**Drift a reconciliar:** a memória de 25/11 13h20 dizia "VPS limpa, sem uv, sem usuário do Slash". Hoje há `uv` (24/11 20:44 UTC) e o usuário `slash`. Alguém preparou a VPS depois do último registro; confirmar com o Alf antes da Etapa 2.

## 7. O que já existia escrito por outro agente e **não** bate

- Spec do Claude Web diz (§3/§8) que o Slash depende de "alicerce" ainda inexistente; isso confere. Já o trecho de "só leitura/SEG-02" foi descartado pelo Alf (CRUD por RPC vale).
- `docs/modulos/README.md` do painel diz alertas às 06:00, health score 06:30 e vigia 07:00 (BRT). O banco confere (09:00/09:30/10:00 UTC).
- O `rules/integracoes.md` do painel diz "15 eventos (17 desde 05/10)". O banco confirma que só chegaram 11 tipos; os demais podem estar cadastrados e sem ocorrência. Conferir no cadastro do Emusys (não feito).

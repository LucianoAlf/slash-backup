# RPCs de leitura do Slash — especificação v1 (16/12/2026)

Autor: Alfredo. Destino: Alf → Claude Code do painel cria a migração → Claude da mentoria revisa → Alfredo liga no Slash.
Banco: Supabase do painel `eyfokkgeptkrakakedrm`. Base: ESPECIFICACAO-PAINEL-SLASH-v1 §8 e §12 (SEG-03/SEG-04).

## Regras para todas

- **Só leitura.** `STABLE`, nenhum INSERT/UPDATE/DELETE, nenhum efeito colateral.
- Prefixo `slash_` em schema próprio exposto só ao papel do Slash (ex.: `slash`), `SECURITY DEFINER` com `search_path` fixo, `REVOKE ALL FROM public, anon, authenticated`, `GRANT EXECUTE` só ao papel `slash_leitor` (SEG-03). Sem `service_role` na VPS do Slash.
- **Mesmo número do painel.** Sempre que já existir RPC do painel, a `slash_` é um invólucro dela, nunca um cálculo novo.
- Matrícula válida = `status='ativa' AND excluida_em IS NULL`. Esquecer `excluida_em` infla outubro/2026 de 27 para 60 (33 matrículas excluídas, todas do Paulo Ricardo).
- Coortes e marcos só com `data_matricula >= 2025-08-01` (§9.1). Antes disso a data é da carga do Emusys.
- Privacidade (SEG-04): devolve nome do aluno, curso, professor e datas. **Nunca** telefone, e-mail, CPF, responsável, endereço ou valor individual.
- Parâmetro `p_hoje date default current_date` (fuso America/Sao_Paulo) em tudo que depende do dia, para teste reproduzível.
- Retorno em linhas planas (`RETURNS TABLE`), sem JSON aninhado, para o Slash formatar.

## Lista

| # | Pergunta do Kenedy | RPC | Campos de saída | Base existente | Prio |
|---|---|---|---|---|---|
| 1 | "Quem chega a 3, 6, 9 e 12 meses nos próximos dias?" | `slash_marcos(p_hoje, p_dias int default 30, p_professor_id bigint default null)` | professor, marco (3/6/9/12), data_marco, aluno, curso, inicio, matricula_id | nova (query validada em 16/12, 74 linhas) | **P0** |
| 2 | "Como foi o mês?" | `slash_resumo_mes(p_mes date)` | alunos, matrículas, 2º curso, bolsistas, extra, trancados, `matriculas_novas` (= `entradas_mes` do painel, campo `nova`), `matriculas_registradas` (todas as acadêmicas válidas com `data_matricula` no mês), saídas, churn %, `pagantes_mes`, `pagantes_que_sairam_no_mes`, receita recorrente, ticket médio, `meta_alunos`, `meta_prazo`, `meta_provisoria` (lidos da tabela de meta, nada fixo) | `painel_geral` | **P0** |
| 3 | "Quem está em risco?" | `slash_alunos_em_risco(p_hoje)` | aluno, curso, professor, sinal, evidência, desde | `alunos_em_risco` (sem campos de contato) | **P0** |
| 4 | "Quem saiu sem motivo?" | `slash_saidas_sem_motivo(p_hoje, p_dias int default 7)` | aluno, curso, professor, data_saida, dias desde a saída | nova (SL-OP-07) | **P0** |
| 5 | "Quem faltou seguido?" | `slash_faltas_consecutivas(p_hoje, p_min int default 2)` | aluno, curso, professor, faltas seguidas, última aula | nova (SL-OP-08). Ressalva: no espelho falta e chamada não lançada são iguais; marcar `confiavel=false` até resolver | P1 |
| 6 | "Quem fez aniversário hoje?" | `slash_aniversariantes(p_hoje)` | aluno, curso, professor, idade | nova (SL-OP-05); conferir se `alunos` tem data de nascimento | **P0** |
| 7 | "Como estão os professores?" | `slash_professores(p_periodo_tipo, p_referencia)` | professor, health score, posição, alunos na carteira, % da base | `health_score_professores` + `carteira_professores` | P1 |
| 8 | "Como está o funil?" | `slash_funil(p_inicio, p_fim)` | leads, experimentais agendadas, comparecimento, matrículas, conversão | `funil_comercial` | P1 |
| 9 | "Quem tem experimental nos próximos dias?" | `slash_experimentais_proximas(p_dias)` | data, curso, professor, nome do interessado | `funil_experimentais_proximas` | P1 |
| 10 | "As rotinas do painel rodaram?" | `slash_saude_sync()` | rotina, último run, status | `vigiar_rotinas` (só leitura do carimbo) | P1 |

Fora desta v1: financeiro (fica para depois de confirmar que a versão no ar é a do código), contas a pagar (SL-OP-03, depende do Inter), planos de ação (módulo ainda não existe).

## Aceite (o Claude da mentoria confere antes de eu ligar; instalação na VPS só depois deste aceite)

1. `slash_marcos('2026-12-16', 30)` devolve 74 linhas: 26 de 3 meses, 18 de 6, 22 de 9 e 8 de 12. Paulo Ricardo com 9.
2. `slash_resumo_mes('2026-10-01')`: `matriculas_novas = 24` (régua do `painel_geral`) e `matriculas_registradas = 27` (7 do Paulo Ricardo). O Slash fala: "24 matrículas novas, mais 3 de quem já era aluno (27 no total)".
2b. `slash_resumo_mes('2026-11-01')`: alunos 390, `pagantes_mes = 404`, `pagantes_que_sairam_no_mes = 23`.
2c. Meta vem do banco: `meta_alunos`/`meta_prazo`/`meta_provisoria` iguais ao registro de meta vigente no dia (vai mudar em 17/12 para o cenário 2027, prazo 31/12/2027).
3. `slash_resumo_mes('2026-12-01')` bate com a tela /painel do mesmo dia.
4. Nenhuma função devolve coluna de contato: conferir com `pg_get_function_result`.
5. Papel `slash_leitor` não consegue `SELECT` direto em tabela nem chamar RPC de escrita (`pdi_*`, `admin_*`, `sync_*`).
6. Rollback: `DROP SCHEMA slash CASCADE; DROP ROLE slash_leitor;` sem tocar em nada do painel.

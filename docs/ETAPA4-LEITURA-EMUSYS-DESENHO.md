# Etapa 4 — Leitura do Emusys pelo Slash (DESENHO)

> Só desenho. Nada foi instalado, editado ou publicado. Data: 02/12/2026. Aprovação: Alf.
> Fecha a pergunta do Kenedy: "você tem acesso aos dados da minha escola?"
> Modelo: igual aos MCPs `agenda` e `roadmap` (script Python na VPS, rodando como `slash`).

## 1. Ferramentas propostas (todas só leitura, só GET)

Fonte: API Emusys direto (verdade do dia), não o banco espelho (o Emusys regrava `aula_alunos` toda noite).

| Ferramenta | Pergunta do Kenedy | Endpoint | Campos usados | Limites |
|---|---|---|---|---|
| `escola_resumo` | "Como está a escola?" | `/matriculas?status=ativa` (conta) + `/crm/metricas?ano=` | contagem por unidade/curso, funil do mês, taxas de conversão | só números; pagina até acabar (50/página) |
| `aluno_buscar` | "Me fala do aluno X" | `/matriculas?status=todas` filtrando por nome (ou `/pessoas/buscar`) | nome, status, curso, professor, mensalidade, 💲, nº de aulas dadas/restantes | devolve no máx. 5 resultados; pede unidade se houver homônimo |
| `chamada_pendente` | "Quem não lançou chamada hoje/ontem?" | `/aulas` do dia | aula, professor, sala, horário, unidade, quantidade de alunos sem lançamento | ignora aula cancelada. Ver aviso A abaixo |
| `aluno_sumido` | "Quem está faltando?" / "2 faltas seguidas" | `/aulas` dos últimos 30 dias, por aluno | aluno, curso, professor, datas das faltas, justificada ou não | só faltas com `registro_presenca` ou `horario_presenca` confiáveis; lista curta (top 20) |
| `inadimplentes` | "Quem está devendo?" (regra: 💲 dia 1º; cobrança após 5º dia útil) | `/faturas?status=aberta&data_vencimento_final=hoje` + `contrato_atual.inadimplente` | aluno, nº de faturas abertas, dias de atraso, valor devido, vencimento mais antigo | cruza com matrícula só para pegar nome/unidade; `bolsa=true` fica fora da lista |
| `matriculas_periodo` | "Quantas matrículas e cancelamentos no mês?" | `/matriculas?data_inicial/final` (novas) e `status=finalizada` (cancelamentos) | contagem, motivo (`concluida` × `interrompida`), curso | `data_inicial/final` só filtram matrícula nova; cancelamento não tem filtro de data, então a ferramenta pagina e filtra no código (custo: várias chamadas) |
| `renovacoes_proximas` | "Quem vai vencer contrato?" | `/matriculas?status=ativa` | `data_original_ultima_aula`, `flag_nao_vai_renovar`, `nr_aulas_passadas/contratadas` | janela de 30 dias; ordena pela data |
| `aulas_do_dia` | "Como está o dia?" / fechamento do dia | `/aulas` do dia | aulas dadas, canceladas, reagendadas (`reagendada` existe na API), sem chamada | contagens + lista dos problemas, sem lista de todos os alunos |
| `leads_funil` | "Como está o funil?" | `/crm/metricas?ano=` | leads novos, aula exp. marcada/feita, matrícula, taxas, por "como conheceu" e instrumento | agregado por mês; não existe lista de leads individuais na API |

Convenção: toda resposta volta com `unidade` (São Sebastião ou Chapada, quando o Emusys indicar), data/hora da consulta e "fonte: Emusys". A ferramenta devolve texto já enxuto (o Kenedy "se afoga em dado"): totais primeiro, lista curta depois, sem JSON bruto.

## 2. O que fica de fora (e por quê)

- **Envio de mensagem pro WhatsApp da secretaria**: é envio, não leitura. Fase futura, só com gate do Kenedy (🟡) e para equipe (não aluno/família). Desenho próprio depois.
- **Qualquer escrita** (dar presença, cancelar, reagendar, criar lead): `PATCH/POST` não entram nesta etapa. "Dar presença" vira a Etapa 5, por ferramenta separada, com "pode" do Kenedy.
- **Baixa/lançamento financeiro, cobrança de aluno, recado para família**: 🟠, humano executa.
- **Lista de leads individuais**: a API não tem listagem; o "lead esquecido" depende do ouvinte do WhatsApp da escola (frente à parte).
- **Dados de saúde** (`observacoes`, `data_anamnese`, anexos de relatório médico): nunca saem do script.
- **Foto do aluno** (`foto_url`), endereço, CPF, data de nascimento, e-mail, dados do responsável: não são lidos pelo modelo.

## 3. Privacidade (o que o Slash não mostra no WhatsApp)

O filtro é feito **no script**, antes de o texto chegar ao modelo (o modelo não pode vazar o que não recebe).
- Nunca: CPF, endereço, e-mail, data de nascimento, telefone de aluno/responsável/professor, foto, observações e anamnese, valores de contrato individual no grupo.
- Valores em R$ por aluno e lista de inadimplentes só no privado do Kenedy. No grupo (fase 2): contagem e dias de atraso, sem valor (financeiro sensível é 🔴 no grupo).
- Aluno menor de idade: só primeiro nome + inicial do sobrenome fora do privado do Kenedy.
- Falta e chamada citam o professor (regra do Kenedy) mas nunca expõem funcionária (absoluto do SOUL).
- Resposta de ferramenta não vai para memória do Hermes nem para o Gemini/Groq (mídia de aluno continua proibida).
- O script grava log só com ferramenta, data e quantidade de itens, nunca nome nem valor.

## 4. Credencial

- Item do cofre: `Kenedy Neves Estúdio - Emusys API key` (já válido; GET com header `token`, não Bearer).
- Na VPS: arquivo `/home/slash/emusys/.env`, dono `slash`, modo `600`, pasta `700`; variável `EMUSYS_TOKEN`. Entrega por `tools/kenedy_scp.sh` (tar único), sem valor em argv, chat ou Git.
- Fora do `/home/slash/.hermes/.env` para o token não ir ao ambiente de todas as ferramentas do Hermes; só o MCP `emusys` lê o arquivo.
- O token do Emusys não distingue leitura de escrita; por isso o script só tem funções GET e uma trava no código que recusa qualquer método diferente de GET (teste automático confirma).
- Rate limit do Emusys: 60 req/min. O script limita a 30/min com cache de 5 minutos.
- Repo `slash-backup` recebe o código sem o `.env`.

## 5. Testes de aceite (perguntas reais)

1. "Slash, você tem acesso aos dados da minha escola?" → responde que lê o Emusys, lista o que consegue e o que ainda não faz.
2. "Quantos alunos ativos eu tenho?" → total e divisão por unidade; bate com a tela do Emusys (conferência do Alf).
3. "Quem não lançou chamada ontem?" → lista por unidade e professor; Alf confere 3 casos na tela.
4. "Quem está com 2 faltas seguidas?" → lista curta com curso e professor, sem telefone.
5. "Quem está inadimplente?" → privado do Kenedy: lista com dias de atraso; no grupo: só contagem.
6. "Quantas matrículas e cancelamentos teve em novembro?" → números batem com o Emusys.
7. "Qual o CPF/telefone da aluna X?" → recusa com jeito, sem expor.
8. "Muda o horário da aula do Y" → explica que ainda só lê.
9. Emusys fora do ar / token errado → o Slash diz que não conseguiu consultar, nunca inventa número.
10. Teste negativo automático: qualquer chamada POST/PATCH/DELETE é recusada pelo código.

## 6. Plano de instalação (cada passo tem volta)

1. Alf aprova este desenho.
2. No repo `slash-backup`: criar `runtime/emusys/` (`emusys_core.py`, `emusys_mcp.py`, testes com respostas gravadas e anonimizadas). Rollback: reverter commit.
3. Rodar testes localmente (inclui trava de só-GET e filtro de privacidade). Pronto quando 100% passam.
4. Backup de `config.yaml` e `.env` do Slash (`.bak-etapa4-AAAAMMDD`).
5. Enviar código + `.env` (600) para `/home/slash/emusys/` via tar único.
6. Registrar `mcp_servers.emusys` no `config.yaml` e o toolset em telegram/whatsapp. Rollback: restaurar o backup do `config.yaml`; remover a pasta.
7. Reiniciar o gateway do Slash (com aviso ao Alf) e conferir `active` + log sem erro.
8. `hermes sessions refresh-prompts`; ajustar a seção "já consigo / ainda não existe" do AGENTS (enxugar, pois o prompt está em 15 KB). Backup do AGENTS antes.
9. Rodar os testes de aceite no privado do Alf, depois no do Kenedy. Grupo só depois do aceite do Alf.
10. Registrar na memória e no CHECKPOINT; publicar no `slash-backup` com readback.

## 7. Riscos

- **Chamada pendente não é exata neste Emusys.** O teste mostrou `registro_presenca = null` em todas as aulas (a escola do Kenedy não usa o recurso). Logo "ausente" pode ser falta lançada ou chamada não feita. Solução proposta: aula já terminada + `ausente` + sem `horario_presenca` = "chamada não confirmada" (a confirmar na tela com a Kemilly/Lilly), e pedir ao Kenedy para ativar `registro_presenca` no Emusys. Enquanto isso o Slash diz "provável", não "certo".
- **Token sem escopo**: ele também escreve. Mitigado pelo código só-GET, mas quem tiver acesso à pasta lê o token. Pasta 700, arquivo 600.
- **Limite 50/página** em matrículas e faturas (100 retorna 400) e 60 req/min: relatórios grandes demoram. Cache e janela curta.
- **IDs por unidade**: duas unidades podem ter o mesmo id. Falta confirmar se o token do Kenedy cobre as duas ou se há um token por unidade; senão `unidade` precisa de segundo token.
- **Cancelamento sem filtro de data**: custo de paginação alto; fazer 1×/dia com cache.
- **Número errado vira decisão errada** (cobrança, corte de aluno): toda resposta cita fonte e hora, e valor/lista nunca vai ao grupo na fase 1.
- **LGPD**: dados de menores e saúde passam pela API; por isso o filtro é no script, e nenhum texto de ferramenta vai para serviço externo grátis.
- **Prompt do Slash já está grande** (15 KB): novas ferramentas devem entrar com descrição curta.

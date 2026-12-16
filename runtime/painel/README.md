# Leitura do painel pelo Slash (v1 + v2)

Conector MCP `painel` com 5 ferramentas, cada uma chamando uma RPC do schema `slash` no Supabase do painel (`eyfokkgeptkrakakedrm`). Especificação: `docs/ESPEC-RPCS-SLASH-v1.md`. Respostas modelo para o teste do Alf: `docs/RESPOSTAS-MODELO-SLASH-RPCS-v1.md`.

| Ferramenta | Operação na Edge Function `slash-consulta` |
|---|---|
| `painel_marcos` | `marcos` (hoje, dias, professor_id) |
| `painel_resumo_mes` | `resumo_mes` (mes) |
| `painel_alunos_em_risco` | `alunos_em_risco` (hoje) |
| `painel_saidas_sem_motivo` | `saidas_sem_motivo` (hoje, dias) |
| `painel_aniversariantes` | `aniversariantes` (hoje) |
| `painel_inadimplencia` | `inadimplencia` (hoje, unidade, situacao ativo/ex_aluno); soma pessoas, faturas e valor |
| `painel_presenca` | `presenca` (data, unidade) |
| `painel_buscar_aluno` | `buscar_aluno` (texto, unidade) |
| `painel_aluno_ficha` | `aluno_ficha` (aluno_id, hoje) |
| `painel_consultar` | qualquer outra operação da lista `OPERACOES` (contrato v2, 44 no total) |

Contrato HTTP: `docs/CONTRATO-SLASH-CONSULTA-v1.md` e v2 (branch `codex/slash-consulta-v2`, `docs/CONTRATO-SLASH-CONSULTA-v2.md`). Desde 16/12/2026 o Slash não conecta mais no Postgres (login do `slash_leitor` suspenso pela mentoria: o papel alcançava o `pg_net`).

## Travas

- Só as operações da lista `OPERACOES`; nome ou parâmetro fora dela é recusado antes de qualquer pedido. Sem SQL.
- Pedido só por HTTPS, assinado com HMAC-SHA256 de (timestamp + corpo). A Edge Function recusa assinatura errada ou timestamp com mais de 5 min.
- Sem filtro de campo (Alf 16/12): o que a RPC devolver chega ao Slash, que atende só Kenedy, Alf e Alfredo.
- **Desligado por padrão:** sem `SLASH_PAINEL_LIGADO=1` e sem `SLASH_CONSULTA_URL` nenhum pedido sai e o Slash diz que ainda não tem acesso.

## Credencial

- Segredo `SLASH_CONSULTA_SECRET` (64 alfanuméricos), gerado pelo Alfredo, no cofre: "Kenedy - SLASH_CONSULTA_SECRET (Edge Function)".
- VPS: `/home/slash/.secrets/slash_consulta.secret` (dono `slash`, 600). Supabase: secret da Edge Function com o mesmo nome. Nunca em chat, repositório ou `config.yaml`.

## Instalação

1. Copiar `painel_core.py` e `painel_mcp.py` para `/home/slash/painel`.
2. `config.yaml` (backup antes): `mcp_servers.painel.env` com `SLASH_PAINEL_DIR`, `SLASH_CONSULTA_URL` e `SLASH_PAINEL_LIGADO`; toolset `painel` só em telegram.
3. Testar as 5 operações com o próprio conector; assinatura errada tem de dar 401.
4. `SLASH_PAINEL_LIGADO: "1"`, reiniciar o gateway e fazer as 5 perguntas do roteiro no Telegram do Alf.

## Testes

`python3 -m unittest discover -s tests` (sem rede; usam um POST falso).

## Rollback

`SLASH_PAINEL_LIGADO: "0"` desliga na hora. Para remover: tirar `mcp_servers.painel` e o toolset do `config.yaml`, reiniciar o gateway, `rm -r /home/slash/painel /home/slash/.secrets/slash_consulta.secret`.

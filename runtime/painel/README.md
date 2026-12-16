# Leitura do painel pelo Slash (P0)

Conector MCP `painel` com 5 ferramentas, cada uma chamando uma RPC do schema `slash` no Supabase do painel (`eyfokkgeptkrakakedrm`). Especificação: `docs/ESPEC-RPCS-SLASH-v1.md`. Respostas modelo para o teste do Alf: `docs/RESPOSTAS-MODELO-SLASH-RPCS-v1.md`.

| Ferramenta | RPC |
|---|---|
| `painel_marcos` | `slash.slash_marcos(p_hoje, p_dias, p_professor_id)` |
| `painel_resumo_mes` | `slash.slash_resumo_mes(p_mes)` |
| `painel_alunos_em_risco` | `slash.slash_alunos_em_risco(p_hoje)` |
| `painel_saidas_sem_motivo` | `slash.slash_saidas_sem_motivo(p_hoje, p_dias)` |
| `painel_aniversariantes` | `slash.slash_aniversariantes(p_hoje)` |

## Travas

- Só as 5 RPCs da lista `RPCS`; nome ou parâmetro fora dela é recusado antes de abrir conexão. Sem SQL livre.
- Transação `READ ONLY`, `statement_timeout` de 15 s, rollback ao fim de cada chamada.
- Coluna de contato ou valor individual na resposta (`PROIBIDAS`) bloqueia a resposta inteira.
- **Desligado por padrão:** sem `SLASH_PAINEL_LIGADO=1` nenhuma conexão é aberta e o Slash diz que ainda não tem acesso.

## Credencial

- Papel `slash_leitor`, criado pelo Claude Code na migração das RPCs. A senha chega pelo cofre; o Alfredo grava em `/home/slash/.secrets/slash_leitor.pg` (dono `slash`, modo 600).
- Nada em `.env` versionado, nada no repositório, nada no `config.yaml`. O `config.yaml` só leva host do pooler, porta e usuário.
- Conexão pelo pooler do Supabase (Supavisor, modo transação, porta 6543), usuário `slash_leitor.eyfokkgeptkrakakedrm`, `sslmode=require`.

## Instalação (só depois do aceite do Claude da mentoria)

1. `mkdir -p /home/slash/painel /home/slash/.secrets` e copiar `painel_core.py` e `painel_mcp.py`; `chmod 700 /home/slash/.secrets`.
2. Gravar a senha do cofre em `/home/slash/.secrets/slash_leitor.pg` (600), sem passar por chat nem log.
3. `psycopg[binary]` no venv do Hermes (conferir antes se já existe).
4. `config.yaml` (backup antes), copiando o bloco do conector `agenda`:
   ```yaml
   mcp_servers:
     painel:
       command: /home/slash/.hermes/hermes-agent/venv/bin/python
       args: [/home/slash/painel/painel_mcp.py]
       env:
         SLASH_PG_HOST: <host do pooler do projeto>
         SLASH_PAINEL_LIGADO: "0"
   ```
   e toolset `painel` em telegram (whatsapp só depois do teste do Alf).
5. Rodar os testes de aceite da ESPEC com o próprio papel (`psql` como `slash_leitor`): RPC de escrita e `SELECT` em tabela têm de falhar.
6. Trocar para `SLASH_PAINEL_LIGADO: "1"`, reiniciar o gateway e fazer as 5 perguntas do roteiro no Telegram do Alf.

## Testes

`python3 -m unittest discover -s tests` (sem banco; usam conexão falsa).

## Rollback

`SLASH_PAINEL_LIGADO: "0"` desliga na hora. Para remover: tirar `mcp_servers.painel` e o toolset do `config.yaml`, reiniciar o gateway, `rm -r /home/slash/painel /home/slash/.secrets/slash_leitor.pg`.

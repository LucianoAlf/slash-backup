# Contrato da Edge Function `slash-consulta` (v1, 16/12/2026)

Lado do Slash pronto em `runtime/painel` (Alfredo). Lado do Supabase: Claude Code/Codex.

## Pedido

- `POST https://eyfokkgeptkrakakedrm.supabase.co/functions/v1/slash-consulta`
- Corpo JSON compacto: `{"operacao":"<op>","parametros":{...}}`. Datas em `AAAA-MM-DD`; parâmetro nulo não vai.
- Headers:
  - `x-slash-timestamp`: unix em segundos (string).
  - `x-slash-signature`: hex minúsculo de `HMAC-SHA256(SLASH_CONSULTA_SECRET, timestamp + corpo_bruto)`, sem separador, sobre os bytes exatos recebidos.
- Sem JWT do Supabase: publicar com `verify_jwt = false`; a autenticação é a assinatura.

## Operações (whitelist, a mesma dos dois lados)

| operacao | parametros | RPC |
|---|---|---|
| `marcos` | `hoje`, `dias`, `professor_id` | `slash.slash_marcos` |
| `resumo_mes` | `mes` (dia 1 do mês) | `slash.slash_resumo_mes` |
| `alunos_em_risco` | `hoje` | `slash.slash_alunos_em_risco` |
| `saidas_sem_motivo` | `hoje`, `dias` | `slash.slash_saidas_sem_motivo` |
| `aniversariantes` | `hoje` | `slash.slash_aniversariantes` |

## Validação na função

1. Timestamp fora de ±300 s → 401.
2. Assinatura errada (comparação em tempo constante) → 401.
3. Operação ou parâmetro fora da lista → 400.
4. Erro interno → 500 com mensagem curta, sem SQL nem dado.

## Resposta

- 200: `{"ok":true,"linhas":[{...}]}`. As mesmas colunas que a RPC devolve hoje.
- Nunca telefone, e-mail, CPF, responsável, endereço ou valor individual: o conector bloqueia a resposta inteira se aparecer.

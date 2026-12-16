# Contrato da slash-consulta · extensão de planos

O [contrato de leitura v2](CONTRATO-SLASH-CONSULTA-v2.md) continua válido. O aviso de publicação fica na [issue do painel](https://github.com/LucianoAlf/Painel-de-Gestao-Kenedy-Neves-Estudio/issues/1). Manter o conector de escrita desligado até esse aviso.

## Envio autenticado

POST `https://eyfokkgeptkrakakedrm.supabase.co/functions/v1/slash-consulta`, JSON UTF-8. Manter os headers `x-slash-timestamp` e `x-slash-signature`. HMAC-SHA256 como na v2, hex minúsculo de timestamp decimal concatenado ao corpo bruto, janela de ±300 s. Leituras usam `SLASH_CONSULTA_SECRET`. Escritas exigem `SLASH_PLANO_SECRET`, distinto, com pelo menos 32 caracteres. A URL não aceita query string.

Somente os canais privados atestados do Alf estão previstos para esta primeira entrega. O conector verifica que a confirmação foi dada pelo mesmo remetente no mesmo diálogo e para a proposta exibida. Use o ID da mensagem de confirmação no histórico, instante Unix em segundos, no máximo 300 s de idade. O identificador de remetente é `telegram:<id>` ou `whatsapp:<DDI e número>`. A verificação acontece fora do modelo. Não aceitar prova digitada, grupo, encaminhamento ou outro pedido com o mesmo "sim".

```json
{
  "operacao": "tarefa_criar",
  "parametros": {
    "pedido_id": "63753dcc-3838-4419-ab8d-459980e7a941",
    "departamento_id": "pedagogico",
    "o_que": "Conferir os contratos",
    "dono_funcao": "Secretaria",
    "prazo": "2027-01-08"
  },
  "confirmacao": {
    "remetente": "telegram:<id>",
    "mensagem_id": 123,
    "instante": 1797450000,
    "conteudo": "<sha256>"
  }
}
```

Usar o hash de `plano_escrita.py` do commit `22287cc`. O conteúdo é o SHA-256 hexadecimal de `json.dumps([operacao, parametros_sem_pedido_id], sort_keys=True, ensure_ascii=False).encode()`, incluindo os espaços padrão. O corpo HTTP pode ser compacto. O conector gera o UUID v4 de cada proposta e inclui `pedido_id` em todas as escritas. Não fornecer autor, origem, resultado ou valor medido.

## Parâmetros das seis operações

Os exemplos abaixo omitem o UUID que o conector acrescenta. IDs e versões são inteiros positivos. Datas civis AAAA-MM-DD. Omitir os campos sem resposta.

| Operação | Campos e exemplo |
|---|---|
| `tarefa_criar` | `{"departamento_id":"pedagogico","o_que":"Conferir contratos","dono_funcao":"Secretaria","prazo":"2027-01-08"}`. Opcionais `plano_id`, `checkpoint_id`, `dono_pessoa`, `por_que`, `onde`, `como`, `custo` em reais, `custo_texto`, `urgente` e `importante` booleanos. Sem plano é válido. |
| `tarefa_delegar` | `{"tarefa_id":42,"versao_esperada":1,"dono_funcao":"Secretaria","dono_pessoa":"Lilly","motivo":"Redistribuição da equipe"}`. Pessoa opcional, omitir para atribuir só à função. Pode incluir `novo_prazo`. |
| `tarefa_reprogramar` | `{"tarefa_id":42,"versao_esperada":2,"novo_prazo":"2027-01-11","motivo":"Aguardar a conferência"}`. |
| `tarefa_concluir` | `{"tarefa_id":42,"versao_esperada":3}`. Motivo opcional. Uma tarefa encerrada não admite novas alterações. |
| `tarefa_cancelar` | `{"tarefa_id":42,"versao_esperada":3,"motivo":"Atividade substituída"}`. Motivo obrigatório. |
| `checkpoint_fechar` | `{"checkpoint_id":27,"versao_esperada":1}` se bateu. Se não bateu, incluir `"hipotese":"Horário inadequado","nova_acao":{"o_que":"Testar outro horário","dono_funcao":"Coordenação","prazo":"2027-01-14"}`. A ação herda o departamento, plano e checkpoint do banco. `decisao` é texto opcional. |

Departamentos válidos são `direcao`, `marketing`, `vendas`, `sucesso`, `pedagogico` e `financeiro`. A parada deve estar pendente, com data já alcançada, alvo e indicador disponível de plano em execução. O banco lê o último mês fechado na data da parada pela mesma regra do painel. Sem medida ou sem uma correção válida nada se fecha. Solicitar apenas a decisão real do usuário. Não criar metas ou histórico fictício em produção.

## Conferência

Usar a chave de **leitura**, corpo de dois campos da v2. `plano_tarefas` aceita filtros opcionais `tarefa_id` e `plano_id`. `tarefa_historico` exige `tarefa_id`. `plano_checkpoints` mantém `ano` e `plano_id` opcionais e passa a trazer também versão, alvo, medição e hipótese. Usar a versão atual em cada alteração. [Planos de ação](https://painel-kenedy-neves-estudio.vercel.app/minha-escola?aba=planos) mostra tarefas e paradas no mesmo banco.

Sucesso HTTP 200 com `{"ok":true,"linhas":[{"pedido_id":"…","id":42,"versao":1,"status":"aberta","sugestao":"delegar"}]}`. A parada retorna `id`, `versao`, `resultado`, `valor` e `correcao` (recibo da tarefa ou nulo). Um pedido já gravado com a mesma prova e dados sob nova assinatura válida retorna o mesmo recibo. Sem nova escrita. Uma assinatura repetida recebe 409.

- 400 `pedido_invalido` para campos inválidos ou regra de negócio não atendida.
- 401 `assinatura_invalida` para falha do HMAC ou relógio. Usar a chave correspondente à operação.
- 403 `nao_autorizado` para prova inválida, vencida ou remetente sem acesso.
- 409 `repeticao` para assinatura repetida e `conflito` para outra versão, pedido alterado, confirmação reutilizada ou tarefa encerrada.
- 429 `limite` com `Retry-After: 60` na janela global de 30 chamadas em 60 s. Não repetir automaticamente.
- 500 `indisponivel` sem SQL. Se a resposta se perder, conferir o estado antes de propor a ação outra vez.

## Entrevista compartilhada e operações adicionais

O [contrato unificado das RPCs](https://github.com/LucianoAlf/Painel-de-Gestao-Kenedy-Neves-Estudio/blob/3a95f33bd3977a7b501be2f7d3d9e67625f00ae8/docs/modulos/contrato-rpcs-plano.md) traz todas as assinaturas, os campos, a versão, os erros, o exemplo de rascunho e o fluxo de propostas. Consultar `plano_entrevista` com a chave de plano e o remetente atestado. A cada resposta gravar `plano_salvar_rascunho` pelo mesmo UUID de entrevista e novo pedido, aguardando o recibo anterior. A confirmação final libera `plano_criar`. Retomar sempre com a versão mais recente da mesma conta. O Slash não decide propostas. Manter o envio de avisos desligado até a troca do emissor.

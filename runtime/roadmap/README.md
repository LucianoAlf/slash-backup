# Motor de roadmap do Slash

> **16/12/2026 (Alf + mentoria):** o plano mora no banco do painel (Minha Escola 2027). As 15 ferramentas que gravam no `roadmap.db` estão desligadas (só voltam com `SLASH_ROADMAP_ESCRITA=1`). Ficam 7 de leitura. Pedido de criar/mudar vai por `slash_anotar_pedido_painel` (conector `painel`) e chega ao Alf no relatório do vigia. Depois do encontro, o `roadmap_core` passa a gravar pela `slash-consulta` (operações de escrita novas); a tabela local `avisos` continua só como controle de envio.

Acompanhamento de metas do Kenedy Neves Estúdio pelo método da Casa (alicerce com fonte e período, andares, escada de volta aos dados): meta → checkpoints → tarefas com dono e prazo → revisitas → medição → decisão. Método em `docs/CASA-HTML-TEXTO.md` e `docs/CASA-ROADMAP-CANTO.md` (os números do canto lá são exemplo didático, não meta definida).

**Estado: construído e testado só no repo. Nada instalado na VPS do Kenedy.**

## O que tem

| Arquivo | Papel |
|---|---|
| `roadmap_core.py` | SQLite + regras. Banco padrão `/home/slash/roadmap/roadmap.db` (env `SLASH_ROADMAP_DB`), horário `America/Sao_Paulo`. |
| `roadmap_mcp.py` | Conector MCP `roadmap` (stdio, mesmo SDK da agenda: `mcp.server.mcpserver.MCPServer`). |
| `roadmap_lembretes.py` | Cron sem IA a cada minuto. Aviso único e idempotente (tabela `avisos`). |
| `skills/entrevista-roadmap/SKILL.md` | Roteiro da entrevista: uma pergunta por mensagem, sem jargão, só cria após "pode". |
| `tests/test_roadmap.py` | 47 testes (unittest, banco temporário, relógio simulado). |

### Entidades
`funcoes` (função → pessoa, editável; padrão: direção = Kenedy, demais vazias) · `roadmaps` (meta com as 5 respostas + plano onde/como/dono/quanto custa + nota gravidade/urgência/tendência e score) · `checkpoints` (data, valor alvo, valor medido, status pendente/segue/ajustar, por que existe, hipótese) · `tarefas` (ação completa: o_que, por_que, onde, como, quanto_custa_valor/texto, dono por função + pessoa opcional, prazo, urgente/importante → quadrante e ação sugerida fazer/agendar/delegar/eliminar) · `reprogramacoes` (histórico de prazo e dono) · `rituais` (semanal, mensal, n-ésima semana, trimestral; duração; dono; pauta; antecedência do aviso) · `medicoes` (indicador, valor, data, decisão).

### Regras que o código garante
- **Meta redonda:** `validar_meta` devolve qual das 5 perguntas falta (o quê, como meço, hoje→meta, por que importa, até quando). Meta incompleta fica `rascunho` e vira `ativo` sozinha quando completa.
- **Ação completa (acréscimo do Alf):** toda ação e o roadmap seguem o-quê/por-quê/onde/quando/quem/como/quanto-custa (a entrevista pergunta sem dizer o nome do método). Mapa: quando = `prazo`, quem = `dono_funcao` (+ `dono_pessoa`). **Ação sem quem ou sem quando não é criada** (erro explica). Custo é opcional (valor em R$ e/ou texto, "sem custo" vale); `validar_plano` lista o que falta de quem/onde/como no roadmap. O painel mostra 💰 só quando há custo. Bancos criados antes ganham as colunas novas sozinhos.
- **Fila:** nota = gravidade × urgência × tendência (1 a 5 cada); maior vai primeiro (`priorizar`).
- **Tarefa:** urgente+importante = fazer; só importante = agendar; só urgente = delegar; nenhuma = eliminar. Dono que não é da direção → sugere delegar (exceto eliminar).
- **Fechar checkpoint:** bateu → segue e o valor medido vira o novo ponto de partida (se bateu a meta final, o roadmap vira `batida`); não bateu → **exige hipótese + nova ação com função dona e prazo**, senão erro e nada é gravado; a ação vira tarefa ligada ao checkpoint. Meta que desce (churn) é detectada pelo sinal meta < ponto de partida.
- **Jargão fica por dentro:** textos pro Kenedy nunca trazem SMART/GUT/Eisenhower/quadrante/score.

### Ferramentas MCP (`roadmap_*`, 22)
`agora` · `criar` · `listar` · `atualizar` · `validar` · `painel` · `checkpoint_criar` · `checkpoint_editar` · `checkpoint_fechar` · `medir` · `tarefa_criar` · `tarefa_editar` · `tarefa_listar` · `tarefa_concluir` · `tarefa_reprogramar` · `tarefa_delegar` · `tarefa_cancelar` · `ritual_criar` · `ritual_listar` · `ritual_editar` · `funcoes` · `funcao_definir`.

## Lembretes (`roadmap_lembretes.py`)
- Tarefa **vence amanhã**, **vence hoje**, **venceu** (pergunta "Reprogramo, passo pra alguém ou cancelo?"). Só a partir das 9h (`SLASH_ROADMAP_HORA_AVISO`). Cada estágio sai uma vez por prazo; reprogramar reabre os avisos. Cron parado manda só o estágio atual, nunca aviso velho.
- **Ritual chegando:** `antecedencia_min` antes (padrão 60), com a pauta. Ritual que já começou não é avisado.
- Várias coisas no mesmo minuto saem numa mensagem só. Saída vazia = nada a enviar. A entrega é a do cron do Hermes (mesmo mecanismo do `agenda_lembretes.py`: o script imprime e o cron entrega no WhatsApp do Kenedy).

## Exemplos de saída

Painel (`roadmap_painel`):
```
🎯 *CANTO: MAIS ALUNOS CHEGANDO A 1 ANO*
43% → *50%* até dez/28
_Medido: % que chega a 1 ano (Emusys)_
_Por que importa: quem passa de 1 ano tende a ficar mais_

🚩 *CHECKPOINTS*
⏳ jun/27 · alvo 46%
⏳ dez/27 · alvo 48%

📋 *TAREFAS*
🔴 Listar quem saiu entre 6 meses e 1 ano
    _pedagógico (Aline) · ontem_ `#1`
⏳ Marcar o dia 5 na agenda
    _secretaria (Lilly) · amanhã_ `#3`

🔁 *REVISITAS*
• Alunos em alerta · toda segunda às 8h30 (15 min)
• Números do mês · todo dia 5 às 10h (30 min)
• Reunião com professores de canto · 2ª quinta do mês às 19h (45 min)
```

Lembrete de atraso:
```
📋 *TAREFA*

🔴 *Listar quem saiu entre 6 meses e 1 ano* `#1`
_Venceu ontem (25/nov) · pedagógico (Aline) · Canto: mais alunos chegando a 1 ano_
Reprogramo, passo pra alguém ou cancelo?

🎸
```

## Instalação (NÃO feita; só quando o Alf autorizar)

Na VPS do Kenedy, usuário `slash`, seguindo o padrão da agenda:

1. Copiar núcleo e conector para `/home/slash/roadmap/` (`roadmap_core.py`, `roadmap_mcp.py`, `roadmap_lembretes.py`). O banco nasce sozinho em `/home/slash/roadmap/roadmap.db` na primeira chamada.
2. Copiar `roadmap_lembretes.py` para `~/.hermes/scripts/` (o script acha o núcleo em `/home/slash/roadmap`, ou em `SLASH_ROADMAP_DIR`).
3. Skill: copiar `skills/entrevista-roadmap/` para o diretório de skills do Hermes do `slash` (ex.: `~/.hermes/skills/entrevista-roadmap/`, ou apontar `skills.external_dirs`). Lembrar que o runtime hoje tem skills desligadas (`.no-bundled-skills`) e `skills.write_approval: true`; conferir com `hermes prompt-size` que a skill entra e o prompt não incha.
4. `config.yaml` (`/home/slash/.hermes/config.yaml`), no mesmo formato do conector `agenda`:
   ```yaml
   mcp_servers:
     roadmap:
       command: /home/slash/.hermes/hermes-agent/venv/bin/python
       args: [/home/slash/roadmap/roadmap_mcp.py]
   platform_toolsets:
     telegram: [..., roadmap]
     whatsapp: [..., roadmap]
   ```
   Copiar o bloco exato do conector `agenda` já instalado (`command`/`args`/`env`) e trocar o caminho; não inventar chave nova.
5. Cron (hermes cron, `--no-agent`, `America/Sao_Paulo`, entrega no WhatsApp do Kenedy, falha avisa o Alf), igual `agenda-lembretes`:
   - `roadmap-lembretes` · `* * * * *` · `roadmap_lembretes.py`
6. Cadastrar quem ocupa cada função (`roadmap_funcao_definir`): coordenação, secretaria, professor, pedagógico, financeiro, vendas (direção já vem como Kenedy).
7. Reiniciar o gateway do Hermes e testar ponta a ponta com roadmap de teste (criar → tarefa vencendo amanhã → conferir entrega no WhatsApp do Alf → cancelar o teste).

## Testes
```bash
cd runtime/roadmap && python3 -m unittest discover -s tests
```
`roadmap_mcp.py` precisa do SDK `mcp` (já no venv do Hermes); os testes cobrem core e lembretes e não dependem dele. O conector só foi checado por compilação aqui, e ainda não foi rodado com o SDK.

## Pendências antes de instalar
- Rodar o MCP no venv do Hermes e listar as ferramentas (smoke).
- Confirmar o caminho do comando/args do conector `agenda` na VPS e copiar o mesmo formato.
- Decidir com o Kenedy/Alf as pessoas de cada função e se o horário mínimo de aviso (9h) serve.
- Metas reais (o canto do material é exemplo) saem da entrevista com o Kenedy.

## Instalado (26/11/2026, Alfredo)
- Arquivos em `/home/slash/roadmap/`, script em `~/.hermes/scripts/roadmap_lembretes.py`, skill em `~/.hermes/skills/entrevista-roadmap/`.
- `config.yaml`: `mcp_servers.roadmap` (venv do Hermes, `SLASH_ROADMAP_DB=/home/slash/roadmap/roadmap.db`) e toolset `roadmap` em telegram/whatsapp. Backup `config.yaml.bak-20261126-roadmap`.
- Cron `roadmap-lembretes` (87d603c22867), `* * * * *`, no-agent, **entrega no WhatsApp do Alf** (fase de teste). Trocar para o Kenedy quando o Alf liberar.
- Roadmap de teste id 1 marcado `[TESTE]`; apagar antes de liberar ao Kenedy.

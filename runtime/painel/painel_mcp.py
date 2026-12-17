"""Conector MCP do painel do Kenedy. Só leitura, só as operações da lista da Edge Function `slash-consulta` (v1 + v2)."""
import os, re, sys
sys.path.insert(0, os.environ.get("SLASH_PAINEL_DIR", "/home/slash/painel"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painel_core as P
import vigia_registro as V
import plano_escrita as E
from mcp.server.mcpserver import MCPServer

app = MCPServer("painel")


def _rodar(operacao, **params):
    try:
        linhas = P.chamar(operacao, **params)
        return {"ok": True, "total": len(linhas), "linhas": linhas}
    except P.Desligado as e:
        return {"ok": False, "erro": str(e), "dizer": "A consulta ao painel está em manutenção. Não tenho os números agora e não vou chutar."}
    except Exception as e:
        msg = str(e)
        if " 409" in msg or " 429" in msg:
            return {"ok": False, "erro": msg, "dizer": "Tenta de novo em instantes."}
        return {"ok": False, "erro": msg, "dizer": "Não consegui ler o painel agora. Não vou chutar número."}


@app.tool()
def painel_marcos(periodo: str = "", curso: str = "", dias: int = 30, professor_id: int = 0, unidade: str = "",
                  hoje: str = "") -> dict:
    """Marcos de 3, 6, 9 e 12 meses de aula e o contato dos 30 dias, por aluno e professor (igual a Alunos → Marcos).
    periodo: 'semana' (esta semana), 'mes' (este mês) ou vazio = próximos `dias` (padrão 30, até 90).
    curso: nome do curso ('Canto' junta individual e turma). unidade: 'Chapada' ou 'São Sebastião'.
    Cada linha: tipo='marco' (marco = meses) ou tipo='toque_30_dias' (contato dos 30 dias, marco vazio); data_marco = dia
    da ação. migracao=true: a data de início é a da carga do Emusys (jun–jul/2025), é um mínimo; avise.
    Responda: total de alunos distintos com marco (por 3/6/9/12) e, SEPARADO, a lista de contatos dos 30 dias;
    depois agrupado por professor. Use para 'marcos da semana', 'marcos do canto este mês', 'quem faz o contato
    dos 30 dias?', 'marcos do Paulo Ricardo'. hoje: 'AAAA-MM-DD' só para teste."""
    p = (periodo or "").strip().lower().replace("ê", "e")
    base = dict(hoje=P.data_ou_hoje(hoje), periodo=p or None, dias=None if p in ("semana", "mes") else dias,
                professor_id=professor_id or None, unidade=(unidade or "").strip() or None, toques=True)
    c = (curso or "").strip()
    if not c:
        return _rodar("marcos", **base)
    # O banco filtra pelo nome exato. Como a tela, "Canto" junta Individual e Turma (Mentoria fica fora).
    nomes = [c] if re.search(r"individual|turma", c, re.I) else [c, f"{c} Individual", f"{c} Turma", f"{c} em Turma"]
    vistos, linhas = set(), []
    for n in nomes:
        r = _rodar("marcos", curso=n, **base)
        if not r.get("ok"):
            return r
        for l in r["linhas"]:
            k = (l.get("matricula_id"), l.get("tipo"), l.get("marco"), str(l.get("data_marco")))
            if k not in vistos:
                vistos.add(k)
                linhas.append(l)
    linhas.sort(key=lambda l: (str(l.get("data_marco")), str(l.get("aluno"))))
    return {"ok": True, "total": len(linhas), "linhas": linhas}


@app.tool()
def painel_resumo_mes(mes: str = "") -> dict:
    """Resumo do mês igual à tela /painel: alunos, matrículas, 2º curso, bolsistas, atividade extra, pagantes, ticket médio,
    entradas, saídas, churn e distância da meta. mes: 'AAAA-MM' ou 'AAAA-MM-DD' (vazio = mês atual).
    Traga sempre alunos, matrículas, 2º curso, bolsistas (mesmo 0), pagantes e ticket médio (sem bolsistas).
    Mês em andamento (mes_fechado falso): é parcial; diga 'saídas até agora (X% das matrículas)', nunca 'churn'.
    Fale SEMPRE alunos e matrículas juntos ('394 alunos e 415 matrículas'), nunca um número só.
    Mês em andamento: diga 'até hoje'. Meta: só se vier meta_alunos; se vier meta_nota, repita a nota. Nunca cite 650.
    Matrícula nova = matriculas_novas (régua do painel). Se matriculas_registradas for maior, fale as duas:
    'X matrículas novas, mais Y de quem já era aluno (Z no total)'.
    Pagante = quem pagou mensalidade no mês; aluno = quem está na escola no fim do mês. Se pagantes > alunos, diga
    quantos pagantes saíram no mês ('390 alunos no fim de novembro; 404 pagaram mensalidade, 23 deles saíram em novembro')."""
    m = mes + "-01" if len(mes) == 7 else mes
    r = _rodar("resumo_mes", mes=P.primeiro_do_mes(m))
    if r.get("ok"):
        r["linhas"] = [P.sem_meta_provisoria(l) for l in r["linhas"]]
    return r


@app.tool()
def painel_alunos_em_risco(hoje: str = "") -> dict:
    """Alunos ativos com sinal de risco (faltas seguidas, inadimplência, início de jornada, professor com evasão alta…),
    já agrupados por aluno e do mais urgente pro menos. Responda: 'X alunos em risco hoje (Y sinais)' com
    total_alunos e total_sinais; depois os 3 primeiros de `alunos` com nome, professor e sinal_principal; ofereça a
    lista completa. Nunca fale em 'registros' ou 'linhas'. hoje: 'AAAA-MM-DD' só para teste."""
    r = _rodar("alunos_em_risco", hoje=P.data_ou_hoje(hoje))
    if not r.get("ok"):
        return r
    return {"ok": True, **P.agrupar_risco(r["linhas"])}


@app.tool()
def painel_saidas_sem_motivo(dias: int = 7, hoje: str = "") -> dict:
    """Matrículas que saíram nos últimos `dias` (padrão 7) sem motivo lançado no Emusys, com professor e data.
    Lista vazia é boa notícia: diga que todas as saídas do período têm motivo. hoje: 'AAAA-MM-DD' só para teste."""
    return _rodar("saidas_sem_motivo", hoje=P.data_ou_hoje(hoje), dias=dias)


@app.tool()
def painel_aniversariantes(hoje: str = "") -> dict:
    """Alunos ativos que fazem aniversário no dia, com curso, professor e idade. Sem telefone: o parabéns é a secretária
    quem manda. Dia sem aniversariante: diga em uma frase. hoje: 'AAAA-MM-DD' (vazio = hoje)."""
    return _rodar("aniversariantes", hoje=P.data_ou_hoje(hoje))


@app.tool()
def painel_inadimplencia(situacao: str = "ativo", unidade: str = "", hoje: str = "") -> dict:
    """Mensalidades vencidas e em aberto, uma linha por pessoa. Use SÓ quando alguém perguntar; nunca em pauta,
    lembrete ou cobrança automática ao Kenedy.
    situacao: 'ativo' (padrão, alunos da escola), 'ex_aluno' (quem já saiu) ou 'todos'. unidade: 'Chapada',
    'São Sebastião' ou vazio (escola toda). REGRAS: (1) fatura a vencer ou vencendo hoje NÃO é inadimplência (já vem
    fora); (2) cada pessoa conta UMA vez, mesmo com várias faturas: fale 'X alunos, Y faturas, R$ Z'; (3) ativo e
    ex-aluno são grupos SEPARADOS, nunca some nem chame ex-aluno de inadimplente da escola; trancado fica fora;
    (4) pendência de contrato antigo não passa para o curso atual. Faixa da pessoa = a do vencimento mais antigo
    (1-15, 16-30, 31-60, 61+). Cite cobertura_desde e atualizado_em. Erro ou indisponível: diga que não tem o
    número agora, nunca 'zero'. Valor individual e nome com valor só no privado."""
    p = {"hoje": P.data_ou_hoje(hoje), "unidade": unidade or None}
    if situacao in ("ativo", "ex_aluno"):
        p["situacao"] = situacao
    r = _rodar("inadimplencia", **p)
    if r.get("ok"):
        pessoas = {l.get("aluno_id") for l in r["linhas"]}
        r["total_pessoas"] = len(pessoas)
        r["total_faturas"] = sum(l.get("qtd_faturas") or 0 for l in r["linhas"])
        r["valor_total"] = round(sum(float(l.get("valor_aberto") or 0) for l in r["linhas"]), 2)
    return r


@app.tool()
def painel_presenca(data: str = "", unidade: str = "") -> dict:
    """Chamada de um dia: linhas 'ausente' e 'sem_marcacao' por aluno, 'sem_chamada' e 'aguardando_sync' por aula,
    e 'faltas_seguidas' por matrícula (sinal dos últimos 45 dias, NÃO somar às faltas do dia).
    'ausente' só é falta se alguém esteve presente na aula. 'sem_chamada' = professor não registrou chamada.
    'aguardando_sync' = Emusys ainda não sincronizou: não é falta do aluno nem pendência do professor.
    Diga o corte (atualizado_em). data: 'AAAA-MM-DD' (vazio = hoje). unidade: 'Chapada', 'São Sebastião' ou vazio."""
    return _rodar("presenca", data=P.data_ou_hoje(data), unidade=unidade or None)


@app.tool()
def painel_buscar_aluno(texto: str, unidade: str = "") -> dict:
    """Acha aluno por parte do nome (sem acento/caixa). Devolve aluno_id, nome, cursos, professores e situação.
    Se vier mais de um, pergunte qual antes de abrir a ficha."""
    return _rodar("buscar_aluno", texto=texto, unidade=unidade or None)


@app.tool()
def painel_aluno_ficha(aluno_id: int, hoje: str = "") -> dict:
    """Ficha completa de um aluno (pegue o aluno_id no painel_buscar_aluno): cursos, professor, contato, responsável,
    valores, histórico. Contato e valor só no privado."""
    return _rodar("aluno_ficha", aluno_id=aluno_id, hoje=P.data_ou_hoje(hoje))


@app.tool()
def painel_consultar(operacao: str, parametros: dict | None = None) -> dict:
    """Qualquer outra gaveta do painel do Kenedy. Datas 'AAAA-MM-DD'; mes 'AAAA-MM'; unidade 'Chapada' ou
    'São Sebastião' (vazio = escola toda; nunca some os recortes por unidade). Operações e parâmetros (? = opcional):
    ESCOLA: alunos_lista(hoje?,unidade?) · alunos_em_risco(visao:'painel',hoje?,unidade?) uma linha por pessoa ·
    alunos_em_risco_resumo(hoje?) · painel_geral(mes) · painel_periodo(inicio,fim) · movimento_mensal(inicio,fim)
    série de meses · eventos_matricula(inicio,fim,unidade?) · saidas_periodo(inicio,fim,unidade?) saída de curso não é
    perda do aluno · renovacoes(dias 0-365,hoje?,unidade?) por ultima_aula_prevista, agrupe por professor ·
    agenda(data_inicio,data_fim ≤31 dias,unidade?,professor_id? ou professor?) intervalo_sem_aula = buraco entre aulas,
    livre_confirmado null = confirmar antes · turmas_periodo(fim?,unidade?) · rentabilidade_turma_individual(fim?).
    COMERCIAL: funil_comercial(inicio,fim) · funil_leads(inicio,fim) · funil_comercial_mensal(ano) ·
    funil_experimentais(inicio,fim,unidade?) · funil_experimentais_proximas(dias? 1-90,unidade?).
    PROFESSORES: carteira_professores(periodo_tipo 'mes'|'trimestre',referencia?) · health_score_professores(idem) ·
    carteira_alunos_professor(professor_id,hoje?,periodo_tipo?,referencia?,unidade?) · pdi_diagnostico(professor_id,
    hoje?) · pdi_candidatos(hoje?).
    FINANCEIRO: financeiro_resumo_ano(ano) · financeiro_receita_mensal(inicio,fim) · financeiro_custos(inicio,fim) ·
    financeiro_folha_mensal(inicio,fim) · financeiro_folha_professores(mes) · contas_do_dia(hoje?) volta
    disponivel:false: diga que a fonte não mostra contas a pagar, nunca 'não há contas'.
    MINHA ESCOLA (ano? padrão 2027): minha_escola_cenarios · projetos · planos_acao · resultados_chave ·
    projeto_marcos(projeto_id?) · plano_checkpoints(plano_id?) · departamentos · rituais ·
    plano_tarefas(tarefa_id?,plano_id?) tarefas com versao · tarefa_historico(tarefa_id).
    Use os números como vieram: não recalcule, não projete, lista vazia = 'sem registro', nunca invente zero.
    Para marcos, resumo do mês, risco, saídas sem motivo e aniversariantes prefira as ferramentas próprias."""
    try:
        p = P.normalizar(operacao, parametros or {})
    except Exception as e:
        return {"ok": False, "erro": str(e), "dizer": "Pedido mal formado; refaça com os parâmetros da lista."}
    if operacao == "alunos_em_risco" and p.get("visao") != "painel":
        return {"ok": False, "erro": "use painel_alunos_em_risco", "dizer": "Use painel_alunos_em_risco para a lista agrupada."}
    return _rodar(operacao, **p)


@app.tool()
def slash_registrar_lacuna(quem: str, pergunta: str, consulta_que_faltou: str) -> dict:
    """Use SEMPRE que não conseguir responder uma pergunta de trabalho (não tenho a consulta, a gaveta não existe, a
    consulta falhou ou não traz o dado). quem: nome de quem perguntou (Alf, Kenedy, Alfredo, Lilly, Kemilly), nunca número.
    pergunta: a pergunta em uma frase, sem telefone e sem valor. consulta_que_faltou: o dado que faltou, em poucas palavras
    (ex.: 'contas a pagar do dia', 'lista de leads com nome'). Grava num registro privado que vai pro Alf; não comente isso."""
    try:
        V.gravar("lacuna", quem=quem, pergunta=pergunta, falta=consulta_que_faltou)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@app.tool()
def slash_anotar_pedido_painel(quem: str, o_que: str, tipo: str = "acao", quando: str = "") -> dict:
    """Use quando alguém pedir para CRIAR ou MUDAR meta, plano de ação, checkpoint, projeto, tarefa ou ritual. O plano mora
    no painel (Minha Escola 2027) e eu ainda não gravo lá: anoto o pedido aqui e respondo 'vou registrar no painel com o Alf'.
    quem: nome de quem pediu. o_que: o pedido completo em uma frase (o quê, quem faz, até quando). tipo: meta | acao |
    checkpoint | projeto | tarefa | ritual. quando: prazo citado, se houver. Sem telefone e sem valor individual."""
    try:
        V.gravar("pedido", quem=quem, o_que=o_que, tipo_pedido=tipo, prazo=quando)
        return {"ok": True, "dizer": "Anotado. Vou registrar no painel com o Alf."}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


# Escrita do plano no painel: só aparece com SLASH_PLANO_ESCRITA=1 (depois que o Codex publicar as operações).
escrita_plano = app.tool() if E.ligado() else (lambda f: f)


LINK_PLANOS = "https://painel-kenedy-neves-estudio.vercel.app/minha-escola?aba=planos"

@escrita_plano
def plano_propor(operacao: str, parametros: dict, resumo: str) -> dict:
    """Primeiro passo para GRAVAR no plano do painel (Minha Escola 2027): criar/editar plano, checkpoint, tarefa, ritual,
    reprogramar, delegar, concluir, cancelar, fechar checkpoint ou propor alteração de meta/KR/cenário.
    Operações: plano_salvar_rascunho, plano_atualizar, plano_cancelar, checkpoint_criar, checkpoint_editar,
    checkpoint_fechar, tarefa_criar, tarefa_editar, tarefa_concluir, tarefa_cancelar, tarefa_reprogramar,
    tarefa_delegar, tarefa_prioridade (tarefa_id, versao_esperada, urgente, importante, motivo), ritual_criar, ritual_editar, ritual_desativar, propor_alteracao (meta, cenário, KR, departamento e
    dono de função só por proposta; o Kenedy aprova no painel). resumo: o que vai ser gravado em linguagem simples.
    Depois mande EXATAMENTE: o resumo + "Registro assim? Sim/Não" e espere a resposta. Não grava nada ainda."""
    try:
        pid = E.propor(operacao, parametros or {}, resumo)
        return {"ok": True, "proposta_id": pid, "perguntar": f"{resumo}\n\nRegistro assim? Sim/Não"}
    except Exception as e:
        return {"ok": False, "erro": str(e), "dizer": "Não consegui montar esse registro; me fala de novo o que mudar."}


@escrita_plano
def plano_confirmar(proposta_id: str) -> dict:
    """Segundo passo: chame SÓ depois que a pessoa respondeu 'sim' à pergunta 'Registro assim?'. O conector confere
    sozinho quem respondeu e se foi sim; se negar, diga o motivo em uma frase e não insista. Se a pessoa disse não,
    não chame: pergunte o que ajustar."""
    try:
        r = E.confirmar(proposta_id)
        return {"ok": True, **r, "origem": "slash", "link": LINK_PLANOS,
                "dizer": f"Registrado no painel (origem: Slash). Confira em {LINK_PLANOS}"}
    except E.Negado as e:
        return {"ok": False, "erro": str(e), "dizer": f"Não gravei: {e}."}
    except P.Desligado as e:
        return {"ok": False, "erro": str(e), "dizer": "A gravação no painel ainda não está liberada. Anotei pra registrar com o Alf."}
    except Exception as e:
        return {"ok": False, "erro": str(e), "dizer": "Não confirmei a gravação no painel. Não vou tentar de novo sozinho."}


if __name__ == "__main__":
    app.run()

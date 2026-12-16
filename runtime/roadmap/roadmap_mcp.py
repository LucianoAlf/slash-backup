"""Conector MCP do roadmap do Slash. Só mexe no banco local de roadmap (SQLite). Escrita desligada por padrão (plano mora no painel)."""
import os, sys
sys.path.insert(0, os.environ.get("SLASH_ROADMAP_DIR", "/home/slash/roadmap"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import roadmap_core as R
from mcp.server.mcpserver import MCPServer

app = MCPServer("roadmap")

# Alf 16/12: o plano mora no painel (Minha Escola 2027). Até a escrita controlada no painel existir, as ferramentas que
# gravam no roadmap.db ficam desligadas: sem SLASH_ROADMAP_ESCRITA=1 elas nem aparecem para o modelo.
ESCRITA = os.environ.get("SLASH_ROADMAP_ESCRITA") == "1"
escrita = app.tool() if ESCRITA else (lambda f: f)


def _ok(**kw):
    return {"ok": True, **kw}


def _erro(e):
    return {"ok": False, "erro": str(e)}


def _fmt_roadmap(r):
    v = R.validar_meta(r)
    p = R.validar_plano(r)
    return {"id": r["id"], "titulo": r["titulo"], "status": r["status"], "o_que": r["o_que"], "indicador": r["indicador"],
            "fonte": r["fonte"], "unidade": r["unidade"], "ponto_partida": r["ponto_partida"], "meta": r["meta"], "prazo": r["prazo"],
            "por_que_importa": r["por_que_importa"], "onde": r["onde"], "como": r["como"],
            "dono_funcao": r["dono_funcao"], "dono_pessoa": r["dono_pessoa"],
            "quanto_custa_valor": r["quanto_custa_valor"], "quanto_custa_texto": r["quanto_custa_texto"],
            "gravidade": r["g"], "urgencia": r["u"], "tendencia": r["t"],
            "nota": r["score"], "lugar_na_fila": R.faixa(r["score"]), "meta_completa": v["completo"],
            "falta_responder": v["perguntas"], "plano_completo": p["completo"], "falta_do_plano": p["perguntas"]}


def _fmt_tarefa(t):
    return {"id": t["id"], "titulo": t["titulo"], "roadmap_id": t["roadmap_id"], "checkpoint_id": t["checkpoint_id"],
            "dono_funcao": t["dono_funcao"], "dono_pessoa": t["dono_pessoa"], "dono": R.quem(t["dono_funcao"], t["dono_pessoa"]),
            "prazo": t["prazo"], "o_que": t["o_que"] or t["titulo"], "por_que": t["por_que"], "onde": t["onde"], "como": t["como"],
            "quanto_custa_valor": t["quanto_custa_valor"], "quanto_custa_texto": t["quanto_custa_texto"],
            "urgente": bool(t["urgente"]), "importante": bool(t["importante"]),
            "acao_sugerida": t["acao_sugerida"], "status": t["status"], "linha_whatsapp": R.linha_tarefa(t)}


def _fmt_ritual(r):
    p = R.proxima_ocorrencia(r) if r["ativo"] else None
    return {"id": r["id"], "nome": r["nome"], "quando": R.descricao_recorrencia(r), "duracao_min": r["duracao_min"],
            "dono_funcao": r["dono_funcao"], "pauta": r["pauta"], "avisa_min_antes": r["antecedencia_min"],
            "roadmap_id": r["roadmap_id"], "ativo": bool(r["ativo"]), "proxima": R.fmt_db(p) if p else None}


@app.tool()
def roadmap_agora() -> dict:
    """Data, dia da semana e hora atuais no horário de Brasília. Use antes de interpretar 'sexta', 'dia 5', 'mês que vem'."""
    n = R.agora()
    return {"agora": R.fmt_db(n), "dia_semana": R.DIAS[n.weekday()], "fuso": "America/Sao_Paulo (Brasília)"}


# ---------- meta ----------

@escrita
def roadmap_criar(titulo: str, o_que: str = "", indicador: str = "", fonte: str = "", ponto_partida: str = "", meta: str = "",
                  prazo: str = "", por_que_importa: str = "", gravidade: int = 0, urgencia: int = 0, tendencia: int = 0,
                  unidade: str = "%", onde: str = "", como: str = "", dono_funcao: str = "", dono_pessoa: str = "",
                  quanto_custa_valor: str = "", quanto_custa_texto: str = "") -> dict:
    """Cria o roadmap (a meta) depois que o Kenedy disse 'pode'. Campos das 5 perguntas: o_que (o quê, exatamente), indicador + fonte
    (como mede e de onde vem o número), ponto_partida + meta (números; unidade '%' ou 'alunos'), por_que_importa, prazo ('AAAA-MM-DD').
    gravidade/urgencia/tendencia: notas 1 a 5 dadas pelo Kenedy (quanto dói, quanto dá pra esperar, se piora sozinho).
    Plano do roadmap: onde (unidade/sala/sistema), como (em linhas gerais), dono_funcao (+ dono_pessoa) e quanto_custa_valor (R$, opcional) /
    quanto_custa_texto (explicação, ex.: 'sem custo, só tempo da coordenação').
    Meta incompleta fica como rascunho e o retorno diz o que falta perguntar (falta_responder, falta_do_plano)."""
    try:
        r = R.criar_roadmap(titulo, o_que, indicador, fonte, ponto_partida, meta, prazo, por_que_importa,
                            gravidade or None, urgencia or None, tendencia or None, unidade, onde, como, dono_funcao, dono_pessoa,
                            quanto_custa_valor, quanto_custa_texto)
        return _ok(roadmap=_fmt_roadmap(r))
    except Exception as e:
        return _erro(e)


@app.tool()
def roadmap_listar(status: str = "") -> dict:
    """Lista os roadmaps do que vai primeiro pro que vai depois. status: rascunho | ativo | batida (vazio = todos menos cancelados).
    Painel resumido pronto pro WhatsApp em 'painel_whatsapp'."""
    try:
        rs = R.listar_roadmaps(status)
        return _ok(total=len(rs), roadmaps=[_fmt_roadmap(r) for r in rs], painel_whatsapp=R.painel_geral())
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_atualizar(id: int, titulo: str = "", o_que: str = "", indicador: str = "", fonte: str = "", ponto_partida: str = "",
                      meta: str = "", prazo: str = "", por_que_importa: str = "", gravidade: int = 0, urgencia: int = 0,
                      tendencia: int = 0, unidade: str = "", status: str = "", onde: str = "", como: str = "",
                      dono_funcao: str = "", dono_pessoa: str = "", quanto_custa_valor: str = "", quanto_custa_texto: str = "") -> dict:
    """Altera o roadmap pelo id (só os campos informados mudam). Rascunho vira ativo sozinho quando a meta fica completa.
    status só pra cancelar ('cancelado') ou reabrir ('ativo')."""
    try:
        r = R.atualizar_roadmap(id, titulo=titulo, o_que=o_que, indicador=indicador, fonte=fonte, ponto_partida=ponto_partida,
                                meta=meta, prazo=prazo, por_que_importa=por_que_importa, gravidade=gravidade or None,
                                urgencia=urgencia or None, tendencia=tendencia or None, unidade=unidade, status=status,
                                onde=onde, como=como, dono_funcao=dono_funcao, dono_pessoa=dono_pessoa,
                                quanto_custa_valor=quanto_custa_valor, quanto_custa_texto=quanto_custa_texto)
        return _ok(roadmap=_fmt_roadmap(r))
    except Exception as e:
        return _erro(e)


@app.tool()
def roadmap_validar(id: int) -> dict:
    """Confere se a meta (o quê, como meço, hoje→meta, por quê, até quando) e o plano (quem, onde, como) estão redondos e devolve as
    perguntas que ainda faltam fazer ao Kenedy (uma por vez, na ordem). Custo é opcional: pergunte, mas aceite 'sem custo'."""
    try:
        r = R.obter_roadmap(id)
        v, p = R.validar_meta(r), R.validar_plano(r)
        return _ok(meta_completa=v["completo"], falta_responder=v["perguntas"],
                   plano_completo=p["completo"], falta_do_plano=p["perguntas"])
    except Exception as e:
        return _erro(e)


@app.tool()
def roadmap_painel(id: int = 0) -> dict:
    """Painel do roadmap pronto pro WhatsApp: 🎯 meta, 🚩 checkpoints, 📋 tarefas (✅ feita / ⏳ em dia / 🔴 atrasada) e 🔁 revisitas.
    id=0 mostra o resumo de todos os roadmaps. Cole o texto de 'painel_whatsapp' como está."""
    try:
        return _ok(painel_whatsapp=R.painel(id) if id else R.painel_geral())
    except Exception as e:
        return _erro(e)


# ---------- checkpoints ----------

@escrita
def roadmap_checkpoint_criar(roadmap_id: int, data: str, valor_alvo: str, por_que_existe: str, titulo: str = "") -> dict:
    """Marca uma parada do caminho: data ('AAAA-MM-DD'), valor_alvo (número) e por_que_existe (o que esta parada confere)."""
    try:
        cp = R.criar_checkpoint(roadmap_id, data, valor_alvo, por_que_existe, titulo)
        return _ok(checkpoint=cp)
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_checkpoint_editar(id: int, data: str = "", valor_alvo: str = "", por_que_existe: str = "", titulo: str = "") -> dict:
    """Altera um checkpoint ainda aberto (só os campos informados mudam)."""
    try:
        return _ok(checkpoint=R.atualizar_checkpoint(id, data, valor_alvo, por_que_existe, titulo))
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_checkpoint_fechar(id: int, valor_medido: str, hipotese: str = "", acao_titulo: str = "", acao_funcao: str = "",
                              acao_prazo: str = "", acao_pessoa: str = "", decisao: str = "", data_medicao: str = "",
                              acao_onde: str = "", acao_como: str = "", acao_custo_valor: str = "", acao_custo_texto: str = "") -> dict:
    """Fecha o checkpoint com o número medido. Bateu: segue e o número vira o novo ponto de partida.
    Não bateu: exige hipotese (o que travou) + nova ação com dono (acao_funcao: coordenação | secretaria | professor | pedagógico |
    direção | financeiro | vendas) e prazo ('AAAA-MM-DD'); a ação vira tarefa sozinha. Sem isso, devolve erro dizendo o que falta."""
    try:
        na = {"titulo": acao_titulo, "dono_funcao": acao_funcao, "prazo": acao_prazo, "dono_pessoa": acao_pessoa, "onde": acao_onde,
              "como": acao_como, "quanto_custa_valor": acao_custo_valor, "quanto_custa_texto": acao_custo_texto} if (acao_titulo or acao_funcao or acao_prazo) else None
        r = R.fechar_checkpoint(id, valor_medido, hipotese, na, decisao, data_medicao)
        return _ok(bateu=r["bateu"], novo_ponto_partida=r["novo_ponto_partida"], meta_batida=r["meta_batida"],
                   tarefa=_fmt_tarefa(r["tarefa"]) if r["tarefa"] else None,
                   painel_whatsapp=R.painel(r["checkpoint"]["roadmap_id"]))
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_medir(roadmap_id: int, valor: str, data: str = "", decisao: str = "") -> dict:
    """Registra uma medição do indicador (a volta aos dados) com a decisão tomada. data vazia = hoje. Não fecha checkpoint:
    pra isso use roadmap_checkpoint_fechar."""
    try:
        m = R.registrar_medicao(roadmap_id, valor, data, decisao)
        return _ok(medicao=m)
    except Exception as e:
        return _erro(e)


# ---------- tarefas ----------

@escrita
def roadmap_tarefa_criar(titulo: str, prazo: str, dono_funcao: str, urgente: bool = False, importante: bool = True,
                         roadmap_id: int = 0, checkpoint_id: int = 0, dono_pessoa: str = "", por_que: str = "", onde: str = "",
                         como: str = "", quanto_custa_valor: str = "", quanto_custa_texto: str = "", o_que: str = "") -> dict:
    """Cria uma ação completa: titulo (o quê), por_que, onde, prazo ('AAAA-MM-DD' = quando), dono_funcao/dono_pessoa (quem), como e
    quanto custa (quanto_custa_valor em R$ opcional + quanto_custa_texto). Sem dono_funcao e sem prazo a ferramenta recusa: ação sem
    dono e sem data não existe. Pergunte por_que/onde/como/custo antes de criar (custo pode ser 'sem custo').
    dono_funcao: coordenação | secretaria | professor | pedagógico | direção | financeiro | vendas.
    urgente/importante vêm da conversa (o Kenedy não vê esses nomes). O retorno traz acao_sugerida: fazer | agendar | delegar | eliminar.
    Se for 'delegar', ofereça passar pra função certa; se for 'eliminar', pergunte se vale mesmo manter."""
    try:
        t = R.criar_tarefa(titulo, prazo, dono_funcao, roadmap_id or None, checkpoint_id or None, dono_pessoa, urgente, importante,
                           o_que, por_que, onde, como, quanto_custa_valor, quanto_custa_texto)
        return _ok(tarefa=_fmt_tarefa(t))
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_tarefa_editar(id: int, titulo: str = "", por_que: str = "", onde: str = "", como: str = "", quanto_custa_valor: str = "",
                          quanto_custa_texto: str = "", o_que: str = "") -> dict:
    """Completa ou corrige os detalhes de uma ação aberta (só os campos informados mudam). Prazo e dono mudam por reprogramar/delegar."""
    try:
        return _ok(tarefa=_fmt_tarefa(R.atualizar_tarefa(id, titulo=titulo, o_que=o_que, por_que=por_que, onde=onde, como=como,
                                                         quanto_custa_valor=quanto_custa_valor, quanto_custa_texto=quanto_custa_texto)))
    except Exception as e:
        return _erro(e)


@app.tool()
def roadmap_tarefa_listar(roadmap_id: int = 0, status: str = "aberta", dono_funcao: str = "") -> dict:
    """Lista tarefas. status: aberta | feita | cancelada | vazio (todas). Filtros opcionais: roadmap_id, dono_funcao."""
    try:
        ts = R.listar_tarefas(roadmap_id or None, status, dono_funcao)
        return _ok(total=len(ts), tarefas=[_fmt_tarefa(t) for t in ts])
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_tarefa_concluir(id: int) -> dict:
    """Marca a tarefa como feita."""
    try:
        return _ok(tarefa=_fmt_tarefa(R.concluir_tarefa(id)))
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_tarefa_reprogramar(id: int, novo_prazo: str, motivo: str = "") -> dict:
    """Muda o prazo da tarefa ('AAAA-MM-DD'). O histórico guarda prazo antigo, novo e motivo; os avisos recomeçam pro prazo novo."""
    try:
        t = R.reprogramar_tarefa(id, novo_prazo, motivo)
        return _ok(tarefa=_fmt_tarefa(t), vezes_reprogramada=len(R.historico_tarefa(id)))
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_tarefa_delegar(id: int, funcao: str, pessoa: str = "", novo_prazo: str = "", motivo: str = "") -> dict:
    """Passa a tarefa pra outra função (e pessoa, se souber). Sem pessoa, usa a pessoa cadastrada pra função."""
    try:
        t = R.delegar_tarefa(id, funcao, pessoa, novo_prazo, motivo)
        return _ok(tarefa=_fmt_tarefa(t))
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_tarefa_cancelar(id: int, motivo: str = "") -> dict:
    """Cancela a tarefa (o registro fica guardado, some dos avisos)."""
    try:
        return _ok(tarefa=_fmt_tarefa(R.cancelar_tarefa(id, motivo)))
    except Exception as e:
        return _erro(e)


# ---------- rituais ----------

@escrita
def roadmap_ritual_criar(nome: str, recorrencia: str, hora: str = "09:00", dia_semana: str = "", dia_mes: int = 0, nesima: int = 0,
                         meses: str = "", duracao_min: int = 30, dono_funcao: str = "direção", pauta: str = "",
                         antecedencia_min: int = 60, roadmap_id: int = 0) -> dict:
    """Marca uma revisita fixa. recorrencia: semanal (dia_semana: segunda..domingo) | mensal (dia_mes) |
    mensal_nesima (dia_semana + nesima: 1 a 4, ou -1 pra última; ex.: 2ª quinta do mês) | trimestral (dia_mes + meses, padrão '3,6,9,12').
    dono_funcao: uma ou mais funções separadas por vírgula. pauta: itens separados por ';' ou quebra de linha.
    O Slash avisa antecedencia_min minutos antes, com a pauta."""
    try:
        r = R.criar_ritual(nome, recorrencia, hora, dia_semana or None, dia_mes or None, nesima or None, meses, duracao_min,
                           dono_funcao, pauta, antecedencia_min, roadmap_id or None)
        return _ok(ritual=_fmt_ritual(r))
    except Exception as e:
        return _erro(e)


@app.tool()
def roadmap_ritual_listar(roadmap_id: int = 0, incluir_inativos: bool = False) -> dict:
    """Lista as revisitas fixas com a próxima data."""
    try:
        rs = R.listar_rituais(roadmap_id or None, not incluir_inativos)
        return _ok(total=len(rs), rituais=[_fmt_ritual(r) for r in rs])
    except Exception as e:
        return _erro(e)


@escrita
def roadmap_ritual_editar(id: int, nome: str = "", hora: str = "", dia_semana: str = "", dia_mes: int = 0, nesima: int = 0,
                          meses: str = "", duracao_min: int = 0, dono_funcao: str = "", pauta: str = "",
                          antecedencia_min: int = 0, ativo: str = "") -> dict:
    """Altera um ritual (só os campos informados mudam). ativo='nao' desliga, ativo='sim' religa."""
    try:
        a = None if not ativo else (_norm_sim(ativo))
        r = R.editar_ritual(id, nome, hora, dia_semana or None, dia_mes or None, nesima or None, meses, duracao_min or None,
                            dono_funcao, pauta, antecedencia_min or None, a)
        return _ok(ritual=_fmt_ritual(r))
    except Exception as e:
        return _erro(e)


def _norm_sim(v):
    return R._norm(v) in ("sim", "s", "true", "1", "ligar", "ativo")


# ---------- funções ----------

@app.tool()
def roadmap_funcoes() -> dict:
    """Mostra quem ocupa cada função (coordenação, secretaria, professor, pedagógico, direção, financeiro, vendas)."""
    return _ok(funcoes=R.listar_funcoes())


@escrita
def roadmap_funcao_definir(funcao: str, pessoa: str) -> dict:
    """Define quem ocupa a função (pessoa vazia limpa). O dono é a função; se a pessoa mudar, o resto continua."""
    try:
        return _ok(funcoes=R.definir_funcao(funcao, pessoa))
    except Exception as e:
        return _erro(e)


if __name__ == "__main__":
    app.run()

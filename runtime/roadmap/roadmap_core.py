"""Motor de roadmap/acompanhamento do Slash (Kenedy Neves Estúdio). SQLite local, horário de Brasília.
Usado pelo conector MCP (roadmap_mcp.py) e pela rotina sem LLM (roadmap_lembretes.py).

Método: docs/CASA-ROADMAP-CANTO.md e docs/CASA-HTML-TEXTO.md (alicerce, andares, escada de volta).
Jargão (SMART, GUT, Eisenhower) vive só aqui dentro; nada disso aparece em texto pro Kenedy."""
import sqlite3, os, calendar, json
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Sao_Paulo")
DB = os.environ.get("SLASH_ROADMAP_DB", "/home/slash/roadmap/roadmap.db")

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["", "jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
FUNCOES = ("coordenação", "secretaria", "professor", "pedagógico", "direção", "financeiro", "vendas")
FUNCAO_DONA = "direção"
RECORRENCIAS = ("semanal", "mensal", "mensal_nesima", "trimestral")
STATUS_ROADMAP = ("rascunho", "ativo", "batida", "cancelado")
STATUS_CHECKPOINT = ("pendente", "segue", "ajustar")
STATUS_TAREFA = ("aberta", "feita", "cancelada")

# as 5 perguntas da meta, na ordem da conversa (texto fala com o Kenedy, sem jargão)
PERGUNTAS_META = {
    "o_que": "O quê, exatamente? (quem ou o que entra na conta)",
    "como_meço": "Como eu meço? (qual número e de onde ele vem)",
    "dá_pra_chegar": "Hoje está em quanto e onde você quer chegar?",
    "por_que_importa": "Por que isso importa pro estúdio?",
    "ate_quando": "Até quando? (data pra conferir a meta)",
}


def agora():
    return datetime.now(TZ).replace(second=0, microsecond=0)


def hoje():
    return agora().date()


def fmt_db(d):
    return d.strftime("%Y-%m-%d %H:%M")


def _norm(txt):
    t = (txt or "").strip().lower()
    for a, b in (("á", "a"), ("à", "a"), ("ã", "a"), ("â", "a"), ("é", "e"), ("ê", "e"), ("í", "i"),
                 ("ó", "o"), ("õ", "o"), ("ô", "o"), ("ú", "u"), ("ç", "c")):
        t = t.replace(a, b)
    return t


def conectar():
    pasta = os.path.dirname(DB)
    if pasta:
        os.makedirs(pasta, exist_ok=True)
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript("""
    CREATE TABLE IF NOT EXISTS funcoes (
      funcao TEXT PRIMARY KEY, pessoa TEXT
    );
    CREATE TABLE IF NOT EXISTS roadmaps (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      titulo TEXT NOT NULL,
      o_que TEXT, indicador TEXT, fonte TEXT, unidade TEXT DEFAULT '',
      ponto_partida REAL, ponto_partida_original REAL, meta REAL, prazo TEXT,
      por_que_importa TEXT,
      onde TEXT, como TEXT, dono_funcao TEXT, dono_pessoa TEXT,
      quanto_custa_valor REAL, quanto_custa_texto TEXT,
      g INTEGER, u INTEGER, t INTEGER, score INTEGER DEFAULT 0,
      status TEXT DEFAULT 'rascunho',
      criado_em TEXT, atualizado_em TEXT
    );
    CREATE TABLE IF NOT EXISTS checkpoints (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      roadmap_id INTEGER NOT NULL REFERENCES roadmaps(id),
      titulo TEXT, data TEXT NOT NULL, valor_alvo REAL, valor_medido REAL,
      status TEXT DEFAULT 'pendente', por_que_existe TEXT, hipotese TEXT,
      fechado_em TEXT
    );
    CREATE TABLE IF NOT EXISTS tarefas (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      roadmap_id INTEGER, checkpoint_id INTEGER,
      titulo TEXT NOT NULL,
      o_que TEXT, por_que TEXT, onde TEXT, como TEXT,
      quanto_custa_valor REAL, quanto_custa_texto TEXT,
      dono_funcao TEXT, dono_pessoa TEXT,
      prazo TEXT NOT NULL,
      urgente INTEGER DEFAULT 0, importante INTEGER DEFAULT 1,
      quadrante INTEGER, acao_sugerida TEXT,
      status TEXT DEFAULT 'aberta',
      concluida_em TEXT, motivo_cancelamento TEXT,
      criado_em TEXT, atualizado_em TEXT
    );
    CREATE TABLE IF NOT EXISTS reprogramacoes (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      tarefa_id INTEGER NOT NULL,
      prazo_anterior TEXT, prazo_novo TEXT,
      dono_funcao_anterior TEXT, dono_funcao_novo TEXT,
      dono_pessoa_anterior TEXT, dono_pessoa_novo TEXT,
      motivo TEXT, em TEXT
    );
    CREATE TABLE IF NOT EXISTS rituais (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      roadmap_id INTEGER,
      nome TEXT NOT NULL,
      recorrencia TEXT NOT NULL,   -- semanal | mensal | mensal_nesima | trimestral
      dia_semana INTEGER,          -- 0=segunda (semanal, mensal_nesima)
      dia_mes INTEGER,             -- mensal, trimestral
      nesima INTEGER,              -- 1..4 ou -1 (última), mensal_nesima
      meses TEXT,                  -- trimestral: '3,6,9,12'
      hora TEXT DEFAULT '09:00',
      duracao_min INTEGER DEFAULT 30,
      dono_funcao TEXT,            -- uma ou mais funções, separadas por vírgula
      pauta TEXT,
      antecedencia_min INTEGER DEFAULT 60,
      ativo INTEGER DEFAULT 1,
      criado_em TEXT, atualizado_em TEXT
    );
    CREATE TABLE IF NOT EXISTS medicoes (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      roadmap_id INTEGER NOT NULL, checkpoint_id INTEGER,
      indicador TEXT, valor REAL NOT NULL, data TEXT NOT NULL, decisao TEXT, criado_em TEXT
    );
    CREATE TABLE IF NOT EXISTS avisos (
      chave TEXT PRIMARY KEY, enviado_em TEXT
    );
    """)
    # bancos criados antes do 5W2H ganham as colunas novas
    for tab, cols in (("roadmaps", ("onde", "como", "dono_funcao", "dono_pessoa", "quanto_custa_valor REAL", "quanto_custa_texto")),
                      ("tarefas", ("o_que", "por_que", "onde", "como", "quanto_custa_valor REAL", "quanto_custa_texto"))):
        existentes = {r[1] for r in c.execute(f"PRAGMA table_info({tab})")}
        for col in cols:
            nome, _, tipo = col.partition(" ")
            if nome not in existentes:
                c.execute(f"ALTER TABLE {tab} ADD COLUMN {nome} {tipo or 'TEXT'}")
    # semeia só na primeira vez: INSERT (mesmo ignorado) pega trava de escrita e travaria conexões aninhadas
    if c.execute("SELECT COUNT(*) FROM funcoes").fetchone()[0] == 0:
        for f in FUNCOES:
            c.execute("INSERT OR IGNORE INTO funcoes(funcao, pessoa) VALUES(?, ?)", (f, "Kenedy" if f == FUNCAO_DONA else None))
        c.commit()
    return c


# ---------- utilidades ----------

def parse_data(txt, campo="data"):
    txt = (txt or "").strip()
    try:
        return datetime.strptime(txt[:10], "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"{campo} inválida: use 'AAAA-MM-DD' (horário de Brasília)")


def rotulo_data(d):
    if isinstance(d, str):
        d = parse_data(d)
    return f"{d.day:02d}/{MESES[d.month]}"


def rotulo_mes(d):
    if isinstance(d, str):
        d = parse_data(d)
    return f"{MESES[d.month]}/{str(d.year)[2:]}"


def num(v):
    """Número no formato do Kenedy: 74 / 74,5. None vira 'sem medida'."""
    if v is None:
        return "—"
    v = float(v)
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


def valor_un(v, unidade):
    if v is None:
        return "—"
    u = (unidade or "").strip()
    if u == "%":
        return f"{num(v)}%"
    return f"{num(v)} {u}".strip()


def _funcao(txt, permitir_vazio=False):
    n = _norm(txt)
    if not n:
        if permitir_vazio:
            return None
        return FUNCAO_DONA
    for f in FUNCOES:
        if _norm(f) == n:
            return f
    raise ValueError(f"função inválida: use {', '.join(FUNCOES)}")


def _funcoes_lista(txt):
    """'direção, coordenação' -> ['direção', 'coordenação'] (valida cada uma)."""
    out = []
    for p in str(txt or "").replace(";", ",").replace("+", ",").split(","):
        if p.strip():
            f = _funcao(p)
            if f not in out:
                out.append(f)
    return out


def _dia_semana(v):
    if isinstance(v, int):
        if 0 <= v <= 6:
            return v
        raise ValueError("dia da semana: 0 (segunda) a 6 (domingo)")
    n = _norm(str(v)).replace("-feira", "").replace(" feira", "")
    if n.isdigit() and 0 <= int(n) <= 6:
        return int(n)
    for i, d in enumerate(DIAS):
        if _norm(d) == n:
            return i
    raise ValueError("dia da semana inválido (segunda, terça, ..., domingo)")


def _hora(txt):
    txt = (txt or "09:00").strip().lower().replace("h", ":")
    if txt.endswith(":"):
        txt += "00"
    try:
        h = datetime.strptime(txt, "%H:%M")
    except ValueError:
        raise ValueError("hora inválida: use 'HH:MM'")
    return h.strftime("%H:%M")


def pessoa_da_funcao(funcao, c=None):
    own = c is None
    c = c or conectar()
    r = c.execute("SELECT pessoa FROM funcoes WHERE funcao=?", (funcao,)).fetchone()
    if own:
        c.close()
    return r["pessoa"] if r and r["pessoa"] else None


def quem(funcao, pessoa=None, c=None):
    """'secretaria (Lilly)' / 'secretaria' (sem pessoa definida)."""
    pessoa = pessoa or pessoa_da_funcao(funcao, c)
    return f"{funcao} ({pessoa})" if pessoa else (funcao or "—")


# ---------- funções (função -> pessoa) ----------

def definir_funcao(funcao, pessoa):
    f = _funcao(funcao)
    with conectar() as c:
        c.execute("UPDATE funcoes SET pessoa=? WHERE funcao=?", ((pessoa or "").strip() or None, f))
    return listar_funcoes()


def listar_funcoes():
    with conectar() as c:
        rows = {r["funcao"]: r["pessoa"] for r in c.execute("SELECT funcao, pessoa FROM funcoes")}
    return [{"funcao": f, "pessoa": rows.get(f)} for f in FUNCOES]


# ---------- meta: validar, priorizar ----------

def sentido(r):
    """'subir' se a meta é maior que o ponto de partida, 'descer' se menor."""
    if r.get("ponto_partida") is None or r.get("meta") is None:
        return "subir"
    return "descer" if float(r["meta"]) < float(r["ponto_partida"]) else "subir"


def validar_meta(r):
    """As 5 perguntas da meta. Devolve o que ainda falta responder (perguntas na fala do Kenedy)."""
    faltam = []
    if not (r.get("o_que") or "").strip():
        faltam.append("o_que")
    if not (r.get("indicador") or "").strip() or not (r.get("fonte") or "").strip():
        faltam.append("como_meço")
    pp, mt = r.get("ponto_partida"), r.get("meta")
    if pp is None or mt is None or float(pp) == float(mt):
        faltam.append("dá_pra_chegar")
    if not (r.get("por_que_importa") or "").strip():
        faltam.append("por_que_importa")
    prazo = r.get("prazo")
    ok_prazo = False
    if prazo:
        try:
            ok_prazo = parse_data(prazo) > hoje() or r.get("status") in ("ativo", "batida")
        except ValueError:
            ok_prazo = False
    if not ok_prazo:
        faltam.append("ate_quando")
    return {"completo": not faltam, "faltam": faltam, "perguntas": [PERGUNTAS_META[f] for f in faltam]}


def validar_plano(r):
    """Resto do plano (onde, como, quem). 'Quanto custa' é opcional: pergunta-se, mas pode ser zero/sem custo."""
    faltam = []
    if not (r.get("dono_funcao") or "").strip():
        faltam.append("quem")
    if not (r.get("onde") or "").strip():
        faltam.append("onde")
    if not (r.get("como") or "").strip():
        faltam.append("como")
    perguntas = {"quem": "Quem toca isso? (a função responsável)", "onde": "Onde isso acontece? (unidade, sala, sistema, canal)",
                 "como": "Como vai ser feito, em linhas gerais?"}
    return {"completo": not faltam, "faltam": faltam, "perguntas": [perguntas[f] for f in faltam]}


def _nota(v, nome):
    if v is None or v == "":
        return None
    v = int(v)
    if not 1 <= v <= 5:
        raise ValueError(f"{nome} vai de 1 a 5")
    return v


def calcular_score(g, u, t):
    if not (g and u and t):
        return 0
    return int(g) * int(u) * int(t)


def faixa(score):
    """Onde cai na fila (texto sem jargão)."""
    if score >= 60:
        return "primeiro da fila"
    if score >= 27:
        return "vem logo depois"
    if score >= 8:
        return "dá pra planejar"
    return "pode esperar"


def priorizar():
    """Roadmaps ativos/rascunho do maior pro menor (maior nota vai primeiro)."""
    with conectar() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT * FROM roadmaps WHERE status IN ('rascunho','ativo') ORDER BY score DESC, id")]
    for i, r in enumerate(rows, 1):
        r["posicao"] = i
        r["faixa"] = faixa(r["score"])
    return rows


# ---------- Eisenhower ----------

def classificar(urgente, importante, dono_funcao=FUNCAO_DONA):
    """Quadrante + ação sugerida. Não é da direção -> delegar (a menos que seja pra eliminar)."""
    urgente, importante = bool(urgente), bool(importante)
    if urgente and importante:
        q, acao = 1, "fazer"
    elif importante:
        q, acao = 2, "agendar"
    elif urgente:
        q, acao = 3, "delegar"
    else:
        q, acao = 4, "eliminar"
    if acao != "eliminar" and (dono_funcao or FUNCAO_DONA) != FUNCAO_DONA:
        acao = "delegar"
    return q, acao


# ---------- roadmap ----------

def obter_roadmap(rid, c=None):
    own = c is None
    c = c or conectar()
    r = c.execute("SELECT * FROM roadmaps WHERE id=?", (rid,)).fetchone()
    if own:
        c.close()
    if not r:
        raise ValueError(f"roadmap {rid} não existe")
    return dict(r)


def _status_pela_meta(r):
    if r.get("status") in ("batida", "cancelado"):
        return r["status"]
    return "ativo" if validar_meta(r)["completo"] else "rascunho"


def criar_roadmap(titulo, o_que="", indicador="", fonte="", ponto_partida=None, meta=None, prazo="",
                  por_que_importa="", gravidade=None, urgencia=None, tendencia=None, unidade="",
                  onde="", como="", dono_funcao="", dono_pessoa="", quanto_custa_valor=None, quanto_custa_texto=""):
    titulo = (titulo or "").strip()
    if not titulo:
        raise ValueError("título obrigatório")
    g, u, t = _nota(gravidade, "gravidade"), _nota(urgencia, "urgência"), _nota(tendencia, "tendência")
    if prazo:
        parse_data(prazo, "prazo")
    r = {"o_que": o_que, "indicador": indicador, "fonte": fonte, "ponto_partida": _f(ponto_partida),
         "meta": _f(meta), "prazo": prazo or None, "por_que_importa": por_que_importa, "status": "rascunho"}
    status = _status_pela_meta(r)
    n = fmt_db(agora())
    cv, ct = _custo(quanto_custa_valor, quanto_custa_texto)
    df = _funcao(dono_funcao, permitir_vazio=True)
    with conectar() as c:
        cur = c.execute(
            "INSERT INTO roadmaps(titulo,o_que,indicador,fonte,unidade,ponto_partida,ponto_partida_original,meta,prazo,por_que_importa,"
            "onde,como,dono_funcao,dono_pessoa,quanto_custa_valor,quanto_custa_texto,"
            "g,u,t,score,status,criado_em,atualizado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (titulo, o_que or None, indicador or None, fonte or None, unidade or "", r["ponto_partida"], r["ponto_partida"],
             r["meta"], prazo or None, por_que_importa or None, (onde or "").strip() or None, (como or "").strip() or None,
             df, (dono_pessoa or "").strip() or None, cv, ct,
             g, u, t, calcular_score(g, u, t), status, n, n))
        return obter_roadmap(cur.lastrowid, c)


def reais(v):
    """1200 -> 'R$ 1.200' · 49.9 -> 'R$ 49,90'."""
    if v is None:
        return ""
    v = float(v)
    if v == int(v):
        return "R$ " + f"{int(v):,}".replace(",", ".")
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def custo_txt(valor, texto):
    """Texto do 'quanto custa': valor e/ou explicação. Vazio quando não há."""
    partes = []
    if valor is not None:
        partes.append(reais(valor))
    if (texto or "").strip():
        partes.append(texto.strip())
    return " · ".join(partes)


def _custo(valor, texto):
    if isinstance(valor, str):
        valor = valor.strip().lower().replace("r$", "").replace(" ", "")
        if "," in valor:
            valor = valor.replace(".", "")
    return _f(valor), (texto or "").strip() or None


def _f(v):
    if v is None or v == "":
        return None
    if isinstance(v, str):
        v = v.strip().replace("%", "").replace(",", ".")
    return float(v)


def atualizar_roadmap(rid, **campos):
    r = obter_roadmap(rid)
    if r["status"] == "cancelado":
        raise ValueError(f"roadmap {rid} está cancelado")
    novos = {}
    for k, v in campos.items():
        if v is None or v == "":
            continue
        if k in ("ponto_partida", "meta"):
            novos[k] = _f(v)
        elif k in ("gravidade", "urgencia", "tendencia"):
            novos[{"gravidade": "g", "urgencia": "u", "tendencia": "t"}[k]] = _nota(v, k)
        elif k == "prazo":
            parse_data(v, "prazo")
            novos[k] = v.strip()
        elif k == "status":
            if v not in STATUS_ROADMAP:
                raise ValueError("status inválido")
            novos[k] = v
        elif k in ("titulo", "o_que", "indicador", "fonte", "unidade", "por_que_importa", "onde", "como", "dono_pessoa"):
            novos[k] = v.strip()
        elif k == "dono_funcao":
            novos[k] = _funcao(v)
        elif k == "quanto_custa_valor":
            novos[k] = _custo(v, "")[0]
        elif k == "quanto_custa_texto":
            novos[k] = v.strip()
    if not novos:
        return r
    r.update(novos)
    if "ponto_partida" in novos and r["ponto_partida_original"] is None:
        novos["ponto_partida_original"] = novos["ponto_partida"]
    novos["score"] = calcular_score(r["g"], r["u"], r["t"])
    novos["status"] = _status_pela_meta(r) if "status" not in campos else novos["status"]
    novos["atualizado_em"] = fmt_db(agora())
    with conectar() as c:
        c.execute(f"UPDATE roadmaps SET {', '.join(k + '=?' for k in novos)} WHERE id=?", (*novos.values(), rid))
        return obter_roadmap(rid, c)


def listar_roadmaps(status=""):
    with conectar() as c:
        if status:
            rows = c.execute("SELECT * FROM roadmaps WHERE status=? ORDER BY score DESC, id", (status,))
        else:
            rows = c.execute("SELECT * FROM roadmaps WHERE status!='cancelado' ORDER BY score DESC, id")
        return [dict(r) for r in rows]


# ---------- checkpoints ----------

def obter_checkpoint(cid, c=None):
    own = c is None
    c = c or conectar()
    r = c.execute("SELECT * FROM checkpoints WHERE id=?", (cid,)).fetchone()
    if own:
        c.close()
    if not r:
        raise ValueError(f"checkpoint {cid} não existe")
    return dict(r)


def criar_checkpoint(roadmap_id, data, valor_alvo=None, por_que_existe="", titulo=""):
    obter_roadmap(roadmap_id)
    d = parse_data(data)
    with conectar() as c:
        cur = c.execute(
            "INSERT INTO checkpoints(roadmap_id,titulo,data,valor_alvo,por_que_existe) VALUES(?,?,?,?,?)",
            (roadmap_id, (titulo or "").strip() or None, d.isoformat(), _f(valor_alvo), (por_que_existe or "").strip() or None))
        return obter_checkpoint(cur.lastrowid, c)


def atualizar_checkpoint(cid, data="", valor_alvo=None, por_que_existe="", titulo=""):
    cp = obter_checkpoint(cid)
    if cp["fechado_em"]:
        raise ValueError(f"checkpoint {cid} já foi fechado")
    novos = {}
    if data:
        novos["data"] = parse_data(data).isoformat()
    if valor_alvo not in (None, ""):
        novos["valor_alvo"] = _f(valor_alvo)
    if por_que_existe:
        novos["por_que_existe"] = por_que_existe.strip()
    if titulo:
        novos["titulo"] = titulo.strip()
    if not novos:
        return cp
    with conectar() as c:
        c.execute(f"UPDATE checkpoints SET {', '.join(k + '=?' for k in novos)} WHERE id=?", (*novos.values(), cid))
        return obter_checkpoint(cid, c)


def listar_checkpoints(roadmap_id):
    with conectar() as c:
        return [dict(r) for r in c.execute("SELECT * FROM checkpoints WHERE roadmap_id=? ORDER BY data, id", (roadmap_id,))]


def bateu(valor, alvo, sent):
    if valor is None or alvo is None:
        return False
    return float(valor) <= float(alvo) if sent == "descer" else float(valor) >= float(alvo)


def registrar_medicao(roadmap_id, valor, data="", decisao="", checkpoint_id=None, c=None):
    """Escada de volta: guarda o número medido (e a decisão tomada) com data."""
    own = c is None
    c = c or conectar()
    r = obter_roadmap(roadmap_id, c)
    d = parse_data(data, "data") if data else hoje()
    try:
        cur = c.execute(
            "INSERT INTO medicoes(roadmap_id,checkpoint_id,indicador,valor,data,decisao,criado_em) VALUES(?,?,?,?,?,?,?)",
            (roadmap_id, checkpoint_id, r["indicador"], _f(valor), d.isoformat(), (decisao or "").strip() or None, fmt_db(agora())))
        if own:
            c.commit()
        return dict(c.execute("SELECT * FROM medicoes WHERE id=?", (cur.lastrowid,)).fetchone())
    finally:
        if own:
            c.close()


def listar_medicoes(roadmap_id):
    with conectar() as c:
        return [dict(r) for r in c.execute("SELECT * FROM medicoes WHERE roadmap_id=? ORDER BY data, id", (roadmap_id,))]


def fechar_checkpoint(cid, valor_medido, hipotese="", nova_acao=None, decisao="", data=""):
    """Bateu: segue e o valor medido vira o novo ponto de partida.
    Não bateu: exige hipótese + nova ação (titulo, dono_funcao, prazo) e marca 'ajustar'."""
    cp = obter_checkpoint(cid)
    if cp["fechado_em"]:
        raise ValueError(f"checkpoint {cid} já foi fechado")
    if cp["valor_alvo"] is None:
        raise ValueError("checkpoint sem valor alvo: defina o alvo antes de fechar")
    valor = _f(valor_medido)
    if valor is None:
        raise ValueError("informe o valor medido")
    r = obter_roadmap(cp["roadmap_id"])
    sent = sentido(r)
    ok = bateu(valor, cp["valor_alvo"], sent)
    hip = (hipotese or "").strip()
    tarefa = None
    if not ok:
        na = nova_acao or {}
        faltou = [k for k in ("titulo", "dono_funcao", "prazo") if not str(na.get(k) or "").strip()]
        if not hip or faltou:
            partes = []
            if not hip:
                partes.append("a hipótese do que travou")
            if faltou:
                partes.append("a nova ação com dono e prazo")
            raise ValueError("não bateu: falta " + " e ".join(partes))
        parse_data(na["prazo"], "prazo da nova ação")
        _funcao(na["dono_funcao"])
    n = fmt_db(agora())
    with conectar() as c:
        c.execute("UPDATE checkpoints SET valor_medido=?, status=?, hipotese=?, fechado_em=? WHERE id=?",
                  (valor, "segue" if ok else "ajustar", hip or None, n, cid))
        registrar_medicao(cp["roadmap_id"], valor, data,
                          decisao or ("bateu: segue" if ok else f"não bateu: {hip}"), cid, c=c)
        novo_pp = None
        meta_batida = False
        if ok:
            c.execute("UPDATE roadmaps SET ponto_partida=?, atualizado_em=? WHERE id=?", (valor, n, cp["roadmap_id"]))
            novo_pp = valor
            if r["meta"] is not None and bateu(valor, r["meta"], sent):
                c.execute("UPDATE roadmaps SET status='batida' WHERE id=?", (cp["roadmap_id"],))
                meta_batida = True
    if not ok:
        na = nova_acao
        tarefa = criar_tarefa(na["titulo"], na["prazo"], na.get("dono_funcao"), roadmap_id=cp["roadmap_id"], checkpoint_id=cid,
                              dono_pessoa=na.get("dono_pessoa", ""), urgente=bool(na.get("urgente", True)), importante=True,
                              por_que=na.get("por_que") or f"não bateu o checkpoint: {hip}", onde=na.get("onde", ""),
                              como=na.get("como", ""), quanto_custa_valor=na.get("quanto_custa_valor"),
                              quanto_custa_texto=na.get("quanto_custa_texto", ""))
    return {"bateu": ok, "checkpoint": obter_checkpoint(cid), "novo_ponto_partida": novo_pp,
            "meta_batida": meta_batida, "tarefa": tarefa}


# ---------- tarefas ----------

def obter_tarefa(tid, c=None):
    own = c is None
    c = c or conectar()
    r = c.execute("SELECT * FROM tarefas WHERE id=?", (tid,)).fetchone()
    if own:
        c.close()
    if not r:
        raise ValueError(f"tarefa {tid} não existe")
    return dict(r)


def criar_tarefa(titulo, prazo, dono_funcao="", roadmap_id=None, checkpoint_id=None, dono_pessoa="",
                 urgente=False, importante=True, o_que="", por_que="", onde="", como="",
                 quanto_custa_valor=None, quanto_custa_texto=""):
    """Ação completa: o quê (título), por quê, onde, quando (prazo), quem (função + pessoa), como e quanto custa.
    Sem quem e sem quando não nasce: ação sem dono e sem data é só desejo."""
    titulo = (titulo or "").strip()
    if not titulo:
        raise ValueError("título obrigatório")
    if not str(prazo or "").strip():
        raise ValueError("falta o quando: toda ação precisa de prazo")
    if not (dono_funcao or "").strip():
        raise ValueError("falta o quem: toda ação precisa de uma função dona")
    p = parse_data(prazo, "prazo")
    f = _funcao(dono_funcao)
    cv, ct = _custo(quanto_custa_valor, quanto_custa_texto)
    if checkpoint_id:
        cp = obter_checkpoint(checkpoint_id)
        roadmap_id = roadmap_id or cp["roadmap_id"]
    if roadmap_id:
        obter_roadmap(roadmap_id)
    q, acao = classificar(urgente, importante, f)
    n = fmt_db(agora())
    with conectar() as c:
        cur = c.execute(
            "INSERT INTO tarefas(roadmap_id,checkpoint_id,titulo,o_que,por_que,onde,como,quanto_custa_valor,quanto_custa_texto,"
            "dono_funcao,dono_pessoa,prazo,urgente,importante,quadrante,acao_sugerida,criado_em,atualizado_em) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (roadmap_id, checkpoint_id, titulo, (o_que or "").strip() or None, (por_que or "").strip() or None,
             (onde or "").strip() or None, (como or "").strip() or None, cv, ct,
             f, (dono_pessoa or "").strip() or None, p.isoformat(),
             int(bool(urgente)), int(bool(importante)), q, acao, n, n))
        return obter_tarefa(cur.lastrowid, c)


def _tarefa_aberta(tid):
    t = obter_tarefa(tid)
    if t["status"] != "aberta":
        raise ValueError(f"tarefa {tid} está {t['status']}")
    return t


def atualizar_tarefa(tid, titulo="", urgente=None, importante=None, o_que="", por_que="", onde="", como="",
                     quanto_custa_valor=None, quanto_custa_texto=""):
    t = _tarefa_aberta(tid)
    novos = {}
    if titulo:
        novos["titulo"] = titulo.strip()
    for k, v in (("o_que", o_que), ("por_que", por_que), ("onde", onde), ("como", como), ("quanto_custa_texto", quanto_custa_texto)):
        if (v or "").strip():
            novos[k] = v.strip()
    if quanto_custa_valor not in (None, ""):
        novos["quanto_custa_valor"] = _custo(quanto_custa_valor, "")[0]
    u = t["urgente"] if urgente is None else int(bool(urgente))
    i = t["importante"] if importante is None else int(bool(importante))
    q, acao = classificar(u, i, t["dono_funcao"])
    novos.update(urgente=u, importante=i, quadrante=q, acao_sugerida=acao, atualizado_em=fmt_db(agora()))
    with conectar() as c:
        c.execute(f"UPDATE tarefas SET {', '.join(k + '=?' for k in novos)} WHERE id=?", (*novos.values(), tid))
        return obter_tarefa(tid, c)


def _log_reprog(c, antes, depois, motivo):
    c.execute(
        "INSERT INTO reprogramacoes(tarefa_id,prazo_anterior,prazo_novo,dono_funcao_anterior,dono_funcao_novo,"
        "dono_pessoa_anterior,dono_pessoa_novo,motivo,em) VALUES(?,?,?,?,?,?,?,?,?)",
        (antes["id"], antes["prazo"], depois["prazo"], antes["dono_funcao"], depois["dono_funcao"],
         antes["dono_pessoa"], depois["dono_pessoa"], (motivo or "").strip() or None, fmt_db(agora())))


def reprogramar_tarefa(tid, novo_prazo, motivo=""):
    t = _tarefa_aberta(tid)
    p = parse_data(novo_prazo, "novo prazo")
    depois = {**t, "prazo": p.isoformat()}
    with conectar() as c:
        c.execute("UPDATE tarefas SET prazo=?, atualizado_em=? WHERE id=?", (depois["prazo"], fmt_db(agora()), tid))
        _log_reprog(c, t, depois, motivo)
        return obter_tarefa(tid, c)


def delegar_tarefa(tid, funcao, pessoa="", novo_prazo="", motivo=""):
    t = _tarefa_aberta(tid)
    f = _funcao(funcao)
    depois = {**t, "dono_funcao": f, "dono_pessoa": (pessoa or "").strip() or None}
    if novo_prazo:
        depois["prazo"] = parse_data(novo_prazo, "novo prazo").isoformat()
    q, acao = classificar(t["urgente"], t["importante"], f)
    with conectar() as c:
        c.execute("UPDATE tarefas SET dono_funcao=?, dono_pessoa=?, prazo=?, quadrante=?, acao_sugerida=?, atualizado_em=? WHERE id=?",
                  (f, depois["dono_pessoa"], depois["prazo"], q, acao, fmt_db(agora()), tid))
        _log_reprog(c, t, depois, motivo or f"passou pra {f}")
        return obter_tarefa(tid, c)


def concluir_tarefa(tid):
    _tarefa_aberta(tid)
    n = fmt_db(agora())
    with conectar() as c:
        c.execute("UPDATE tarefas SET status='feita', concluida_em=?, atualizado_em=? WHERE id=?", (n, n, tid))
        return obter_tarefa(tid, c)


def cancelar_tarefa(tid, motivo=""):
    _tarefa_aberta(tid)
    with conectar() as c:
        c.execute("UPDATE tarefas SET status='cancelada', motivo_cancelamento=?, atualizado_em=? WHERE id=?",
                  ((motivo or "").strip() or None, fmt_db(agora()), tid))
        return obter_tarefa(tid, c)


def listar_tarefas(roadmap_id=None, status="aberta", dono_funcao=""):
    q, args = "SELECT * FROM tarefas WHERE 1=1", []
    if roadmap_id:
        q += " AND roadmap_id=?"
        args.append(roadmap_id)
    if status:
        q += " AND status=?"
        args.append(status)
    if dono_funcao:
        q += " AND dono_funcao=?"
        args.append(_funcao(dono_funcao))
    with conectar() as c:
        return [dict(r) for r in c.execute(q + " ORDER BY prazo, id", args)]


def historico_tarefa(tid):
    with conectar() as c:
        return [dict(r) for r in c.execute("SELECT * FROM reprogramacoes WHERE tarefa_id=? ORDER BY id", (tid,))]


# ---------- rituais ----------

def obter_ritual(rid, c=None):
    own = c is None
    c = c or conectar()
    r = c.execute("SELECT * FROM rituais WHERE id=?", (rid,)).fetchone()
    if own:
        c.close()
    if not r:
        raise ValueError(f"ritual {rid} não existe")
    return dict(r)


def criar_ritual(nome, recorrencia, hora="09:00", dia_semana=None, dia_mes=None, nesima=None, meses="",
                 duracao_min=30, dono_funcao="", pauta="", antecedencia_min=60, roadmap_id=None):
    """recorrencia: semanal (dia_semana) | mensal (dia_mes) | mensal_nesima (dia_semana + nesima) |
    trimestral (dia_mes + meses, padrão 3,6,9,12)."""
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("nome obrigatório")
    rec = _norm(recorrencia).replace(" ", "_").replace("-", "_")
    if rec not in RECORRENCIAS:
        raise ValueError(f"recorrência inválida: use {', '.join(RECORRENCIAS)}")
    ds = _dia_semana(dia_semana) if dia_semana not in (None, "") else None
    dm = int(dia_mes) if dia_mes not in (None, "") else None
    ns = int(nesima) if nesima not in (None, "") else None
    if rec in ("semanal", "mensal_nesima") and ds is None:
        raise ValueError("informe o dia da semana")
    if rec == "mensal_nesima" and ns not in (1, 2, 3, 4, -1):
        raise ValueError("nesima: 1 a 4 (ou -1 pra última)")
    if rec in ("mensal", "trimestral") and not (dm and 1 <= dm <= 31):
        raise ValueError("informe o dia do mês (1 a 31)")
    ms = ""
    if rec == "trimestral":
        lista = [int(x) for x in str(meses or "3,6,9,12").replace(";", ",").split(",") if x.strip()]
        if not lista or any(not 1 <= x <= 12 for x in lista):
            raise ValueError("meses inválidos (1 a 12, separados por vírgula)")
        ms = ",".join(map(str, sorted(set(lista))))
    funcs = ", ".join(_funcoes_lista(dono_funcao) or [FUNCAO_DONA])
    if roadmap_id:
        obter_roadmap(roadmap_id)
    n = fmt_db(agora())
    with conectar() as c:
        cur = c.execute(
            "INSERT INTO rituais(roadmap_id,nome,recorrencia,dia_semana,dia_mes,nesima,meses,hora,duracao_min,dono_funcao,pauta,"
            "antecedencia_min,criado_em,atualizado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (roadmap_id, nome, rec, ds, dm, ns, ms, _hora(hora), int(duracao_min), funcs, (pauta or "").strip() or None,
             int(antecedencia_min), n, n))
        return obter_ritual(cur.lastrowid, c)


def editar_ritual(rid, nome="", hora="", dia_semana=None, dia_mes=None, nesima=None, meses="", duracao_min=None,
                  dono_funcao="", pauta="", antecedencia_min=None, ativo=None):
    obter_ritual(rid)
    novos = {}
    if nome:
        novos["nome"] = nome.strip()
    if hora:
        novos["hora"] = _hora(hora)
    if dia_semana not in (None, ""):
        novos["dia_semana"] = _dia_semana(dia_semana)
    if dia_mes not in (None, ""):
        novos["dia_mes"] = int(dia_mes)
    if nesima not in (None, ""):
        novos["nesima"] = int(nesima)
    if meses:
        novos["meses"] = ",".join(sorted({str(int(x)) for x in str(meses).split(",") if x.strip()}, key=int))
    if duracao_min not in (None, ""):
        novos["duracao_min"] = int(duracao_min)
    if dono_funcao:
        novos["dono_funcao"] = ", ".join(_funcoes_lista(dono_funcao))
    if pauta:
        novos["pauta"] = pauta.strip()
    if antecedencia_min not in (None, ""):
        novos["antecedencia_min"] = int(antecedencia_min)
    if ativo is not None:
        novos["ativo"] = int(bool(ativo))
    if not novos:
        return obter_ritual(rid)
    novos["atualizado_em"] = fmt_db(agora())
    with conectar() as c:
        c.execute(f"UPDATE rituais SET {', '.join(k + '=?' for k in novos)} WHERE id=?", (*novos.values(), rid))
        return obter_ritual(rid, c)


def listar_rituais(roadmap_id=None, so_ativos=True):
    q, args = "SELECT * FROM rituais WHERE 1=1", []
    if so_ativos:
        q += " AND ativo=1"
    if roadmap_id:
        q += " AND roadmap_id=?"
        args.append(roadmap_id)
    with conectar() as c:
        return [dict(r) for r in c.execute(q + " ORDER BY id", args)]


def _nesimo_dia(ano, mes, dia_semana, n):
    """Data da n-ésima (ou última, n=-1) ocorrência do dia da semana no mês."""
    ultimo = calendar.monthrange(ano, mes)[1]
    dias = [date(ano, mes, d) for d in range(1, ultimo + 1) if date(ano, mes, d).weekday() == dia_semana]
    if n == -1:
        return dias[-1]
    return dias[n - 1] if n <= len(dias) else None


def cai_no_dia(rit, d):
    rec = rit["recorrencia"]
    if rec == "semanal":
        return d.weekday() == rit["dia_semana"]
    if rec in ("mensal", "trimestral"):
        if rec == "trimestral" and d.month not in [int(x) for x in rit["meses"].split(",")]:
            return False
        return d.day == min(rit["dia_mes"], calendar.monthrange(d.year, d.month)[1])
    if rec == "mensal_nesima":
        return _nesimo_dia(d.year, d.month, rit["dia_semana"], rit["nesima"]) == d
    return False


def ocorrencias_ritual(rit, de, ate):
    """Ocorrências (datetime) do ritual entre dois datetimes."""
    h, m = map(int, rit["hora"].split(":"))
    out, d = [], de.date()
    while d <= ate.date():
        if cai_no_dia(rit, d):
            dt = datetime(d.year, d.month, d.day, h, m, tzinfo=TZ)
            if de <= dt <= ate:
                out.append(dt)
        d += timedelta(days=1)
    return out


def proxima_ocorrencia(rit, a_partir=None):
    n = a_partir or agora()
    for dias in (35, 130, 400):
        o = ocorrencias_ritual(rit, n, n + timedelta(days=dias))
        if o:
            return o[0]
    return None


def descricao_recorrencia(rit):
    hh, mm = map(int, rit["hora"].split(":"))
    h = f"{hh}h" if mm == 0 else f"{hh}h{mm:02d}"
    rec = rit["recorrencia"]
    if rec == "semanal":
        return f"toda {DIAS[rit['dia_semana']]} às {h}"
    if rec == "mensal":
        return f"todo dia {rit['dia_mes']} às {h}"
    if rec == "mensal_nesima":
        ord_ = "última" if rit["nesima"] == -1 else f"{rit['nesima']}ª"
        return f"{ord_} {DIAS[rit['dia_semana']]} do mês às {h}"
    meses = " · ".join(MESES[int(x)] for x in rit["meses"].split(","))
    return f"dia {rit['dia_mes']} de {meses} às {h}"


# ---------- painel (texto pro WhatsApp) ----------

def _situacao_tarefa(t, ref=None):
    ref = ref or hoje()
    if t["status"] == "feita":
        return "✅"
    if t["status"] == "cancelada":
        return "⚪"
    return "🔴" if parse_data(t["prazo"]) < ref else "⏳"


def _prazo_humano(prazo, ref=None):
    ref = ref or hoje()
    d = parse_data(prazo)
    delta = (d - ref).days
    if delta == 0:
        return "hoje"
    if delta == 1:
        return "amanhã"
    if delta == -1:
        return "ontem"
    return f"{DIAS[d.weekday()][:3]}, {rotulo_data(d)}" if 0 < delta < 7 else rotulo_data(d)


def linha_tarefa(t, com_id=True):
    s = f"{_situacao_tarefa(t)} {t['titulo']}"
    resto = f"{quem(t['dono_funcao'], t['dono_pessoa'])} · {_prazo_humano(t['prazo'])}"
    if t["status"] == "aberta":
        s += f"\n    _{resto}_" + (f" `#{t['id']}`" if com_id else "")
        custo = custo_txt(t.get("quanto_custa_valor"), t.get("quanto_custa_texto"))
        if custo:
            s += f"\n    💰 {custo}"
    return s


def painel(rid, max_tarefas=8):
    r = obter_roadmap(rid)
    un = r["unidade"]
    cps = listar_checkpoints(rid)
    ref = hoje()
    linhas = [f"🎯 *{r['titulo'].upper()}*"]
    if r["status"] == "batida":
        linhas[0] += " ✅ meta batida"
    elif r["status"] == "rascunho":
        linhas[0] += " _(rascunho)_"
    linhas.append(f"{valor_un(r['ponto_partida'], un)} → *{valor_un(r['meta'], un)}*"
                  + (f" até {rotulo_mes(r['prazo'])}" if r["prazo"] else ""))
    sub = []
    if r["indicador"]:
        sub.append(f"Medido: {r['indicador']}" + (f" ({r['fonte']})" if r["fonte"] else ""))
    if sub:
        linhas.append("_" + " · ".join(sub) + "_")
    if r["por_que_importa"]:
        linhas.append(f"_Por que importa: {r['por_que_importa']}_")
    if r.get("dono_funcao"):
        linhas.append(f"_Dono: {quem(r['dono_funcao'], r.get('dono_pessoa'))}_" + (f" · _{r['onde']}_" if r.get("onde") else ""))
    elif r.get("onde"):
        linhas.append(f"_Onde: {r['onde']}_")
    if r.get("como"):
        linhas.append(f"_Como: {r['como']}_")
    custo = custo_txt(r.get("quanto_custa_valor"), r.get("quanto_custa_texto"))
    if custo:
        linhas.append(f"💰 {custo}")
    if cps:
        linhas += ["", "🚩 *CHECKPOINTS*"]
        for cp in cps:
            d = parse_data(cp["data"])
            if cp["fechado_em"]:
                ic = "✅" if cp["status"] == "segue" else "🔴"
                txt = f"{ic} {rotulo_mes(d)} · alvo {valor_un(cp['valor_alvo'], un)} · deu *{valor_un(cp['valor_medido'], un)}*"
            else:
                ic = "🔴" if d < ref else "⏳"
                txt = f"{ic} {rotulo_mes(d)} · alvo {valor_un(cp['valor_alvo'], un)}"
                if d < ref:
                    txt += " _(falta medir)_"
            if cp["titulo"]:
                txt += f" · {cp['titulo']}"
            linhas.append(txt)
    abertas = listar_tarefas(rid, "aberta")
    feitas = listar_tarefas(rid, "feita")
    if abertas or feitas:
        linhas += ["", "📋 *TAREFAS*"]
        for t in abertas[:max_tarefas]:
            linhas.append(linha_tarefa(t))
        if len(abertas) > max_tarefas:
            linhas.append(f"_+{len(abertas) - max_tarefas} depois dessas_")
        if feitas:
            linhas.append(f"✅ {len(feitas)} feita{'s' if len(feitas) > 1 else ''}")
    rits = listar_rituais(rid)
    if rits:
        linhas += ["", "🔁 *REVISITAS*"]
        for ri in rits:
            linhas.append(f"• {ri['nome']} · {descricao_recorrencia(ri)} ({ri['duracao_min']} min)")
    return "\n".join(linhas)


def painel_geral():
    """Visão curta de todos os roadmaps ativos, na ordem da fila."""
    rs = [r for r in priorizar()]
    if not rs:
        return "🎯 *ROADMAPS*\n\nNenhum roadmap aberto ainda."
    linhas = ["🎯 *ROADMAPS*", ""]
    for r in rs:
        ab = listar_tarefas(r["id"], "aberta")
        atrasadas = [t for t in ab if parse_data(t["prazo"]) < hoje()]
        sit = f"🔴 {len(atrasadas)} atrasada{'s' if len(atrasadas) > 1 else ''}" if atrasadas else (f"⏳ {len(ab)} em andamento" if ab else "⏳ sem tarefa aberta")
        linhas.append(f"{r['posicao']}. *{r['titulo']}* · {valor_un(r['ponto_partida'], r['unidade'])} → {valor_un(r['meta'], r['unidade'])}"
                      + (f" ({rotulo_mes(r['prazo'])})" if r["prazo"] else "") + f"\n    _{sit} · `#{r['id']}`_")
    return "\n".join(linhas)

"""Agenda própria do Slash (Kenedy Neves Estúdio). SQLite local, horário de Brasília.
Usado pelo conector MCP (agenda_mcp.py) e pelas rotinas sem LLM (scripts de cron)."""
import sqlite3, os, calendar
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Sao_Paulo")
DB = os.environ.get("SLASH_AGENDA_DB", "/home/slash/agenda/agenda.db")
RECORRENCIAS = ("", "diaria", "semanal", "mensal", "anual")
CATEGORIAS = ("compromisso", "conta", "reuniao", "evento", "tarefa", "aniversario")
AREAS = ("pessoal", "estudio")
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["", "jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def agora():
    return datetime.now(TZ).replace(second=0, microsecond=0)


def conectar():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript("""
    CREATE TABLE IF NOT EXISTS eventos (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      titulo TEXT NOT NULL,
      inicio TEXT NOT NULL,          -- 'YYYY-MM-DD HH:MM' Brasília
      fim TEXT,
      dia_inteiro INTEGER DEFAULT 0,
      local TEXT, notas TEXT,
      categoria TEXT DEFAULT 'compromisso',
      area TEXT DEFAULT 'pessoal',
      lembretes TEXT DEFAULT '60',   -- minutos antes, separados por vírgula
      recorrencia TEXT DEFAULT '',
      ate TEXT,                      -- fim da recorrência 'YYYY-MM-DD'
      cancelado INTEGER DEFAULT 0,
      criado_em TEXT, atualizado_em TEXT, criado_por TEXT
    );
    CREATE TABLE IF NOT EXISTS avisos (
      evento_id INTEGER, ocorrencia TEXT, lembrete_min INTEGER, enviado_em TEXT,
      PRIMARY KEY (evento_id, ocorrencia, lembrete_min)
    );
    """)
    cols = [r[1] for r in c.execute("PRAGMA table_info(eventos)")]
    if "area" not in cols:
        c.execute("ALTER TABLE eventos ADD COLUMN area TEXT DEFAULT 'pessoal'")
    return c


def _area(a):
    a = (a or "pessoal").strip().lower().replace("ú", "u")
    if a in ("empresa", "escola", "estudio", "trabalho", "kne"):
        return "estudio"
    if a != "pessoal":
        raise ValueError("area inválida: use pessoal ou estudio")
    return a


def parse_dt(txt, campo="inicio"):
    txt = (txt or "").strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            d = datetime.strptime(txt[:16] if fmt.endswith("%M") else txt[:10], fmt)
            return d.replace(tzinfo=TZ), fmt == "%Y-%m-%d"
        except ValueError:
            continue
    raise ValueError(f"{campo} inválido: use 'AAAA-MM-DD HH:MM' (horário de Brasília) ou 'AAAA-MM-DD' pra dia inteiro")


def fmt_db(d):
    return d.strftime("%Y-%m-%d %H:%M")


def _lembretes(txt):
    out = []
    for p in str(txt or "").replace(";", ",").split(","):
        p = p.strip()
        if p:
            n = int(p)
            if n < 0 or n > 60 * 24 * 30:
                raise ValueError("lembrete fora do intervalo (0 a 43200 minutos)")
            out.append(n)
    return sorted(set(out), reverse=True)


def _somar_mes(d, n):
    m = d.month - 1 + n
    a = d.year + m // 12
    m = m % 12 + 1
    dia = min(d.day, calendar.monthrange(a, m)[1])
    return d.replace(year=a, month=m, day=dia)


def ocorrencias(ev, de, ate):
    """Ocorrências (datetime) do evento entre de e ate (inclusive)."""
    ini, _ = parse_dt(ev["inicio"])
    rec = ev["recorrencia"] or ""
    limite = None
    if ev["ate"]:
        limite = datetime.strptime(ev["ate"], "%Y-%m-%d").replace(tzinfo=TZ, hour=23, minute=59)
    out, d, i = [], ini, 0
    while d <= ate and i < 5000:
        if limite and d > limite:
            break
        if d >= de:
            out.append(d)
        if not rec:
            break
        i += 1
        if rec == "diaria":
            d = ini + timedelta(days=i)
        elif rec == "semanal":
            d = ini + timedelta(weeks=i)
        elif rec == "mensal":
            d = _somar_mes(ini, i)
        elif rec == "anual":
            d = _somar_mes(ini, 12 * i)
        else:
            break
    return out


def adicionar(titulo, inicio, fim="", local="", notas="", categoria="compromisso", lembretes="60",
              recorrencia="", ate="", criado_por="slash", area="pessoal"):
    titulo = (titulo or "").strip()
    if not titulo:
        raise ValueError("título obrigatório")
    ini, dia_inteiro = parse_dt(inicio)
    if fim:
        f, _ = parse_dt(fim, "fim")
        if f < ini:
            raise ValueError("fim antes do início")
        fim = fmt_db(f)
    recorrencia = (recorrencia or "").strip().lower()
    if recorrencia not in RECORRENCIAS:
        raise ValueError(f"recorrência inválida: use {', '.join(r or 'vazio' for r in RECORRENCIAS)}")
    categoria = (categoria or "compromisso").strip().lower()
    if categoria not in CATEGORIAS:
        categoria = "compromisso"
    area = _area(area)
    lem = _lembretes(lembretes if lembretes != "" else "60")
    if dia_inteiro and lembretes in ("", "60"):
        lem = [0]  # dia inteiro: avisa no horário da rotina da manhã
    if ate:
        datetime.strptime(ate, "%Y-%m-%d")
    agora_txt = fmt_db(agora())
    with conectar() as c:
        cur = c.execute(
            "INSERT INTO eventos(titulo,inicio,fim,dia_inteiro,local,notas,categoria,area,lembretes,recorrencia,ate,criado_em,atualizado_em,criado_por)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (titulo, fmt_db(ini), fim or None, 1 if dia_inteiro else 0, local or None, notas or None, categoria, area,
             ",".join(map(str, lem)), recorrencia, ate or None, agora_txt, agora_txt, criado_por))
        return obter(cur.lastrowid, c)


def obter(eid, c=None):
    own = c is None
    c = c or conectar()
    r = c.execute("SELECT * FROM eventos WHERE id=?", (eid,)).fetchone()
    if own:
        c.close()
    if not r:
        raise ValueError(f"evento {eid} não existe")
    return dict(r)


def editar(eid, **campos):
    ev = obter(eid)
    if ev["cancelado"]:
        raise ValueError(f"evento {eid} está cancelado")
    novos = {}
    for k, v in campos.items():
        if v is None or v == "":
            continue
        if k in ("inicio", "fim"):
            d, inteiro = parse_dt(v, k)
            novos[k] = fmt_db(d)
            if k == "inicio":
                novos["dia_inteiro"] = 1 if inteiro else 0
        elif k == "lembretes":
            novos[k] = ",".join(map(str, _lembretes(v)))
        elif k == "recorrencia":
            v = v.strip().lower()
            if v == "nenhuma":
                v = ""
            if v not in RECORRENCIAS:
                raise ValueError("recorrência inválida")
            novos[k] = v
        elif k == "area":
            novos[k] = _area(v)
        elif k in ("titulo", "local", "notas", "categoria", "ate"):
            novos[k] = v.strip()
    if not novos:
        return ev
    novos["atualizado_em"] = fmt_db(agora())
    with conectar() as c:
        c.execute(f"UPDATE eventos SET {', '.join(k + '=?' for k in novos)} WHERE id=?", (*novos.values(), eid))
        if "inicio" in novos or "lembretes" in novos or "recorrencia" in novos:
            c.execute("DELETE FROM avisos WHERE evento_id=? AND enviado_em IS NULL", (eid,))
        return obter(eid, c)


def cancelar(eid):
    ev = obter(eid)
    with conectar() as c:
        c.execute("UPDATE eventos SET cancelado=1, atualizado_em=? WHERE id=?", (fmt_db(agora()), eid))
    ev["cancelado"] = 1
    return ev


def listar(de, ate, busca="", categoria="", area=""):
    de_d, _ = parse_dt(de, "de")
    ate_d, inteiro = parse_dt(ate, "ate")
    if inteiro:
        ate_d = ate_d.replace(hour=23, minute=59)
    out = []
    with conectar() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM eventos WHERE cancelado=0")]
    for ev in rows:
        if busca and busca.lower() not in (ev["titulo"] + " " + (ev["notas"] or "") + " " + (ev["local"] or "")).lower():
            continue
        if categoria and ev["categoria"] != categoria:
            continue
        if area and (ev.get("area") or "pessoal") != _area(area):
            continue
        for oc in ocorrencias(ev, de_d, ate_d):
            out.append({**ev, "quando": oc})
    out.sort(key=lambda x: (x["quando"], x["dia_inteiro"] == 0))
    return out


def rotulo_dia(d):
    hoje = agora().date()
    if d.date() == hoje:
        pre = "Hoje"
    elif d.date() == hoje + timedelta(days=1):
        pre = "Amanhã"
    else:
        pre = DIAS[d.weekday()].capitalize()
    return f"{pre}, {d.day:02d}/{MESES[d.month]}"


def linha(ev, com_id=True):
    d = ev["quando"]
    hora = "Dia todo" if ev["dia_inteiro"] else d.strftime("%Hh%M").replace("h00", "h")
    icone = {"conta": "💸", "reuniao": "🤝", "evento": "🎤", "tarefa": "✅", "aniversario": "🎂"}.get(ev["categoria"], "📌")
    t = f"{icone} *{hora}* · {ev['titulo']}"
    if ev.get("local"):
        t += f" ({ev['local']})"
    if ev["recorrencia"]:
        t += f" 🔁"
    if com_id:
        t += f"  [#{ev['id']}]"
    return t


def devidos(janela_atraso_min=180, area=""):
    """Lembretes que já venceram e ainda não foram enviados (sem esquecimento: pega atrasados)."""
    n = agora()
    out = []
    with conectar() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM eventos WHERE cancelado=0")]
        enviados = {(r[0], r[1], r[2]) for r in c.execute("SELECT evento_id, ocorrencia, lembrete_min FROM avisos WHERE enviado_em IS NOT NULL")}
    for ev in rows:
        if area and (ev.get("area") or "pessoal") != _area(area):
            continue
        lem = _lembretes(ev["lembretes"])
        if not lem:
            continue
        maior = max(lem)
        for oc in ocorrencias(ev, n - timedelta(minutes=janela_atraso_min), n + timedelta(minutes=maior + 1)):
            for m in lem:
                hora_aviso = oc - timedelta(minutes=m)
                if ev["dia_inteiro"] and m == 0:
                    hora_aviso = oc.replace(hour=7, minute=30)
                if hora_aviso <= n and (oc >= n - timedelta(minutes=janela_atraso_min)):
                    k = (ev["id"], fmt_db(oc), m)
                    if k not in enviados:
                        out.append((ev, oc, m))
    return out


def marcar_enviado(ev, oc, m):
    with conectar() as c:
        c.execute("INSERT OR REPLACE INTO avisos(evento_id, ocorrencia, lembrete_min, enviado_em) VALUES(?,?,?,?)",
                  (ev["id"], fmt_db(oc), m, fmt_db(agora())))

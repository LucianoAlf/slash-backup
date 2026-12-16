"""Leitura do painel do Kenedy pelo Slash. Só chama as RPCs `slash.*` da lista abaixo, com o papel `slash_leitor`.

Nada de SQL livre, nada de escrita: a lista RPCS é a única porta. Conexão pelo pooler do Supabase,
senha num arquivo fora do repositório (vem do cofre na instalação), transação sempre READ ONLY.
Desligado até o aceite: sem SLASH_PAINEL_LIGADO=1 nenhuma conexão é aberta.
"""
import os
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Sao_Paulo")
PROJETO = "eyfokkgeptkrakakedrm"
SENHA_ARQ = os.environ.get("SLASH_PG_SENHA_ARQ", "/home/slash/.secrets/slash_leitor.pg")
HOST = os.environ.get("SLASH_PG_HOST", "")          # host do pooler do projeto (Supavisor), sem senha
PORTA = int(os.environ.get("SLASH_PG_PORTA", "6543"))
USUARIO = os.environ.get("SLASH_PG_USUARIO", f"slash_leitor.{PROJETO}")
TIMEOUT_MS = 15000

# RPC -> parâmetros aceitos, na ordem da assinatura (ESPEC-RPCS-SLASH-v1). Só P0.
RPCS = {
    "slash_marcos": ("p_hoje", "p_dias", "p_professor_id"),
    "slash_resumo_mes": ("p_mes",),
    "slash_alunos_em_risco": ("p_hoje",),
    "slash_saidas_sem_motivo": ("p_hoje", "p_dias"),
    "slash_aniversariantes": ("p_hoje",),
}

# Colunas que nunca podem chegar ao Slash (SEG-04). Se a RPC devolver alguma, a resposta é bloqueada.
PROIBIDAS = {"telefone", "email", "e_mail", "cpf", "responsavel", "responsavel_nome", "responsavel_telefone",
             "endereco", "valor_mensalidade", "valor"}


class Desligado(Exception):
    pass


def ligado():
    return os.environ.get("SLASH_PAINEL_LIGADO") == "1"


def hoje():
    return datetime.now(TZ).date()


def _senha():
    with open(SENHA_ARQ, encoding="utf-8") as f:
        return f.read().strip()


def conectar():
    if not ligado():
        raise Desligado("leitura do painel ainda não liberada (aguardando aceite)")
    if not HOST:
        raise Desligado("SLASH_PG_HOST não configurado")
    import psycopg
    c = psycopg.connect(host=HOST, port=PORTA, dbname="postgres", user=USUARIO, password=_senha(),
                        sslmode="require", connect_timeout=10, prepare_threshold=None,
                        options=f"-c statement_timeout={TIMEOUT_MS}")
    c.read_only = True
    return c


def _valor(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


def chamar(rpc, conectar_fn=None, **params):
    """Chama slash.<rpc> com parâmetros nomeados. Devolve lista de dicts. Parâmetro fora da lista = erro."""
    if rpc not in RPCS:
        raise ValueError(f"RPC fora da lista: {rpc}")
    extras = set(params) - set(RPCS[rpc])
    if extras:
        raise ValueError(f"parâmetro não aceito em {rpc}: {sorted(extras)}")
    usados = [p for p in RPCS[rpc] if params.get(p) is not None]
    args = ", ".join(f"{p} => %({p})s" for p in usados)
    sql = f"select * from slash.{rpc}({args})"
    con = (conectar_fn or conectar)()
    try:
        with con.cursor() as cur:
            cur.execute(sql, {p: params[p] for p in usados})
            cols = [d[0] for d in cur.description]
            linhas = cur.fetchall()
        con.rollback()
    finally:
        con.close()
    vazou = PROIBIDAS & {c.lower() for c in cols}
    if vazou:
        raise PermissionError(f"{rpc} devolveu coluna proibida: {sorted(vazou)}")
    return [{c: _valor(v) for c, v in zip(cols, l)} for l in linhas]


def data_ou_hoje(s):
    if not s:
        return hoje()
    return date.fromisoformat(s)


def primeiro_do_mes(s):
    d = data_ou_hoje(s)
    return d.replace(day=1)

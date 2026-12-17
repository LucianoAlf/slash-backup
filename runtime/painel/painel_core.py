"""Leitura do painel do Kenedy pelo Slash. Só chama a Edge Function `slash-consulta`, com as operações da lista abaixo.

Sem acesso ao Postgres (o papel slash_leitor foi suspenso em 16/12/2026). Cada pedido vai por HTTPS, com
corpo {operacao, parametros} e assinatura HMAC-SHA256 de (timestamp + corpo) com o segredo compartilhado,
que fica num arquivo fora do repositório (vem do cofre). Desligado até o aceite: sem SLASH_PAINEL_LIGADO=1
e sem SLASH_CONSULTA_URL nenhum pedido sai.
"""
import hashlib, hmac, json, os, time, urllib.error, urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Sao_Paulo")
SEGREDO_ARQ = os.environ.get("SLASH_CONSULTA_SECRET_ARQ", "/home/slash/.secrets/slash_consulta.secret")
URL = os.environ.get("SLASH_CONSULTA_URL", "")      # https://<projeto>.supabase.co/functions/v1/slash-consulta
H_TS = os.environ.get("SLASH_CONSULTA_H_TS", "x-slash-timestamp")
H_ASS = os.environ.get("SLASH_CONSULTA_H_ASS", "x-slash-signature")
TIMEOUT_S = 30

# operação -> parâmetros aceitos. v1 (P0) + v2 (contrato CONTRATO-SLASH-CONSULTA-v2, 16/12/2026).
# A Edge Function repete a mesma lista do lado dela e recusa com 400 o que não bater.
OPERACOES = {
    # v1
    "marcos": ("hoje", "dias", "professor_id", "unidade", "curso", "periodo", "toques"),
    "resumo_mes": ("mes",),
    "alunos_em_risco": ("hoje", "visao", "unidade"),
    "saidas_sem_motivo": ("hoje", "dias", "unidade"),
    "aniversariantes": ("hoje", "unidade"),
    # v2: prioridade do encontro
    "presenca": ("data", "unidade"),
    "inadimplencia": ("hoje", "unidade", "situacao"),
    # v2: escola e atendimento
    "buscar_aluno": ("texto", "unidade"),
    "aluno_ficha": ("aluno_id", "hoje"),
    "alunos_lista": ("hoje", "unidade"),
    "alunos_em_risco_resumo": ("hoje",),
    "painel_geral": ("mes",),
    "painel_periodo": ("inicio", "fim"),
    "movimento_mensal": ("inicio", "fim"),
    "eventos_matricula": ("inicio", "fim", "unidade"),
    "turmas_periodo": ("fim", "unidade"),
    "rentabilidade_turma_individual": ("fim",),
    "saidas_periodo": ("inicio", "fim", "unidade"),
    "renovacoes": ("hoje", "dias", "unidade"),
    "agenda": ("data_inicio", "data_fim", "unidade", "professor_id", "professor"),
    # v2: comercial, professores, financeiro
    "funil_comercial": ("inicio", "fim"),
    "funil_leads": ("inicio", "fim"),
    "funil_comercial_mensal": ("ano",),
    "funil_experimentais": ("inicio", "fim", "unidade"),
    "funil_experimentais_proximas": ("dias", "unidade"),
    "carteira_professores": ("periodo_tipo", "referencia"),
    "health_score_professores": ("periodo_tipo", "referencia"),
    "carteira_alunos_professor": ("professor_id", "hoje", "periodo_tipo", "referencia", "unidade"),
    "pdi_diagnostico": ("professor_id", "hoje"),
    "pdi_candidatos": ("hoje",),
    "financeiro_resumo_ano": ("ano",),
    "financeiro_receita_mensal": ("inicio", "fim"),
    "financeiro_custos": ("inicio", "fim"),
    "financeiro_folha_mensal": ("inicio", "fim"),
    "financeiro_folha_professores": ("mes",),
    "contas_do_dia": ("hoje",),
    # v2: Minha Escola
    "minha_escola_cenarios": ("ano",),
    "projetos": ("ano",),
    "planos_acao": ("ano",),
    "resultados_chave": ("ano",),
    "projeto_marcos": ("ano", "projeto_id"),
    "plano_checkpoints": ("ano", "plano_id"),
    "plano_tarefas": ("tarefa_id", "plano_id"),
    "tarefa_historico": ("tarefa_id",),
    "departamentos": (),
    "rituais": (),
}

# Parâmetros que a Edge Function exige como primeiro dia do mês.
PARAM_MES = {"mes"}

# Alf 16/12: Slash sem restrição de campo para Kenedy, Alf e Alfredo. O que a RPC devolver chega ao Slash.
PROIBIDAS = set()


class Desligado(Exception):
    pass


def ligado():
    return os.environ.get("SLASH_PAINEL_LIGADO") == "1"


def hoje():
    return datetime.now(TZ).date()


def _segredo():
    with open(SEGREDO_ARQ, encoding="utf-8") as f:
        s = f.read().strip()
    if len(s) < 32:
        raise Desligado("segredo da consulta ausente ou curto")
    return s.encode()


def _json(v):
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    raise TypeError(f"tipo não serializável: {type(v).__name__}")


def assinar(segredo, ts, corpo):
    """HMAC-SHA256 em hex de (timestamp + corpo), sem separador. corpo = bytes exatos enviados."""
    return hmac.new(segredo, ts.encode() + corpo, hashlib.sha256).hexdigest()


def _post(url, corpo, headers):
    req = urllib.request.Request(url, data=corpo, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def chamar(operacao, post_fn=None, agora=None, **params):
    """Pede a operação à Edge Function. Devolve lista de dicts. Operação ou parâmetro fora da lista = erro."""
    if operacao not in OPERACOES:
        raise ValueError(f"operação fora da lista: {operacao}")
    extras = set(params) - set(OPERACOES[operacao])
    if extras:
        raise ValueError(f"parâmetro não aceito em {operacao}: {sorted(extras)}")
    if not ligado():
        raise Desligado("leitura do painel ainda não liberada (aguardando aceite)")
    if not URL.startswith("https://"):
        raise Desligado("SLASH_CONSULTA_URL não configurada")
    usados = {p: params[p] for p in OPERACOES[operacao] if params.get(p) is not None}
    corpo = json.dumps({"operacao": operacao, "parametros": usados}, default=_json,
                       separators=(",", ":"), ensure_ascii=False).encode()
    ts = str(int(agora if agora is not None else time.time()))
    headers = {"Content-Type": "application/json", H_TS: ts, H_ASS: assinar(_segredo(), ts, corpo)}
    status, bruto = (post_fn or _post)(URL, corpo, headers)
    if status != 200:
        raise RuntimeError(f"slash-consulta respondeu {status}: {bruto[:200].decode(errors='replace')}")
    r = json.loads(bruto)
    linhas = r.get("linhas") if isinstance(r, dict) else r
    if not isinstance(linhas, list):
        raise RuntimeError("resposta sem lista de linhas")
    vazou = PROIBIDAS & {k.lower() for l in linhas if isinstance(l, dict) for k in l}
    if vazou:
        raise PermissionError(f"{operacao} devolveu campo proibido: {sorted(vazou)}")
    return linhas


def data_ou_hoje(s):
    if not s:
        return hoje()
    return date.fromisoformat(s)


def primeiro_do_mes(s):
    d = data_ou_hoje(s)
    return d.replace(day=1)


def agrupar_risco(linhas):
    """A RPC devolve uma linha por sinal (e por curso). Agrupa por aluno_id, sem repetir (aluno_id, sinal)."""
    alunos, ordem = {}, []
    for l in linhas:
        k = l.get("aluno_id")
        if k not in alunos:
            alunos[k] = {"aluno_id": k, "aluno": l.get("aluno"), "posicao": l.get("posicao"),
                         "sinal_principal": l.get("sinal"), "professores": [], "cursos": [], "sinais": [], "evidencias": []}
            ordem.append(k)
        a = alunos[k]
        if l.get("posicao") is not None and (a["posicao"] is None or l["posicao"] < a["posicao"]):
            a["posicao"], a["sinal_principal"] = l["posicao"], l.get("sinal")
        for campo, valor in (("professores", l.get("professor")), ("cursos", l.get("curso")), ("sinais", l.get("sinal"))):
            if valor and valor not in a[campo]:
                a[campo].append(valor)
        if l.get("evidencia"):
            a["evidencias"].append({"curso": l.get("curso"), "sinal": l.get("sinal"), "evidencia": l["evidencia"]})
    lista = sorted((alunos[k] for k in ordem), key=lambda a: (a["posicao"] is None, a["posicao"] or 0))
    # Evidência só nos 10 mais urgentes: a lista inteira com evidência passa de 45 KB e o modelo se perde.
    for a in lista[10:]:
        a.pop("evidencias", None)
    por_sinal = {}
    for a in lista:
        for s in a["sinais"]:
            por_sinal[s] = por_sinal.get(s, 0) + 1
    return {"total_alunos": len(lista), "total_sinais": sum(len(a["sinais"]) for a in lista),
            "alunos_por_sinal": por_sinal, "alunos": lista}


META_NOTA = "A meta de 2027 é definida no encontro de 17/12; os cenários na mesa são 480, 540 e 600 matrículas."


def sem_meta_provisoria(linha):
    """Meta provisória (650) foi descartada pela mentoria em 16/12. Some do retorno até o cenário oficial existir."""
    if not isinstance(linha, dict) or not linha.get("meta_provisoria"):
        return linha
    l = {k: v for k, v in linha.items() if k not in ("meta_alunos", "meta_prazo", "falta_para_meta", "meta_provisoria")}
    l["meta_nota"] = META_NOTA
    return l


PARAM_INTEIRO = {"dias", "ano", "aluno_id", "professor_id", "projeto_id", "plano_id"}


def normalizar(operacao, parametros):
    """Prepara os parâmetros vindos do modelo: tira vazios, 'AAAA-MM' vira primeiro dia, número em texto vira int."""
    if not isinstance(parametros, dict):
        raise ValueError("parametros precisa ser um objeto")
    out = {}
    for k, v in parametros.items():
        if v is None or v == "":
            continue
        if k in PARAM_MES and isinstance(v, str):
            v = primeiro_do_mes(v + "-01" if len(v) == 7 else v).isoformat()
        elif k in PARAM_INTEIRO and isinstance(v, str) and v.strip().isdigit():
            v = int(v.strip())
        out[k] = v
    return out


def chamar_escrita(operacao, parametros, confirmacao, segredo_arq, post_fn=None, agora=None):
    """Escrita do plano. Corpo {operacao, parametros, confirmacao}, assinado com o segredo de ESCRITA (separado do de
    leitura). A lista de operações e a trava de confirmação ficam em plano_escrita.py; aqui só transporte."""
    if not URL.startswith("https://"):
        raise Desligado("SLASH_CONSULTA_URL não configurada")
    with open(segredo_arq, encoding="utf-8") as f:
        seg = f.read().strip()
    if len(seg) < 32:
        raise Desligado("segredo de escrita ausente ou curto")
    corpo = json.dumps({"operacao": operacao, "parametros": parametros, "confirmacao": confirmacao}, default=_json,
                       separators=(",", ":"), ensure_ascii=False).encode()
    ts = str(int(agora if agora is not None else time.time()))
    headers = {"Content-Type": "application/json", H_TS: ts, H_ASS: assinar(seg.encode(), ts, corpo)}
    status, bruto = (post_fn or _post)(URL, corpo, headers)
    if status != 200:
        raise RuntimeError(f"slash-consulta respondeu {status}: {bruto[:200].decode(errors='replace')}")
    r = json.loads(bruto)
    linhas = r.get("linhas") if isinstance(r, dict) else r
    if not isinstance(linhas, list):
        raise RuntimeError("resposta sem lista de linhas")
    return linhas

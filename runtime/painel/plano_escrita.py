"""Escrita do plano no painel (Minha Escola 2027) pelo Slash, via slash-consulta. Decisão do Alf 16/12/2026.

Fluxo em dois passos, com trava fora do modelo:
1. propor(operacao, parametros): valida a operação na lista fechada, guarda a proposta (uso único, 10 min) e devolve o
   resumo para o Slash perguntar "Registro assim? Sim/Não".
2. confirmar(proposta_id): só grava se a ÚLTIMA mensagem recebida no Telegram/WhatsApp, depois da proposta, for de um
   remetente autorizado (Alf e Kenedy, nos privados) e disser "sim". A prova vem do histórico do Hermes (state.db, só
   leitura), não do modelo. A operação vai assinada com o segredo de ESCRITA (separado do de leitura), com
   pedido_id = proposta_id e o remetente atestado fora dos parâmetros.

Desligado por padrão: sem SLASH_PLANO_ESCRITA=1 e sem segredo de escrita nenhuma gravação sai.
"""
import hashlib, json, os, re, secrets, sqlite3, time, uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import painel_core as P

TZ = ZoneInfo("America/Sao_Paulo")
SEGREDO_ARQ = os.environ.get("SLASH_PLANO_SECRET_ARQ", "/home/slash/.secrets/slash_plano.secret")
STATE = os.environ.get("SLASH_STATE_DB", "/home/slash/.hermes/state.db")
PROPOSTAS = os.environ.get("SLASH_PLANO_PROPOSTAS", "/home/slash/vigia/propostas.json")
VALIDADE_S = 600
JANELA_SIM_S = 300

# Alf (16/12) e Kenedy (17/12) gravam, só nos privados. Formato "canal:id". O banco confere de novo pelo remetente_hash.
AUTORIZADOS = {x for x in os.environ.get(
    "SLASH_PLANO_AUTORIZADOS",
    "telegram:1668476586,whatsapp:5521981278047,telegram:9259133959,whatsapp:553187570960").split(",") if x}

# Lista fechada, nomes da proposta do Codex (plano único, 16/12). Ajustar aos parâmetros quando o contrato sair.
OPERACOES_ESCRITA = {
    "plano_salvar_rascunho", "plano_atualizar", "plano_cancelar",
    "checkpoint_criar", "checkpoint_editar", "checkpoint_fechar",
    "tarefa_criar", "tarefa_editar", "tarefa_concluir", "tarefa_cancelar", "tarefa_reprogramar", "tarefa_delegar",
    "tarefa_prioridade",
    "ritual_criar", "ritual_editar", "ritual_desativar",
    "propor_alteracao",
}
CAMPOS_PROIBIDOS = {"pedido_id", "remetente", "confirmacao", "autor", "solicitado_por", "origem"}
SIM = re.compile(r"^\s*(sim|s|pode|pode sim|isso|confirmo|confirmado|registra|pode registrar|ok)\s*[.!👍✅]*\s*$", re.I)


class Negado(Exception):
    pass


def ligado():
    return os.environ.get("SLASH_PLANO_ESCRITA") == "1"


def _ler():
    try:
        with open(PROPOSTAS, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def _salvar(d):
    os.makedirs(os.path.dirname(PROPOSTAS), mode=0o700, exist_ok=True)
    tmp = PROPOSTAS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, PROPOSTAS)


def _hash(operacao, parametros):
    return hashlib.sha256(json.dumps([operacao, parametros], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def propor(operacao, parametros, resumo, agora=None):
    if operacao not in OPERACOES_ESCRITA:
        raise ValueError(f"operação de escrita fora da lista: {operacao}")
    if not isinstance(parametros, dict):
        raise ValueError("parametros precisa ser um objeto")
    proibidos = CAMPOS_PROIBIDOS & set(parametros)
    if proibidos:
        raise ValueError(f"campo controlado pelo conector: {sorted(proibidos)}")
    agora = agora or time.time()
    d = {k: v for k, v in _ler().items() if v["criada"] > agora - 3600}
    pid = str(uuid.uuid4())
    d[pid] = {"operacao": operacao, "parametros": parametros, "hash": _hash(operacao, parametros),
              "resumo": str(resumo)[:500], "criada": agora, "usada": False}
    _salvar(d)
    return pid


def _remetente(source, user_id):
    uid = re.sub(r"\D", "", str(user_id or ""))
    return f"{source}:{uid}"


def prova_de_sim(criada, agora=None, state=None):
    """Última mensagem recebida (Telegram/WhatsApp) depois da proposta: precisa ser 'sim' de remetente autorizado."""
    agora = agora or time.time()
    c = sqlite3.connect(f"file:{state or STATE}?mode=ro", uri=True)
    r = c.execute(
        "select m.id, m.content, m.timestamp, s.source, s.user_id, s.chat_type from messages m join sessions s on s.id=m.session_id "
        "where m.role='user' and s.source in ('telegram','whatsapp') and m.timestamp > ? order by m.timestamp desc, m.id desc limit 1",
        (criada,)).fetchone()
    if not r:
        raise Negado("ainda não chegou a confirmação")
    mid, texto, ts, source, uid, chat_type = r
    ts = float(ts) if not isinstance(ts, str) else datetime.fromisoformat(ts).timestamp()
    rem = _remetente(source, uid)
    if chat_type == "group":
        raise Negado("confirmação de escrita só vale no privado")
    if rem not in AUTORIZADOS:
        raise Negado("quem confirmou não está autorizado a gravar no plano")
    if agora - ts > JANELA_SIM_S:
        raise Negado("confirmação velha; proponha de novo")
    if not isinstance(texto, str) or not SIM.match(texto):
        raise Negado("a última mensagem não foi um 'sim'")
    return {"remetente": rem, "mensagem_id": mid, "instante": int(ts)}


def confirmar(pid, post_fn=None, agora=None, state=None):
    if not ligado():
        raise P.Desligado("gravação no painel ainda não liberada")
    agora = agora or time.time()
    d = _ler()
    p = d.get(pid)
    if not p:
        raise Negado("proposta não encontrada")
    if p["usada"]:
        raise Negado("proposta já usada")
    if agora - p["criada"] > VALIDADE_S:
        raise Negado("proposta vencida; proponha de novo")
    if _hash(p["operacao"], p["parametros"]) != p["hash"]:
        raise Negado("proposta alterada")
    prova = prova_de_sim(p["criada"], agora, state)
    p["usada"] = True
    _salvar(d)  # uso único antes de enviar: sem repetição automática
    parametros = dict(p["parametros"], pedido_id=pid)
    linhas = P.chamar_escrita(p["operacao"], parametros, {**prova, "conteudo": p["hash"]},
                              segredo_arq=SEGREDO_ARQ, post_fn=post_fn, agora=agora)
    return {"pedido_id": pid, "linhas": linhas}

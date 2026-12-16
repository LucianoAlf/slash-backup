"""Relatório do vigia do Slash. Uso: vigia_relatorio.py diario|semanal

Junta duas fontes, só leitura:
1. o registro privado (/home/slash/vigia/*.jsonl), que o Slash grava com slash_registrar_lacuna e slash_anotar_pedido_painel;
2. uma rede de segurança no histórico do Hermes (state.db, aberto read-only): resposta do Slash com frase de "não tenho"
   no Telegram/WhatsApp que não foi registrada. Testes pela linha de comando (oneshot) ficam fora.
Sai texto pronto pro Telegram do Alf. Sem telefone, valor ou e-mail (passa pelo mesmo limpar() do registro).
"""
import json, os, re, sqlite3, sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vigia_registro as V

TZ = ZoneInfo("America/Sao_Paulo")
STATE = os.environ.get("SLASH_STATE_DB", "/home/slash/.hermes/state.db")
PESSOAS = {"1668476586": "Alf", "5521981278047": "Alf", "9259133959": "Kenedy",
           "553187570960": "Kenedy", "5531987570960": "Kenedy"}
FRASES = re.compile(r"ainda não tenho|não tenho (essa|esse|acesso|como)|sendo ligad|não consegui ler|não consigo (ver|ler|consultar|acessar)"
                    r"|essa gaveta|fonte .{0,30}não mostra|em manutenção", re.I)


def quem(user_id, chat_type):
    uid = re.sub(r"\D", "", str(user_id or ""))
    nome = PESSOAS.get(uid) or next((n for k, n in PESSOAS.items() if uid.endswith(k[-8:]) and len(uid) >= 8), None)
    nome = nome or "outra pessoa"
    return f"{nome} (grupo)" if chat_type == "group" else nome


def ler_jsonl(nome, desde):
    arq = os.path.join(V.DIR, nome)
    if not os.path.exists(arq):
        return []
    out = []
    with open(arq, encoding="utf-8") as f:
        for l in f:
            try:
                d = json.loads(l)
                if datetime.fromisoformat(d["quando"]) >= desde:
                    out.append(d)
            except Exception:
                continue
    return out


def _ts(v):
    return float(v) if not isinstance(v, str) else datetime.fromisoformat(v).timestamp()


def rede(desde, registradas):
    """Respostas com frase de 'não tenho' em conversa real, sem lacuna registrada perto (±10 min)."""
    if not os.path.exists(STATE):
        return []
    c = sqlite3.connect(f"file:{STATE}?mode=ro", uri=True)
    rows = c.execute(
        "select m.session_id, m.role, m.content, m.timestamp, s.source, s.user_id, s.chat_type from messages m "
        "join sessions s on s.id = m.session_id where m.timestamp >= ? and s.source in ('telegram','whatsapp') "
        "and m.role in ('user','assistant') order by m.session_id, m.id", (desde.timestamp(),)).fetchall()
    marcas = [datetime.fromisoformat(r["quando"]).timestamp() for r in registradas]
    achados, ultima = [], {}
    for sid, role, content, ts, src, uid, ct in rows:
        texto = content if isinstance(content, str) else ""
        if role == "user":
            ultima[sid] = texto
        elif texto and FRASES.search(texto) and sid in ultima:
            t = _ts(ts)
            if any(abs(t - m) < 600 for m in marcas):
                continue
            achados.append({"quando": datetime.fromtimestamp(t, TZ).isoformat(timespec="seconds"), "quem": quem(uid, ct),
                            "pergunta": V.limpar(ultima[sid]), "falta": "(detectado: o Slash disse que não tem)"})
            ultima.pop(sid, None)
    return achados


def hhmm(iso):
    return datetime.fromisoformat(iso).strftime("%d/%m %H:%M")


def relatorio(modo, agora=None):
    agora = agora or datetime.now(TZ)
    desde = agora - (timedelta(days=1) if modo == "diario" else timedelta(days=7))
    lac = ler_jsonl("lacunas.jsonl", desde)
    lac_todas = lac + rede(desde, lac)
    ped = ler_jsonl("pedidos.jsonl", desde)
    titulo = "🎸 Vigia do Slash — " + ("hoje" if modo == "diario" else f"semana {desde:%d/%m} a {agora:%d/%m}")
    if not lac_todas and not ped:
        return titulo + "\n\nNenhuma pergunta sem resposta e nenhum pedido de lançar no painel."
    linhas = [titulo, ""]
    if modo == "diario":
        linhas.append(f"❓ Perguntas sem resposta: {len(lac_todas)}")
        for d in sorted(lac_todas, key=lambda d: d["quando"]):
            linhas.append(f"• {hhmm(d['quando'])} · {d.get('quem')}: “{d.get('pergunta')}” → faltou: {d.get('falta')}")
    else:
        grupos = defaultdict(list)
        for d in lac_todas:
            grupos[(d.get("falta") or "").lower()].append(d)
        linhas.append(f"❓ Gavetas que faltaram ({len(lac_todas)} perguntas). Pedido pro Codex:")
        for falta, ds in sorted(grupos.items(), key=lambda kv: -len(kv[1])):
            pessoas = ", ".join(f"{p} {n}x" for p, n in Counter(d.get("quem") for d in ds).most_common())
            linhas.append(f"• {ds[0].get('falta')} — {len(ds)}x ({pessoas}). Ex.: “{ds[-1].get('pergunta')}”")
    linhas.append("")
    linhas.append(f"📝 Lançar no painel ({len(ped)}), aguardando escrita do Slash no painel:")
    if not ped:
        linhas.append("• nenhum")
    for d in sorted(ped, key=lambda d: d["quando"]):
        prazo = f" · prazo {d['prazo']}" if d.get("prazo") else ""
        linhas.append(f"• {hhmm(d['quando'])} · {d.get('quem')} · {d.get('tipo_pedido')}: {d.get('o_que')}{prazo}")
    return "\n".join(linhas)


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "diario"
    if modo not in ("diario", "semanal"):
        sys.exit("uso: vigia_relatorio.py diario|semanal")
    print(relatorio(modo))

"""Conector MCP da agenda do Slash. Só mexe na agenda própria (SQLite local)."""
import sys
sys.path.insert(0, "/home/slash/agenda")
import agenda_core as A
from mcp.server.mcpserver import MCPServer

app = MCPServer("agenda")


def _fmt_ev(ev):
    d = A.parse_dt(ev["inicio"])[0]
    return {"id": ev["id"], "titulo": ev["titulo"], "inicio": ev["inicio"], "dia_inteiro": bool(ev["dia_inteiro"]),
            "fim": ev["fim"], "local": ev["local"], "notas": ev["notas"], "categoria": ev["categoria"], "area": ev.get("area") or "pessoal",
            "lembretes_min_antes": ev["lembretes"], "recorrencia": ev["recorrencia"] or "nenhuma", "ate": ev["ate"],
            "cancelado": bool(ev["cancelado"]), "dia_semana": A.DIAS[d.weekday()]}


@app.tool()
def agenda_agora() -> dict:
    """Data, dia da semana e hora atuais no horário de Brasília. Use antes de interpretar 'amanhã', 'sexta', 'semana que vem'."""
    n = A.agora()
    return {"agora": A.fmt_db(n), "dia_semana": A.DIAS[n.weekday()], "fuso": "America/Sao_Paulo (Brasília)"}


@app.tool()
def agenda_adicionar(titulo: str, inicio: str, area: str, fim: str = "", local: str = "", notas: str = "",
                     categoria: str = "compromisso", lembretes: str = "60", recorrencia: str = "", ate: str = "") -> dict:
    """Anota um compromisso ou conta na agenda do Kenedy.
    inicio/fim: 'AAAA-MM-DD HH:MM' no horário de Brasília, ou 'AAAA-MM-DD' para dia inteiro.
    area (obrigatório): pessoal (vida do Kenedy) | estudio (Kenedy Neves Estúdio). Na dúvida, pergunte.
    categoria: compromisso | conta | reuniao | evento | tarefa | aniversario.
    lembretes: minutos antes, separados por vírgula (ex.: '1440,60' = 1 dia e 1 hora antes). Padrão 60. Dia inteiro avisa às 7h30.
    recorrencia: '' (única) | diaria | semanal | mensal | anual. ate: 'AAAA-MM-DD' opcional para encerrar a recorrência.
    O aviso chega sozinho no WhatsApp do Kenedy; não precisa criar lembrete separado."""
    try:
        return {"ok": True, "evento": _fmt_ev(A.adicionar(titulo, inicio, fim, local, notas, categoria, lembretes, recorrencia, ate, area=area))}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@app.tool()
def agenda_listar(de: str, ate: str, busca: str = "", categoria: str = "", area: str = "") -> dict:
    """Lista compromissos entre duas datas ('AAAA-MM-DD' ou 'AAAA-MM-DD HH:MM', Brasília), já expandindo os recorrentes.
    busca: texto no título/notas/local. categoria: compromisso | conta | reuniao | evento | tarefa | aniversario. area: pessoal | estudio (vazio = tudo).
    Use pra responder 'o que tenho quinta?', 'quais contas vencem esse mês?', 'quando é o festival?'."""
    try:
        evs = A.listar(de, ate, busca, categoria, area)
        return {"ok": True, "total": len(evs), "itens": [
            {**_fmt_ev(e), "ocorrencia": A.fmt_db(e["quando"]), "dia_semana": A.DIAS[e["quando"].weekday()],
             "linha_whatsapp": A.linha(e, com_id=False)} for e in evs]}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@app.tool()
def agenda_editar(id: int, titulo: str = "", inicio: str = "", fim: str = "", local: str = "", notas: str = "",
                  categoria: str = "", area: str = "", lembretes: str = "", recorrencia: str = "", ate: str = "") -> dict:
    """Altera um compromisso pelo id (só os campos informados mudam). recorrencia='nenhuma' tira a repetição."""
    try:
        return {"ok": True, "evento": _fmt_ev(A.editar(id, titulo=titulo, inicio=inicio, fim=fim, local=local, notas=notas,
                                                       categoria=categoria, area=area, lembretes=lembretes, recorrencia=recorrencia, ate=ate))}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@app.tool()
def agenda_cancelar(id: int) -> dict:
    """Cancela (desmarca) um compromisso pelo id. Some da agenda e dos avisos; o registro fica guardado."""
    try:
        return {"ok": True, "evento": _fmt_ev(A.cancelar(id))}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


if __name__ == "__main__":
    app.run()

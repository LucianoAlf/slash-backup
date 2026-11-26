#!/usr/bin/env python3
"""Rotina sem LLM (cron a cada minuto): avisa tarefa que vence amanhã, vence hoje, venceu, e ritual chegando.
Saída vazia = nada a enviar. Cada aviso sai uma vez só (tabela `avisos`); tarefa reprogramada ganha avisos novos.
Avisos de tarefa só saem a partir das 9h (o Kenedy dá aula à tarde/noite e não quero acordar ninguém)."""
import os, sys
from datetime import timedelta

sys.path.insert(0, os.environ.get("SLASH_ROADMAP_DIR", "/home/slash/roadmap"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import roadmap_core as R

HORA_AVISO_TAREFA = int(os.environ.get("SLASH_ROADMAP_HORA_AVISO", "9"))
JANELA_RITUAL_ATRASO_MIN = 0  # ritual que já começou não é mais avisado


def _ja_enviado(c, chave):
    return c.execute("SELECT 1 FROM avisos WHERE chave=? AND enviado_em IS NOT NULL", (chave,)).fetchone() is not None


def _estagio(prazo, ref):
    d = R.parse_data(prazo)
    delta = (d - ref).days
    if delta == 1:
        return "amanha"
    if delta == 0:
        return "hoje"
    if delta < 0:
        return "venceu"
    return None


def _txt_tarefa(t, estagio, ref):
    d = R.parse_data(t["prazo"])
    dono = R.quem(t["dono_funcao"], t["dono_pessoa"])
    rm = ""
    if t["roadmap_id"]:
        try:
            rm = " · " + R.obter_roadmap(t["roadmap_id"])["titulo"]
        except ValueError:
            pass
    ident = f" `#{t['id']}`"
    if estagio == "venceu":
        atraso = (ref - d).days
        quando = "ontem" if atraso == 1 else f"há {atraso} dias"
        return (f"🔴 *{t['titulo']}*{ident}\n_Venceu {quando} ({R.rotulo_data(d)}) · {dono}{rm}_\n"
                "Reprogramo, passo pra alguém ou cancelo?")
    quando = "amanhã" if estagio == "amanha" else "hoje"
    return f"⏳ *{t['titulo']}*{ident}\n_Vence {quando} ({R.rotulo_data(d)}) · {dono}{rm}_"


def _txt_ritual(rit, oc, agora):
    falta = int((oc - agora).total_seconds() // 60)
    hora = f"{oc.hour}h" if oc.minute == 0 else f"{oc.hour}h{oc.minute:02d}"
    if oc.date() != agora.date():
        quando = "amanhã às " + hora
    elif falta <= 0:
        quando = "agora"
    elif falta < 90:
        quando = f"em {falta} min (às {hora})"
    else:
        quando = f"hoje às {hora}"
    funcs = [f.strip() for f in rit["dono_funcao"].split(",") if f.strip()]
    quem = " + ".join(R.quem(f) for f in funcs)
    linhas = [f"🔁 *{rit['nome']}*", f"_{quando} · {rit['duracao_min']} min · {quem}_"]
    if rit["pauta"]:
        pauta = [p.strip(" -•\t") for p in rit["pauta"].replace(";", "\n").splitlines() if p.strip(" -•\t")]
        linhas += ["Pauta:"] + [f"• {p}" for p in pauta]
    return "\n".join(linhas)


def gerar(agora=None):
    """Devolve (texto, chaves). Não grava nada: quem chama marca as chaves depois de imprimir."""
    n = agora or R.agora()
    ref = n.date()
    blocos_t, blocos_r, chaves = [], [], []
    with R.conectar() as c:
        if n.hour >= HORA_AVISO_TAREFA:
            for t in R.listar_tarefas(status="aberta"):
                est = _estagio(t["prazo"], ref)
                if not est:
                    continue
                chave = f"tarefa:{t['id']}:{t['prazo']}:{est}"
                if _ja_enviado(c, chave):
                    continue
                # tarefa que já passou do estágio (ex.: cron parado) não manda o aviso velho: só o mais recente
                blocos_t.append((est, R.parse_data(t["prazo"]), _txt_tarefa(t, est, ref)))
                chaves.append(chave)
        for rit in R.listar_rituais():
            lim = timedelta(minutes=rit["antecedencia_min"])
            for oc in R.ocorrencias_ritual(rit, n - timedelta(minutes=JANELA_RITUAL_ATRASO_MIN), n + lim):
                chave = f"ritual:{rit['id']}:{R.fmt_db(oc)}"
                if _ja_enviado(c, chave):
                    continue
                blocos_r.append((oc, _txt_ritual(rit, oc, n)))
                chaves.append(chave)
    if not (blocos_t or blocos_r):
        return "", []
    ordem = {"venceu": 0, "hoje": 1, "amanha": 2}
    partes = []
    if blocos_t:
        blocos_t.sort(key=lambda x: (ordem[x[0]], x[1]))
        titulo = "📋 *TAREFA* " if len(blocos_t) == 1 else f"📋 *TAREFAS ({len(blocos_t)})*"
        partes.append(titulo.strip() + "\n\n" + "\n\n".join(b[2] for b in blocos_t))
    if blocos_r:
        blocos_r.sort(key=lambda x: x[0])
        titulo = "🗓️ *REVISITA CHEGANDO*" if len(blocos_r) == 1 else f"🗓️ *REVISITAS CHEGANDO ({len(blocos_r)})*"
        partes.append(titulo + "\n\n" + "\n\n".join(b[1] for b in blocos_r))
    return "\n\n".join(partes) + "\n\n🎸", chaves


def marcar(chaves, agora=None):
    n = R.fmt_db(agora or R.agora())
    with R.conectar() as c:
        for k in chaves:
            c.execute("INSERT OR REPLACE INTO avisos(chave, enviado_em) VALUES(?,?)", (k, n))


def main():
    texto, chaves = gerar()
    if not texto:
        return 0
    print(texto)
    marcar(chaves)
    return 0


if __name__ == "__main__":
    sys.exit(main())

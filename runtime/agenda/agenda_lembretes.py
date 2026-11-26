#!/usr/bin/env python3
"""Rotina sem LLM: avisa compromissos que estão chegando. Saída vazia = nada a enviar."""
import sys
sys.path.insert(0, "/home/slash/agenda")
import agenda_core as A

itens = A.devidos()
if not itens:
    sys.exit(0)
blocos = []
for ev, oc, m in sorted(itens, key=lambda x: x[1]):
    e = {**ev, "quando": oc}
    falta = int((oc - A.agora()).total_seconds() // 60)
    if ev["dia_inteiro"]:
        quando = "hoje" if oc.date() == A.agora().date() else A.rotulo_dia(oc)
    elif falta >= 720:
        quando = A.rotulo_dia(oc).replace("Amanhã", "amanhã").replace("Hoje", "hoje") + oc.strftime(" às %Hh%M").replace("h00", "h")
    elif falta <= 0:
        quando = "agora"
    else:
        h, mm = divmod(falta, 60)
        quando = "em " + (f"{h}h" if h else "") + (f"{mm:02d}" if h and mm else (f"{mm}min" if mm else ""))
    tag = "🏢 Estúdio" if (ev.get("area") or "pessoal") == "estudio" else "🏠 Pessoal"
    blocos.append(f"{A.linha(e, com_id=False)}\n_{quando} · {tag}_")
titulo = "⏰ *LEMBRETE*" if len(blocos) == 1 else f"⏰ *LEMBRETES ({len(blocos)})*"
print(titulo + "\n\n" + "\n\n".join(blocos) + "\n\n🎸")
for ev, oc, m in itens:
    A.marcar_enviado(ev, oc, m)

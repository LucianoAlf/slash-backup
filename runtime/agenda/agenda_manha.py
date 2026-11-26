#!/usr/bin/env python3
"""Rotina sem LLM: agenda do dia do Kenedy às 7h30 (Brasília), separando estúdio e pessoal. Dia vazio = silêncio."""
import sys
from datetime import timedelta
sys.path.insert(0, "/home/slash/agenda")
import agenda_core as A

n = A.agora()
hoje = n.strftime("%Y-%m-%d")
amanha = (n + timedelta(days=1)).strftime("%Y-%m-%d")
est = A.listar(hoje, hoje, area="estudio")
pes = A.listar(hoje, hoje, area="pessoal")
contas = A.listar(amanha, amanha, categoria="conta")
if not (est or pes or contas):
    sys.exit(0)
out = ["☀️ *BOM DIA, KENEDY!*", f"_{A.DIAS[n.weekday()].capitalize()}, {n.day:02d}/{A.MESES[n.month]}_"]
if est:
    out += ["", "🏢 *ESTÚDIO*"] + [A.linha(e, com_id=False) for e in est]
if pes:
    out += ["", "🏠 *PESSOAL*"] + [A.linha(e, com_id=False) for e in pes]
if contas:
    out += ["", "💸 *VENCE AMANHÃ*"] + [A.linha(e, com_id=False) for e in contas]
out += ["", "Bora! 🎸"]
print("\n".join(out))

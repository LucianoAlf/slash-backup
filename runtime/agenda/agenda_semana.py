#!/usr/bin/env python3
"""Rotina sem LLM: domingo à noite, a semana que vem (Brasília), separando estúdio e pessoal. Semana vazia = silêncio."""
import sys
from datetime import timedelta
sys.path.insert(0, "/home/slash/agenda")
import agenda_core as A

n = A.agora()
ini = n + timedelta(days=1)
fim = n + timedelta(days=7)
de, ate = ini.strftime("%Y-%m-%d"), fim.strftime("%Y-%m-%d")
evs = A.listar(de, ate)
if not evs:
    sys.exit(0)
out = ["🗓️ *SUA SEMANA, KENEDY*", f"_{ini.day:02d}/{A.MESES[ini.month]} a {fim.day:02d}/{A.MESES[fim.month]}_"]
for area, titulo in (("estudio", "🏢 *ESTÚDIO*"), ("pessoal", "🏠 *PESSOAL*")):
    itens = [e for e in evs if (e.get("area") or "pessoal") == area]
    if not itens:
        continue
    out += ["", titulo]
    dia = None
    for e in itens:
        r = A.rotulo_dia(e["quando"])
        if r != dia:
            out.append(f"*{r}*")
            dia = r
        out.append("  " + A.linha(e, com_id=False))
out += ["", "Semana boa! 🎸"]
print("\n".join(out))

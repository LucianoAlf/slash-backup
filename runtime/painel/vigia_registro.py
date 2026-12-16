"""Registro privado do vigia do Slash: perguntas sem resposta (lacunas) e pedidos de lançar no painel.

Uma linha JSON por evento em /home/slash/vigia (700, dono slash). Sem telefone, sem valor em R$ e sem número longo:
o texto passa por limpar() antes de gravar. Quem perguntou = nome (Alf, Kenedy, Alfredo...), nunca número.
"""
import json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Sao_Paulo")
DIR = os.environ.get("SLASH_VIGIA_DIR", "/home/slash/vigia")
ARQ = {"lacuna": "lacunas.jsonl", "pedido": "pedidos.jsonl"}
MAX = 300

_RE = [
    (re.compile(r"R\$\s*[\d.,]+"), "R$ [valor]"),
    (re.compile(r"\+?\d[\d\s().-]{7,}\d"), "[número]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[e-mail]"),
]


def limpar(texto):
    t = " ".join(str(texto or "").split())
    for rx, sub in _RE:
        t = rx.sub(sub, t)
    return t[:MAX]


def gravar(tipo, **campos):
    if tipo not in ARQ:
        raise ValueError(f"tipo desconhecido: {tipo}")
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    linha = {"quando": datetime.now(TZ).isoformat(timespec="seconds"), "tipo": tipo}
    linha.update({k: limpar(v) for k, v in campos.items()})
    with open(os.path.join(DIR, ARQ[tipo]), "a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    return linha

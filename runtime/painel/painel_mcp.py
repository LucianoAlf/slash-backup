"""Conector MCP do painel do Kenedy. Só leitura, só as 5 operações P0 da Edge Function `slash-consulta`."""
import os, sys
sys.path.insert(0, os.environ.get("SLASH_PAINEL_DIR", "/home/slash/painel"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painel_core as P
from mcp.server.mcpserver import MCPServer

app = MCPServer("painel")


def _rodar(operacao, **params):
    try:
        linhas = P.chamar(operacao, **params)
        return {"ok": True, "total": len(linhas), "linhas": linhas}
    except P.Desligado as e:
        return {"ok": False, "erro": str(e), "dizer": "A consulta ao painel está em manutenção. Não tenho os números agora e não vou chutar."}
    except Exception as e:
        return {"ok": False, "erro": str(e), "dizer": "Não consegui ler o painel agora."}


@app.tool()
def painel_marcos(dias: int = 30, professor_id: int = 0, hoje: str = "") -> dict:
    """Alunos que completam 3, 6, 9 ou 12 meses de aula nos próximos `dias` (padrão 30), por professor.
    Só matrículas a partir de 01/08/2025 (antes disso a data é da migração do Emusys: avise isso).
    Use para 'quem faz aniversário de casa?', 'quem chega a 3/6/9/12 meses?', 'marcos do Paulo Ricardo'.
    Responda agrupado por professor, com o total por marco primeiro. hoje: 'AAAA-MM-DD' só para teste."""
    return _rodar("marcos", hoje=P.data_ou_hoje(hoje), dias=dias, professor_id=professor_id or None)


@app.tool()
def painel_resumo_mes(mes: str = "") -> dict:
    """Resumo do mês igual à tela /painel: alunos, matrículas, 2º curso, bolsistas, atividade extra, pagantes, ticket médio,
    entradas, saídas, churn e distância da meta. mes: 'AAAA-MM' ou 'AAAA-MM-DD' (vazio = mês atual).
    Traga sempre alunos, matrículas, 2º curso, bolsistas (mesmo 0), pagantes e ticket médio (sem bolsistas).
    Mês em andamento (mes_fechado falso): é parcial; diga 'saídas até agora (X% das matrículas)', nunca 'churn'.
    Fale SEMPRE alunos e matrículas juntos ('394 alunos e 415 matrículas'), nunca um número só.
    Mês em andamento: diga 'até hoje'. Meta: só se vier meta_alunos; se vier meta_nota, repita a nota. Nunca cite 650.
    Matrícula nova = matriculas_novas (régua do painel). Se matriculas_registradas for maior, fale as duas:
    'X matrículas novas, mais Y de quem já era aluno (Z no total)'.
    Pagante = quem pagou mensalidade no mês; aluno = quem está na escola no fim do mês. Se pagantes > alunos, diga
    quantos pagantes saíram no mês ('390 alunos no fim de novembro; 404 pagaram mensalidade, 23 deles saíram em novembro')."""
    m = mes + "-01" if len(mes) == 7 else mes
    r = _rodar("resumo_mes", mes=P.primeiro_do_mes(m))
    if r.get("ok"):
        r["linhas"] = [P.sem_meta_provisoria(l) for l in r["linhas"]]
    return r


@app.tool()
def painel_alunos_em_risco(hoje: str = "") -> dict:
    """Alunos ativos com sinal de risco (faltas seguidas, inadimplência, início de jornada, professor com evasão alta…),
    já agrupados por aluno e do mais urgente pro menos. Responda: 'X alunos em risco hoje (Y sinais)' com
    total_alunos e total_sinais; depois os 3 primeiros de `alunos` com nome, professor e sinal_principal; ofereça a
    lista completa. Nunca fale em 'registros' ou 'linhas'. hoje: 'AAAA-MM-DD' só para teste."""
    r = _rodar("alunos_em_risco", hoje=P.data_ou_hoje(hoje))
    if not r.get("ok"):
        return r
    return {"ok": True, **P.agrupar_risco(r["linhas"])}


@app.tool()
def painel_saidas_sem_motivo(dias: int = 7, hoje: str = "") -> dict:
    """Matrículas que saíram nos últimos `dias` (padrão 7) sem motivo lançado no Emusys, com professor e data.
    Lista vazia é boa notícia: diga que todas as saídas do período têm motivo. hoje: 'AAAA-MM-DD' só para teste."""
    return _rodar("saidas_sem_motivo", hoje=P.data_ou_hoje(hoje), dias=dias)


@app.tool()
def painel_aniversariantes(hoje: str = "") -> dict:
    """Alunos ativos que fazem aniversário no dia, com curso, professor e idade. Sem telefone: o parabéns é a secretária
    quem manda. Dia sem aniversariante: diga em uma frase. hoje: 'AAAA-MM-DD' (vazio = hoje)."""
    return _rodar("aniversariantes", hoje=P.data_ou_hoje(hoje))


if __name__ == "__main__":
    app.run()

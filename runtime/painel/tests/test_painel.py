import os, sys, unittest
from datetime import date
from decimal import Decimal
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import painel_core as P


class Cur:
    def __init__(self, cols, linhas, log):
        self.description = [(c,) for c in cols]
        self._linhas, self.log = linhas, log

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def execute(self, sql, params):
        self.log.append((sql, params))

    def fetchall(self):
        return self._linhas


class Con:
    def __init__(self, cols, linhas):
        self.cols, self.linhas, self.log = cols, linhas, []
        self.fechada = self.rollback_feito = False

    def cursor(self):
        return Cur(self.cols, self.linhas, self.log)

    def rollback(self):
        self.rollback_feito = True

    def close(self):
        self.fechada = True


class TestPainel(unittest.TestCase):
    def test_desligado_nao_conecta(self):
        with mock.patch.dict(os.environ, {"SLASH_PAINEL_LIGADO": "0"}):
            with self.assertRaises(P.Desligado):
                P.conectar()

    def test_rpc_fora_da_lista(self):
        for rpc in ("pdi_salvar", "admin_qualquer", "sync_emusys", "slash_professores"):
            with self.assertRaises(ValueError):
                P.chamar(rpc, conectar_fn=lambda: Con([], []))

    def test_parametro_estranho(self):
        with self.assertRaises(ValueError):
            P.chamar("slash_marcos", conectar_fn=lambda: Con([], []), p_sql="drop")

    def test_sql_so_com_parametros_ligados(self):
        con = Con(["professor", "marco", "data_marco", "aluno"], [("Paulo Ricardo", 3, date(2026, 12, 20), "X")])
        r = P.chamar("slash_marcos", conectar_fn=lambda: con, p_hoje=date(2026, 12, 16), p_dias=30, p_professor_id=None)
        sql, params = con.log[0]
        self.assertEqual(sql, "select * from slash.slash_marcos(p_hoje => %(p_hoje)s, p_dias => %(p_dias)s)")
        self.assertEqual(params, {"p_hoje": date(2026, 12, 16), "p_dias": 30})
        self.assertEqual(r[0]["data_marco"], "2026-12-20")
        self.assertTrue(con.rollback_feito and con.fechada)

    def test_coluna_proibida_bloqueia(self):
        con = Con(["aluno", "telefone"], [("X", "21 9")])
        with self.assertRaises(PermissionError):
            P.chamar("slash_aniversariantes", conectar_fn=lambda: con, p_hoje=date(2026, 12, 16))
        self.assertTrue(con.fechada)

    def test_decimal_vira_numero(self):
        con = Con(["alunos", "matriculas", "ticket_medio"], [(394, 415, Decimal("228.16"))])
        r = P.chamar("slash_resumo_mes", conectar_fn=lambda: con, p_mes=date(2026, 12, 1))
        self.assertEqual(r, [{"alunos": 394, "matriculas": 415, "ticket_medio": 228.16}])

    def test_datas(self):
        self.assertEqual(P.primeiro_do_mes("2026-11-30"), date(2026, 11, 1))
        self.assertEqual(P.data_ou_hoje("2026-12-16"), date(2026, 12, 16))


if __name__ == "__main__":
    unittest.main()

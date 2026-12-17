import hashlib, hmac, json, os, sys, tempfile, unittest
from datetime import date
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import painel_core as P

SEGREDO = "a" * 64


class Post:
    def __init__(self, status=200, resposta=None):
        self.status, self.resposta, self.log = status, resposta if resposta is not None else {"ok": True, "linhas": []}, []

    def __call__(self, url, corpo, headers):
        self.log.append((url, corpo, headers))
        return self.status, json.dumps(self.resposta).encode()


class TestPainel(unittest.TestCase):
    def setUp(self):
        f = tempfile.NamedTemporaryFile("w", delete=False)
        f.write(SEGREDO); f.close()
        self.arq = f.name
        self.p = [mock.patch.object(P, "SEGREDO_ARQ", f.name),
                  mock.patch.object(P, "URL", "https://x.supabase.co/functions/v1/slash-consulta"),
                  mock.patch.dict(os.environ, {"SLASH_PAINEL_LIGADO": "1"})]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()
        os.unlink(self.arq)

    def test_desligado_nao_chama(self):
        post = Post()
        with mock.patch.dict(os.environ, {"SLASH_PAINEL_LIGADO": "0"}):
            with self.assertRaises(P.Desligado):
                P.chamar("aniversariantes", post_fn=post, hoje=date(2026, 12, 16))
        self.assertEqual(post.log, [])

    def test_sem_url_https_nao_chama(self):
        post = Post()
        with mock.patch.object(P, "URL", "http://x"):
            with self.assertRaises(P.Desligado):
                P.chamar("aniversariantes", post_fn=post)
        self.assertEqual(post.log, [])

    def test_operacao_fora_da_lista(self):
        for op in ("pdi_salvar", "slash_marcos", "sql", "professores"):
            with self.assertRaises(ValueError):
                P.chamar(op, post_fn=Post())

    def test_parametro_estranho(self):
        with self.assertRaises(ValueError):
            P.chamar("marcos", post_fn=Post(), sql="drop")

    def test_corpo_e_assinatura(self):
        post = Post(resposta={"ok": True, "linhas": [{"professor": "Paulo Ricardo", "marco": 3}]})
        r = P.chamar("marcos", post_fn=post, agora=1797436000, hoje=date(2026, 12, 16), dias=30, professor_id=None)
        url, corpo, h = post.log[0]
        self.assertEqual(json.loads(corpo), {"operacao": "marcos", "parametros": {"hoje": "2026-12-16", "dias": 30}})
        self.assertEqual(h["x-slash-timestamp"], "1797436000")
        esperado = hmac.new(SEGREDO.encode(), b"1797436000" + corpo, hashlib.sha256).hexdigest()
        self.assertEqual(h["x-slash-signature"], esperado)
        self.assertEqual(r, [{"professor": "Paulo Ricardo", "marco": 3}])

    def test_marcos_semana_curso_toques(self):
        import painel_mcp as M
        post = Post(resposta={"ok": True, "linhas": []})
        with mock.patch.object(P, "_post", post):
            M.painel_marcos(periodo="Semana", curso=" Canto ", dias=30, hoje="2026-12-17")
            M.painel_marcos(hoje="2026-12-17")
        cursos = [json.loads(x[1])["parametros"].get("curso") for x in post.log[:4]]
        self.assertEqual(cursos, ["Canto", "Canto Individual", "Canto Turma", "Canto em Turma"])
        self.assertEqual(json.loads(post.log[0][1])["parametros"],
                         {"hoje": "2026-12-17", "curso": "Canto", "periodo": "semana", "toques": True})
        self.assertEqual(json.loads(post.log[4][1])["parametros"], {"hoje": "2026-12-17", "dias": 30, "toques": True})

    def test_campo_de_contato_passa(self):
        # Alf 16/12: sem restrição de campo para Kenedy, Alf e Alfredo.
        post = Post(resposta={"ok": True, "linhas": [{"aluno": "X", "telefone": "21 9"}]})
        r = P.chamar("aniversariantes", post_fn=post, hoje=date(2026, 12, 16))
        self.assertEqual(r, [{"aluno": "X", "telefone": "21 9"}])

    def test_agrupar_risco(self):
        linhas = [
            {"aluno_id": 1, "aluno": "A", "posicao": 2, "sinal": "inadimplente", "professor": "P1", "curso": "Canto"},
            {"aluno_id": 1, "aluno": "A", "posicao": 1, "sinal": "faltas_seguidas", "professor": "P1", "curso": "Canto"},
            {"aluno_id": 1, "aluno": "A", "posicao": 3, "sinal": "inadimplente", "professor": "P2", "curso": "Guitarra"},
            {"aluno_id": 2, "aluno": "B", "posicao": 5, "sinal": "inicio_jornada", "professor": "P3", "curso": "Bateria"},
        ]
        r = P.agrupar_risco(linhas)
        self.assertEqual((r["total_alunos"], r["total_sinais"]), (2, 3))
        self.assertEqual(r["alunos"][0]["sinal_principal"], "faltas_seguidas")
        self.assertEqual(r["alunos"][0]["professores"], ["P1", "P2"])
        self.assertEqual(r["alunos_por_sinal"], {"faltas_seguidas": 1, "inadimplente": 1, "inicio_jornada": 1})

    def test_meta_provisoria_some(self):
        l = P.sem_meta_provisoria({"alunos_ativos": 394, "meta_alunos": 650, "meta_prazo": "2027-08-31",
                                   "falta_para_meta": 256, "meta_provisoria": True})
        self.assertEqual(l, {"alunos_ativos": 394, "meta_nota": P.META_NOTA})
        self.assertEqual(P.sem_meta_provisoria({"meta_alunos": 540, "meta_provisoria": False})["meta_alunos"], 540)

    def test_erro_http_vira_erro(self):
        with self.assertRaises(RuntimeError):
            P.chamar("resumo_mes", post_fn=Post(status=401, resposta={"erro": "assinatura"}), mes=date(2026, 12, 1))

    def test_segredo_curto_nao_chama(self):
        with open(self.arq, "w") as f:
            f.write("curto")
        post = Post()
        with self.assertRaises(P.Desligado):
            P.chamar("aniversariantes", post_fn=post)
        self.assertEqual(post.log, [])

    def test_datas(self):
        self.assertEqual(P.primeiro_do_mes("2026-11-30"), date(2026, 11, 1))
        self.assertEqual(P.data_ou_hoje("2026-12-16"), date(2026, 12, 16))


    def test_v2_inadimplencia_manda_situacao(self):
        post = Post()
        P.chamar("inadimplencia", post_fn=post, hoje=date(2026, 12, 16), situacao="ativo")
        corpo = json.loads(post.log[0][1])
        self.assertEqual(corpo, {"operacao": "inadimplencia", "parametros": {"hoje": "2026-12-16", "situacao": "ativo"}})

    def test_v2_parametro_fora_recusado(self):
        post = Post()
        with self.assertRaises(ValueError):
            P.chamar("presenca", post_fn=post, data=date(2026, 12, 16), professor="x")
        self.assertEqual(post.log, [])

    def test_v2_sem_parametro_manda_objeto_vazio(self):
        post = Post()
        P.chamar("rituais", post_fn=post)
        self.assertEqual(json.loads(post.log[0][1]), {"operacao": "rituais", "parametros": {}})

    def test_normalizar_mes_e_inteiro(self):
        self.assertEqual(P.normalizar("financeiro_folha_professores", {"mes": "2026-11"}), {"mes": "2026-11-01"})
        self.assertEqual(P.normalizar("pdi_diagnostico", {"professor_id": "12", "hoje": ""}), {"professor_id": 12})


if __name__ == "__main__":
    unittest.main()


class TestVigia(unittest.TestCase):
    def test_limpa_e_relata(self):
        import vigia_registro as V, vigia_relatorio as R
        d = tempfile.mkdtemp()
        with mock.patch.object(V, "DIR", d), mock.patch.object(R, "STATE", "/nao/existe"):
            V.gravar("lacuna", quem="Kenedy", pergunta="tel 31 98757-0960 deve R$ 230,00?", falta="contas a pagar")
            V.gravar("pedido", quem="Kenedy", o_que="criar ação: ligar pros 3 em risco até sexta", tipo_pedido="acao", prazo="sexta")
            txt = R.relatorio("diario")
            self.assertIn("contas a pagar", txt)
            self.assertIn("Lançar no painel (1)", txt)
            self.assertNotIn("98757", txt)
            self.assertNotIn("230", txt)
            self.assertIn("1x", R.relatorio("semanal"))


class TestPlanoEscrita(unittest.TestCase):
    def _state(self, linhas):
        import sqlite3
        f = tempfile.NamedTemporaryFile(suffix=".db", delete=False); f.close()
        c = sqlite3.connect(f.name)
        c.execute("create table sessions(id text, source text, user_id text, chat_type text)")
        c.execute("create table messages(id integer primary key, session_id text, role text, content text, timestamp real)")
        for i, (src, uid, ct, txt, ts) in enumerate(linhas):
            c.execute("insert into sessions values(?,?,?,?)", (f"s{i}", src, uid, ct))
            c.execute("insert into messages(session_id,role,content,timestamp) values(?,?,?,?)", (f"s{i}", "user", txt, ts))
        c.commit(); c.close()
        return f.name

    def setUp(self):
        import plano_escrita as E
        self.E = E
        d = tempfile.mkdtemp()
        seg = os.path.join(d, "seg"); open(seg, "w").write("b" * 64)
        self.p = [mock.patch.object(E, "PROPOSTAS", os.path.join(d, "p.json")), mock.patch.object(E, "SEGREDO_ARQ", seg),
                  mock.patch.object(P, "URL", "https://x.supabase.co/functions/v1/slash-consulta"),
                  mock.patch.dict(os.environ, {"SLASH_PLANO_ESCRITA": "1"})]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()

    def test_sim_do_alf_grava_uma_vez(self):
        pid = self.E.propor("tarefa_delegar", {"tarefa_id": 3, "pessoa": "Lilly"}, "Delegar pra Lilly", agora=1000)
        st = self._state([("telegram", "1668476586", "dm", "Sim", 1010)])
        post = Post(resposta={"ok": True, "linhas": [{"tarefa_id": 3}]})
        r = self.E.confirmar(pid, post_fn=post, agora=1020, state=st)
        corpo = json.loads(post.log[0][1])
        self.assertEqual(corpo["parametros"]["pedido_id"], pid)
        self.assertEqual(corpo["confirmacao"]["remetente"], "telegram:1668476586")
        self.assertEqual(r["linhas"], [{"tarefa_id": 3}])
        with self.assertRaises(self.E.Negado):
            self.E.confirmar(pid, post_fn=post, agora=1030, state=st)

    def test_sim_do_kenedy_no_privado_grava(self):
        for src, uid in (("telegram", "9259133959"), ("whatsapp", "553187570960@s.whatsapp.net")):
            pid = self.E.propor("tarefa_criar", {"o_que": "x"}, "x", agora=1000)
            post = Post(resposta={"ok": True, "linhas": [{"tarefa_id": 9}]})
            self.E.confirmar(pid, post_fn=post, agora=1020, state=self._state([(src, uid, "dm", "sim", 1010)]))
            self.assertEqual(json.loads(post.log[0][1])["confirmacao"]["remetente"], f"{src}:{uid.split('@')[0]}")

    def test_estranho_grupo_ou_nao_negam(self):
        for linha in [("telegram", "111222333", "dm", "sim", 1010), ("whatsapp", "5521981278047", "group", "sim", 1010),
                      ("whatsapp", "553187570960", "group", "sim", 1010),
                      ("telegram", "1668476586", "dm", "não, muda o prazo", 1010),
                      ("telegram", "9259133959", "dm", "não", 1010)]:
            pid = self.E.propor("tarefa_criar", {"titulo": "x"}, "x", agora=1000)
            post = Post()
            with self.assertRaises(self.E.Negado):
                self.E.confirmar(pid, post_fn=post, agora=1020, state=self._state([linha]))
            self.assertEqual(post.log, [])

    def test_operacao_e_campo_controlado(self):
        with self.assertRaises(ValueError):
            self.E.propor("apagar_tudo", {}, "x")
        with self.assertRaises(ValueError):
            self.E.propor("tarefa_criar", {"remetente": "telegram:1"}, "x")

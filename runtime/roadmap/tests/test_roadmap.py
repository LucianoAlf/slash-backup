import os, sys, tempfile, unittest
from datetime import datetime, timedelta
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import roadmap_core as R
import roadmap_lembretes as L

TZ = R.TZ


def dt(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_db = R.DB
        R.DB = os.path.join(self.tmp.name, "roadmap.db")
        self.relogio = dt("2026-11-26 10:00")
        self.p = mock.patch.object(R, "agora", lambda: self.relogio)
        self.p.start()

    def tearDown(self):
        self.p.stop()
        R.DB = self.old_db
        self.tmp.cleanup()

    def roadmap(self, **kw):
        base = dict(titulo="Canto: chegar a 1 ano", o_que="alunos novos de canto individual", indicador="% que chega a 1 ano",
                    fonte="Emusys", ponto_partida=43, meta=50, prazo="2028-12-05", por_que_importa="quem passa de 1 ano fica mais",
                    gravidade=4, urgencia=4, tendencia=4, unidade="%")
        base.update(kw)
        return R.criar_roadmap(**base)


class TestMeta(Base):
    def test_validar_mostra_o_que_falta(self):
        r = R.criar_roadmap("Melhorar retenção")
        v = R.validar_meta(r)
        self.assertFalse(v["completo"])
        self.assertEqual(v["faltam"], ["o_que", "como_meço", "dá_pra_chegar", "por_que_importa", "ate_quando"])
        self.assertEqual(r["status"], "rascunho")

    def test_meta_completa_vira_ativa(self):
        r = self.roadmap()
        self.assertTrue(R.validar_meta(r)["completo"])
        self.assertEqual(r["status"], "ativo")

    def test_rascunho_vira_ativo_ao_completar(self):
        r = R.criar_roadmap("Churn", o_que="alunos ativos", indicador="% evasão", fonte="Emusys", ponto_partida=5.5, meta=4)
        self.assertEqual(r["status"], "rascunho")
        r = R.atualizar_roadmap(r["id"], por_que_importa="folha no limite", prazo="2027-08-31")
        self.assertEqual(r["status"], "ativo")

    def test_prazo_no_passado_e_meta_igual_ao_ponto_nao_valem(self):
        r = self.roadmap(prazo="2026-01-01", meta=43)
        self.assertEqual(R.validar_meta(r)["faltam"], ["dá_pra_chegar", "ate_quando"])

    def test_nota_fora_da_faixa(self):
        with self.assertRaises(ValueError):
            R.criar_roadmap("x", gravidade=6)

    def test_prioriza_pelo_maior_score(self):
        self.roadmap(titulo="Musicalização", gravidade=5, urgencia=4, tendencia=4)   # 80
        self.roadmap(titulo="Canto", gravidade=4, urgencia=4, tendencia=4)           # 64
        self.roadmap(titulo="Atraso", gravidade=2, urgencia=2, tendencia=2)          # 8
        fila = R.priorizar()
        self.assertEqual([r["titulo"] for r in fila], ["Musicalização", "Canto", "Atraso"])
        self.assertEqual([r["score"] for r in fila], [80, 64, 8])
        self.assertEqual(fila[0]["faixa"], "primeiro da fila")


class TestEisenhower(Base):
    def test_quadrantes_direcao(self):
        self.assertEqual(R.classificar(True, True, "direção"), (1, "fazer"))
        self.assertEqual(R.classificar(False, True, "direção"), (2, "agendar"))
        self.assertEqual(R.classificar(True, False, "direção"), (3, "delegar"))
        self.assertEqual(R.classificar(False, False, "direção"), (4, "eliminar"))

    def test_fora_da_direcao_sugere_delegar(self):
        self.assertEqual(R.classificar(True, True, "secretaria"), (1, "delegar"))
        self.assertEqual(R.classificar(False, True, "pedagógico"), (2, "delegar"))
        self.assertEqual(R.classificar(False, False, "secretaria"), (4, "eliminar"))

    def test_tarefa_guarda_quadrante_e_acao(self):
        t = R.criar_tarefa("Mensagem na 2ª falta", "2026-11-30", "secretaria", urgente=True, importante=True)
        self.assertEqual((t["quadrante"], t["acao_sugerida"]), (1, "delegar"))

    def test_funcao_invalida(self):
        with self.assertRaises(ValueError):
            R.criar_tarefa("x", "2026-11-30", "zelador")

    def test_funcao_aceita_sem_acento(self):
        self.assertEqual(R.criar_tarefa("x", "2026-11-30", "direcao")["dono_funcao"], "direção")


class TestTarefas(Base):
    def test_reprogramar_guarda_historico(self):
        t = R.criar_tarefa("Lista de saídas", "2026-11-27", "pedagógico")
        R.reprogramar_tarefa(t["id"], "2026-12-03", "feriado")
        R.reprogramar_tarefa(t["id"], "2026-12-10")
        h = R.historico_tarefa(t["id"])
        self.assertEqual([(x["prazo_anterior"], x["prazo_novo"]) for x in h],
                         [("2026-11-27", "2026-12-03"), ("2026-12-03", "2026-12-10")])
        self.assertEqual(h[0]["motivo"], "feriado")
        self.assertEqual(R.obter_tarefa(t["id"])["prazo"], "2026-12-10")

    def test_delegar_troca_dono_e_registra(self):
        R.definir_funcao("secretaria", "Lilly")
        t = R.criar_tarefa("Avisar pais", "2026-11-30", "direção", urgente=True, importante=False)
        self.assertEqual(t["acao_sugerida"], "delegar")
        t2 = R.delegar_tarefa(t["id"], "secretaria", motivo="é rotina da secretaria")
        self.assertEqual(t2["dono_funcao"], "secretaria")
        h = R.historico_tarefa(t["id"])
        self.assertEqual((h[0]["dono_funcao_anterior"], h[0]["dono_funcao_novo"]), ("direção", "secretaria"))
        self.assertEqual(R.quem("secretaria"), "secretaria (Lilly)")

    def test_cancelar_e_concluir_fecham(self):
        a = R.criar_tarefa("a", "2026-11-30", "direção")
        b = R.criar_tarefa("b", "2026-11-30", "direção")
        R.cancelar_tarefa(a["id"], "não faz mais sentido")
        R.concluir_tarefa(b["id"])
        self.assertEqual(R.listar_tarefas(), [])
        with self.assertRaises(ValueError):
            R.reprogramar_tarefa(a["id"], "2026-12-01")

    def test_data_invalida(self):
        with self.assertRaises(ValueError):
            R.criar_tarefa("x", "amanhã", "direção")


class TestCincoW2H(Base):
    def test_acao_sem_quem_ou_sem_quando_nao_nasce(self):
        with self.assertRaisesRegex(ValueError, "falta o quem"):
            R.criar_tarefa("Ligar pros pais", "2026-12-01", "")
        with self.assertRaisesRegex(ValueError, "falta o quando"):
            R.criar_tarefa("Ligar pros pais", "", "secretaria")
        with self.assertRaisesRegex(ValueError, "falta o quem"):
            R.criar_tarefa("Ligar pros pais", "2026-12-01", "  ", dono_pessoa="Lilly")  # só nome não basta: dono é função
        self.assertEqual(R.listar_tarefas(), [])

    def test_acao_completa_guarda_tudo(self):
        t = R.criar_tarefa("Gravar 30s do aluno cantando", "2026-12-10", "professor", por_que="aluno vê a própria evolução",
                           onde="sala de canto, São Sebastião", como="celular do professor, na aula da semana 4",
                           quanto_custa_valor="1.200,50", quanto_custa_texto="material de gravação")
        self.assertEqual((t["por_que"], t["onde"], t["quanto_custa_valor"]), ("aluno vê a própria evolução", "sala de canto, São Sebastião", 1200.5))
        self.assertIn("celular", t["como"])
        self.assertEqual(R.custo_txt(t["quanto_custa_valor"], t["quanto_custa_texto"]), "R$ 1.200,50 · material de gravação")

    def test_custo_opcional_e_formato(self):
        t = R.criar_tarefa("x", "2026-12-10", "direção")
        self.assertIsNone(t["quanto_custa_valor"])
        self.assertEqual(R.custo_txt(None, ""), "")
        self.assertEqual(R.reais(300), "R$ 300")
        self.assertEqual(R.reais(49.9), "R$ 49,90")
        self.assertEqual(R.custo_txt(None, "sem custo, só tempo"), "sem custo, só tempo")

    def test_atualizar_tarefa_completa_detalhes(self):
        t = R.criar_tarefa("x", "2026-12-10", "direção")
        t = R.atualizar_tarefa(t["id"], por_que="p", onde="o", como="c", quanto_custa_valor=50)
        self.assertEqual((t["por_que"], t["onde"], t["como"], t["quanto_custa_valor"]), ("p", "o", "c", 50.0))

    def test_roadmap_plano_falta_quem_onde_como(self):
        r = self.roadmap()
        self.assertEqual(R.validar_plano(r)["faltam"], ["quem", "onde", "como"])
        r = R.atualizar_roadmap(r["id"], dono_funcao="pedagógico", onde="canto, as duas unidades", como="protocolo dos 90 dias",
                                quanto_custa_valor=0, quanto_custa_texto="sem custo, tempo da equipe")
        self.assertTrue(R.validar_plano(r)["completo"])
        self.assertEqual(r["dono_funcao"], "pedagógico")

    def test_painel_mostra_custo_quando_ha(self):
        r = self.roadmap(onde="canto, as duas unidades", como="protocolo dos 90 dias", dono_funcao="pedagógico",
                         quanto_custa_valor=2500, quanto_custa_texto="evento de apresentação")
        R.criar_tarefa("Reservar o espaço", "2026-12-10", "secretaria", roadmap_id=r["id"], quanto_custa_valor=300)
        R.criar_tarefa("Chamar os pais", "2026-12-11", "secretaria", roadmap_id=r["id"])
        txt = R.painel(r["id"])
        self.assertIn("💰 R$ 2.500 · evento de apresentação", txt)
        self.assertIn("💰 R$ 300", txt)
        self.assertEqual(txt.count("💰"), 2)  # tarefa sem custo não mostra linha
        self.assertIn("_Dono: pedagógico_ · _canto, as duas unidades_", txt)
        self.assertIn("_Como: protocolo dos 90 dias_", txt)

    def test_nao_bateu_leva_o_contexto_pra_nova_acao(self):
        r = self.roadmap()
        cp = R.criar_checkpoint(r["id"], "2027-06-05", 46, "confere")
        res = R.fechar_checkpoint(cp["id"], 44, hipotese="professor X perde aluno", nova_acao={
            "titulo": "Conversa com professor X", "dono_funcao": "pedagógico", "prazo": "2027-06-12", "onde": "sala dos professores",
            "como": "conversa de 30 min com os números", "quanto_custa_texto": "sem custo"})
        t = res["tarefa"]
        self.assertIn("professor X perde aluno", t["por_que"])
        self.assertEqual((t["onde"], t["quanto_custa_texto"]), ("sala dos professores", "sem custo"))

    def test_migracao_de_banco_antigo(self):
        import sqlite3
        c = sqlite3.connect(R.DB)
        c.executescript("CREATE TABLE tarefas (id INTEGER PRIMARY KEY, titulo TEXT, dono_funcao TEXT, prazo TEXT, status TEXT);"
                        "CREATE TABLE roadmaps (id INTEGER PRIMARY KEY, titulo TEXT, status TEXT);")
        c.commit()
        c.close()
        cols = {r[1] for r in R.conectar().execute("PRAGMA table_info(tarefas)")}
        self.assertTrue({"o_que", "por_que", "onde", "como", "quanto_custa_valor", "quanto_custa_texto"} <= cols)


class TestCheckpoint(Base):
    def test_bateu_novo_ponto_de_partida(self):
        r = self.roadmap()
        cp = R.criar_checkpoint(r["id"], "2027-06-05", 46, "confere se o protocolo puxou o 1 ano")
        res = R.fechar_checkpoint(cp["id"], 47)
        self.assertTrue(res["bateu"])
        self.assertEqual(res["novo_ponto_partida"], 47)
        self.assertEqual(R.obter_roadmap(r["id"])["ponto_partida"], 47)
        self.assertEqual(R.obter_roadmap(r["id"])["ponto_partida_original"], 43)
        self.assertEqual(R.obter_checkpoint(cp["id"])["status"], "segue")
        self.assertEqual(len(R.listar_medicoes(r["id"])), 1)
        self.assertFalse(res["meta_batida"])

    def test_nao_bateu_exige_hipotese_e_acao(self):
        r = self.roadmap()
        cp = R.criar_checkpoint(r["id"], "2027-06-05", 46, "confere")
        with self.assertRaisesRegex(ValueError, "hipótese"):
            R.fechar_checkpoint(cp["id"], 44)
        with self.assertRaisesRegex(ValueError, "ação com dono e prazo"):
            R.fechar_checkpoint(cp["id"], 44, hipotese="professor X perde aluno")
        with self.assertRaisesRegex(ValueError, "ação com dono e prazo"):
            R.fechar_checkpoint(cp["id"], 44, hipotese="h", nova_acao={"titulo": "Conversar", "dono_funcao": "pedagógico"})
        self.assertIsNone(R.obter_checkpoint(cp["id"])["fechado_em"])  # nada foi gravado nas tentativas
        self.assertEqual(R.listar_medicoes(r["id"]), [])

    def test_nao_bateu_cria_tarefa_com_dono_e_prazo(self):
        r = self.roadmap()
        cp = R.criar_checkpoint(r["id"], "2027-06-05", 46, "confere")
        res = R.fechar_checkpoint(cp["id"], 44, hipotese="professor X perde aluno depois do 6º mês",
                                  nova_acao={"titulo": "Conversa com professor X", "dono_funcao": "pedagógico", "prazo": "2027-06-12"})
        self.assertFalse(res["bateu"])
        self.assertEqual(R.obter_checkpoint(cp["id"])["status"], "ajustar")
        self.assertEqual(R.obter_roadmap(r["id"])["ponto_partida"], 43)  # não andou
        t = res["tarefa"]
        self.assertEqual((t["dono_funcao"], t["prazo"], t["checkpoint_id"], t["roadmap_id"]), ("pedagógico", "2027-06-12", cp["id"], r["id"]))

    def test_nao_fecha_duas_vezes(self):
        r = self.roadmap()
        cp = R.criar_checkpoint(r["id"], "2027-06-05", 46, "x")
        R.fechar_checkpoint(cp["id"], 46)
        with self.assertRaises(ValueError):
            R.fechar_checkpoint(cp["id"], 46)

    def test_meta_que_desce_bate_quando_menor(self):
        r = self.roadmap(titulo="Churn", ponto_partida=5.5, meta=4, indicador="% evasão mensal")
        cp = R.criar_checkpoint(r["id"], "2027-03-05", 5, "primeira queda")
        self.assertTrue(R.fechar_checkpoint(cp["id"], 4.8)["bateu"])
        cp2 = R.criar_checkpoint(r["id"], "2027-08-05", 4, "meta")
        res = R.fechar_checkpoint(cp2["id"], 3.9)
        self.assertTrue(res["meta_batida"])
        self.assertEqual(R.obter_roadmap(r["id"])["status"], "batida")

    def test_medicao_avulsa(self):
        r = self.roadmap()
        m = R.registrar_medicao(r["id"], "44,5", "2026-12-05", "mantém o protocolo")
        self.assertEqual((m["valor"], m["decisao"], m["indicador"]), (44.5, "mantém o protocolo", "% que chega a 1 ano"))


class TestRituais(Base):
    def test_semanal(self):
        r = R.criar_ritual("Alunos em alerta", "semanal", "08:30", dia_semana="segunda", duracao_min=15, dono_funcao="pedagógico, secretaria")
        self.assertEqual(R.proxima_ocorrencia(r), dt("2026-11-30 08:30"))  # 26/11/2026 é quinta
        self.assertEqual(r["dono_funcao"], "pedagógico, secretaria")

    def test_mensal_dia_5(self):
        r = R.criar_ritual("Números do mês", "mensal", "10:00", dia_mes=5)
        self.assertEqual(R.proxima_ocorrencia(r), dt("2026-12-05 10:00"))

    def test_mensal_dia_31_cai_no_ultimo_dia(self):
        r = R.criar_ritual("Fechamento", "mensal", "18:00", dia_mes=31)
        self.relogio = dt("2027-02-01 09:00")
        self.assertEqual(R.proxima_ocorrencia(r, self.relogio), dt("2027-02-28 18:00"))

    def test_segunda_quinta_do_mes(self):
        r = R.criar_ritual("Reunião professores de canto", "mensal_nesima", "19:00", dia_semana="quinta", nesima=2, duracao_min=45)
        self.assertEqual(R.proxima_ocorrencia(r), dt("2026-12-10 19:00"))  # quintas de dez/26: 3, 10...
        self.assertEqual(R.descricao_recorrencia(r), "2ª quinta do mês às 19h")

    def test_ultima_sexta(self):
        r = R.criar_ritual("Fecho", "mensal_nesima", "17:00", dia_semana="sexta", nesima=-1)
        self.assertEqual(R.proxima_ocorrencia(r), dt("2026-11-27 17:00"))

    def test_trimestral_padrao(self):
        r = R.criar_ritual("Revisão do roadmap", "trimestral", "10:00", dia_mes=5)
        self.assertEqual(R.proxima_ocorrencia(r), dt("2026-12-05 10:00"))
        self.relogio = dt("2027-03-06 00:00")
        self.assertEqual(R.proxima_ocorrencia(r, self.relogio), dt("2027-06-05 10:00"))

    def test_validacoes(self):
        with self.assertRaises(ValueError):
            R.criar_ritual("x", "semanal")
        with self.assertRaises(ValueError):
            R.criar_ritual("x", "mensal_nesima", dia_semana="quinta", nesima=5)
        with self.assertRaises(ValueError):
            R.criar_ritual("x", "diario")


class TestPainel(Base):
    def test_painel_tem_meta_checkpoints_tarefas(self):
        r = self.roadmap()
        R.definir_funcao("pedagógico", "Aline")
        cp1 = R.criar_checkpoint(r["id"], "2026-11-01", 45, "confere o arranque")
        R.fechar_checkpoint(cp1["id"], 45)
        R.criar_checkpoint(r["id"], "2027-06-05", 46, "confere o 6º mês")
        R.criar_tarefa("Lista dos alunos que saíram", "2026-11-25", "pedagógico", roadmap_id=r["id"])
        R.criar_tarefa("Marcar quem tinha faltas", "2026-12-03", "pedagógico", roadmap_id=r["id"])
        feita = R.criar_tarefa("Abrir planilha", "2026-11-20", "secretaria", roadmap_id=r["id"])
        R.concluir_tarefa(feita["id"])
        R.criar_ritual("Números do mês", "mensal", "10:00", dia_mes=5, roadmap_id=r["id"])
        txt = R.painel(r["id"])
        for esperado in ("🎯 *CANTO: CHEGAR A 1 ANO*", "45% → *50%*", "🚩 *CHECKPOINTS*", "✅ nov/26", "⏳ jun/27",
                         "📋 *TAREFAS*", "🔴 Lista dos alunos", "⏳ Marcar quem tinha faltas", "pedagógico (Aline)", "✅ 1 feita", "🔁 *REVISITAS*"):
            self.assertIn(esperado, txt)
        for banido in ("SMART", "GUT", "Eisenhower", "quadrante", "score"):
            self.assertNotIn(banido, txt)

    def test_painel_geral_vazio(self):
        self.assertIn("Nenhum roadmap", R.painel_geral())


class TestLembretes(Base):
    def gerar(self, quando):
        self.relogio = dt(quando)
        return L.gerar(self.relogio)

    def test_sem_nada_sem_saida(self):
        self.assertEqual(self.gerar("2026-11-26 10:00"), ("", []))

    def test_amanha_hoje_venceu_um_por_vez(self):
        t = R.criar_tarefa("Lista de saídas", "2026-11-27", "pedagógico")
        txt, ch = self.gerar("2026-11-26 10:00")
        self.assertIn("Vence amanhã (27/nov)", txt)
        L.marcar(ch, self.relogio)
        self.assertEqual(self.gerar("2026-11-26 10:01"), ("", []))      # idempotente
        txt, ch = self.gerar("2026-11-27 09:00")
        self.assertIn("Vence hoje", txt)
        L.marcar(ch, self.relogio)
        txt, ch = self.gerar("2026-11-28 09:00")
        self.assertIn("Venceu ontem", txt)
        self.assertIn("Reprogramo, passo pra alguém ou cancelo?", txt)
        self.assertIn(f"#{t['id']}", txt)
        L.marcar(ch, self.relogio)
        self.assertEqual(self.gerar("2026-11-30 12:00"), ("", []))      # aviso único: não repete atraso

    def test_cron_parado_manda_so_o_estagio_atual(self):
        R.criar_tarefa("x", "2026-11-27", "direção")
        txt, ch = self.gerar("2026-11-29 09:00")
        self.assertEqual(len(ch), 1)
        self.assertIn("Venceu há 2 dias", txt)
        self.assertNotIn("Vence amanhã", txt)

    def test_nao_avisa_de_madrugada(self):
        R.criar_tarefa("x", "2026-11-27", "direção")
        self.assertEqual(self.gerar("2026-11-26 07:30"), ("", []))
        self.assertNotEqual(self.gerar("2026-11-26 09:00")[0], "")

    def test_reprogramar_reabre_os_avisos(self):
        t = R.criar_tarefa("x", "2026-11-26", "direção")
        txt, ch = self.gerar("2026-11-26 10:00")
        self.assertIn("Vence hoje", txt)
        L.marcar(ch, self.relogio)
        R.reprogramar_tarefa(t["id"], "2026-11-30")
        txt, ch = self.gerar("2026-11-29 10:00")
        self.assertIn("Vence amanhã (30/nov)", txt)

    def test_concluida_ou_cancelada_nao_avisa(self):
        a = R.criar_tarefa("a", "2026-11-27", "direção")
        b = R.criar_tarefa("b", "2026-11-27", "direção")
        R.concluir_tarefa(a["id"])
        R.cancelar_tarefa(b["id"])
        self.assertEqual(self.gerar("2026-11-26 10:00"), ("", []))

    def test_ritual_chegando_com_pauta_e_uma_vez(self):
        R.definir_funcao("pedagógico", "Aline")
        R.criar_ritual("Alunos em alerta", "semanal", "08:30", dia_semana="segunda", duracao_min=15,
                       dono_funcao="pedagógico, secretaria", pauta="Quem acendeu sinal; Quem já foi contatado", antecedencia_min=60)
        self.assertEqual(self.gerar("2026-11-30 07:00"), ("", []))        # ainda cedo
        txt, ch = self.gerar("2026-11-30 07:35")
        self.assertIn("REVISITA CHEGANDO", txt)
        self.assertIn("Alunos em alerta", txt)
        self.assertIn("em 55 min (às 8h30)", txt)
        self.assertIn("• Quem acendeu sinal", txt)
        self.assertIn("• Quem já foi contatado", txt)
        self.assertIn("pedagógico (Aline)", txt)
        L.marcar(ch, self.relogio)
        self.assertEqual(self.gerar("2026-11-30 07:40"), ("", []))
        self.assertEqual(self.gerar("2026-11-30 08:45"), ("", []))        # já começou, não avisa

    def test_ritual_desativado_nao_avisa(self):
        r = R.criar_ritual("x", "semanal", "08:30", dia_semana="segunda")
        R.editar_ritual(r["id"], ativo=False)
        self.assertEqual(self.gerar("2026-11-30 08:00"), ("", []))

    def test_main_imprime_e_marca(self):
        R.criar_tarefa("Lista", "2026-11-26", "direção")
        self.relogio = dt("2026-11-26 10:00")
        import io, contextlib
        buf = io.StringIO()
        with mock.patch.object(L.R, "agora", lambda: self.relogio), contextlib.redirect_stdout(buf):
            self.assertEqual(L.main(), 0)
            self.assertIn("Vence hoje", buf.getvalue())
            buf2 = io.StringIO()
        with mock.patch.object(L.R, "agora", lambda: self.relogio), contextlib.redirect_stdout(buf2):
            L.main()
        self.assertEqual(buf2.getvalue(), "")


if __name__ == "__main__":
    unittest.main()

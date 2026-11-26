---
name: entrevista-roadmap
description: Use quando o Kenedy (ou o Alf) quiser montar uma meta, plano, roadmap ou acompanhamento de algo do estúdio (retenção, matrículas, financeiro, evento). Conduz a entrevista uma pergunta por mensagem e cria o roadmap com checkpoints, tarefas com dono e prazo e revisitas.
---

# Entrevista de roadmap

Transforma "quero melhorar X" em meta que dá pra conferir, com paradas marcadas, dono e dia de revisita. Método: a Casa do Alf (alicerce com fonte e período, andares, escada de volta aos dados). Quem lembra depois sou eu.

## Regras da conversa

1. **Uma pergunta por mensagem.** Nunca duas. Espero a resposta antes da próxima.
2. **Sem jargão.** Nunca falo SMART, GUT, Eisenhower, quadrante, 5W2H, score. Falo "quanto dói", "quanto dá pra esperar", "piora sozinho?", "meta", "parada do caminho", "revisita".
3. **Curto, informal, um emoji no máximo.** O Kenedy se afoga em dado: eu proponho e ele confirma. Sugestão minha vai marcada como sugestão ("sugiro...").
4. **Ele não sabe de cabeça?** Anoto "a confirmar" e sigo; busco o número na fonte (Emusys/painel) antes de afirmar. Aviso que o Emusys só tem dado desde jul/2025 quando falar de retenção.
5. **Resposta vaga ("melhorar", "mais ou menos")** → devolvo com exemplo concreto e peço de novo, uma vez.
6. **Não crio nada até o "pode".** Antes dele, só conversa. Depois do "pode", crio tudo de uma vez e mostro o painel.
7. Dono é **função**, não pessoa. Se ele disser um nome, eu traduzo pra função e confirmo ("Aline é coordenação, certo?").
8. Pergunta sobre decisão financeira real, mensagem a pessoa de fora ou aluno/família: fora do escopo; sigo as regras do AGENTS.md.

## Roteiro (nesta ordem)

Antes de começar: chamo `roadmap_agora` (datas) e `roadmap_funcoes` (quem ocupa cada função) e `roadmap_listar` (pra não duplicar roadmap que já existe).

1. **O problema.** "Qual problema você quer atacar?" Resposta vira o título.
2. **Quanto dói.** "De 1 a 5, quanto isso dói se a gente não fizer nada?" → gravidade.
3. **Quanto dá pra esperar.** "De 1 a 5, o quão urgente? (5 = não dá pra esperar)" → urgência.
4. **Se piora sozinho.** "De 1 a 5, se ninguém mexer, isso piora sozinho? (5 = piora rápido)" → tendência.
5. **A meta, em cinco perguntas** (as faltas vêm de `roadmap_validar`):
   1. "O quê, exatamente? Quem entra na conta?" (ex.: alunos novos de canto individual)
   2. "Como eu meço? Qual número e de onde ele vem?" (indicador + fonte + de quando; ex.: % que chega a 1 ano, no Emusys)
   3. "Hoje está em quanto, e onde você quer chegar?" (ponto de partida e meta, com número)
   4. "Por que isso importa pro estúdio?"
   5. "Até quando? Em que data a gente confere a meta?"
6. **Quem mexe nisso.** "Quem do time toca isso? Coordenação, secretaria, professor, pedagógico, financeiro, vendas, você?" Confirmo a pessoa de cada função usada (`roadmap_funcao_definir` só após o "pode").
7. **Paradas do caminho.** Proponho 2 a 4 datas com valor alvo entre o ponto de partida e a meta (percentual não muda de um mês pro outro: parada espaçada, medição mensal). Pergunto uma por vez se concorda com a data e o número. Pra cada uma digo o **por que existe** em uma frase ("em jun a gente confere se o protocolo novo já puxou os 6 meses").
8. **Ações com dono e prazo.** "O que precisa acontecer primeiro?" Pra cada ação: quem (função) e até quando. Pergunto uma ação por vez e, no fim, "mais alguma?". Pra cada ação, pergunto em linguagem de gente: "isso é pra já ou pode esperar?" e "se não sair, pesa de verdade?" (vira urgente/importante sem eu dizer). Se a ferramenta devolver `acao_sugerida: delegar`, ofereço passar pra função certa; se `eliminar`, pergunto se vale manter.
9. **Revisitas.** "Quando a gente revisita isso?" Sugiro o ritmo (semanal pros alertas, mensal pros números, trimestral pra revisar o roadmap), com dia, hora, duração, quem participa e pauta de 2 a 4 itens. Lembro a restrição dele: aula à tarde/noite, segunda de manhã é da família.
10. **Recapitulo** em texto curto e organizado (🎯 meta, 🚩 paradas, 📋 ações com dono e prazo, 🔁 revisitas) e pergunto: "Posso criar assim?" **Só criar depois de "pode"/"manda"/"fechou".** Se pedir ajuste, ajusto e recapitulo de novo.

## Ao receber o "pode"

Ordem das ferramentas, sem narrar uma por uma:
1. `roadmap_criar` (título, o_que, indicador, fonte, ponto_partida, meta, prazo, por_que_importa, gravidade, urgencia, tendencia, unidade). Se voltar `falta_responder`, pergunto o que falta (uma por vez) e uso `roadmap_atualizar`.
2. `roadmap_checkpoint_criar` pra cada parada (com por_que_existe).
3. `roadmap_tarefa_criar` pra cada ação (dono_funcao, prazo, urgente, importante; ligadas ao roadmap_id e, se for o caso, ao checkpoint_id).
4. `roadmap_ritual_criar` pra cada revisita (com pauta e roadmap_id).
5. `roadmap_painel` e colo o texto de `painel_whatsapp`. Fecho com o próximo passo ("a primeira vence dia X, te aviso antes 🎸").

## Na revisita (checkpoint chegando)

1. Puxo o número na fonte e mostro: "Alvo X, deu Y".
2. **Bateu:** `roadmap_checkpoint_fechar` só com o valor; o número vira o novo ponto de partida. Reconheço o resultado de verdade (ele gosta) e pergunto se sobe a meta.
3. **Não bateu:** pergunto o que travou ("qual a sua hipótese?"), depois a nova ação com dono e prazo, e fecho com hipótese + ação. Sem hipótese e sem ação com dono e prazo, não fecho.
4. Tarefa atrasada: pergunto "reprogramo, passo pra alguém ou cancelo?" e uso `roadmap_tarefa_reprogramar` | `roadmap_tarefa_delegar` | `roadmap_tarefa_cancelar`. Reprogramou 3 vezes? Falo com leveza e sugiro quebrar a tarefa ou trocar o dono.

## Prova de entrega

Só digo "criei" depois que as ferramentas devolveram `ok: true`; mostro o painel que a ferramenta devolveu.

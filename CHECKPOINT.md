# CHECKPOINT — Slash

Atualizado em 25/11/2026.

- Etapa 0 (mapa da casa): feita.
- Etapa 1 (SOUL): provisório aprovado em entrevista; AGENTS mínimo.
- Etapa 3 (runtime sem canal): **parcial**. Hermes v0.23.1 instalado na VPS do Kenedy, usuário `slash`, unit `hermes-gateway-slash` instalada (parada/desabilitada), skills e toolsets desligados, `prompt-size` ok. Detalhes: `runtime/INSTALACAO.md`.

## Rollout (Alf, 25/11 15h56)
- **Fase 1:** o Slash fala SÓ com o Kenedy, no privado. Sem grupo e sem equipe.
- Fases seguintes (grupo do administrativo, equipe): depois, em etapas, com ok do Alf.
- Questionário da equipe não bloqueia a fase 1.

## Pendências
1. Login OAuth da conta GPT do Kenedy (modelo `openai-codex` / `gpt-6-luna`); só então subir o serviço e testar uma sessão nova com a voz certa.
2. QR do número +55 31 98214-4371 (canal) — não ligado.
3. RPCs/ferramentas de leitura (Etapa 5 em diante).
4. Hardening que depende do ok do Alf: senha root e login por senha no SSH.

## 25/11 noite — Etapa 1 fechada (aguarda aceite final do Alf/Kenedy)
- SOUL (identidade de parceiro, marca 🎸, toque do Slash do Guns, PT-BR sempre), PESSOAS, AGENTS (ciclo, escola, permissões e memória resumidas, já consigo / ainda não existe), PERMISSOES e MEMORY-POLICY publicados. Fonte: docs/REGRAS-KENEDY-2026-11-25.md.
- Runtime: WhatsApp (bot, Alf+Kenedy, grupo Operações com menção) e Telegram; Groq whisper-large-v3 pt; visão gemini-3.1-flash-lite; toolsets memory/session_search/cronjob/vision/todo; avisos do Hermes suprimidos; home WhatsApp = grupo, Telegram = Kenedy.
- Próximo: Etapa 4 (leitura Emusys/painel por RPC: presença, faltas, 💲), agenda própria do Slash, ouvinte só-leitura do WhatsApp da escola.

## 25/11 23h — fechamento do dia
- Pronto: Etapa 0, Etapa 1 (SOUL/AGENTS/PESSOAS/PERMISSOES/MEMORY + CONTEXTO-KENEDY), Etapa 2 (WhatsApp, Telegram, grupo Operações), áudio/visão, memória, agenda própria com rotinas sem LLM.
- Próximo: transcrição do grupo de mentoria; horários das secretárias; Etapa 3 (fechar o que está aberto) e Etapa 4 (ferramentas de leitura), com "pode" do Alf.

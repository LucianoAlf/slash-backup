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

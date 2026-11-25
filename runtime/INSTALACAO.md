# Instalação do runtime Hermes do Slash (Etapa 3, parcial)

VPS do Kenedy (Ubuntu 24.04, 7,9 GB RAM). Feito em 25/11/2026. Sem canal, sem ferramentas, sem credenciais.

## Versões (mesmas da LAHQ: lia/mila)
- Hermes Agent v0.23.1 (2026.9.24), commit `3b42157858` (NousResearch/hermes-agent), instalação "git".
- Python 3.11.18 (venv via `uv` 0.13.10, em `/usr/local/bin/uv`).
- Dependências: o `pip install -e .` não trouxe o conjunto completo; foi aplicado o `uv pip freeze` do venv da lia (107 pacotes) para ficar idêntico.

## Passos
```bash
useradd -m -s /bin/bash slash                      # sem sudo
curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh
su - slash -c 'mkdir -p ~/.hermes && cd ~/.hermes && git clone https://github.com/NousResearch/hermes-agent.git \
  && cd hermes-agent && git checkout 3b42157858 && uv venv --python 3.11 venv \
  && uv pip install --python venv/bin/python -e . && uv pip install --python venv/bin/python -r <freeze-da-lia>'
```
- `SOUL.md` -> `/home/slash/.hermes/SOUL.md`; `AGENTS.md` -> `/home/slash/AGENTS.md` (CWD lógico); `config.yaml` -> `/home/slash/.hermes/config.yaml` (cópias neste diretório).
- Skills desligadas: `hermes skills opt-out --remove --yes` (marcador `.no-bundled-skills`); toolsets `[]` em todas as plataformas.
- Unit: `/etc/systemd/system/hermes-gateway-slash.service` (system unit, mesmo padrão da lahq; cópia em `hermes-gateway-slash.service`). Está **desabilitada e parada**; `TERMINAL_CWD=/home/slash` no ambiente.
- Modelo: `openai-codex` / `gpt-6-luna`, reasoning high. Login OAuth da conta GPT do Kenedy feito em 25/11 16h29 por device code (`hermes auth add openai-codex --type oauth --label kenedy`, credencial #1 `kenedy`); a conta exigiu ligar "login com código de dispositivo" em Segurança e login do ChatGPT. Smoke `hermes chat -q` respondeu pelo Luna. Nenhuma credencial da LA foi copiada.
- Firewall: `ufw allow 22/tcp` + `ufw enable` (nada mais escuta fora o SSH).

## Prova
`TERMINAL_CWD=/home/slash hermes prompt-size`: system prompt 3,0 KB; context (AGENTS.md) 387 B; skills index 0 B; 0 tools; memória 0 B. Modelo gpt-6-luna.

## Avisos
- `hermes` reclama de node/npm/ripgrep ausentes (`libatomic1` exige sudo/root). Irrelevante sem ferramentas; instalar como root quando houver ferramentas.
- Não foram alterados: senha root, login por senha no SSH (dependem de ok do Alf).

## Rollback
```bash
systemctl disable --now hermes-gateway-slash; rm /etc/systemd/system/hermes-gateway-slash.service; systemctl daemon-reload
userdel -r slash          # apaga /home/slash inteiro
ufw disable               # reverte o firewall
rm /usr/local/bin/uv /usr/local/bin/uvx
```

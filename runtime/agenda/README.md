# Agenda própria do Slash

- Banco: `/home/slash/agenda/agenda.db` (SQLite, horário de Brasília). Áreas: `pessoal` e `estudio`.
- Conector MCP `agenda` (config.yaml → mcp_servers.agenda): `agenda_agora`, `agenda_adicionar`, `agenda_listar`, `agenda_editar`, `agenda_cancelar`. Toolset `agenda` ligado em telegram e whatsapp.
- Rotinas sem LLM (hermes cron, `--no-agent`, America/Sao_Paulo, entrega no WhatsApp do Kenedy, falha avisa o Alf):
  - `agenda-lembretes` · a cada minuto · `agenda_lembretes.py` (pega atrasados até 3h; cada aviso sai uma vez só, tabela `avisos`)
  - `agenda-bom-dia` · 7h30 · `agenda_manha.py` (dia vazio = silêncio)
  - `agenda-semana` · domingo 20h · `agenda_semana.py`
- Scripts ficam em `~/.hermes/scripts/`; núcleo e conector em `/home/slash/agenda/`.
- Teste ponta a ponta 25/11 22h04: lembrete entregue no WhatsApp do Alf (deliveries.db = delivered).

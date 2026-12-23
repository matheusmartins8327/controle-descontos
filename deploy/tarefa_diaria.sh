#!/bin/bash
# Tarefa diária no PythonAnywhere: backup do banco + instalação de atualizações publicadas no GitHub.
DIR="$HOME/controle-descontos"
PY="${PY:-python3.11}"
# Localiza o arquivo WSGI do Web app (ex.: /var/www/usuario_pythonanywhere_com_wsgi.py)
localizar_wsgi() {
  local arquivos=(/var/www/*_wsgi.py)
  [ -e "${arquivos[0]}" ] || return 1
  for f in "${arquivos[@]}"; do
    # prefere o do próprio usuário (sem diferenciar maiúsculas/minúsculas)
    if [[ "${f,,}" == "/var/www/${USER,,}_"* ]]; then echo "$f"; return 0; fi
  done
  echo "${arquivos[0]}"
}
WSGI="${WSGI:-$(localizar_wsgi || true)}"
set -e
cd "$DIR"
# v6.02: se a atualização parar no meio, avisa no sino do sistema
avisar_falha() {
  $PY -c "import app; app.registrar_erro('atualizacao:diaria', 'atualizacao', 'A atualização diária não foi concluída', 'Veja o registro da tarefa agendada no PythonAnywhere.')" || true
}
trap avisar_falha ERR

$PY -c "import app; print('Backup:', app.backup_banco('-diario'))" || true  # sem backup, a atualização segue
# resumo diário de pendências do Financeiro e reenvio de e-mails na fila
$PY -c "import app; print('E-mails:', app.tarefa_diaria())" || true

git fetch -q origin main
if [ "$(git rev-parse HEAD)" != "$(git rev-parse origin/main)" ]; then
  $PY -c "import app; app.backup_banco('-antes-atualizacao')" || true
  git reset -q --hard origin/main  # o servidor fica idêntico ao GitHub
  $PY -m pip install --user -q --disable-pip-version-check --no-warn-script-location -r requirements.txt
  touch "$WSGI"
  echo "Atualizado para: $(git log -1 --format='%h %s')"
else
  echo "Sem atualizações."
fi
$PY -c "import app; app.resolver_erro('atualizacao:diaria')" || true

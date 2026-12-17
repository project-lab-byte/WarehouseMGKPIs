#!/usr/bin/env bash
# Publica o estado atual (HEAD) no repositório público project-lab-byte/WarehouseMGKPIs.
# O público recebe um commit por publicação, sem o histórico do fork (não expõe e-mails de quem contribuiu).
# Uso (Git Bash):  bash scripts/publicar.sh "mensagem da publicação"
set -euo pipefail
MSG="${1:-Atualiza o painel WarehouseMGKPIs}"
git diff --quiet HEAD || { echo "Há alterações não commitadas: faça o commit antes de publicar."; exit 1; }
git fetch -q publico || true
PAI=$(git rev-parse -q --verify refs/remotes/publico/main || true)
export GIT_AUTHOR_NAME="project-lab-byte" GIT_AUTHOR_EMAIL="nino884455@gmail.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
if [ -n "$PAI" ] && [ "$(git rev-parse "$PAI^{tree}")" = "$(git rev-parse HEAD^{tree})" ]; then
  echo "Nada novo para publicar."; exit 0
fi
COMMIT=$(git commit-tree HEAD^{tree} ${PAI:+-p "$PAI"} -m "$MSG")
git push publico "$COMMIT:refs/heads/main"
echo "Publicado: https://project-lab-byte.github.io/WarehouseMGKPIs/"

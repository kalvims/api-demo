#!/usr/bin/env bash
# Aguarda o PostgreSQL aceitar conexões antes de entregar o controle ao comando
# do container. O healthcheck do compose já cobre o caso normal; isto protege
# reinícios do banco e execuções fora do compose.
set -euo pipefail

host="${POSTGRES_HOST:-db}"
port="${POSTGRES_PORT:-5432}"
tentativas="${DB_WAIT_RETRIES:-30}"

if [[ "${DB_WAIT:-1}" == "1" ]]; then
  for ((i = 1; i <= tentativas; i++)); do
    if python - "$host" "$port" <<'PY'
import socket, sys
host, port = sys.argv[1], int(sys.argv[2])
with socket.create_connection((host, port), timeout=2):
    pass
PY
    then
      echo "entrypoint: PostgreSQL disponível em ${host}:${port}"
      break
    fi
    if ((i == tentativas)); then
      echo "entrypoint: PostgreSQL indisponível em ${host}:${port} após ${tentativas} tentativas" >&2
      exit 1
    fi
    echo "entrypoint: aguardando PostgreSQL em ${host}:${port} (${i}/${tentativas})..."
    sleep 2
  done
fi

exec "$@"

#!/usr/bin/env bash
set -euo pipefail

model_root=${OPTIMIST_MODEL_ROOT:-/models}
python3.12 /opt/optimist-deploy/cache_bundle.py check "$model_root"
if [[ "$model_root" != /models ]]; then
    echo "The Vast template expects the restored model directory mounted at /models." >&2
    exit 1
fi

cat >/etc/supervisor/conf.d/optimist.conf <<'EOF'
[program:optimist]
directory=/opt/Optimist
command=/bin/bash /opt/optimist-deploy/run.sh
autostart=true
autorestart=false
stopwaitsecs=30
redirect_stderr=true
stdout_logfile=/var/log/optimist.log
stdout_logfile_maxbytes=20MB
stdout_logfile_backups=2
EOF
supervisorctl reread
supervisorctl update optimist
supervisorctl status optimist

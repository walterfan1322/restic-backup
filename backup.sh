#!/usr/bin/env bash
set -euo pipefail

export RESTIC_REPOSITORY="/mnt/apacer_backup/restic-monitor-backup"
export RESTIC_PASSWORD_FILE="/etc/restic-monitor/password"

BACKUP_TAGS=("monitor-server" "daily")
BACKUP_PATHS=(
  /etc/prometheus
  /var/lib/prometheus
  /etc/grafana
  /var/lib/grafana
  /home/$USER/monitor-logger
  /etc/systemd/system
  # /var/lib/tailscale
)

mountpoint -q /mnt/apacer_backup || mount /mnt/apacer_backup

if ! restic snapshots >/dev/null 2>&1; then
  restic init
fi

restic backup \
  --one-file-system \
  --exclude-file /etc/restic-monitor/excludes.txt \
  --tag "${BACKUP_TAGS[0]}" \
  --tag "${BACKUP_TAGS[1]}" \
  "${BACKUP_PATHS[@]}"

restic forget \
  --group-by paths,tags \
  --keep-daily 14 \
  --keep-weekly 8 \
  --keep-monthly 12 \
  --prune

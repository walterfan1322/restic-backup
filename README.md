# Restic Backup

Automated daily encrypted backups of a Prometheus monitoring server to an external NTFS drive using [Restic](https://restic.net/). Includes remote deployment automation via SSH.

## What Gets Backed Up

- `/etc/prometheus` — Prometheus configuration
- `/var/lib/prometheus` — Time-series data
- `/etc/grafana` — Grafana configuration
- `/var/lib/grafana` — Grafana data
- `/home/$USER/monitor-logger` — Metrics logger
- `/etc/systemd/system` — Service definitions

## Features

- **Daily Backups at 3:30 AM**: systemd timer-based scheduling
- **Retention Policy**: 14 daily, 8 weekly, 12 monthly snapshots with auto-prune
- **Auto Mount**: Detects and mounts NTFS drive if needed
- **Smart Exclusions**: Skips cache/tmp directories to prevent bloat
- **Self-Initializing**: Creates Restic repository on first run
- **Remote Deployment**: One-command setup via SSH (Python + Paramiko)

## Quick Start

### Remote Deployment (Recommended)

```bash
export BACKUP_SERVER_HOST="your_server_ip"
export BACKUP_SERVER_USER="your_username"
python3 deploy_restic_backup.py
```

This handles everything: installs Restic, creates password file, deploys backup script, sets up systemd timer.

### Manual Backup

```bash
export RESTIC_REPOSITORY="/mnt/apacer_backup/restic-monitor-backup"
export RESTIC_PASSWORD_FILE="/etc/restic-monitor/password"
/usr/local/bin/monitor-restic-backup.sh
```

## Retention Policy

| Type | Count |
|------|-------|
| Daily | 14 |
| Weekly | 8 |
| Monthly | 12 |

## Requirements

- Linux server with systemd
- Restic (`apt install restic`)
- ntfs-3g (for NTFS drive support)
- Python 3 + Paramiko (for remote deployment only)

import json
import secrets
from pathlib import Path

import paramiko


LOCAL_DIR = Path(__file__).resolve().parent
SERVER_HOST = os.environ.get("BACKUP_SERVER_HOST", "")
SERVER_USER = os.environ.get("BACKUP_SERVER_USER", "")
SERVER_PASSWORD = os.environ.get("BACKUP_SERVER_PASSWORD", "")
MOUNTPOINT = os.environ.get("BACKUP_MOUNTPOINT", "/mnt/apacer_backup")
UUID = os.environ.get("BACKUP_DISK_UUID", "")
REPO_PATH = f"{MOUNTPOINT}/restic-monitor-backup"


def run(client: paramiko.SSHClient, command: str, timeout: int = 120):
    stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
    out = stdout.read().decode(errors="ignore")
    err = stderr.read().decode(errors="ignore")
    code = stdout.channel.recv_exit_status()
    return code, out, err


def sudo(command: str) -> str:
    escaped = command.replace("\\", "\\\\").replace('"', '\\"')
    return f"echo {SERVER_PASSWORD} | sudo -S -p '' bash -lc \"{escaped}\""


def main():
    password = secrets.token_urlsafe(32)

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        SERVER_HOST,
        username=SERVER_USER,
        password=SERVER_PASSWORD,
        timeout=20,
        banner_timeout=20,
        auth_timeout=20,
    )

    try:
        sftp = client.open_sftp()
        try:
            sftp.put(str(LOCAL_DIR / "backup.sh"), "/tmp/monitor-restic-backup.sh")
            sftp.put(str(LOCAL_DIR / "excludes.txt"), "/tmp/restic-monitor-excludes.txt")
            sftp.put(
                str(LOCAL_DIR / "restic-monitor-backup.service"),
                "/tmp/restic-monitor-backup.service",
            )
            sftp.put(
                str(LOCAL_DIR / "restic-monitor-backup.timer"),
                "/tmp/restic-monitor-backup.timer",
            )
        finally:
            sftp.close()

        commands = [
            (
                sudo(
                    "apt-get update && apt-get install -y restic ntfs-3g"
                ),
                600,
            ),
            (
                sudo(
                    f"mkdir -p {MOUNTPOINT} /etc/restic-monitor && "
                    f"grep -q '{UUID} {MOUNTPOINT} ntfs-3g' /etc/fstab || "
                    f"printf 'UUID={UUID} {MOUNTPOINT} ntfs-3g defaults,nofail,uid=1000,gid=1000,umask=022 0 0\\n' >> /etc/fstab && "
                    f"mount {MOUNTPOINT} || true"
                ),
                120,
            ),
            (
                sudo(
                    f"printf '%s\\n' '{password}' > /etc/restic-monitor/password && "
                    "chmod 600 /etc/restic-monitor/password && "
                    "mv /tmp/restic-monitor-excludes.txt /etc/restic-monitor/excludes.txt && "
                    "chmod 644 /etc/restic-monitor/excludes.txt && "
                    "mv /tmp/monitor-restic-backup.sh /usr/local/bin/monitor-restic-backup.sh && "
                    "chmod 755 /usr/local/bin/monitor-restic-backup.sh && "
                    "mv /tmp/restic-monitor-backup.service /etc/systemd/system/restic-monitor-backup.service && "
                    "mv /tmp/restic-monitor-backup.timer /etc/systemd/system/restic-monitor-backup.timer && "
                    "chmod 644 /etc/systemd/system/restic-monitor-backup.service /etc/systemd/system/restic-monitor-backup.timer && "
                    "systemctl daemon-reload && systemctl enable --now restic-monitor-backup.timer"
                ),
                120,
            ),
            (
                sudo("/usr/local/bin/monitor-restic-backup.sh"),
                1800,
            ),
            (
                sudo(f"restic -r {REPO_PATH} --password-file /etc/restic-monitor/password snapshots --json"),
                120,
            ),
            (
                sudo("systemctl status restic-monitor-backup.timer --no-pager"),
                120,
            ),
        ]

        results = []
        for command, timeout in commands:
            code, out, err = run(client, command, timeout=timeout)
            results.append({"command": command, "code": code, "stdout": out, "stderr": err})

        print(
            json.dumps(
                {
                    "repository": REPO_PATH,
                    "password_file": "/etc/restic-monitor/password",
                    "results": results,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    finally:
        client.close()


if __name__ == "__main__":
    main()

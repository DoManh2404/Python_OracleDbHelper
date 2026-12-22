# Oracle 26ai Free Lite on macOS ARM64

Run commands from the directory containing compose.yaml. The oracle-helper profile uses two vCPUs, 4 GiB RAM and a 30 GiB data disk. Colima also manages a root disk for the operating system. Start the environment manually after boot.

## Start, restart and stop

```sh
cd ~/Documents/GitHub/Python_OracleDbHelper/infra/oracle-local
colima start oracle-helper --activate=false --arch aarch64 --cpus 2 --memory 4 --disk 30 --vm-type vz --binfmt=false --mount none
docker --context colima-oracle-helper compose up -d --wait --wait-timeout 600
docker --context colima-oracle-helper compose ps
```

For a fresh volume, run `./create-test-user.sh` once after the database is ready. It generates a random password in `secrets/test-password` with permissions 600 and grants CREATE SESSION in FREEPDB1. For administration, use SQL*Plus with OS authentication inside the container. The image generates the administrator password. Compose disables container output logging to keep it out of logs.

Restart with `docker --context colima-oracle-helper compose restart db` and wait for healthy status before connecting. The following commands stop the database and release RAM while preserving volume data.

```sh
docker --context colima-oracle-helper compose stop db
colima stop oracle-helper
```

## Connect

In DBeaver Community, select Oracle, host 127.0.0.1, port 1521, service name FREEPDB1, user ORACLE_HELPER_TEST and role Normal. Enter the password from the private file or copy it with `pbcopy < secrets/test-password`, paste it and clear the clipboard with `pbcopy < /dev/null`. DBeaver may request a JDBC driver download on first use.

For Python, use `.venv/bin/python`, import oracledb and supply the same credentials with DSN `127.0.0.1:1521/FREEPDB1`. Run `.venv/bin/python check_connection.py` to verify Thin mode. On another machine, recreate the virtual environment with a compatible Python 3 interpreter and install `oracledb`. See .env.example for application connection fields.

## Cold backup

Close application sessions and run the commands from the environment directory. Shut down Oracle cleanly before reading the volume. Protect the full backup as carefully as the database and store the application password separately.

```sh
(
  set -eu
  umask 077
  mkdir -p backups
  file="backups/oradata-$(date +%Y%m%d-%H%M%S).tar.gz"
  docker --context colima-oracle-helper compose stop -t 180 db
  trap 'docker --context colima-oracle-helper compose up -d db' EXIT
  cid=$(docker --context colima-oracle-helper compose ps -aq db)
  test "$(docker --context colima-oracle-helper inspect -f '{{.State.ExitCode}}' "$cid")" = 0
  image=$(docker --context colima-oracle-helper inspect -f '{{.Image}}' "$cid")
  docker --context colima-oracle-helper run --rm --network none --read-only --user 0 \
    -v oracle-helper-local-oradata:/data:ro --entrypoint tar "$image" \
    -czf - -C /data . > "$file.partial"
  gzip -t "$file.partial"
  mv "$file.partial" "$file"
  shasum -a 256 "$file"
)
```

To rehearse recovery, extract the archive into a new volume while preserving file ownership. Start the same image version with that volume in an isolated environment. Leave the active volume intact.

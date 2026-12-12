#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
mkdir -p secrets
# Keep the generated password for both provisioning and subsequent connections.
if [[ ! -f secrets/test-password ]]; then
  (set -C; openssl rand -hex 14 > secrets/test-password)
fi
pw=$(cat secrets/test-password)
[[ "$pw" =~ ^[a-f0-9]{28}$ ]] || exit 2
# Suppress SQL*Plus command echoes and never print SQL containing the password.
if ! result=$(docker --context colima-oracle-helper compose exec -T db sqlplus -s '/ as sysdba' <<SQL
whenever oserror exit failure
whenever sqlerror exit failure
set echo off verify off define off
alter session set container=FREEPDB1;
create user ORACLE_HELPER_TEST identified by "${pw}";
grant create session to ORACLE_HELPER_TEST;
exit success
SQL
); then
  printf '%s\n' "$result" | grep -oE '(ORA|SP2)-[0-9]+' || true
  exit 1
fi

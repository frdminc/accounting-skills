#!/usr/bin/env bash
# Generic encrypted backup of a plain-text ledger (template).
#
# Builds a dated tarball of the ledger (including its Git history, excluding
# virtualenvs and caches), optionally encrypts it with age, writes a SHA-256
# checksum, optionally copies it to a cloud remote with rclone, and prunes old
# local copies. Nothing is hardcoded: configure it with environment variables.
#
# Required:
#   LEDGER_DIR          Ledger directory to back up (a Git repo).
# Optional:
#   EXTRA_DIRS          Other directories to include, separated by ':' (e.g. docs).
#   BACKUP_DIR          Where local backups are written (default: $LEDGER_DIR/../ledger-backup).
#   AGE_RECIPIENT       age public key (age1...). If set, the archive is encrypted to it.
#   AGE_RECIPIENTS_FILE File of age recipients (alternative to AGE_RECIPIENT).
#   RCLONE_REMOTE       rclone destination, e.g. "remote:Backups/ledger". If set, upload.
#   KEEP                Local copies to keep (default: 14).
#
# Restore an encrypted backup:
#   age -d -i /path/to/identity.txt ledger-backup-<ts>.tgz.age | tar -xzf -
#
# Example (cron/systemd timer, nightly):
#   LEDGER_DIR="$HOME/ledger" AGE_RECIPIENT="age1..." RCLONE_REMOTE="remote:Backups/ledger" \
#     "$HOME/ledger/scripts/backup.sh"
set -euo pipefail

: "${LEDGER_DIR:?set LEDGER_DIR to the ledger directory}"
BACKUP_DIR="${BACKUP_DIR:-$(dirname "$LEDGER_DIR")/ledger-backup}"
KEEP="${KEEP:-14}"

command -v tar >/dev/null || { echo "tar not found" >&2; exit 1; }
mkdir -p "$BACKUP_DIR"

TS=$(date +%Y-%m-%d_%H%M%S)
NAME="ledger-backup-$TS.tgz"
ARCHIVE="$BACKUP_DIR/$NAME"

PARENT=$(dirname "$LEDGER_DIR")
ITEMS=("$(basename "$LEDGER_DIR")")
if [ -n "${EXTRA_DIRS:-}" ]; then
  IFS=':' read -r -a extras <<< "$EXTRA_DIRS"
  for d in "${extras[@]}"; do
    [ -d "$d" ] && ITEMS+=("$(realpath --relative-to="$PARENT" "$d")")
  done
fi

tar -C "$PARENT" \
  --exclude='.venv' --exclude='venv' --exclude='__pycache__' --exclude='.pytest_cache' \
  -czf "$ARCHIVE" "${ITEMS[@]}"

OUT="$ARCHIVE"
if [ -n "${AGE_RECIPIENT:-}" ] || [ -n "${AGE_RECIPIENTS_FILE:-}" ]; then
  command -v age >/dev/null || { echo "age not found; install it or unset AGE_RECIPIENT" >&2; exit 1; }
  if [ -n "${AGE_RECIPIENTS_FILE:-}" ]; then
    age -R "$AGE_RECIPIENTS_FILE" -o "$ARCHIVE.age" "$ARCHIVE"
  else
    age -r "$AGE_RECIPIENT" -o "$ARCHIVE.age" "$ARCHIVE"
  fi
  rm -f "$ARCHIVE"
  OUT="$ARCHIVE.age"
elif [ "${ALLOW_UNENCRYPTED:-0}" != "1" ]; then
  echo "warning: no AGE_RECIPIENT set; backup is NOT encrypted (set ALLOW_UNENCRYPTED=1 to silence)" >&2
fi

sha256sum "$OUT" | cut -d' ' -f1 > "$OUT.sha256"

if [ -n "${RCLONE_REMOTE:-}" ]; then
  command -v rclone >/dev/null || { echo "rclone not found" >&2; exit 1; }
  rclone copy "$OUT" "$RCLONE_REMOTE"
  rclone copy "$OUT.sha256" "$RCLONE_REMOTE"
fi

# Keep the newest $KEEP local copies.
find "$BACKUP_DIR" -maxdepth 1 -type f \( -name 'ledger-backup-*.tgz' -o -name 'ledger-backup-*.tgz.age' \) -printf '%T@ %p\n' \
  | sort -rn | cut -d' ' -f2- | tail -n +"$((KEEP + 1))" \
  | while read -r old; do rm -f "$old" "$old.sha256"; done

printf '{"file":"%s","bytes":%s,"sha256":"%s","encrypted":%s}\n' \
  "$OUT" "$(stat -c%s "$OUT")" "$(cat "$OUT.sha256")" \
  "$([ "${OUT##*.}" = age ] && echo true || echo false)"

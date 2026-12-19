#!/usr/bin/env bash
# Fix GPG signing on macOS for good. Idempotent: safe to re-run.
#
#   ./fix-gpg-signing.sh            # diagnose + fix
#   ./fix-gpg-signing.sh --check    # diagnose only, change nothing
#
# The curses pinentry needs a valid GPG_TTY. A GUI pinentry needs no TTY at
# all, which is why this installs pinentry-mac rather than patching GPG_TTY
# in a shell rc file -- that has now failed three times.
set -uo pipefail
CHECK=0; [ "${1:-}" = "--check" ] && CHECK=1

say() { printf '\n== %s\n' "$*"; }

say "current state"
printf '  GPG_TTY     = %q\n' "${GPG_TTY:-<unset>}"
printf '  tty         = %s\n' "$(tty 2>/dev/null || echo '<none>')"
printf '  signingkey  = %s\n' "$(git config --get user.signingkey || echo '<unset>')"
printf '  commit sign = %s\n' "$(git config --get commit.gpgsign || echo '<unset>')"
printf '  pinentry    = %s\n' "$(gpgconf --list-options gpg-agent 2>/dev/null | awk -F: '/^pinentry-program/{print $10}' | tr -d '"')"
BAD=0
case "${GPG_TTY:-}" in
  "") echo "  -> GPG_TTY unset" ;;
  *[!-/_.[:alnum:]]*) echo "  -> GPG_TTY CONTAINS JUNK (this is the bug)"; BAD=1 ;;
  *) [ -c "${GPG_TTY}" ] || { echo "  -> GPG_TTY points at nothing"; BAD=1; } ;;
esac

say "malformed rc lines"
for rc in "$HOME/.zshrc" "$HOME/.zprofile" "$HOME/.bash_profile"; do
  [ -f "$rc" ] || continue
  if grep -n 'GPG_TTY' "$rc" | grep -q 'ngpgconf\|\\n'; then
    echo "  $rc: MALFORMED ->"; grep -n 'GPG_TTY' "$rc" | sed 's/^/     /'
    BAD=1
  else
    grep -n 'GPG_TTY' "$rc" 2>/dev/null | sed "s|^|  $rc: |" || true
  fi
done
[ "$BAD" = 0 ] && echo "  nothing obviously wrong"

[ "$CHECK" = 1 ] && { echo; echo "check only, nothing changed"; exit 0; }

say "repairing rc files (backup kept)"
for rc in "$HOME/.zshrc" "$HOME/.zprofile" "$HOME/.bash_profile"; do
  [ -f "$rc" ] || continue
  if grep -q 'GPG_TTY' "$rc"; then
    cp -n "$rc" "$rc.bak.$(date +%s)" 2>/dev/null
    # drop every GPG_TTY line and any line mangled onto it
    grep -v 'GPG_TTY' "$rc" > "$rc.tmp" && mv "$rc.tmp" "$rc"
    printf '\nexport GPG_TTY="$(tty)"\n' >> "$rc"
    echo "  $rc: GPG_TTY lines replaced with a single correct one"
  fi
done

say "GUI pinentry (needs no TTY at all)"
if command -v pinentry-mac >/dev/null 2>&1; then
  echo "  pinentry-mac already installed"
elif command -v brew >/dev/null 2>&1; then
  brew install pinentry-mac || echo "  brew install failed; staying on curses pinentry"
else
  echo "  no brew; staying on curses pinentry"
fi
if command -v pinentry-mac >/dev/null 2>&1; then
  conf="$HOME/.gnupg/gpg-agent.conf"; mkdir -p "$HOME/.gnupg"; chmod 700 "$HOME/.gnupg"
  grep -q '^pinentry-program' "$conf" 2>/dev/null \
    && sed -i '' "s|^pinentry-program.*|pinentry-program $(command -v pinentry-mac)|" "$conf" \
    || echo "pinentry-program $(command -v pinentry-mac)" >> "$conf"
  echo "  $conf -> $(grep '^pinentry-program' "$conf")"
fi

say "restart agent"
gpgconf --kill gpg-agent && echo "  killed; it restarts on next use"

say "test"
export GPG_TTY="$(tty 2>/dev/null || true)"
if echo test | gpg --clearsign >/dev/null 2>&1; then
  echo "  SIGNING WORKS"
else
  echo "  still failing. Run 'echo test | gpg --clearsign' and read the gpg error."
  echo "  if it mentions a TTY, open a NEW terminal first -- this shell still"
  echo "  has the old environment."
  exit 1
fi
printf '\nOpen a new terminal, then: git commit\n'

#!/usr/bin/env bash
# Sign, push and timestamp a release tag. Idempotent: safe to re-run.
#
#   ./release.sh v0.5 "closed form, deferred 29/30"
#   ./release.sh v0.5            # message defaults to the head commit subject
#
# Every run appends what it did to provenance.log. Each step reports the real
# reason it failed instead of leaving a tag half-made.
set -uo pipefail

VERSION="${1:-}"
[ -n "$VERSION" ] || { echo "usage: $0 <version> [message]" >&2; exit 2; }
MESSAGE="${2:-$(git log -1 --pretty=%s)}"
LOG="PROVENANCE.tsv"

die() { echo "FAILED: $*" >&2; exit 1; }
step() { printf '\n== %s\n' "$*"; }

# pinentry needs a TTY or it dies with 'Inappropriate ioctl for device'
export GPG_TTY="$(tty 2>/dev/null || true)"
[ -n "$GPG_TTY" ] || echo "warning: no TTY; signing will fail unless pinentry is a GUI"

step "preflight"
git rev-parse --git-dir >/dev/null 2>&1 || die "not a git repository"
KEY="$(git config --get user.signingkey || true)"
[ -n "$KEY" ] || die "no user.signingkey set (git config --global user.signingkey <fpr>)"
gpg --list-secret-keys "$KEY" >/dev/null 2>&1 || die "signing key $KEY not in the keyring"
COMMIT="$(git rev-parse HEAD)"
DIRTY="$(git status --porcelain | wc -l | tr -d ' ')"
[ "$DIRTY" = "0" ] || echo "warning: $DIRTY uncommitted change(s); tagging HEAD anyway"
echo "  key    $KEY"
echo "  head   ${COMMIT:0:7}  $MESSAGE"

step "tag"
if git rev-parse -q --verify "refs/tags/$VERSION" >/dev/null; then
  EXISTING="$(git rev-list -n1 "$VERSION")"
  [ "$EXISTING" = "$COMMIT" ] || die "$VERSION already exists on ${EXISTING:0:7}, not HEAD. Pick a new version, or delete it deliberately."
  echo "  $VERSION already on HEAD, reusing"
else
  git tag -s "$VERSION" -m "$MESSAGE" || die "git tag -s failed (see the gpg error above; usually GPG_TTY or a missing pinentry)"
  echo "  created"
fi

step "verify"
git tag -v "$VERSION" 2>&1 | grep -E 'Good signature|gpg:' || die "signature did not verify"

step "push"
git push origin "$VERSION" 2>&1 | tail -3
git ls-remote --tags origin "refs/tags/$VERSION" | grep -q . || die "tag is not on the remote"
echo "  on remote"

step "timestamp"
TS="none"
if command -v ots >/dev/null 2>&1; then
  git cat-file tag "$VERSION" > ".tag-$VERSION"
  if ots stamp ".tag-$VERSION"; then TS="ots:.tag-$VERSION.ots"; echo "  stamped (upgrade later with: ots upgrade $TS)"
  else echo "  ots stamp failed; tag is signed but not timestamped"; fi
else
  echo "  ots not installed -- signed but NOT timestamped."
  echo "  the signature proves who, only a timestamp proves when:"
  echo "    pipx install opentimestamps-client   # then re-run this script"
fi

step "record"
printf '%s\t%s\t%s\t%s\t%s\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$VERSION" "${COMMIT:0:12}" "$KEY" "$TS" >> "$LOG"
echo "  appended to $LOG"
printf '\n%s -> %s, signed, pushed, timestamp=%s\n' "$VERSION" "${COMMIT:0:7}" "$TS"

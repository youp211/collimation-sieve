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
[ -n "$VERSION" ] || { echo "usage: $0 <version> [message]   |   $0 --upgrade" >&2; exit 2; }

if [ "$VERSION" = "--next" ]; then
  KIND="${2:-patch}"; shift 2 2>/dev/null || shift 1
  LAST="$(git tag --list 'v[0-9]*' | sed 's/^v//' | sort -t. -k1,1n -k2,2n -k3,3n | tail -1)"
  [ -n "$LAST" ] || { echo "no vN.N tags to count from" >&2; exit 1; }
  MA="${LAST%%.*}"; REST="${LAST#*.}"; MI="${REST%%.*}"
  case "$REST" in *.*) PA="${REST#*.}" ;; *) PA=0 ;; esac
  case "$KIND" in
    patch) VERSION="v$MA.$MI.$((PA+1))" ;;
    minor) VERSION="v$MA.$((MI+1))" ;;
    major) VERSION="v$((MA+1)).0" ;;
    *) echo "FAILED: --next takes patch, minor or major (got '$KIND')" >&2; exit 2 ;;
  esac
  echo "latest v$LAST, $KIND -> $VERSION"
  set -- "$VERSION" "${1:-}"
fi

if [ "$VERSION" = "--upgrade" ]; then
  command -v ots >/dev/null 2>&1 || { echo "ots not installed" >&2; exit 1; }
  found=0
  for f in timestamps/*.ots .tag-*.ots; do
    [ -e "$f" ] || continue
    found=1; echo "== $f"; ots upgrade "$f" 2>&1 | sed 's/^/   /'
  done
  [ "$found" = 1 ] || { echo "no receipts found"; exit 1; }
  echo
  echo "Upgraded receipts are staged; commit them so the proof is in the repo."
  git add timestamps/*.ots .tag-*.ots 2>/dev/null
  exit 0
fi
case "$VERSION" in
  v[0-9]*.[0-9]*) : ;;
  *) echo "FAILED: version must look like v1.2 or v1.2.3 (got '$VERSION')" >&2; exit 2 ;;
esac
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
# A tag over a dirty tree attests to the wrong snapshot. v0.7 was cut that way:
# it landed on HEAD while the findings it was meant to certify were still
# uncommitted, and the receipt was already minted by the time anyone looked.
# This used to warn and carry on, which is how that happened.
#
# timestamps/ and PROVENANCE.tsv are exempt because this script stages them
# itself, so a re-run would otherwise refuse on its own output.
DIRTY="$(git status --porcelain \
         | grep -v '^.\{2\} *timestamps/' \
         | grep -v '^.\{2\} *PROVENANCE\.tsv' \
         | wc -l | tr -d ' ')"
if [ "$DIRTY" != "0" ]; then
  echo "uncommitted changes outside timestamps/ and PROVENANCE.tsv:" >&2
  git status --short \
    | grep -v ' timestamps/' | grep -v ' PROVENANCE\.tsv' | sed 's/^/  /' >&2
  die "$DIRTY uncommitted change(s). Commit first: a tag cut now would point at
       HEAD and attest to a snapshot that does not contain this work."
fi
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
mkdir -p timestamps
if command -v ots >/dev/null 2>&1; then
  git cat-file tag "$VERSION" > "timestamps/$VERSION.tag"
  if ots stamp "timestamps/$VERSION.tag"; then
    TS="timestamps/$VERSION.tag.ots"
    echo "  stamped -> $TS"
    # the receipt is the only proof the timestamp exists; track it
    git add "timestamps/$VERSION.tag" "$TS" PROVENANCE.tsv 2>/dev/null
    echo "  receipt staged. Commit and push it, or the timestamp lives only here."
    echo "  a fresh stamp is PENDING until a Bitcoin block confirms:"
    echo "    ./release.sh --upgrade    # in a few hours, then commit again"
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

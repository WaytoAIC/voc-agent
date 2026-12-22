#!/usr/bin/env bash
set -euo pipefail
TARGET="claude"; DEST=""; REF="main"; REPO="WaytoAIC/voc-agent"; NAME="voc-agent"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET="$2"; shift 2;;
    --dest) DEST="$2"; shift 2;;
    --ref) REF="$2"; shift 2;;
    --repo) REPO="$2"; shift 2;;
    -h|--help) echo "usage: install.sh [--target claude|codex|openclaw] [--dest DIR] [--ref REF] [--repo OWNER/NAME]"; exit 0;;
    *) echo "unknown arg: $1" >&2; exit 1;;
  esac
done
if [[ -z "$DEST" ]]; then
  case "$TARGET" in
    claude) DEST="$HOME/.claude/skills";;
    codex) DEST="$HOME/.codex/skills";;
    openclaw) DEST="$HOME/.openclaw/skills";;
    *) echo "unknown target: $TARGET (claude|codex|openclaw)" >&2; exit 1;;
  esac
fi
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
if [[ -d "$REPO/skill" ]]; then
  cp -r "$REPO" "$TMP/repo"
else
  git clone --depth 1 --branch "$REF" "https://github.com/$REPO.git" "$TMP/repo" >/dev/null 2>&1
fi
mkdir -p "$DEST/$NAME"
# 以前的版本把评测结果存在 examples/ 里：换掉这个目录之前先挪出来，同名但内容不同的加序号，不覆盖
KEEP="$DEST/$NAME/_eval"; KEPT=0
for f in "$DEST/$NAME/examples"/eval-*.json; do
  [[ -e "$f" ]] || continue
  mkdir -p "$KEEP"
  to="$KEEP/$(basename "$f")"; n=1
  while [[ -e "$to" ]] && ! cmp -s "$f" "$to"; do n=$((n + 1)); to="$KEEP/$(basename "$f" .json)-$n.json"; done
  mv -f "$f" "$to"; KEPT=$((KEPT + 1))
done
rm -rf "$DEST/$NAME/examples"
cp -r "$TMP/repo/skill/." "$DEST/$NAME/"
echo "Installed to $DEST/$NAME"
if [[ $KEPT -gt 0 ]]; then
  echo "以前的 $KEPT 份评测结果留在 $KEEP/，挪进项目的 voc-reports/_eval/ 就能接着显示在时间线里。"
  echo "Kept $KEPT earlier eval result(s) in $KEEP/; move them into voc-reports/_eval/ of your project to see them on the timeline."
fi
echo "Restart your agent, then say: 分析 B0FMJCMKY1"

#!/usr/bin/env bash
# Scaffold one creator: <platform>/<handle>/ with the research layout, a profile, a registry row
# in creators.md, and the editor's link to the creator's teardown folder.
# Safe to re-run: existing files are never overwritten.
#
#   scripts/new-creator.sh <instagram|youtube|tiktok> "<Display Name>" <short|long> [profile-url]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# The editor is the sibling folder ai-video-editor/; the link is relative so the pair can move.
EDITOR_TEARDOWNS="$ROOT/../ai-video-editor/creator-teardowns"

platform="${1:?platform: instagram, youtube or tiktok}"
name="${2:?display name, for example \"Moksh Vasanth\"}"
format="${3:?format: short or long}"
profile="${4:-TBD}"

case "$platform" in instagram|youtube|tiktok) ;; *) echo "unknown platform: $platform" >&2; exit 2 ;; esac
case "$format" in
  short) shape="short-form vertical (9:16)" ;;
  long)  shape="long-form horizontal (16:9)" ;;
  *) echo "format must be short or long" >&2; exit 2 ;;
esac

handle="$(printf '%s' "$name" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g')"
dir="$ROOT/$platform/$handle"
mkdir -p "$dir"/{videos,media,audio,storyboards,transcripts,guides,teardown/video}

if [ ! -e "$dir/creator.md" ]; then
  cat > "$dir/creator.md" <<EOF
# $name

- Handle: $handle
- Platform: $platform
- Profile: $profile
- Format: $shape
- Status: no videos yet
- Added: $(date +%F)

## Styles

One style for now: teardown/style.json. When the reels split into distinct styles, list them here
(Style | Say | Profile | Default | From | Notes) and build each with scripts/style_profile.py.

## What to copy

(What the user likes about this creator's videos. Fill in when the user says.)

## Files

- links.md: every source link, one row each
- videos/<id>.md: one note per link
- guides/: research reports (content cards, editing, speaking, summary)
- teardown/style.json: measured pace, cuts, zoom and captions, used by the editor
  (with several styles: teardown/styles/<style>.json each, style.json = the default)
EOF
fi

if [ ! -e "$dir/links.md" ]; then
  cat > "$dir/links.md" <<EOF
# $name links

| Label | URL | Status | Note |
|---|---|---|---|
EOF
fi

registry="$ROOT/creators.md"
if [ ! -e "$registry" ]; then
  cat > "$registry" <<EOF
# Creators

Every creator the research agent tracks. The AI video editor looks names up here.
A creator with several styles lists them in its creator.md Styles table.

| Creator | Handle | Platform | Format | Styles | Folder |
|---|---|---|---|---|---|
EOF
fi
grep -q "| Styles |" "$registry" ||
  { echo "$registry has no Styles column: add it (after Format) before adding creators" >&2; exit 1; }
grep -q "| $handle | $platform |" "$registry" ||
  printf '| %s | %s | %s | %s | one (style.json) | %s/%s |\n' \
    "$name" "$handle" "$platform" "$shape" "$platform" "$handle" >> "$registry"

mkdir -p "$EDITOR_TEARDOWNS"
link="$EDITOR_TEARDOWNS/$handle"
target="../../$(basename "$ROOT")/$platform/$handle/teardown"
if [ -L "$link" ]; then
  [ "$(readlink "$link")" = "$target" ] ||
    { echo "editor link $link already points to $(readlink "$link")" >&2; exit 1; }
elif [ -e "$link" ]; then
  echo "editor path $link exists and is not a link; move it first" >&2; exit 1
else
  ln -s "$target" "$link"
fi

echo "ready: $platform/$handle  (editor: creator-teardowns/$handle)"

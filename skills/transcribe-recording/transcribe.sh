#!/bin/bash
# 使い方: bash transcribe.sh <録画か音声のファイル> <出力する.txt>
set -e
here="$(cd "$(dirname "$0")" && pwd)"
bin="$HOME/.cache/transcribe-recording"
mkdir -p "$bin"
if [ ! -x "$bin/transcribe" ] || [ "$here/transcribe.swift" -nt "$bin/transcribe" ]; then
  swiftc -parse-as-library -O "$here/transcribe.swift" -o "$bin/transcribe"
fi
wav="$(mktemp -d)/audio.wav"
ffmpeg -nostdin -v error -y -i "$1" -vn -ac 1 -ar 16000 "$wav"
"$bin/transcribe" "$wav" > "$2"
rm -f "$wav"
[ -s "$2" ] || { echo "文字起こしが空です（無音か、日本語の部品が未導入）" >&2; exit 1; }
echo "できました: $2"

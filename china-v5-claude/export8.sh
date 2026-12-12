#!/bin/zsh
# Lean export (from V9.8): after v98.py has written out/$NAME-silent.mp4, one finished film with the V6 score and one
# comparison against the version it was made from (./export8.sh v98 v97), so the comparison shows this round's changes only.
# No V4-music copy and no V4 comparison (see export6.sh for those).
set -e
NAME=${1:-v98}; TAG=${(U)NAME}; BASE=${2:?previous version, e.g. v97}; BTAG=${(U)BASE}
cd "$(dirname "$0")/out"
BGM6=../audio/score-v6.wav
ENC=(-c:v libx264 -crf 15 -preset slow -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart)
ffmpeg -v error -y -i $NAME-silent.mp4 -i $BGM6 -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart China-$TAG-claude.mp4
ffmpeg -v error -y -i $BASE-silent.mp4 -i $NAME-silent.mp4 -i labels/$BASE.png -i labels/$NAME.png -i $BGM6 -filter_complex \
  "[0:v]scale=960:540[a0];[a0][2:v]overlay=12:12[a];[1:v]scale=960:540[b0];[b0][3:v]overlay=12:12[b];[a][b]vstack=inputs=2[v]" \
  -map "[v]" -map 4:a $ENC -c:a aac -b:a 256k -shortest China-$BTAG-vs-$TAG-compare.mp4
for f in China-$TAG-claude.mp4 China-$BTAG-vs-$TAG-compare.mp4; do
  printf '%s  ' $f; ffprobe -v error -show_entries format=duration:stream=width,height -of csv=p=0 $f | tr '\n' ' '; echo
done

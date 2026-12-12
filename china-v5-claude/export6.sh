#!/bin/zsh
# After v6.py has written out/$NAME-silent.mp4: mux the soundtracks and build the comparison.
set -e
NAME=${1:-v6}; TAG=${(U)NAME}
cd "$(dirname "$0")/out"
V4=../../../outputs/China-V4.mp4; BGM4=../../../outputs/China-V4-BGM.wav; BGM6=../audio/score-v6.wav
ENC=(-c:v libx264 -crf 15 -preset slow -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart)
# 1. V6 picture with the V6 score
ffmpeg -v error -y -i $NAME-silent.mp4 -i $BGM6 -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart China-$TAG-claude.mp4
# 2. V6 picture with the untouched V4 music, to judge the music change on its own
ffmpeg -v error -y -i $NAME-silent.mp4 -i $BGM4 -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart China-$TAG-claude-V4music.mp4
# 3. V4 over V6, whole film, V6 score
ffmpeg -v error -y -i $V4 -i $NAME-silent.mp4 -i labels/v4.png -i labels/v6.png -i $BGM6 -filter_complex \
  "[0:v]scale=960:540[a0];[a0][2:v]overlay=12:12[a];[1:v]scale=960:540[b0];[b0][3:v]overlay=12:12[b];[a][b]vstack=inputs=2[v]" \
  -map "[v]" -map 4:a $ENC -c:a aac -b:a 256k -shortest China-V4-vs-$TAG-compare.mp4
for f in China-$TAG-claude.mp4 China-$TAG-claude-V4music.mp4 China-V4-vs-$TAG-compare.mp4; do
  printf '%s  ' $f; ffprobe -v error -show_entries format=duration:stream=width,height -of csv=p=0 $f | tr '\n' ' '; echo
done

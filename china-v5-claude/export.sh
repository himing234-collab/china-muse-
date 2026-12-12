#!/bin/zsh
# Rebuild the playable files after render: v5b.py writes out/v5b-segment-silent.mp4 first.
set -e
cd "$(dirname "$0")/out"
V4PIC=../../china-v4/vision.mp4; V4=../../../outputs/China-V4.mp4; BGM=../../../outputs/China-V4-BGM.wav
ENC=(-c:v libx264 -crf 15 -preset slow -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart)
# 1. the re-cut 6.21 s with the same stretch of V4 music (13.667–19.875 s)
ffmpeg -v error -y -i v5b-segment-silent.mp4 -ss 13.666667 -t 6.208333 -i $BGM -af "afade=t=in:d=0.03,afade=t=out:st=6.17:d=0.035" \
  -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart China-V5b-claude-segment.mp4
# 2. the whole 24 s: V4 picture before frame 328 and from 477, V4 mix unchanged
ffmpeg -v error -y -i $V4PIC -i v5b-segment-silent.mp4 -i $V4 -filter_complex \
  "[0:v]trim=end_frame=328,setpts=PTS-STARTPTS[a];[0:v]trim=start_frame=477,setpts=PTS-STARTPTS[c];[a][1:v][c]concat=n=3:v=1[v]" \
  -map "[v]" -map 2:a -c:a copy $ENC China-V5b-claude-full.mp4
# 3. V4 / V5 / V5b stacked, 11.67–22.5 s, one soundtrack
ffmpeg -v error -y -i $V4 -i China-V5-claude-full.mp4 -i China-V5b-claude-full.mp4 -i labels/v4.png -i labels/v5a.png -i labels/v5b.png -filter_complex \
  "[0:v]trim=start_frame=280:end_frame=540,setpts=PTS-STARTPTS,scale=960:540[a0];[a0][3:v]overlay=12:12[a];\
   [1:v]trim=start_frame=280:end_frame=540,setpts=PTS-STARTPTS,scale=960:540[b0];[b0][4:v]overlay=12:12[b];\
   [2:v]trim=start_frame=280:end_frame=540,setpts=PTS-STARTPTS,scale=960:540[c0];[c0][5:v]overlay=12:12[c];\
   [a][b][c]vstack=inputs=3[v];[0:a]atrim=start=11.666667:end=22.5,asetpts=PTS-STARTPTS[s]" \
  -map "[v]" -map "[s]" $ENC -c:a aac -b:a 256k China-V4-V5-V5b-compare.mp4
for f in China-V5b-claude-segment.mp4 China-V5b-claude-full.mp4 China-V4-V5-V5b-compare.mp4; do
  printf '%s  ' $f; ffprobe -v error -show_entries format=duration:stream=width,height -of csv=p=0 $f | tr '\n' ' '; echo
done

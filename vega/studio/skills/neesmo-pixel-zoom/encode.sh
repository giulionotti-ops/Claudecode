#!/bin/bash
# Usage: encode.sh <framesdir> <out.mp4> [sfx.wav]   (frames f0000.png at 540x960, 24 fps -> 1080x1920 nearest x2)
F=$1; O=$2; A=$3
VF="scale=1080:1920:flags=neighbor,format=yuv420p"
if [ -n "$A" ] && [ -f "$A" ]; then
  ffmpeg -v error -y -framerate 24 -i "$F/f%04d.png" -i "$A" -vf "$VF" -c:v libx264 -crf 16 -preset slow -c:a aac -b:a 160k -movflags +faststart -shortest "$O"
else
  ffmpeg -v error -y -framerate 24 -i "$F/f%04d.png" -vf "$VF" -c:v libx264 -crf 16 -preset slow -movflags +faststart "$O"
fi
echo "wrote $O"

#!/bin/bash
# Usage: encode.sh <framesdir> <out.mp4> [audio.wav]
F=$1; O=$2; A=$3
if [ -n "$A" ] && [ -f "$A" ]; then
  ffmpeg -v error -y -framerate 30 -i "$F/f%04d.png" -i "$A" -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a aac -b:a 192k -shortest "$O"
else
  ffmpeg -v error -y -framerate 30 -i "$F/f%04d.png" -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p "$O"
fi
echo "wrote $O"

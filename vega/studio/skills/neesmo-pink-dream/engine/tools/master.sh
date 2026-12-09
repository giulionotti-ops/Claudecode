#!/bin/bash
# master.sh in.wav out.wav : gain to -16 LUFS then true-peak limit (<= -1 dBTP), iterate gain
in=$1; out=$2; g=0
meas(){ ffmpeg -nostats -i "$1" -af ebur128=peak=true -f null - 2>&1 | tail -12; }
I=$(meas $in | grep -E "^\s+I:" | awk '{print $2}'); g=$(python3 -c "print(-16-($I))")
for k in 1 2 3; do
 ffmpeg -y -v error -i $in -af "volume=${g}dB,alimiter=limit=0.80:attack=2:release=40:level=0" -ar 48000 $out
 R=$(meas $out); I=$(echo "$R"|grep -E "^\s+I:"|awk '{print $2}'); TP=$(echo "$R"|grep -E "Peak:"|awk '{print $2}')
 echo "iter$k I=$I TP=$TP"
 g=$(python3 -c "print($g+(-16-($I)))")
done

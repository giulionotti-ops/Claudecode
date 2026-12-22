node render.js
for a in 0 -43 153 75 12;do convert -size 880x1720 -depth 8 rgba:v$a.raw v$a.png;done
montage v0.png v-43.png v153.png v12.png -geometry 260x510 -tile 4x1 small.jpg

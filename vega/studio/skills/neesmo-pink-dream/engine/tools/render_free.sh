#!/bin/bash
# Render the composition in the current folder -> silent_free.mp4 (local render only). Run from the video folder.
DO_NOT_TRACK=1 npx --yes hyperframes@0.10.25 render --quality looks --crf 14 --workers 4 -o silent_free.mp4 --quiet

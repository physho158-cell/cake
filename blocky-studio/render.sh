#!/usr/bin/env bash
set -euo pipefail

echo "=== 1/4 Installing Node libraries (Three.js + Remotion) ==="
npm install

echo "=== 2/4 Setting up Python environment ==="
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install --upgrade pip
.venv/bin/pip install numpy imageio-ffmpeg

echo "=== 3/4 Building project & mixing sound ==="
npx tsx scripts/build-video.ts projects/birthday_cake
mkdir -p public/audio out
.venv/bin/python scripts/mix_audio.py projects/birthday_cake/audio/narration.wav projects/birthday_cake/words.json public/audio/birthday_cake.wav --sounds projects/birthday_cake/sounds.json --sfx-dir sfx

echo "=== 4/4 Rendering REAL 3D video (Three.js + Remotion) ==="
FRAMES_OPT=""
if [ -n "${RENDER_FRAMES:-}" ]; then FRAMES_OPT="--frames=$RENDER_FRAMES"; fi
npx remotion render src/index.ts Final out/birthday_cake.mp4 --props=projects/birthday_cake/final.json --gl=swangle $FRAMES_OPT --crf=16 --concurrency=2 --timeout=180000

echo ""
echo "DONE! Your 3D video is saved at: out/birthday_cake.mp4"

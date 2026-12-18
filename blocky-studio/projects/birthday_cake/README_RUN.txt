BIRTHDAY CAKES EAT YOUR MEMORIES — READY TO RENDER
==================================================

1. Copy this folder into your blocky-studio as:
     blocky-studio/projects/birthday_cake/

2. Make sure extra-sounds/*.wav from Roblox Animation.zip are copied into:
     blocky-studio/sfx/

3. Align the tightened narration and build final.json:
     python scripts/align.py projects/birthday_cake/audio/narration.wav projects/birthday_cake/script.txt projects/birthday_cake/words.json
     npx tsx scripts/build-video.ts projects/birthday_cake

4. (Optional) Preview character sheets & storyboard:
     npx tsx scripts/sheet-props.ts projects/birthday_cake sheet.cast
     npx remotion still src/index.ts CastSheet out/birthday_cake_cast.png --props=projects/birthday_cake/sheet.json --gl=angle
     npx tsx scripts/sheet-props.ts projects/birthday_cake sheet.faces
     npx remotion still src/index.ts FaceSheet out/birthday_cake_faces.png --props=projects/birthday_cake/sheet.json --gl=angle

     npx tsx scripts/storyboard.ts projects/birthday_cake
     npx remotion render src/index.ts Final out/birthday_cake_board --props=projects/birthday_cake/storyboard.json --sequence --image-format=jpeg --gl=angle --concurrency=1 --timeout=180000
     python scripts/board_sheet.py projects/birthday_cake out/birthday_cake_board out/birthday_cake_storyboard.jpg

5. Mix audio (narration + SFX + optional music.wav):
     python scripts/mix_audio.py projects/birthday_cake/audio/narration.wav projects/birthday_cake/words.json public/audio/birthday_cake.wav --sounds projects/birthday_cake/sounds.json --sfx-dir sfx

6. Render final MP4:
     npx remotion render src/index.ts Final out/birthday_cake.mp4 --props=projects/birthday_cake/final.json --gl=angle --crf=16 --concurrency=2 --timeout=180000

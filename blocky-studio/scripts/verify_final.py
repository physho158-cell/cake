"""Checks a finished video against its final.json and words.json.
usage: python verify_final.py <video.mp4> <project dir> <contact sheet out.jpg>
 - caption switches: the frame where the caption band changes vs the frame the word should start on
 - cuts: the frame where the picture changes most vs each shot's start frame
 - audio: where sound ends vs end of speech, and the length of the silent hold
 - re-transcribes the mixed audio and compares word onsets with the caption frames
Frames stream through in a single pass (caption masks, cut diffs and contact-sheet
tiles are collected on the way); the whole video is never held in RAM."""
import sys, json, subprocess, os
import numpy as np, cv2, imageio_ffmpeg
video, proj, sheet = sys.argv[1:4]
fin = json.load(open(os.path.join(proj, "final.json"))); words = json.load(open(os.path.join(proj, "words.json")))
starts = np.cumsum([0] + [s["frames"] for s in fin["shots"]["shots"]])[1:-1]
cap = cv2.VideoCapture(video)
n = 0; fps = cap.get(cv2.CAP_PROP_FPS)
masks = []; diff = []; tiles = []; last = None; H = W = 0
# tile labels mirror the batch version: every shot start and start+8, then the final frame
need = {min(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) - 1, k): k for s in [0] + list(starts) for k in (s, s + 8)}
while True:
    ok, f = cap.read()
    if not ok: break
    if not H: H, W = f.shape[:2]
    band = (f[int(H * 0.655):int(H * 0.735), int(W * 0.1):int(W * 0.9)].min(axis=2) > 236)
    masks.append(band)
    if n > 0: diff.append(float(cv2.absdiff(f, last).mean()))
    if n in need:
        t = cv2.resize(f, (180, 240)); cv2.putText(t, str(need[n]), (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1); tiles.append(t)
    last = f; n += 1
cap.release()
print(f"video: {W}x{H}, {fps:.0f} fps, {n} frames ({n / fps:.2f} s)")
# caption glyph mask per frame: near-white pixels in the caption band
blank = [i for i, m in enumerate(masks) if m.sum() < 150 and i >= fin["captions"][0]["f"]]
change = [i for i in range(1, n) if (masks[i] ^ masks[i - 1]).sum() > 0.25 * max(masks[i].sum(), masks[i - 1].sum(), 1)]
exp = [c["f"] for c in fin["captions"] if c["f"] > 0]
off = [min(change, key=lambda x: abs(x - e)) - e for e in exp]
print(f"captions: {len(exp)} expected switches, {len(change)} detected; offsets (frames) min {min(off)} max {max(off)}; exact {sum(o == 0 for o in off)}/{len(off)}; frames with no caption after the first word: {len(blank)}")
# cuts
for s in starts:
    k = max(range(max(1, s - 3), min(n, s + 4)), key=lambda i: diff[i - 1])
    print(f"  cut expected at frame {s}: biggest picture change at {k} (offset {k - s})")
# audio
raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", video, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
win = 160; m = len(a) // win; rms = np.sqrt((a[:m * win].reshape(m, win) ** 2).mean(axis=1) + 1e-12)
loud = np.nonzero(20 * np.log10(rms) > -50)[0]; end = (loud[-1] + 1) * win / 16000
print(f"audio: {len(a) / 16000:.2f} s; last sound at {end:.2f} s (speech ends {words['speech_end']:.2f} s); silent hold {n / fps - end:.2f} s; level in the last 0.1 s of sound {20 * np.log10(rms[loud[-1] - 9:loud[-1] + 1].mean()):.1f} dBFS")
try:
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(a, word_timestamps=True, language="en")
    heard = [w for s in segs for w in s.words]
    if len(heard) == len(fin["captions"]):
        d = [c["f"] / fps - w.start for c, w in zip(fin["captions"], heard)]
        print(f"sync: caption start minus spoken onset in the finished file: median {np.median(d) * 1000:+.0f} ms, worst {max(d, key=abs) * 1000:+.0f} ms")
    else: print(f"sync: re-transcription heard {len(heard)} words vs {len(fin['captions'])} captions; not compared")
except Exception as e: print("sync: skipped:", e)
tiles.append(cv2.resize(last, (180, 240)))
while len(tiles) % 9: tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(sheet, np.vstack([np.hstack(tiles[i:i + 9]) for i in range(0, len(tiles), 9)]))

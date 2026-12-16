import argparse
import asyncio
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path

from gradio_client import Client
import edge_tts

SCENES = [
    "Cinematic realistic Pakistani social drama, same 17-year-old boy Ali, slim build, short black hair, wearing a faded blue shalwar kameez and carrying an old brown school bag. Ali walks through a modest Lahore neighborhood at golden sunrise, small homes and narrow street, hopeful but thoughtful expression, natural documentary film look, vertical portrait 9:16, no text, no logos.",
    "Same Ali in the same faded blue shalwar kameez helps at a small roadside shop in Lahore, carrying boxes and sweeping the shop floor, busy street in background, hardworking and humble, cinematic realistic Pakistani drama, warm daylight, vertical portrait 9:16, no text, no logos.",
    "Same Ali sits outside a modest home at night under a small warm bulb, studying from worn schoolbooks and writing in a notebook, his tired mother visible softly in the doorway, intimate emotional cinematic scene, realistic Pakistani setting, vertical portrait 9:16, no text, no logos.",
    "Same Ali walks past a group of young men who laugh in the background, he looks briefly hurt but holds his books close and keeps walking with determination, Lahore neighborhood, cinematic realistic storytelling, vertical portrait 9:16, no text, no logos.",
    "A few years later, same Ali now a young adult in a neat simple shirt, studying late at a desk and then working confidently on a laptop, modest home, sunrise light through window, visual sense of time and perseverance, cinematic realistic Pakistani drama, vertical portrait 9:16, no text, no logos.",
    "Same Ali as a successful young professional returns to his modest family home and lovingly embraces his proud elderly mother, both smiling with tears of happiness, warm golden light, heartfelt uplifting ending, cinematic realistic Pakistani drama, vertical portrait 9:16, no text, no logos."
]

NARRATION = [
    "ایک چھوٹے سے گھر میں علی اپنی ماں کے ساتھ رہتا تھا۔ غربت بہت تھی، مگر اس کے خواب بہت بڑے تھے۔",
    "دن میں وہ لوگوں کے کام کرتا، رات کو سڑک کے کنارے بیٹھ کر پڑھائی کرتا۔",
    "لوگ اس کا مذاق اڑاتے، مگر علی نے کبھی ہمت نہیں ہاری۔",
    "کئی سال کی محنت، صبر اور قربانی کے بعد اس کی زندگی بدلنے لگی۔",
    "علی نے کامیابی حاصل کی اور اپنے خواب پورے کیے۔",
    "جس لڑکے کو کبھی لوگ کمزور سمجھتے تھے، آج وہ اپنی ماں کا فخر بن چکا تھا۔ یاد رکھو، حالات تمہاری منزل کا فیصلہ نہیں کرتے، تمہاری محنت کرتی ہے۔"
]

def run(cmd):
    subprocess.run(cmd, check=True)

async def make_voice(text, output):
    communicate = edge_tts.Communicate(text, "ur-PK-AsadNeural", rate="+0%")
    await communicate.save(str(output))

def main():
    parser = argparse.ArgumentParser(description="Create a 30-second Urdu motivational story video.")
    parser.add_argument("--output-dir", default="output")
    args = parser.parse_args()

    token = os.environ.get("HF_TOKEN")
    if not token:
        raise SystemExit("Missing HF_TOKEN. Add it as a GitHub Actions repository secret.")

    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    client = Client("Lightricks/LTX-2.5", hf_token=token)
    clips = []

    for index, prompt in enumerate(SCENES, start=1):
        print(f"Generating scene {index}/{len(SCENES)}...")
        result = client.predict(
            prompt, None, 832, 512, 5.0, 41 + index,
            "conv", False, True, False, api_name="/run"
        )
        video = result[0] if isinstance(result, (list, tuple)) else result
        if isinstance(video, dict):
            video = video.get("video") or video.get("path") or video.get("url")
        if not video:
            raise RuntimeError(f"Space returned no video for scene {index}: {result!r}")
        clip_path = outdir / f"scene_{index:02d}.mp4"
        if isinstance(video, str) and video.startswith(("http://", "https://")):
            urllib.request.urlretrieve(video, clip_path)
        else:
            shutil.copyfile(video, clip_path)
        clips.append(clip_path)

    concat_file = outdir / "clips.txt"
    concat_file.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in clips), encoding="utf-8")
    silent_video = outdir / "joined_silent.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
         "-vf", "scale=512:832:force_original_aspect_ratio=decrease,pad=512:832:(ow-iw)/2:(oh-ih)/2",
         "-r", "24", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-an", str(silent_video)])

    narration_text = " ".join(NARRATION)
    voice_path = outdir / "urdu_narration.mp3"
    asyncio.run(make_voice(narration_text, voice_path))

    final_video = outdir / "ali_ka_khwab_urdu_30s.mp4"
    run(["ffmpeg", "-y", "-i", str(silent_video), "-i", str(voice_path),
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
         "-b:a", "128k", "-af", "apad", "-t", "30", "-movflags", "+faststart", str(final_video)])

    # A separate Urdu subtitle file is included so it can be styled later if desired.
    subtitle_lines = [
        (0, 5, NARRATION[0]),
        (5, 10, NARRATION[1]),
        (10, 15, NARRATION[2]),
        (15, 20, NARRATION[3]),
        (20, 25, NARRATION[4]),
        (25, 30, NARRATION[5]),
    ]
    def stamp(seconds):
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        return f"{h:02}:{m:02}:{s:02},000"
    srt = []
    for n, (start, end, line) in enumerate(subtitle_lines, 1):
        srt.extend([str(n), f"{stamp(start)} --> {stamp(end)}", line, ""])
    (outdir / "urdu_subtitles.srt").write_text("\n".join(srt), encoding="utf-8")
    print(f"Created {final_video}")

if __name__ == "__main__":
    main()

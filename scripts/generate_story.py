import argparse
import asyncio
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path

from gradio_client import Client
import edge_tts

# Twelve connected five-second scenes create a one-minute vertical story.
# Each new scene starts from the final frame of the previous scene to help
# preserve the same people, clothing, lighting, and location across cuts.
SCENES = [
    """A cinematic live-action Pakistani family drama in a real modest Lahore home at dawn.
The SAME Ali in every scene: a 17-year-old Pakistani boy, slim build, medium-brown skin,
oval face, thick eyebrows, short neat black hair, wearing the SAME faded deep-blue
shalwar kameez. His mother is the SAME Pakistani woman, about 45, warm brown skin,
gentle oval face, dark eyes, dark hair with a few silver strands under a dusty-rose dupatta,
wearing a muted teal shalwar kameez. Ali sits with his mother at a simple breakfast table.
Intimate natural acting, realistic skin and hands, cinematic 35mm film, vertical 9:16.
Keep both identities and outfits stable. No text, no subtitles, no logos, no watermark.""",
    """Continue with the EXACT SAME 17-year-old Ali from the input image: same face, haircut,
medium-brown skin and faded deep-blue shalwar kameez, same brown canvas school bag.
He walks through a narrow, busy Lahore neighborhood street carrying schoolbooks.
Natural Pakistani street details, cinematic tracking shot, believable movement.
Preserve Ali's identity and clothes exactly. Vertical 9:16, no text, no logos.""",
    """The EXACT SAME Ali, same face and faded deep-blue shalwar kameez, works at a small
neighborhood grocery shop in Lahore, carefully carrying a light cardboard box to a shelf.
Show his face clearly for identity continuity. Realistic shop, warm late-afternoon light,
cinematic documentary drama, natural movement. Vertical 9:16, no text or logos.""",
    """The EXACT SAME Ali, same face and blue shalwar kameez, studies from worn books at a
small desk outside his modest home at night under one warm bulb. His SAME mother, 45,
dusty-rose dupatta and teal clothes, quietly places a cup of tea beside him.
Emotional but restrained acting, realistic Pakistani home, cinematic close-up.
Keep both faces consistent with the input image. Vertical 9:16, no text or logos.""",
    """The EXACT SAME Ali, same face, haircut and faded deep-blue shalwar kameez, walks past
two young men who laugh in the distant background. Ali looks briefly hurt, then calmly
continues holding his books. Do not make Ali look at the camera. Realistic Lahore lane,
cinematic shallow depth of field, natural body movement. Vertical 9:16, no text or logos.""",
    """The EXACT SAME Ali, same recognizable face and blue shalwar kameez, works hard at a
small roadside tea stall, serving a customer and carefully counting a few coins.
Keep the same age and appearance; do not change his outfit or face.
Authentic Pakistani street atmosphere, cinematic realistic drama. Vertical 9:16,
no text, no signs with readable writing, no logos.""",
    """The EXACT SAME Ali, same face and blue shalwar kameez, studies late at night at his
desk. His SAME mother, with dusty-rose dupatta and teal shalwar kameez, stands in the
doorway watching him proudly. Soft warm practical lighting, tender quiet moment,
realistic faces and hands. Preserve both identities. Vertical 9:16, no text or logos.""",
    """The EXACT SAME Ali, same face and blue shalwar kameez, sits at a simple table opening
an exam envelope and smiling with relief. His SAME mother in dusty-rose dupatta and teal
clothes smiles beside him. Do not generate readable text or numbers. Natural emotional
acting, intimate cinematic Pakistani family drama. Preserve identities. Vertical 9:16.""",
    """A modest passage of time: the SAME Ali is now about 21, but unmistakably the same
person with the same oval face, thick eyebrows, medium-brown skin and short black hair.
He wears a clean simple navy-blue shirt and studies at a desk with a basic laptop in the
same modest Lahore home. Cinematic natural window light, realistic details. Vertical 9:16,
no text, no logos.""",
    """The SAME older Ali, about 21, same face and short black hair, now wearing a simple
neat navy-blue shirt, works confidently at a modest office desk. He pauses, smiles with
quiet relief, and closes his notebook. Realistic small Pakistani office, cinematic
professional look, natural movement. Keep his face identical to earlier scenes.
Vertical 9:16, no text, no logos.""",
    """The SAME Ali, now about 21 with the same recognizable face, wearing his neat navy-blue
shirt, returns to the SAME modest family home and stands at the doorway holding a small
gift bag. His SAME mother, about 45, same gentle face, dusty-rose dupatta and teal
shalwar kameez, opens the door and recognizes him. Warm evening light, heartfelt
cinematic realism. Preserve both faces and clothing. Vertical 9:16, no text or logos.""",
    """Emotional final scene: the SAME Ali, same face and navy-blue shirt, gently embraces
his SAME mother, same 45-year-old woman with the same face, dusty-rose dupatta and teal
shalwar kameez, outside their modest Lahore home. Both are smiling with joyful tears.
Keep the two identities exactly consistent with the input image. Warm golden-hour
cinematic close-up, authentic restrained emotion, realistic skin and hands.
Vertical 9:16, no text, no logos, no watermark."""
]

NARRATION = [
    "لاہور کی ایک تنگ گلی میں علی اپنی ماں کے ساتھ رہتا تھا۔",
    "گھر چھوٹا تھا، پیسے کم تھے، مگر علی کے خواب بہت بڑے تھے۔",
    "وہ دن بھر دکان پر محنت کرتا اور اپنی ماں کا ہاتھ بٹاتا۔",
    "رات کو سب سو جاتے، مگر علی کتابیں لے کر بیٹھ جاتا۔",
    "کچھ لوگ اس کا مذاق اڑاتے اور کہتے، تم سے کچھ نہیں ہوگا۔",
    "علی خاموش رہتا، کیونکہ اسے اپنی منزل پر یقین تھا۔",
    "اس کی ماں ہر رات اس کے لیے دعا کرتی اور حوصلہ دیتی۔",
    "مشکل دن گزرے، امتحان آئے، اور علی نے ہمت نہ چھوڑی۔",
    "وقت کے ساتھ اس کی محنت رنگ لانے لگی۔",
    "ایک دن اسے اچھی نوکری مل گئی اور اس کا خواب پورا ہونے لگا۔",
    "وہ خوشخبری لے کر اپنی ماں کے پاس واپس آیا۔",
    "ماں کی آنکھوں میں خوشی کے آنسو تھے۔ یاد رکھو، حالات نہیں، تمہاری محنت تمہاری منزل بناتی ہے۔"
]

def run(command):
    subprocess.run(command, check=True)

def probe_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True
    )
    return float(result.stdout.strip())

async def make_voice(text, output):
    speech = edge_tts.Communicate(text, "ur-PK-AsadNeural", rate="+0%")
    await speech.save(str(output))

def srt_stamp(seconds):
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"

def resolve_video(result):
    value = result[0] if isinstance(result, (list, tuple)) else result
    if isinstance(value, dict):
        value = value.get("video") or value.get("path") or value.get("url")
    if not value:
        raise RuntimeError(f"LTX Space returned no video: {result!r}")
    return value

def main():
    parser = argparse.ArgumentParser(description="Create a connected 60-second Urdu story.")
    parser.add_argument("--output-dir", default="output")
    args = parser.parse_args()

    token = os.environ.get("HF_TOKEN")
    if not token:
        raise SystemExit("Missing HF_TOKEN. Add it as a GitHub Actions repository secret.")

    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    client = Client("Lightricks/LTX-2.5", hf_token=token)

    clips = []
    previous_frame = None
    for index, prompt in enumerate(SCENES, start=1):
        print(f"Generating connected scene {index}/{len(SCENES)}...")
        last_error = None
        result = None
        for attempt in range(1, 4):
            try:
                result = client.predict(
                    prompt,
                    str(previous_frame) if previous_frame else None,
                    896, 512, 5.0, 4200 + index,
                    "conv", False, False, False,
                    api_name="/run"
                )
                last_error = None
                break
            except Exception as exc:
                last_error = exc
                print(f"Scene {index} attempt {attempt}/3 failed: {exc}", flush=True)
                if attempt < 3:
                    import time
                    wait_seconds = 20 * attempt
                    print(f"Waiting {wait_seconds}s before retry...", flush=True)
                    time.sleep(wait_seconds)
        if last_error is not None:
            raise RuntimeError(
                f"LTX-2.5 failed on scene {index} after 3 attempts. "
                "The hosted generator may be temporarily unavailable or out of quota."
            ) from last_error
        video = resolve_video(result)
        clip_path = outdir / f"scene_{index:02d}.mp4"
        if isinstance(video, str) and video.startswith(("http://", "https://")):
            urllib.request.urlretrieve(video, clip_path)
        else:
            shutil.copyfile(str(video), clip_path)
        clips.append(clip_path)

        # Capture the last clean frame to seed the next scene.
        previous_frame = outdir / f"continuity_{index:02d}.jpg"
        run([
            "ffmpeg", "-y", "-sseof", "-0.15", "-i", str(clip_path),
            "-frames:v", "1", "-q:v", "2", str(previous_frame)
        ])

    concat_file = outdir / "clips.txt"
    concat_file.write_text(
        "".join(f"file '{clip.resolve().as_posix()}'\n" for clip in clips),
        encoding="utf-8"
    )
    silent_video = outdir / "joined_silent.mp4"
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-vf", "scale=512:896:force_original_aspect_ratio=decrease,pad=512:896:(ow-iw)/2:(oh-ih)/2,setsar=1",
        "-r", "24", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-an", str(silent_video)
    ])

    # Generate each narration line separately so subtitle timing follows the
    # actual TTS audio duration instead of assuming every line lasts five seconds.
    voice_parts = []
    for index, line in enumerate(NARRATION, start=1):
        part = outdir / f"voice_{index:02d}.mp3"
        asyncio.run(make_voice(line, part))
        voice_parts.append(part)

    audio_concat = outdir / "voice_parts.txt"
    audio_concat.write_text(
        "".join(f"file '{part.resolve().as_posix()}'\n" for part in voice_parts),
        encoding="utf-8"
    )
    voice_path = outdir / "urdu_narration.mp3"
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(audio_concat),
        "-c:a", "libmp3lame", "-q:a", "3", str(voice_path)
    ])

    # Build subtitle timings from the measured duration of each spoken line.
    elapsed = 0.0
    subtitle_entries = []
    for index, (line, part) in enumerate(zip(NARRATION, voice_parts), start=1):
        duration = probe_duration(part)
        start = max(0.0, elapsed)
        end = elapsed + duration
        subtitle_entries.extend([
            str(index),
            f"{srt_stamp(start)} --> {srt_stamp(end)}",
            line,
            ""
        ])
        elapsed = end
    subtitle_path = outdir / "urdu_subtitles.srt"
    subtitle_path.write_text("\n".join(subtitle_entries), encoding="utf-8")

    # Keep the full 60-second story even if narration ends a little early.
    target_duration = 60.0
    final_duration = max(target_duration, probe_duration(voice_path))
    extra_video = max(0.0, final_duration - probe_duration(silent_video))
    subtitle_filter = (
        f"subtitles=filename='{subtitle_path.resolve().as_posix()}':"
        "force_style='FontName=Noto Naskh Arabic,FontSize=22,"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        "BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=48'"
    )
    video_filter = f"tpad=stop_mode=clone:stop_duration={extra_video:.3f},{subtitle_filter}"

    final_video = outdir / "ali_ka_khwab_urdu_60s.mp4"
    run([
        "ffmpeg", "-y", "-i", str(silent_video), "-i", str(voice_path),
        "-vf", video_filter, "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-c:a", "aac", "-b:a", "160k", "-af", "apad",
        "-t", f"{final_duration:.3f}", "-movflags", "+faststart",
        str(final_video)
    ])

    print(f"Created {final_video} ({final_duration:.2f}s)")
    print("Urdu subtitles are burned into the video and also saved separately.")

if __name__ == "__main__":
    main()

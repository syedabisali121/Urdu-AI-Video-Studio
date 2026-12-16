import argparse
import os
from pathlib import Path

from gradio_client import Client


def main():
    parser = argparse.ArgumentParser(description="Generate a short video with the hosted LTX-2.5 Space.")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--output", default="output/clip.mp4")
    args = parser.parse_args()

    token = os.environ.get("HF_TOKEN")
    if not token:
        raise SystemExit("Missing HF_TOKEN. Add it as a GitHub Actions repository secret.")
    if not 1 <= args.duration <= 5:
        raise SystemExit("Duration must be between 1 and 5 seconds.")

    client = Client("Lightricks/LTX-2.5", hf_token=token)
    result = client.predict(
        args.prompt, None, 832, 512, args.duration, 42,
        "conv", False, True, False, api_name="/run"
    )

    video = result[0] if isinstance(result, (list, tuple)) else result
    if isinstance(video, dict):
        video = video.get("video") or video.get("path") or video.get("url")
    if not video:
        raise RuntimeError(f"Space returned no video path: {result!r}")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(video, str) and video.startswith(("http://", "https://")):
        import urllib.request
        urllib.request.urlretrieve(video, output)
    else:
        import shutil
        shutil.copyfile(video, output)
    print(f"Saved generated video to {output}")


if __name__ == "__main__":
    main()

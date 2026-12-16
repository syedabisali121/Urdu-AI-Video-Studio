# Urdu AI Video Studio

A GitHub Actions workflow that creates a connected Urdu story video using the hosted LTX-2.5 Space and Urdu text-to-speech.

## What changed in version 2

- Twelve 5-second scenes target a 60-second story.
- Each scene uses the previous scene's final frame as its image reference to help maintain character and visual continuity.
- Portrait output is rendered at 512×896 (9:16).
- Urdu narration is generated line by line.
- Subtitle timing is measured from the actual audio clips rather than assigning every line an arbitrary five seconds.
- Urdu subtitles are burned into the MP4 and also saved as a separate SRT file.
- Generation is manual only. Pushing code changes will NOT consume Hugging Face GPU quota.

## Setup

1. Open repository Settings → Secrets and variables → Actions.
2. Confirm the repository secret named `HF_TOKEN` is present. Never paste the token into chat or commit it.
3. Open the Actions tab.
4. Select **Generate Urdu Story Video**.
5. Choose **Run workflow** on the `main` branch.

The workflow uploads an artifact named `ali-urdu-story-video-v2`. Download the artifact ZIP and extract it to get the final MP4, separate narration and subtitles, plus the individual scene clips.

## Important limits

The hosted LTX-2.5 Space uses limited GPU quota on free accounts. Twelve scene generations can use a meaningful portion of the daily allowance. The workflow is intentionally manual so code edits and improvements do not start generation automatically.

Image conditioning between scenes is intended to improve continuity, but AI video generation cannot guarantee perfectly identical faces in every frame. Review the finished video before publishing.

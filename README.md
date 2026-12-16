# Urdu AI Video Studio

A small GitHub Actions project to request short Urdu story-video clips from the hosted LTX-2.5 Gradio Space.

## Setup

1. In this repository, open Settings → Secrets and variables → Actions.
2. Add a repository secret named `HF_TOKEN` containing your Hugging Face access token. Never paste the token into chat or commit it to the repository.
3. Open Actions and run the workflow named **Generate Urdu Video Clip**.

The workflow uses a hosted GPU Space; the GitHub runner only orchestrates the request. Free hosted GPU quotas are limited, and video length/resolution depend on the Space's current limits.

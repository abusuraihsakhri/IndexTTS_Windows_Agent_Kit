# IndexTTS 2.5 — Windows local agent kit

Target: RTX 3060 6 GB VRAM, 16 GB RAM, approximately 130 GB free disk. Default install root: `C:\AI\IndexTTS25` (change via `-InstallRoot`). No training required. Use only voices you own or have explicit permission to clone.

## Agent-first setup
Extract this ZIP. Give your local agent `MASTER_AGENT_PROMPT.txt` and the extracted directory path. The agent must execute setup, test real audio, report blockers, and leave your Qwen environment untouched.

## Manual alternative
In PowerShell, check `nvidia-smi`, `git --version`, `uv --version`. If Git or uv is missing, install only missing prerequisites:

```powershell
winget install --id Git.Git -e
winget install --id astral-sh.uv -e
```
Reopen PowerShell. From the extracted folder:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\SETUP.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\LAUNCH_WEBUI.ps1
```
The process-level execution policy override does not permanently modify policy. Read scripts before running. Visit http://127.0.0.1:7860. Do not enable Gradio sharing. On first launch additional official auxiliary weights/examples may download. Review `checkpoints/LICENSE` before commercial use. Approximate primary checkpoint download: 5.49 GB; allow 25–40 GB total provisionally for dependencies/caches and outputs. No weights are bundled.

## Voice and narration
Place a clean 10–15 s WAV of your own voice at `C:\AI\IndexTTS25\production\voices\neutral.wav`. In the WebUI, test the same short sentence with speaker-reference-only, emotion vector and emotional reference WAV. Do not use text-to-emotion mode on this low-memory profile. Emotion vectors are in the order happy, angry, sad, afraid, disgusted, melancholic, surprised, calm. Presets are experimental. Speed is left neutral until tested.

Close WebUI before batch inference. The setup script copies the runner and example files to the production folder. From the extracted kit:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\RUN_NARRATION.ps1 -Job C:\AI\IndexTTS25\production\examples\job.json
```
Use `directed_job.json` for per-segment emotion presets. Change a copy of the job JSON to point to your script and voice; relative paths resolve against the job JSON directory. Use a dedicated output directory for every episode. Add `-Regenerate 2` to rerun segment 2 (or use an array in a PowerShell session). Outputs: raw per-segment WAVs, merged narration, sample-accurate timestamps, resume cache, benchmark and completion marker. Completion means generation only, not a guarantee of audio quality. No audio normalization or ASR is built into this baseline; the agent must implement and validate those separately before production use. Sentence/length splitting is heuristic, not semantic AI annotation. Inspect `directed_job.json` for explicit annotation. IndexTTS itself may further split text on low-VRAM GPUs.

For dry-run planning, from the kit use Python 3.11: `python tools/narrate.py --job examples/job.json --model-dir unused --plan-only`. No model or voice is needed for planning. The actual runner requires the installed upstream environment.

## Memory and validation
Start with BF16, no QwenEmotion, no acceleration extras, one process, 80 tokens. A 6 GB GPU is borderline, especially under Windows WDDM. Close competing GPU apps; monitor `nvidia-smi -l 1` separately and system RAM via Task Manager. Reduce to 60 tokens if inference (not model loading) fails. If model loading OOMs, stop and diagnose rather than loop retries or automatically switch to CPU. Report measured load time, generation time, peak VRAM/RAM and actual RTF. Keep GPU and ASR stages separate. Do not claim setup success until real inference is verified.

## Sources and scope
See `SOURCES.md`. Scripts were constructed against the official documentation/API and dry-tested where possible outside Windows. The kit is not a preinstalled model or validated RTX 3060 runtime.

# IndexTTS 2.5 Windows Wrapper

A clean, one-click Windows wrapper for [IndexTTS 2.5](https://github.com/index-tts/index-tts) that automatically sets up Python 3.11 via `uv`, clones the upstream repository, downloads the `IndexTeam/IndexTTS-2.5` model weights from Hugging Face, and configures a ready-to-use local workspace.

## Prerequisites
- **Windows 10/11** with an **NVIDIA GPU** (CUDA + BF16 support, ~6 GB+ VRAM recommended)
- **Git** (`git`)
- **uv** (`uv` — Python package & environment manager)

## Quick Start

1. **Clone this repository:**
   ```powershell
   git clone https://github.com/<your-username>/IndexTTS_Windows_Agent_Kit.git
   cd IndexTTS_Windows_Agent_Kit
   ```

2. **Run the one-click installer:**
   - Double-click **`install.bat`**, or run in PowerShell:
     ```powershell
     .\SETUP.ps1
     ```
   - This installs everything into `C:\AI\IndexTTS25` (or pass `-InstallRoot "D:\YourPath"`).

3. **Launch IndexTTS:**
   - Double-click **`Launch IndexTTS.cmd`** or run **`.\LAUNCH_WEBUI.ps1`**.

## What `SETUP.ps1` Downloads
- Clones `https://github.com/index-tts/index-tts.git`
- Installs Python 3.11 & dependencies via `uv sync --python 3.11 --extra webui`
- Downloads `IndexTeam/IndexTTS-2.5` checkpoints from Hugging Face into `checkpoints/`
- Copies `tools/`, `config/`, and `examples/` into the `production/` folder

## License & Sources
See [SOURCES.md](SOURCES.md) for upstream links and license details.

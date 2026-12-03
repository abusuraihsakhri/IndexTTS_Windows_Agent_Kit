param([string]$InstallRoot = 'C:\AI\IndexTTS25',[int]$Port = 7860)
$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $InstallRoot 'index-tts')
try { & uv run --no-sync webui.py --version 2.5 --model_dir checkpoints --host 127.0.0.1 --port $Port --gui_seg_tokens 80; if ($LASTEXITCODE -ne 0) { throw 'WebUI failed' } } finally { Pop-Location }

param([string]$InstallRoot = 'C:\AI\IndexTTS25')
$ErrorActionPreference = 'Stop'
$Kit = $PSScriptRoot
function Run-Native { param([string]$Exe,[string[]]$Arguments) & $Exe @Arguments; if ($LASTEXITCODE -ne 0) { throw "$Exe failed with exit code $LASTEXITCODE" } }
foreach ($cmd in @('git','uv','nvidia-smi')) { if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "Missing $cmd. See START_HERE.md prerequisites and reopen PowerShell." } }
New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null
$InstallRoot = (Resolve-Path $InstallRoot).Path
$Repo = Join-Path $InstallRoot 'index-tts'
$Work = Join-Path $InstallRoot 'production'
New-Item -ItemType Directory -Force -Path $Work | Out-Null
Start-Transcript -Path (Join-Path $InstallRoot 'setup.log') -Append
try {
 Run-Native 'nvidia-smi' @()
 if (-not (Test-Path $Repo)) { Run-Native 'git' @('clone','https://github.com/index-tts/index-tts.git',$Repo) }
 if (-not (Test-Path (Join-Path $Repo '.git'))) { throw 'Existing repository directory is not a Git checkout. Do not overwrite it.' }
 Push-Location $Repo
 try {
  $remote = & git remote get-url origin
  if ($LASTEXITCODE -ne 0 -or $remote -notin @('https://github.com/index-tts/index-tts.git','https://github.com/index-tts/index-tts')) { throw 'Unexpected Git origin. Inspect before proceeding.' }
  Run-Native 'uv' @('python','install','3.11')
  Run-Native 'uv' @('sync','--python','3.11','--extra','webui')
  Run-Native 'uv' @('run','--no-sync','python','-c','import torch; print(torch.__version__); assert torch.cuda.is_available(), "CUDA unavailable"; print(torch.cuda.get_device_name(0)); assert torch.cuda.is_bf16_supported(), "BF16 unavailable"')
  Run-Native 'uv' @('tool','run','--from','huggingface-hub','hf','download','IndexTeam/IndexTTS-2.5','--local-dir','checkpoints')
  Run-Native 'uv' @('run','--no-sync','tools/gpu_check.py')
  Run-Native 'uv' @('run','--no-sync','webui.py','-h')
  $sha = & git rev-parse HEAD; if ($LASTEXITCODE -ne 0) { throw 'Cannot record commit' }; $sha | Set-Content (Join-Path $InstallRoot 'upstream_commit.txt')
 } finally { Pop-Location }
 foreach ($folder in @('tools','config','examples')) { Copy-Item (Join-Path $Kit $folder) -Destination $Work -Recurse -Force }
 foreach ($folder in @('voices','jobs','reports')) { New-Item -ItemType Directory -Force -Path (Join-Path $Work $folder) | Out-Null }
 Write-Host "Setup downloads complete. Actual GPU inference and license review still required. Root: $InstallRoot"
} finally { Stop-Transcript }

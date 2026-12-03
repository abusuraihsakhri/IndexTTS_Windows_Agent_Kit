param([string]$InstallRoot = 'C:\AI\IndexTTS25',[Parameter(Mandatory=$true)][string]$Job,[int[]]$Regenerate=@())
$ErrorActionPreference = 'Stop'
$Job = (Resolve-Path $Job).Path
$Work = Join-Path $InstallRoot 'production'
Push-Location (Join-Path $InstallRoot 'index-tts')
try {
 $argsList = @('run','--no-sync','python',(Join-Path $Work 'tools\narrate.py'),'--job',$Job,'--model-dir',(Join-Path (Get-Location) 'checkpoints'))
 foreach ($i in $Regenerate) { $argsList += @('--regenerate',"$i") }
 & uv @argsList
 if ($LASTEXITCODE -ne 0) { throw 'Narration failed; inspect logs and incomplete segments.' }
} finally { Pop-Location }

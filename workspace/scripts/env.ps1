# Dot-source this in PowerShell to use the Skilled Assistant toolchain:
#   . "<Skilled Assistant>\scripts\env.ps1"
# Everything (binaries, Python, caches, models) stays inside the Skilled Assistant folder.
$SA = Split-Path -Parent $PSScriptRoot
$env:SKILLED_ASSISTANT = $SA
$torchLib = Join-Path $SA ".venv\Lib\site-packages\torch\lib"
$env:PATH = @(
  (Join-Path $SA "tools\bin"),
  (Join-Path $SA ".venv\Scripts"),
  (Join-Path $SA "engines\node_modules\.bin"),
  $torchLib,
  $env:PATH
) -join ";"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $SA "python"
$env:UV_PYTHON_BIN_DIR     = Join-Path $SA "python\bin"
$env:UV_CACHE_DIR          = Join-Path $SA ".cache\uv"
$env:UV_PYTHON_PREFERENCE  = "only-managed"
$env:UV_LINK_MODE          = "copy"
$env:VIRTUAL_ENV           = Join-Path $SA ".venv"
$env:HF_HOME               = Join-Path $SA "models\huggingface"
$env:TORCH_HOME            = Join-Path $SA "models\torch"
$env:U2NET_HOME            = Join-Path $SA "models\u2net"
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"
$env:npm_config_cache      = Join-Path $SA ".cache\npm"
$env:PUPPETEER_CACHE_DIR   = Join-Path $SA ".cache\puppeteer"
$env:REMOTION_FONTS_DIR    = Join-Path $SA "assets\fonts"
$env:PYTHONUTF8            = "1"
# Optional: API keys in <SA>\.env (KEY=value lines). Prefer user environment variables.
$dotenv = Join-Path $SA ".env"
if (Test-Path $dotenv) {
  Get-Content $dotenv | Where-Object { $_ -match '^\s*[A-Za-z_][A-Za-z0-9_]*=' } | ForEach-Object {
    $k, $v = $_ -split '=', 2
    if (-not [Environment]::GetEnvironmentVariable($k.Trim())) { Set-Item -Path "env:$($k.Trim())" -Value $v.Trim().Trim('"') }
  }
}
function sa { param([Parameter(ValueFromRemainingArguments=$true)]$a) & (Join-Path $SA ".venv\Scripts\python.exe") (Join-Path $SA "scripts\$($a[0]).py") @($a | Select-Object -Skip 1) }
Write-Host "Skilled Assistant toolchain active ($SA). Try: sa doctor"

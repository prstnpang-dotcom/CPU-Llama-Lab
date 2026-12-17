<#
Hidden, detached start of tools/keep_awake.py with stdout/stderr logs and a ready confirmation.
Orchestration only; not part of the frozen harness.

Usage:
  powershell -NoProfile -ExecutionPolicy Bypass -File tools/start_keep_awake.ps1 -LogDir <new dir> -MaxSeconds <1..43200> `
    [-StopFile <path that does not yet exist>] [-WatchPid <pid> -WatchCreationUtc <iso>]

To release normally, create the stop file (or let the tracked process exit). The safety expiry releases in any case.
This does NOT block explicit user or application sleep requests.
#>
param(
  [Parameter(Mandatory = $true)][string]$LogDir,
  [Parameter(Mandatory = $true)][int]$MaxSeconds,
  [string]$StopFile,
  [int]$WatchPid = 0,
  [string]$WatchCreationUtc,
  [int]$ReadyTimeoutSeconds = 20
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$enc = New-Object System.Text.UTF8Encoding($false)
function Get-FullPath([string]$rel) { if ([IO.Path]::IsPathRooted($rel)) { $rel } else { Join-Path $root $rel } }
$full = Get-FullPath $LogDir
if (Test-Path -LiteralPath $full) { throw "log dir exists: $LogDir" }
$outer = $full + '-launcher'
if (Test-Path -LiteralPath $outer) { throw "launcher log dir exists: $outer" }
New-Item -ItemType Directory -Path $outer | Out-Null
$py = Join-Path $root '.venv\Scripts\python.exe'
$argv = @('-X', 'utf8', 'tools/keep_awake.py', '--log-dir', $LogDir, '--max-seconds', "$MaxSeconds")
if ($StopFile) { $argv += @('--stop-file', $StopFile) }
if ($WatchPid) { $argv += @('--watch-pid', "$WatchPid", '--watch-creation-utc', $WatchCreationUtc) }
$requested = (Get-Date).ToUniversalTime().ToString('o')
$proc = Start-Process -FilePath $py -ArgumentList $argv -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $outer 'stdout.txt') -RedirectStandardError (Join-Path $outer 'stderr.txt') -PassThru
$deadline = (Get-Date).AddSeconds($ReadyTimeoutSeconds); $ready = $null; $release = $null
while ((Get-Date) -lt $deadline) {
  if (Test-Path -LiteralPath (Join-Path $full 'ready.json')) { $ready = [IO.File]::ReadAllText((Join-Path $full 'ready.json')) | ConvertFrom-Json; break }
  if (Test-Path -LiteralPath (Join-Path $full 'release.json')) { $release = [IO.File]::ReadAllText((Join-Path $full 'release.json')) | ConvertFrom-Json; break }
  if ($proc.HasExited) { break }
  Start-Sleep -Milliseconds 250
}
$identity = if (Test-Path -LiteralPath (Join-Path $full 'identity.json')) { [IO.File]::ReadAllText((Join-Path $full 'identity.json')) | ConvertFrom-Json } else { $null }
$status = if ($ready) { 'HELD' } elseif ($release) { [string]$release.status } else { 'NOT_CONFIRMED' }
$record = [ordered]@{ status = $status; requested_utc = $requested; launcher_pid = $proc.Id; launcher_exited = $proc.HasExited; helper_pid = $(if ($identity) { $identity.pid } else { $null }); helper_creation_utc = $(if ($identity) { $identity.process_creation_utc } else { $null }); exact_command = ('"' + $py + '" ' + ($argv -join ' ')); log_dir = $LogDir; ready = $ready; early_release = $release }
[IO.File]::WriteAllText((Join-Path $outer 'launch.json'), (($record | ConvertTo-Json -Depth 6) + "`n"), $enc)
$record | ConvertTo-Json -Depth 6
if ($status -ne 'HELD') { exit 1 }

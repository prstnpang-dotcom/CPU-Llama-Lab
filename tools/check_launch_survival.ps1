<#
Separate survival check for a launch made by tools/launch_frozen_study.ps1. Read-only except for writing a new
survival-check JSON next to launch.json (never overwriting an existing one).
Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools/check_launch_survival.ps1 -LaunchJson <LogDir>/launch.json [-WaitSeconds 20]
#>
param([Parameter(Mandatory = $true)][string]$LaunchJson, [int]$WaitSeconds = 20)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$enc = New-Object System.Text.UTF8Encoding($false)
function ConvertTo-UtcText($d) { if ($d) { ([datetime]$d).ToUniversalTime().ToString('o') } else { $null } }
$launchPath = if ([IO.Path]::IsPathRooted($LaunchJson)) { $LaunchJson } else { Join-Path $root $LaunchJson }
$launch = [IO.File]::ReadAllText($launchPath) | ConvertFrom-Json
Start-Sleep -Seconds $WaitSeconds
$checked = (Get-Date).ToUniversalTime().ToString('o')
$all = @(Get-CimInstance Win32_Process)
$launcherPid = [int]$launch.launcher.pid
$launcher = $all | Where-Object { $_.ProcessId -eq $launcherPid }
$children = @($all | Where-Object { $_.ParentProcessId -eq $launcherPid -and $_.Name -eq 'python.exe' })
$interpreter = $children | Select-Object -First 1
$servers = if ($interpreter) { @($all | Where-Object { $_.ParentProcessId -eq $interpreter.ProcessId }) } else { @() }
$lockPath = Join-Path $root 'evidence\PILOT_RUNNING.lock'; $lock = $null
if (Test-Path -LiteralPath $lockPath) { try { $lock = [IO.File]::ReadAllText($lockPath) | ConvertFrom-Json } catch { $lock = [ordered]@{ unparsable = [IO.File]::ReadAllText($lockPath) } } }
$lockMatches = $false
if ($lock -and $interpreter) { $lockMatches = ($lock.pid -eq $interpreter.ProcessId) -and ([datetimeoffset]::Parse($lock.process_creation_utc).UtcDateTime - ([datetime]$interpreter.CreationDate).ToUniversalTime()).Duration().TotalSeconds -lt 1 }
$alive = [bool]$launcher -and [bool]$interpreter
$result = [ordered]@{
  schema = 'detached-launch-survival-v1'; status = $(if ($alive -and $lockMatches) { 'RUNNING_SURVIVED_LAUNCHING_CALL' } elseif ($alive) { 'RUNNING_LOCK_NOT_CONFIRMED' } else { 'NOT_RUNNING_STOP_AND_REVIEW' })
  checked_at_utc = $checked; launch_json = $LaunchJson; exact_command = $launch.exact_command
  launcher = $(if ($launcher) { [ordered]@{ pid = $launcher.ProcessId; creation_utc = (ConvertTo-UtcText $launcher.CreationDate) } } else { $null })
  runner_interpreter = $(if ($interpreter) { [ordered]@{ pid = $interpreter.ProcessId; creation_utc = (ConvertTo-UtcText $interpreter.CreationDate); command_line = $interpreter.CommandLine } } else { $null })
  child_processes = @($servers | ForEach-Object { [ordered]@{ pid = $_.ProcessId; name = $_.Name; creation_utc = (ConvertTo-UtcText $_.CreationDate) } })
  lock = $lock; lock_matches_interpreter = $lockMatches
  note = 'A NOT_RUNNING status means stop and review: never relaunch automatically.'
}
$dir = Split-Path -Parent $launchPath; $target = Join-Path $dir 'survival-check.json'
if (Test-Path -LiteralPath $target) { $target = Join-Path $dir ('survival-check-' + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ') + '.json') }
[IO.File]::WriteAllText($target, (($result | ConvertTo-Json -Depth 6) + "`n"), $enc)
$result | ConvertTo-Json -Depth 6

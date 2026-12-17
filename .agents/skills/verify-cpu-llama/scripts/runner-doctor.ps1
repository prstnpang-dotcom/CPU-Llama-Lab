# Read-only doctor for experiment-runner journeys. Prints JSON; changes nothing.
# Usage (from repository root): powershell -NoProfile -ExecutionPolicy Bypass -File .agents/skills/verify-cpu-llama/scripts/runner-doctor.ps1
# Helper names avoid PowerShell aliases (H, U, W ... are built-in aliases; never name helpers like that).
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path
function Get-Sha256Hex([string]$rel) { $p = Join-Path $root $rel; if (-not (Test-Path -LiteralPath $p)) { return $null }; $s = [Security.Cryptography.SHA256]::Create(); try { ($s.ComputeHash([IO.File]::ReadAllBytes($p)) | ForEach-Object { $_.ToString('x2') }) -join '' } finally { $s.Dispose() } }
$all = @(Get-CimInstance Win32_Process)
$own = @(); $p = $PID
while ($p -and $own.Count -lt 20) { $w = $all | Where-Object { $_.ProcessId -eq $p }; if (-not $w) { break }; $own += $w; $p = $w.ParentProcessId }
$ownIds = @($own | ForEach-Object { $_.ProcessId })
$rx = '^(python|pythonw|py|benchmark_server|token_server|cpu_llama|batch_trace|allocation_probe|test_.*|cmake|ctest|cl|link|msbuild|ninja)\.exe$'
$tr = 'run_experiments|benchmark_server|persistent_benchmark|CPU-Llama-Lab[\\/](build|scripts|[.]venv)'
$exec = @($all | Where-Object { $_.Name -match $rx -and $_.ProcessId -notin $ownIds } | ForEach-Object { [ordered]@{ pid = $_.ProcessId; parent_pid = $_.ParentProcessId; name = $_.Name; command_line = $_.CommandLine } })
$text = @($all | Where-Object { $_.Name -notmatch $rx -and $_.ProcessId -notin $ownIds -and $_.CommandLine -and $_.CommandLine -match $tr } | ForEach-Object { [ordered]@{ pid = $_.ProcessId; name = $_.Name } })
$lockPath = Join-Path $root 'evidence\PILOT_RUNNING.lock'
$lock = $null
if (Test-Path -LiteralPath $lockPath) { $raw = [IO.File]::ReadAllText($lockPath); $kind = 'legacy-or-foreign'; try { $j = $raw | ConvertFrom-Json; if ($j.schema -eq 'cpulab-run-lock-v1') { $kind = 'json-v1' } } catch { }; $lock = [ordered]@{ kind = $kind; content = $raw; sha256 = (Get-Sha256Hex 'evidence\PILOT_RUNNING.lock') } }
$files = [ordered]@{}
foreach ($rel in @('build/kernel-v2/Release/benchmark_server.exe', 'build/kernel-v2/build-manifest.json', 'scripts/run_experiments.py', 'scripts/run_policy.py', 'scripts/persistent_benchmark.py', 'scripts/session_validation.py', 'scripts/formal_gate.py', 'scripts/freeze_study.py', 'scripts/analyze_formal.py', 'scripts/measure_memory.py', 'docs/operational-amendment-v1.3.md')) { $files[$rel] = Get-Sha256Hex $rel }
$result = [ordered]@{
  observed_at_utc = (Get-Date).ToUniversalTime().ToString('o')
  repository = $root
  excluded_own_chain = @($own | ForEach-Object { '{0}:{1}' -f $_.ProcessId, $_.Name })
  execution_type_processes_outside_own_chain = $exec
  text_match_only_processes_outside_own_chain = $text
  lock = $lock
  file_sha256 = $files
  execution_slot_idle = (($exec.Count -eq 0) -and ($null -eq $lock))
  authorization = 'NOT_CHECKED'
  note = 'execution_slot_idle only means no competing execution-type process and no run lock. It is never experiment permission: a run additionally needs a Codex-issued acceptance/freeze authorization binding the exact current hashes.'
}
$result | ConvertTo-Json -Depth 6

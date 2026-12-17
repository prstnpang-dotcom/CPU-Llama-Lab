<#
Hidden, detached launcher for an independently authorized frozen study (formal run or E2 memory probe).
Orchestration only: not a bound harness file, never changes study code, and never issues authorization.

Usage (from any directory; paths are relative to the repository root):
  powershell -NoProfile -ExecutionPolicy Bypass -File tools/launch_frozen_study.ps1 -Mode formal `
    -Freeze evidence/freezes/main-v1/freeze.json -ExpectedFreezeSha256 <sha> `
    -Authorization docs/reviews/2026-12-04/main-formal-authorization.json -ExpectedAuthorizationSha256 <sha> `
    -Out results/main-formal-v1 -LogDir evidence/launches/main-formal-v1 [-CooldownAfterState <prior state.json>] [-DryRun]
  Then run tools/check_launch_survival.ps1 -LaunchJson <LogDir>/launch.json in a separate step.

Fail-closed checks before any launch:
- freeze and authorization bytes equal the expected SHA-256 values;
- authorization is PASS, formal_allowed, and binds this freeze's SHA-256;
- the mode matches the study kind;
- the output and log directories are absent (except formal resume, which needs an explicit permit);
- there is no run lock;
- no execution-type process exists outside this launcher's own ancestor chain;
- the optional cross-study cooldown is satisfied.

Helper names deliberately avoid PowerShell aliases. Nothing is retried. A refusal changes nothing; with -DryRun only the plan is printed.
#>
param(
  [Parameter(Mandatory = $true)][ValidateSet('formal', 'memory')][string]$Mode,
  [Parameter(Mandatory = $true)][string]$Freeze,
  [Parameter(Mandatory = $true)][string]$ExpectedFreezeSha256,
  [Parameter(Mandatory = $true)][string]$Authorization,
  [Parameter(Mandatory = $true)][string]$ExpectedAuthorizationSha256,
  [Parameter(Mandatory = $true)][string]$Out,
  [Parameter(Mandatory = $true)][string]$LogDir,
  [string]$CooldownAfterState,
  [int]$CooldownSeconds = 600,
  [string]$ResumePermit,
  [string]$OrphanRecord,
  [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$enc = New-Object System.Text.UTF8Encoding($false)
function Get-FullPath([string]$rel) { if ([IO.Path]::IsPathRooted($rel)) { $rel } else { Join-Path $root $rel } }
function Get-Sha256Hex([string]$rel) { $s = [Security.Cryptography.SHA256]::Create(); try { ($s.ComputeHash([IO.File]::ReadAllBytes((Get-FullPath $rel))) | ForEach-Object { $_.ToString('x2') }) -join '' } finally { $s.Dispose() } }
function ConvertTo-UtcText($d) { if ($d) { ([datetime]$d).ToUniversalTime().ToString('o') } else { $null } }
function Save-JsonUtf8([string]$rel, $obj) { [IO.File]::WriteAllText((Get-FullPath $rel), (($obj | ConvertTo-Json -Depth 8) + "`n"), $enc) }
function Get-UtcNow() { (Get-Date).ToUniversalTime().ToString('o') }
function Read-JsonFile([string]$rel) { [IO.File]::ReadAllText((Get-FullPath $rel)) | ConvertFrom-Json }
function Get-ProcDesc($x) { [ordered]@{ pid = $x.ProcessId; parent_pid = $x.ParentProcessId; name = $x.Name; creation_utc = (ConvertTo-UtcText $x.CreationDate); command_line = $x.CommandLine } }

# ---- identity of the authorized study ----
foreach ($f in @($Freeze, $Authorization)) { if (-not (Test-Path -LiteralPath (Get-FullPath $f) -PathType Leaf)) { throw "missing input: $f" } }
$freezeSha = Get-Sha256Hex $Freeze; $authSha = Get-Sha256Hex $Authorization
if ($freezeSha -ne $ExpectedFreezeSha256.ToLower()) { throw "freeze sha256 $freezeSha differs from expected" }
if ($authSha -ne $ExpectedAuthorizationSha256.ToLower()) { throw "authorization sha256 $authSha differs from expected" }
$fz = Read-JsonFile $Freeze; $au = Read-JsonFile $Authorization
if ($fz.status -ne 'FROZEN') { throw 'freeze is not FROZEN' }
if ($au.status -ne 'PASS' -or $au.formal_allowed -ne $true -or $au.freeze_sha256 -ne $freezeSha) { throw 'authorization is not PASS/formal_allowed for this exact freeze' }
if ($Mode -eq 'memory' -and $fz.study_kind -ne 'mechanism') { throw 'memory mode requires the mechanism freeze' }
if ($Mode -eq 'memory' -and ($ResumePermit -or $OrphanRecord)) { throw 'memory mode has no resume' }
if ($OrphanRecord -and -not $ResumePermit) { throw '-OrphanRecord requires -ResumePermit' }
$outExists = Test-Path -LiteralPath (Get-FullPath $Out)
if ($ResumePermit) {
  if (-not $outExists) { throw 'resume requires an existing output directory' }
  foreach ($f in @($ResumePermit, $OrphanRecord) | Where-Object { $_ }) { if (-not (Test-Path -LiteralPath (Get-FullPath $f) -PathType Leaf)) { throw "missing input: $f" } }
} elseif ($outExists) { throw "output already exists: $Out (no overwrite; resume needs an independent permit)" }
if (Test-Path -LiteralPath (Get-FullPath $LogDir)) { throw "log directory already exists: $LogDir" }
if (Test-Path -LiteralPath (Get-FullPath 'evidence\PILOT_RUNNING.lock')) { throw 'run lock exists; refusing (never removed by this launcher)' }

# ---- competing execution ----
$all = @(Get-CimInstance Win32_Process)
$own = @(); $p = $PID
while ($p -and $own.Count -lt 20) { $w = $all | Where-Object { $_.ProcessId -eq $p }; if (-not $w) { break }; $own += $w; $p = $w.ParentProcessId }
$ownIds = @($own | ForEach-Object { $_.ProcessId })
$rx = '^(python|pythonw|py|benchmark_server|token_server|cpu_llama|batch_trace|allocation_probe|test_.*|cmake|ctest|cl|link|msbuild|ninja)\.exe$'
$tr = 'run_experiments|measure_memory|benchmark_server|persistent_benchmark|CPU-Llama-Lab[\\/](build|scripts|[.]venv)'
$execOutside = @($all | Where-Object { $_.Name -match $rx -and $_.ProcessId -notin $ownIds })
$textOnly = @($all | Where-Object { $_.Name -notmatch $rx -and $_.ProcessId -notin $ownIds -and $_.CommandLine -and $_.CommandLine -match $tr })
$scanAt = Get-UtcNow
if ($execOutside.Count) { throw ('competing execution present: ' + (($execOutside | ForEach-Object { '{0}:{1}' -f $_.ProcessId, $_.Name }) -join ',')) }

# ---- optional cross-study cooldown (no waiting here: refuse and report the remaining seconds) ----
$cooldown = $null
if ($CooldownAfterState) {
  if ($CooldownSeconds -lt 600) { throw 'cross-study cooldown below the registered 600 s' }
  $st = Read-JsonFile $CooldownAfterState
  $anchors = @(); if ($st.last_process_end_utc) { $anchors += [datetimeoffset]::Parse($st.last_process_end_utc) }
  foreach ($x in @($st.attempts)) { if ($x.invalidation -eq 'orphan' -and $x.observed_absent_utc) { $anchors += [datetimeoffset]::Parse($x.observed_absent_utc) } }
  if (-not $anchors.Count) { throw 'previous study state has no recorded process end; cooldown cannot be proven' }
  $anchor = ($anchors | Sort-Object -Descending)[0]; $elapsed = ([datetimeoffset]::UtcNow - $anchor).TotalSeconds
  if ($elapsed -lt $CooldownSeconds) { throw ("cross-study cooldown not satisfied: {0:N1} s elapsed, {1:N1} s remaining" -f $elapsed, ($CooldownSeconds - $elapsed)) }
  $cooldown = [ordered]@{ previous_state = $CooldownAfterState; previous_state_sha256 = (Get-Sha256Hex $CooldownAfterState); anchor_utc = $anchor.UtcDateTime.ToString('o'); checked_utc = $scanAt; elapsed_seconds = $elapsed; required_seconds = $CooldownSeconds; no_execution_type_process_at_check = $true; lock_absent_at_check = $true }
}

# ---- exact command ----
$py = Join-Path $root '.venv\Scripts\python.exe'
if ($Mode -eq 'formal') {
  $argv = @('-X', 'utf8', 'scripts/run_experiments.py', '--phase', 'formal', '--freeze', $Freeze, '--acceptance', $Authorization, '--out', $Out)
  if ($ResumePermit) { $argv += @('--resume', '--resume-permit', $ResumePermit); if ($OrphanRecord) { $argv += @('--orphan-record', $OrphanRecord) } }
} else {
  $argv = @('-X', 'utf8', 'scripts/measure_memory.py', '--freeze', $Freeze, '--authorization', $Authorization, '--out', $Out)
}
$exact = '"' + $py + '" ' + ($argv -join ' ')
$plan = [ordered]@{ mode = $Mode; study_kind = $fz.study_kind; design = $fz.design; expected_rows = $fz.expected_rows; timeout_seconds = $fz.timeout_seconds; freeze = $Freeze; freeze_sha256 = $freezeSha; authorization = $Authorization; authorization_sha256 = $authSha; out = $Out; log_dir = $LogDir; working_directory = $root; exact_command = $exact; process_scan_utc = $scanAt; text_match_only_processes = @($textOnly | ForEach-Object { Get-ProcDesc $_ }); cross_study_cooldown = $cooldown; launcher_sha256 = (Get-Sha256Hex $PSCommandPath) }
if ($DryRun) { [ordered]@{ status = 'DRY_RUN_NOT_LAUNCHED'; plan = $plan } | ConvertTo-Json -Depth 8; exit 0 }

# ---- launch ----
New-Item -ItemType Directory -Path (Get-FullPath $LogDir) | Out-Null
Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path (Get-FullPath $LogDir) 'launch_frozen_study.ps1')
Save-JsonUtf8 (Join-Path $LogDir 'preflight.json') ([ordered]@{ status = 'PREFLIGHT_PASSED'; recorded_at_utc = (Get-UtcNow); plan = $plan; excluded_own_chain = @($own | ForEach-Object { '{0}:{1}' -f $_.ProcessId, $_.Name }) })
if ($cooldown) { Save-JsonUtf8 (Join-Path $LogDir 'inter-study-cooldown.json') $cooldown }
$stdout = Join-Path (Get-FullPath $LogDir) 'stdout.txt'; $stderr = Join-Path (Get-FullPath $LogDir) 'stderr.txt'
$requested = Get-UtcNow
$proc = Start-Process -FilePath $py -ArgumentList $argv -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
$returned = Get-UtcNow
Start-Sleep -Milliseconds 500
$lw = Get-CimInstance Win32_Process -Filter "ProcessId=$($proc.Id)"; $self = Get-CimInstance Win32_Process -Filter "ProcessId=$PID"
Save-JsonUtf8 (Join-Path $LogDir 'launch.json') ([ordered]@{
  status = 'LAUNCHED_PENDING_SURVIVAL_CHECK'; launch_requested_utc = $requested; start_process_returned_utc = $returned
  executable = $py; argv = $argv; exact_command = $exact; plan = $plan
  stdout = (Join-Path $LogDir 'stdout.txt'); stderr = (Join-Path $LogDir 'stderr.txt')
  launcher = [ordered]@{ pid = $proc.Id; has_exited_at_record = $proc.HasExited; creation_utc = (ConvertTo-UtcText $lw.CreationDate); parent_pid = $lw.ParentProcessId; command_line = $lw.CommandLine }
  launching_powershell = [ordered]@{ pid = $PID; creation_utc = (ConvertTo-UtcText $self.CreationDate); parent_pid = $self.ParentProcessId; command_line = $self.CommandLine }
  note = 'venv python.exe is a redirector; the runner interpreter is its child and writes its pid/creation into the JSON lock. Run tools/check_launch_survival.ps1 separately.'
})
"launched pid=$($proc.Id) at $requested; next: powershell -NoProfile -ExecutionPolicy Bypass -File tools/check_launch_survival.ps1 -LaunchJson $LogDir/launch.json"

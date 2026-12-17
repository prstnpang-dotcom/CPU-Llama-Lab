<#
Keep-awake orchestration wrapper for one frozen-study launch (orchestration only; the frozen runner and
tools/launch_frozen_study.ps1 are invoked unchanged).

This PowerShell process holds SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED) on its own script thread. It
invokes tools/launch_frozen_study.ps1 as a child process, so it sits in the launcher's ancestor chain, which the
launcher exempts from its competing-execution scan. It reads the resulting launch.json and identifies the actual
runner: its pid and creation time must match the run lock, and its parent must be the launcher process.

It keeps the request while that exact runner lives. It releases in finally when any of these happens:
- the runner exits;
- the stop file appears;
- the finite expiry is reached (1..43200 s; at most 12 h);
- an error occurs.

It never touches the runner or the lock. It never requests ES_DISPLAY_REQUIRED and changes no power settings.
LIMITATION: this cannot block explicit sleep requested by a user (Start menu, power button, lid) or by an application
(the 2026-12-05 sleep was logged as "Application API").

Modes:
- run: launch, identify the runner, hold while it lives.
- dryrun: hold, invoke the launcher with -DryRun using the real parameters (creates nothing), release.
- selftest: no benchmark; acquire, hold briefly or until the stop file or expiry, release.
- LauncherMode selects formal (default) or memory in the unchanged launcher. Memory does not support resume.

-Detach starts this script as a hidden detached process (file logs) and returns once the outcome is known.

Cross-study cooling: -CooldownAfterState <previous study state.json> [-CooldownSeconds >= 600] is validated before acquire
and passed unchanged to the original launcher, which enforces the cooling and refuses (no wait) if it is not yet satisfied.

Evidence in -LogDir (must not exist): identity.json, events.jsonl, held.json (only if the native call succeeded),
runner-identity.json (run mode), launcher-stdout.txt (dryrun), release.json (always, with its status). HELD and
RELEASED are written only when the native call reports success.

Exit codes:
- 0: ok;
- 2: refused before acquire;
- 3: acquire failed or native API unavailable;
- 4: error, launch failed or dry run failed (request released);
- 5: release call failed (the request ends when this process exits).
#>
param(
  [Parameter(Mandatory = $true)][ValidateSet('run', 'dryrun', 'selftest')][string]$Mode,
  [ValidateSet('formal', 'memory')][string]$LauncherMode = 'formal',
  [Parameter(Mandatory = $true)][string]$LogDir,
  [Parameter(Mandatory = $true)][int]$MaxSeconds,
  [string]$StopFile,
  [int]$PollSeconds = 10,
  [string]$Freeze, [string]$ExpectedFreezeSha256,
  [string]$Authorization, [string]$ExpectedAuthorizationSha256,
  [string]$Out, [string]$LauncherLogDir,
  [string]$ResumePermit, [string]$ExpectedResumePermitSha256,
  [string]$CooldownAfterState, [int]$CooldownSeconds = 600,
  [int]$SelfTestHoldSeconds = 3,
  [switch]$SelfTestFailAcquire,
  [switch]$Detach,
  [int]$DetachReadySeconds = 180
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$enc = New-Object System.Text.UTF8Encoding($false)
function Get-FullPath([string]$rel) { if ([IO.Path]::IsPathRooted($rel)) { $rel } else { Join-Path $root $rel } }
function Get-Sha256Hex([string]$rel) { $s = [Security.Cryptography.SHA256]::Create(); try { ($s.ComputeHash([IO.File]::ReadAllBytes((Get-FullPath $rel))) | ForEach-Object { $_.ToString('x2') }) -join '' } finally { $s.Dispose() } }
function Get-UtcNow() { (Get-Date).ToUniversalTime().ToString('o') }
function Save-JsonUtf8([string]$name, $obj) { [IO.File]::WriteAllText((Join-Path $script:logFull $name), (($obj | ConvertTo-Json -Depth 8) + "`n"), $enc) }
function Add-EventLine([string]$kind, $fields) { $o = [ordered]@{ utc = (Get-UtcNow); event = $kind }; if ($fields) { foreach ($k in $fields.Keys) { $o[$k] = $fields[$k] } }; [IO.File]::AppendAllText((Join-Path $script:logFull 'events.jsonl'), (($o | ConvertTo-Json -Compress -Depth 6) + "`n"), $enc) }
function Get-ProcessStartUtc([int]$id) { try { (Get-Process -Id $id -ErrorAction Stop).StartTime.ToUniversalTime() } catch { $null } }

# ---- detached start: relaunch this script hidden with file logs, report the observed outcome ----
if ($Detach) {
  $full = Get-FullPath $LogDir; $outer = $full + '-detach'
  if ((Test-Path -LiteralPath $full) -or (Test-Path -LiteralPath $outer)) { throw 'log directory already exists' }
  New-Item -ItemType Directory -Path $outer | Out-Null
  $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath)
  foreach ($k in $PSBoundParameters.Keys) { if ($k -in 'Detach', 'DetachReadySeconds') { continue }; $v = $PSBoundParameters[$k]; if ($v -is [System.Management.Automation.SwitchParameter]) { if ($v.IsPresent) { $argList += "-$k" } } else { $argList += @("-$k", "$v") } }
  $requested = Get-UtcNow
  $p = Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -ArgumentList $argList -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $outer 'stdout.txt') -RedirectStandardError (Join-Path $outer 'stderr.txt') -PassThru
  $deadline = (Get-Date).AddSeconds($DetachReadySeconds); $observed = 'NOT_CONFIRMED'
  while ((Get-Date) -lt $deadline) {
    if (Test-Path -LiteralPath (Join-Path $full 'release.json')) { $observed = 'TERMINAL:' + ([IO.File]::ReadAllText((Join-Path $full 'release.json')) | ConvertFrom-Json).status; break }
    if ($Mode -eq 'run' -and (Test-Path -LiteralPath (Join-Path $full 'runner-identity.json'))) { $observed = 'HELD_RUNNER_IDENTIFIED'; break }
    if ($Mode -ne 'run' -and (Test-Path -LiteralPath (Join-Path $full 'held.json'))) { $observed = 'HELD'; if ($Mode -eq 'selftest') { break } }
    if ($p.HasExited) { Start-Sleep -Milliseconds 500; if (Test-Path -LiteralPath (Join-Path $full 'release.json')) { continue }; $observed = 'WRAPPER_EXITED_WITHOUT_RECORD'; break }
    Start-Sleep -Milliseconds 500
  }
  $record = [ordered]@{ requested_utc = $requested; wrapper_pid = $p.Id; wrapper_creation_utc = $(if ($t = Get-ProcessStartUtc $p.Id) { $t.ToString('o') } else { $null }); argv = $argList; observed = $observed; log_dir = $LogDir }
  [IO.File]::WriteAllText((Join-Path $outer 'detach.json'), (($record | ConvertTo-Json -Depth 5) + "`n"), $enc)
  $record | ConvertTo-Json -Depth 5
  if ($observed -in 'HELD_RUNNER_IDENTIFIED', 'HELD', 'TERMINAL:RELEASED') { exit 0 } else { exit 1 }
}

# ---- foreground wrapper ----
$script:logFull = Get-FullPath $LogDir
if (Test-Path -LiteralPath $script:logFull) { [Console]::Error.WriteLine('log directory already exists; refusing'); exit 2 }
New-Item -ItemType Directory -Path $script:logFull | Out-Null
$me = Get-Process -Id $PID
Save-JsonUtf8 'identity.json' ([ordered]@{ pid = $PID; process_creation_utc = $me.StartTime.ToUniversalTime().ToString('o'); mode = $Mode; script = $PSCommandPath; script_sha256 = (Get-Sha256Hex $PSCommandPath); bound_parameters = $PSBoundParameters; requested_flags = 'ES_CONTINUOUS|ES_SYSTEM_REQUIRED'; display_required = $false; power_settings_changed = $false; limitation = 'Cannot block explicit user or application sleep requests.' })
function Stop-Refused([string]$reason) { Add-EventLine 'refused' @{ reason = $reason }; Save-JsonUtf8 'release.json' ([ordered]@{ status = 'REFUSED_NOT_ACQUIRED'; reason = $reason; utc = (Get-UtcNow) }); [Console]::Error.WriteLine($reason); exit 2 }

# validation before any acquire
if ($LauncherMode -eq 'memory' -and ($ResumePermit -or $ExpectedResumePermitSha256)) { Stop-Refused 'memory mode has no resume' }
if ($MaxSeconds -lt 1 -or $MaxSeconds -gt 43200) { Stop-Refused 'MaxSeconds must be within 1..43200' }
if ($PollSeconds -lt 1 -or $PollSeconds -gt 60) { Stop-Refused 'PollSeconds must be within 1..60' }
if ($StopFile -and (Test-Path -LiteralPath (Get-FullPath $StopFile))) { Stop-Refused 'stop file already exists before acquire' }
if ($Mode -eq 'selftest') {
  if ($SelfTestHoldSeconds -lt 1 -or $SelfTestHoldSeconds -gt 120) { Stop-Refused 'SelfTestHoldSeconds must be within 1..120' }
  if ($CooldownAfterState -or $PSBoundParameters.ContainsKey('CooldownSeconds')) { Stop-Refused 'cooldown parameters apply only to run/dryrun' }
} else {
  foreach ($pair in @(@('Freeze', $Freeze), @('ExpectedFreezeSha256', $ExpectedFreezeSha256), @('Authorization', $Authorization), @('ExpectedAuthorizationSha256', $ExpectedAuthorizationSha256), @('Out', $Out), @('LauncherLogDir', $LauncherLogDir))) { if (-not $pair[1]) { Stop-Refused ('missing parameter ' + $pair[0]) } }
  if ($ResumePermit -and -not $ExpectedResumePermitSha256) { Stop-Refused 'ResumePermit requires ExpectedResumePermitSha256' }
  if ($CooldownAfterState) {
    if (-not (Test-Path -LiteralPath (Get-FullPath $CooldownAfterState) -PathType Leaf)) { Stop-Refused 'CooldownAfterState file missing' }
    if ($CooldownSeconds -lt 600 -or $CooldownSeconds -gt 86400) { Stop-Refused 'CooldownSeconds must be within 600..86400' }
  } elseif ($PSBoundParameters.ContainsKey('CooldownSeconds')) { Stop-Refused 'CooldownSeconds requires CooldownAfterState' }
  $checks = @(@($Freeze, $ExpectedFreezeSha256), @($Authorization, $ExpectedAuthorizationSha256)); if ($ResumePermit) { $checks += , @($ResumePermit, $ExpectedResumePermitSha256) }
  foreach ($c in $checks) {
    if ($c[1] -notmatch '^[0-9a-fA-F]{64}$') { Stop-Refused ('expected sha256 is not 64 hex characters for ' + $c[0]) }
    if (-not (Test-Path -LiteralPath (Get-FullPath $c[0]) -PathType Leaf)) { Stop-Refused ('missing input ' + $c[0]) }
    $actual = Get-Sha256Hex $c[0]; if ($actual -ne $c[1].ToLower()) { Stop-Refused ("sha256 mismatch for {0}: {1}" -f $c[0], $actual) }
  }
  if (Test-Path -LiteralPath (Get-FullPath $LauncherLogDir)) { Stop-Refused 'launcher log directory already exists' }
}

# native API
try {
  Add-Type -Namespace CpuLabKeepAwake -Name Native -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError = true)] public static extern uint SetThreadExecutionState(uint esFlags);
[DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
[DllImport("powrprof.dll")] public static extern int CallNtPowerInformation(int informationLevel, System.IntPtr inputBuffer, uint inputBufferLength, out uint outputBuffer, uint outputBufferLength);
'@
} catch { Add-EventLine 'native_unavailable' @{ error = $_.Exception.Message }; Save-JsonUtf8 'release.json' ([ordered]@{ status = 'NATIVE_UNAVAILABLE_NOT_ACQUIRED'; error = $_.Exception.Message; utc = (Get-UtcNow) }); exit 3 }
function Get-SystemState { try { $v = [uint32]0; $s = [CpuLabKeepAwake.Native]::CallNtPowerInformation(16, [IntPtr]::Zero, 0, [ref]$v, 4); if ($s -eq 0) { [ordered]@{ ntstatus = 0; flags_hex = ('0x{0:X}' -f $v); system_required_bit = [bool]($v -band 1); display_required_bit = [bool]($v -band 2) } } else { [ordered]@{ ntstatus = $s } } } catch { [ordered]@{ error = $_.Exception.Message } } }

$ES_HOLD = [uint32]2147483649   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
$ES_CLEAR = [uint32]2147483648  # ES_CONTINUOUS
$before = Get-SystemState
$acquireThread = [CpuLabKeepAwake.Native]::GetCurrentThreadId()
if ($SelfTestFailAcquire) { $previous = [uint32]0; $lastError = 0 } else { $previous = [CpuLabKeepAwake.Native]::SetThreadExecutionState($ES_HOLD); $lastError = [Runtime.InteropServices.Marshal]::GetLastWin32Error() }
if ($previous -eq 0) {
  Add-EventLine 'acquire_failed' @{ last_error = $lastError; self_test = [bool]$SelfTestFailAcquire }
  Save-JsonUtf8 'release.json' ([ordered]@{ status = 'ACQUIRE_FAILED'; last_error = $lastError; self_test = [bool]$SelfTestFailAcquire; utc = (Get-UtcNow) }); exit 3
}
$acquired = Get-UtcNow; $clock = [Diagnostics.Stopwatch]::StartNew()
Save-JsonUtf8 'held.json' ([ordered]@{ status = 'HELD'; acquired_utc = $acquired; pid = $PID; thread_id = $acquireThread; previous_thread_state_hex = ('0x{0:X}' -f $previous); system_state_before = $before; system_state_after_acquire = (Get-SystemState); max_seconds = $MaxSeconds; stop_file = $StopFile })
Add-EventLine 'acquired' @{ thread_id = $acquireThread }
$reason = 'error'; $detail = $null; $exitCode = 4
try {
  if ($Mode -eq 'selftest') {
    while ($true) {
      if ($StopFile -and (Test-Path -LiteralPath (Get-FullPath $StopFile))) { $reason = 'stop_file'; $exitCode = 0; break }
      if ($clock.Elapsed.TotalSeconds -ge $MaxSeconds) { $reason = 'safety_expiry'; $exitCode = 0; break }
      if ($clock.Elapsed.TotalSeconds -ge $SelfTestHoldSeconds) { $reason = 'selftest_hold_complete'; $exitCode = 0; break }
      Start-Sleep -Milliseconds 250
    }
  } else {
    $launcherArgs = @('-Mode', $LauncherMode, '-Freeze', $Freeze, '-ExpectedFreezeSha256', $ExpectedFreezeSha256, '-Authorization', $Authorization, '-ExpectedAuthorizationSha256', $ExpectedAuthorizationSha256, '-Out', $Out, '-LogDir', $LauncherLogDir)
    if ($ResumePermit) { $launcherArgs += @('-ResumePermit', $ResumePermit) }
    if ($CooldownAfterState) { $launcherArgs += @('-CooldownAfterState', $CooldownAfterState, '-CooldownSeconds', "$CooldownSeconds") }
    if ($Mode -eq 'dryrun') { $launcherArgs += '-DryRun' }
    $psi = New-Object Diagnostics.ProcessStartInfo
    $psi.FileName = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $psi.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + (Join-Path $root 'tools\launch_frozen_study.ps1') + '" ' + (($launcherArgs | ForEach-Object { '"' + $_ + '"' }) -join ' ')
    $psi.WorkingDirectory = $root; $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    # dry run creates no grandchild, so its output can be captured; a real launch inherits this process's file handles instead of pipes
    if ($Mode -eq 'dryrun') { $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true }
    Add-EventLine 'launcher_start' @{ arguments = $psi.Arguments }
    $launcher = [Diagnostics.Process]::Start($psi)
    if ($Mode -eq 'dryrun') { $stdoutText = $launcher.StandardOutput.ReadToEnd(); $stderrText = $launcher.StandardError.ReadToEnd() }
    if (-not $launcher.WaitForExit(300000)) { throw 'launcher did not exit within 300 s' }
    Add-EventLine 'launcher_exit' @{ exit_code = $launcher.ExitCode }
    if ($Mode -eq 'dryrun') {
      [IO.File]::WriteAllText((Join-Path $script:logFull 'launcher-stdout.txt'), $stdoutText, $enc); [IO.File]::WriteAllText((Join-Path $script:logFull 'launcher-stderr.txt'), $stderrText, $enc)
      $plan = $null; try { $plan = $stdoutText | ConvertFrom-Json } catch { }
      if ($launcher.ExitCode -eq 0 -and $plan -and $plan.status -eq 'DRY_RUN_NOT_LAUNCHED' -and -not (Test-Path -LiteralPath (Get-FullPath $LauncherLogDir))) { $reason = 'dryrun_complete'; $exitCode = 0; $detail = $plan.plan.exact_command } else { $reason = 'dryrun_failed'; $exitCode = 4; $detail = "launcher exit $($launcher.ExitCode)" }
    } else {
      if ($launcher.ExitCode -ne 0) { $reason = 'launch_failed'; $detail = "launcher exit $($launcher.ExitCode)"; throw $detail }
      $launch = [IO.File]::ReadAllText((Join-Path (Get-FullPath $LauncherLogDir) 'launch.json')) | ConvertFrom-Json
      $launcherPid = [int]$launch.launcher.pid; $launcherStart = Get-ProcessStartUtc $launcherPid
      $watchPid = $null; $watchStart = $null; $how = $null; $lockPath = Join-Path $root 'evidence\PILOT_RUNNING.lock'; $idDeadline = (Get-Date).AddSeconds(120)
      while ((Get-Date) -lt $idDeadline -and -not $watchPid) {
        if (Test-Path -LiteralPath $lockPath) {
          try { $lock = [IO.File]::ReadAllText($lockPath) | ConvertFrom-Json } catch { $lock = $null }
          if ($lock -and $lock.pid) {
            $cim = Get-CimInstance Win32_Process -Filter "ProcessId=$([int]$lock.pid)"
            if ($cim -and $cim.ParentProcessId -eq $launcherPid -and (([datetime]$cim.CreationDate).ToUniversalTime() - [datetimeoffset]::Parse($lock.process_creation_utc).UtcDateTime).Duration().TotalSeconds -lt 1) { $watchPid = [int]$lock.pid; $watchStart = ([datetime]$cim.CreationDate).ToUniversalTime(); $how = 'lock pid+creation matched, parent is launcher' }
          }
        }
        if (-not $watchPid) { Start-Sleep -Seconds 1 }
      }
      if (-not $watchPid) { if (-not $launcherStart) { throw 'runner not identified and launcher not running' }; $watchPid = $launcherPid; $watchStart = $launcherStart; $how = 'RUNNER_NOT_IDENTIFIED_WATCHING_LAUNCHER_REDIRECTOR' }
      Save-JsonUtf8 'runner-identity.json' ([ordered]@{ status = 'HELD'; identified_utc = (Get-UtcNow); watched_pid = $watchPid; watched_creation_utc = $watchStart.ToString('o'); method = $how; launcher_pid = $launcherPid; launch_json = (Join-Path $LauncherLogDir 'launch.json'); exact_command = $launch.exact_command })
      Add-EventLine 'watching' @{ pid = $watchPid; method = $how }
      $lastBeat = $clock.Elapsed.TotalSeconds
      while ($true) {
        $start = Get-ProcessStartUtc $watchPid
        if (-not $start -or ($start - $watchStart).Duration().TotalSeconds -ge 1) { $reason = 'runner_exited'; $exitCode = 0; break }
        if ($StopFile -and (Test-Path -LiteralPath (Get-FullPath $StopFile))) { $reason = 'stop_file_runner_still_alive'; $exitCode = 0; break }
        if ($clock.Elapsed.TotalSeconds -ge $MaxSeconds) { $reason = 'safety_expiry_runner_still_alive'; $exitCode = 0; break }
        if ($clock.Elapsed.TotalSeconds - $lastBeat -ge 1800) { Add-EventLine 'heartbeat' @{ watched_pid = $watchPid; elapsed_seconds = [int]$clock.Elapsed.TotalSeconds }; $lastBeat = $clock.Elapsed.TotalSeconds }
        Start-Sleep -Seconds $PollSeconds
      }
    }
  }
} catch {
  if ($reason -eq 'error' -or -not $detail) { $detail = $_.Exception.Message }
  if ($reason -notin 'launch_failed') { $reason = 'error' }
  $exitCode = 4
} finally {
  $releaseThread = [CpuLabKeepAwake.Native]::GetCurrentThreadId()
  $r = [CpuLabKeepAwake.Native]::SetThreadExecutionState($ES_CLEAR); $releaseError = [Runtime.InteropServices.Marshal]::GetLastWin32Error()
  $status = if ($r -eq 0) { 'RELEASE_CALL_FAILED' } elseif ($releaseThread -ne $acquireThread) { 'RELEASE_ON_DIFFERENT_THREAD' } else { 'RELEASED' }
  if ($status -ne 'RELEASED') { $exitCode = 5 }
  Save-JsonUtf8 'release.json' ([ordered]@{ status = $status; reason = $reason; detail = $detail; acquired_utc = $acquired; released_utc = (Get-UtcNow); held_seconds = [math]::Round($clock.Elapsed.TotalSeconds, 3); acquire_thread_id = $acquireThread; release_thread_id = $releaseThread; clear_call_returned_hex = ('0x{0:X}' -f $r); last_error = $releaseError; system_state_after_release = (Get-SystemState); note = $(if ($status -ne 'RELEASED') { 'Native release not confirmed on the acquiring thread; the request ends when this wrapper process exits.' } else { $null }) })
  Add-EventLine 'released' @{ status = $status; reason = $reason }
}
exit $exitCode

$ErrorActionPreference = 'Stop'
$root = 'D:\AI-Projects\CPU-Llama-Lab'
Set-Location $root
$enc = New-Object System.Text.UTF8Encoding($false)
function Get-Sha256Hex([string]$rel) { $s = [Security.Cryptography.SHA256]::Create(); try { ($s.ComputeHash([IO.File]::ReadAllBytes((Join-Path $root $rel))) | ForEach-Object { $_.ToString('x2') }) -join '' } finally { $s.Dispose() } }
function ConvertTo-UtcText($d) { if ($d) { ([datetime]$d).ToUniversalTime().ToString('o') } else { $null } }
function Save-JsonUtf8([string]$rel, $obj) { [IO.File]::WriteAllText((Join-Path $root $rel), (($obj | ConvertTo-Json -Depth 8) + "`n"), $enc) }
function Get-UtcNow() { (Get-Date).ToUniversalTime().ToString('o') }
function Get-ProcDesc($x) { [ordered]@{ pid = $x.ProcessId; parent_pid = $x.ParentProcessId; name = $x.Name; creation_utc = (ConvertTo-UtcText $x.CreationDate); command_line = $x.CommandLine } }

$log = 'evidence\launches\mechanism-pilot-v2'
$logPosix = 'evidence/launches/mechanism-pilot-v2'
if (Test-Path -LiteralPath (Join-Path $root $log)) { throw 'log directory already exists; refusing' }
New-Item -ItemType Directory -Path (Join-Path $root $log) | Out-Null
Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $root "$log\launch-mech-v2.ps1")

$accRel = 'docs/reviews/2026-12-04/mechanism-pilot-v2-acceptance.json'
$expected = [ordered]@{
  'docs/reviews/2026-12-04/mechanism-pilot-v2-acceptance.json' = 'df14c90a2da251bd3a36334dba17bc678e998542ce14ff9e607bd9cd730a8cd4'
  'docs/reviews/2026-12-04/operational-v1.3-acceptance.json' = '3851e4d9a963982af04e990e28351255979a41eb3c979fe9f1a6c78c69b082ef'
  'evidence/schedules/mechanism-pilot-v1/schedule.jsonl' = 'e40ebf4c14931e0daf53a2f14d24751eec231f61c512a7601e69a76ca30d2bd5'
  'build/kernel-v2/Release/benchmark_server.exe' = '0debf506d5a509b38092472b8dda39b04b3797f3c8effeef9ec36379d2c784e7'
  'build/kernel-v2/build-manifest.json' = '099f61fc5dce92e4e6459a834bb7d982a6e15244677894dccc1759654407ee6c'
  'scripts/run_experiments.py' = '6c38176e03dbee1ec413db815f65e4b8eca9f778c46ba6461e33d693f630674f'
  'scripts/persistent_benchmark.py' = 'eff9eed52315f97b4ca107f6dbfc2fbfe4ee264c2f5efa8215e0a615a7ad0880'
  'scripts/run_policy.py' = 'f04271deb3ad7edf1215001b6ae347dad3a969a5538b322bc9cd276d1e758cc8'
  'scripts/session_validation.py' = '7fcdc49d7c45cc06c71cb0da582e76ec8354ee12358132e35662b230261d3f56'
  'docs/operational-amendment-v1.3.md' = '10ddd0995e332972cc506237e23274a9c1a7e8071901bf84c543abddd6f467c0'
  'scripts/analyze.py' = '21e4c537fdfade0b4847a8d006b88eada8f5477efd4075f729e52d0f6ec3584b'
  'docs/development-selection-v1.2.md' = 'f1e708aa27048b628826891f988863a8b01131c8c5a17f6c4e39045661ebb7fe'
  'data/manifests/wikitext-v1/manifest.json' = '3c0248f2db455fdd88646cff29f2f87873644e3cdb9b5da444b022b3b49593dc'
  'results/mechanism-pilot-v1/mechanism-pilot-session-attempt-1/report.json' = '822c530f153a43b751c8d4e8d7ce710be62cc8f1f3d583c2e6d0830630d03105'
}
$hashChecks = @(foreach ($k in $expected.Keys) { $a = Get-Sha256Hex $k; [ordered]@{ path = $k; expected = $expected[$k]; actual = $a; match = ($a -eq $expected[$k]) } })
$lockExists = Test-Path -LiteralPath (Join-Path $root 'evidence\PILOT_RUNNING.lock')
$outExists = Test-Path -LiteralPath (Join-Path $root 'results\mechanism-pilot-v2')

$obs = Get-UtcNow
$all = @(Get-CimInstance Win32_Process)
$own = @(); $p = $PID
while ($p -and $own.Count -lt 20) { $w = $all | Where-Object { $_.ProcessId -eq $p }; if (-not $w) { break }; $own += $w; $p = $w.ParentProcessId }
$ownIds = @($own | ForEach-Object { $_.ProcessId })
$rx = '^(python|pythonw|py|benchmark_server|token_server|cpu_llama|batch_trace|allocation_probe|test_.*|cmake|ctest|cl|link|msbuild|ninja)\.exe$'
$tr = 'run_experiments|benchmark_server|persistent_benchmark|CPU-Llama-Lab[\\/](build|scripts|[.]venv)'
$execOutside = @($all | Where-Object { $_.Name -match $rx -and $_.ProcessId -notin $ownIds })
$textOnly = @($all | Where-Object { $_.Name -notmatch $rx -and $_.ProcessId -notin $ownIds -and $_.CommandLine -and $_.CommandLine -match $tr })
$scan = [ordered]@{
  observed_at_utc = $obs
  excluded_own_chain = @($own | ForEach-Object { [ordered]@{ pid = $_.ProcessId; parent_pid = $_.ParentProcessId; name = $_.Name } })
  execution_type_processes_outside_own_chain = @($execOutside | ForEach-Object { Get-ProcDesc $_ })
  text_match_only_processes_outside_own_chain = @($textOnly | ForEach-Object { Get-ProcDesc $_ })
  execution_type_pattern = $rx
  command_line_pattern = $tr
  rule = 'Abort if any execution-type process exists outside this script''s own ancestor chain; text-only matches recorded for review.'
}
Save-JsonUtf8 "$log\preflight.json" ([ordered]@{ status = 'PREFLIGHT_RECORDED'; recorded_at_utc = (Get-UtcNow); hash_checks = $hashChecks; lock_exists = $lockExists; output_exists = $outExists; process_scan = $scan; acceptance_scope_replay = 'run_policy.check_pilot_acceptance replayed read-only against live files before this launcher: PASS (timeout 1200, 8 rows)' })

if (@($hashChecks | Where-Object { -not $_.match }).Count) { throw 'hash mismatch; aborted before launch' }
if ($lockExists) { throw 'run lock exists; aborted before launch' }
if ($outExists) { throw 'results/mechanism-pilot-v2 already exists; aborted before launch' }
if ($execOutside.Count) { throw 'competing execution present; aborted before launch' }

$py = Join-Path $root '.venv\Scripts\python.exe'
$argv = @('-X', 'utf8', 'scripts/run_experiments.py', '--stage', 'mechanism-pilot', '--schedule', 'evidence/schedules/mechanism-pilot-v1/schedule.jsonl', '--acceptance', $accRel, '--tile', '32', '--out', 'results/mechanism-pilot-v2')
$stdout = Join-Path $root "$log\stdout.txt"
$stderr = Join-Path $root "$log\stderr.txt"
$requested = Get-UtcNow
$proc = Start-Process -FilePath $py -ArgumentList $argv -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
$returned = Get-UtcNow
Start-Sleep -Milliseconds 500
$lw = Get-CimInstance Win32_Process -Filter "ProcessId=$($proc.Id)"
$self = Get-CimInstance Win32_Process -Filter "ProcessId=$PID"
Save-JsonUtf8 "$log\launch.json" ([ordered]@{
  status = 'LAUNCHED_PENDING_SURVIVAL_CHECK'
  stage = 'mechanism-pilot v2 (development; formal not authorized); harness v1.3; timeout 1200 s from acceptance'
  launch_requested_utc = $requested
  start_process_returned_utc = $returned
  working_directory = $root
  executable = $py
  argv = $argv
  exact_command = ('"' + $py + '" ' + ($argv -join ' '))
  start_process = 'Start-Process -FilePath <executable> -ArgumentList <argv> -WorkingDirectory <working_directory> -WindowStyle Hidden -RedirectStandardOutput <stdout> -RedirectStandardError <stderr> -PassThru'
  stdout = "$logPosix/stdout.txt"
  stderr = "$logPosix/stderr.txt"
  launcher = [ordered]@{ pid = $proc.Id; has_exited_at_record = $proc.HasExited; creation_utc = (ConvertTo-UtcText $lw.CreationDate); parent_pid = $lw.ParentProcessId; command_line = $lw.CommandLine; name = $lw.Name }
  launching_powershell = [ordered]@{ pid = $PID; creation_utc = (ConvertTo-UtcText $self.CreationDate); parent_pid = $self.ParentProcessId; command_line = $self.CommandLine }
  acceptance = $accRel
  acceptance_sha256 = $expected[$accRel]
  preflight = "$logPosix/preflight.json"
  process_identity_note = '.venv\Scripts\python.exe is a venv redirector; the runner interpreter is its child and writes its own pid into the JSON lock evidence/PILOT_RUNNING.lock. Interpreter and benchmark_server PIDs are recorded by the separate survival check.'
  required_scope = 'complete single fresh session: 8 warmups and 8 measurements (A/B00, L32/128, O32, two development articles, tile32); no resume, no stitching, no retry'
})
"launcher_pid=$($proc.Id) exited=$($proc.HasExited) requested=$requested"

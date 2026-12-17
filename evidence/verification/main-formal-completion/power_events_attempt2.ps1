param([Parameter(Mandatory = $true)][string]$OutFile)
# Read-only System-log power-event export over exact session report bounds (same method as the sessions 1-2 review).
$ErrorActionPreference = 'Stop'
$root = 'D:\AI-Projects\CPU-Llama-Lab'; Set-Location $root
$enc = New-Object System.Text.UTF8Encoding($false)
if (Test-Path -LiteralPath $OutFile) { throw 'output exists' }
$providers = @('Microsoft-Windows-Kernel-Power', 'Microsoft-Windows-Power-Troubleshooter', 'Microsoft-Windows-Kernel-General', 'Microsoft-Windows-Kernel-Boot', 'EventLog')
$r2 = [IO.File]::ReadAllText((Join-Path $root 'results\main-formal-v1\session-3-attempt-2\report.json')) | ConvertFrom-Json
$windows = @(
  [ordered]@{ name = 'session-3-attempt-2'; role = 'runner-accepted session under review'; start_utc = $r2.session_start_utc; end_utc = $r2.session_end_utc },
  [ordered]@{ name = 'positive-control-session-3-attempt-1'; role = 'known sleep inside window; proves the query method finds such events'; start_utc = '2026-12-05T04:13:39.422292+00:00'; end_utc = '2026-12-05T11:44:20.287536+00:00' }
)
$oldest = $null; $oldestError = $null
try { $oldest = (Get-WinEvent -LogName System -MaxEvents 1 -Oldest).TimeCreated.ToUniversalTime().ToString('o') } catch { $oldestError = $_.Exception.Message }
$results = foreach ($w in $windows) {
  $start = [datetimeoffset]::Parse($w.start_utc); $end = [datetimeoffset]::Parse($w.end_utc)
  $filter = @{ LogName = 'System'; ProviderName = $providers; StartTime = $start.LocalDateTime; EndTime = $end.LocalDateTime }
  $status = $null; $events = @(); $err = $null
  try {
    $events = @(Get-WinEvent -FilterHashtable $filter -ErrorAction Stop | ForEach-Object { [ordered]@{ time_utc = $_.TimeCreated.ToUniversalTime().ToString('o'); provider = $_.ProviderName; id = $_.Id; level = $_.LevelDisplayName; message = $_.Message } })
    $status = 'QUERY_SUCCEEDED'
  } catch {
    if ($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*') { $status = 'QUERY_SUCCEEDED'; $events = @() } else { $status = 'QUERY_FAILED'; $err = [ordered]@{ message = $_.Exception.Message; fully_qualified_error_id = $_.FullyQualifiedErrorId } }
  }
  $power = @($events | Where-Object { $_.provider -in 'Microsoft-Windows-Kernel-Power', 'Microsoft-Windows-Power-Troubleshooter', 'Microsoft-Windows-Kernel-Boot' -or ($_.provider -eq 'EventLog' -and $_.id -in 6005, 6006, 6008) -or ($_.provider -eq 'Microsoft-Windows-Kernel-General' -and $_.id -in 12, 13) })
  $timeChanges = @($events | Where-Object { $_.provider -eq 'Microsoft-Windows-Kernel-General' -and $_.id -eq 1 })
  $covered = $false; if ($oldest) { $covered = ([datetimeoffset]::Parse($oldest) -le $start) }
  [ordered]@{
    window = $w.name; role = $w.role; start_utc = $w.start_utc; end_utc = $w.end_utc
    query = [ordered]@{ log = 'System'; providers = $providers; start_local = $start.LocalDateTime.ToString('o'); end_local = $end.LocalDateTime.ToString('o') }
    query_status = $status; query_error = $err; log_covers_window_start = $covered
    event_count = $events.Count; power_boot_event_count = $power.Count; time_change_event_count = $timeChanges.Count
    absence_of_power_boot_events_established = ($status -eq 'QUERY_SUCCEEDED' -and $covered -and $power.Count -eq 0)
    events = $events
  }
}
$doc = [ordered]@{
  schema = 'power-event-review-v1'; generated_utc = (Get-Date).ToUniversalTime().ToString('o'); generated_by = 'claude-opus-5-5 (sole executor); evidence for Codex review, not an acceptance'
  system_log_oldest_event_utc = $oldest; system_log_oldest_error = $oldestError
  power_boot_events_counted = 'any Kernel-Power, Power-Troubleshooter or Kernel-Boot event; EventLog 6005/6006/6008; Kernel-General 12/13. Kernel-General 1 counted separately as system-time changes.'
  rule = 'Absence is claimed only if the query succeeded and the System log covers the window start.'
  windows = @($results)
}
[IO.File]::WriteAllText($OutFile, (($doc | ConvertTo-Json -Depth 7) + "`n"), $enc)
$results | ForEach-Object { '{0}: status={1} covered={2} events={3} power_boot={4} time_changes={5} absence_established={6}' -f $_.window, $_.query_status, $_.log_covers_window_start, $_.event_count, $_.power_boot_event_count, $_.time_change_event_count, $_.absence_of_power_boot_events_established }
'oldest System event: ' + $oldest

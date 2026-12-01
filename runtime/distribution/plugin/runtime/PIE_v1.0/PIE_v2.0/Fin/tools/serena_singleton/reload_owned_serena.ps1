param([Parameter(Mandatory=$true)][string]$SerenaRoot, [Parameter(Mandatory=$true)][string]$ProjectRoot)
$ErrorActionPreference = 'Stop'
$guardPath = (Resolve-Path -LiteralPath (Join-Path $SerenaRoot 'serena_runtime_guard.py')).Path
$projectPath = (Resolve-Path -LiteralPath $ProjectRoot).Path
$listener = @(Get-NetTCPConnection -LocalPort 9121 -State Listen -ErrorAction Stop)
if ($listener.Count -ne 1) { throw 'Bind exactly one existing 9121 listener.' }
$process = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $listener[0].OwningProcess)
$chain = @()
for ($depth = 0; $depth -lt 6 -and $process; $depth++) {
    $chain += $process
    $process = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $process.ParentProcessId)
}
$serve = @($chain | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($guardPath) -and $_.CommandLine.Contains($projectPath) -and $_.CommandLine -match '\bserve\b' -and $_.CommandLine -notmatch '\bsupervise\b' })
$supervisor = @($chain | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($guardPath) -and $_.CommandLine.Contains($projectPath) -and $_.CommandLine -match '\bsupervise\b' })
if ($serve.Count -lt 1 -or $supervisor.Count -lt 1) { throw 'No verified owned serve/supervise chain; refusing process termination.' }
$ownedPid = $serve[-1].ProcessId
$oldListenerPid = $listener[0].OwningProcess
# This is the verified child of the existing owner. Keep that owner running.
& taskkill.exe /PID $ownedPid /T /F | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Owned child did not terminate.' }
$deadline = [DateTime]::UtcNow.AddSeconds(45)
$successor = $null
do {
    Start-Sleep -Milliseconds 400
    $found = @(Get-NetTCPConnection -LocalPort 9121 -State Listen -ErrorAction SilentlyContinue)
    if ($found.Count -eq 1 -and $found[0].OwningProcess -ne $oldListenerPid) {
        $candidate = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $found[0].OwningProcess)
        if ($candidate.CommandLine.Contains($guardPath) -and $candidate.CommandLine.Contains($projectPath)) { $successor = $candidate }
    }
} while (-not $successor -and [DateTime]::UtcNow -lt $deadline)
if (-not $successor) { throw 'Existing supervisor has not recovered its listener; inspect its preserved logs.' }
@{ old_listener_pid=$oldListenerPid; retired_owned_child=$ownedPid; new_listener_pid=$successor.ProcessId; existing_supervisor_preserved=$true; new_server_started_by_this_script=$false; capability_readiness='VERIFY_THROUGH_MCP' } | ConvertTo-Json -Compress

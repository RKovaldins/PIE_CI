param([switch]$Serve)
$ErrorActionPreference = 'Stop'
$taskPlugin = Split-Path $PSScriptRoot -Parent
$taskLocal = Get-Content -LiteralPath (Join-Path $taskPlugin 'runtime.local.json') -Raw | ConvertFrom-Json
if (-not $taskLocal.serena_executable -or -not $taskLocal.repository_root) { throw 'Run receiver setup before starting Serena.' }
$taskExe = [IO.Path]::GetFullPath($taskLocal.serena_executable)
$taskProject = [IO.Path]::GetFullPath($taskLocal.repository_root)
$taskData = Join-Path $taskLocal.data_root 'serena'
$taskPort = [int]$taskLocal.serena_port
if (-not (Test-Path -LiteralPath $taskExe -PathType Leaf)) { throw 'Receiver Serena executable is unavailable.' }
New-Item -ItemType Directory -Path $taskData -Force | Out-Null
$taskStatePath = Join-Path $taskData 'owner.json'
$taskSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$taskKey = $taskSid + ':' + $taskProject.ToLowerInvariant() + ':' + $taskPort
$taskHasher = [Security.Cryptography.SHA256]::Create()
$taskHash = ([BitConverter]::ToString($taskHasher.ComputeHash([Text.Encoding]::UTF8.GetBytes($taskKey)))).Replace('-', '')
$taskMutex = New-Object Threading.Mutex($false, ('Local\PIEReceiverSerena-' + $taskHash))
function Test-TaskPort {
    $taskClient = New-Object Net.Sockets.TcpClient
    try { $taskPending = $taskClient.BeginConnect('127.0.0.1', $taskPort, $null, $null); if (-not $taskPending.AsyncWaitHandle.WaitOne(300)) { return $false }; $taskClient.EndConnect($taskPending); return $true }
    catch { return $false } finally { $taskClient.Dispose() }
}
function Test-TaskOwner {
    if (-not (Test-Path -LiteralPath $taskStatePath)) { return $false }
    $taskOwner = Get-Content -LiteralPath $taskStatePath -Raw | ConvertFrom-Json
    $taskProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$($taskOwner.pid)"
    return ($taskProcess -and $taskOwner.project -eq $taskProject -and $taskOwner.port -eq $taskPort -and $taskProcess.CommandLine.Contains('receiver_serena_v0_1.ps1') -and $taskProcess.CommandLine.Contains('-Serve') -and $taskProcess.CreationDate.ToUniversalTime().ToString('o') -eq $taskOwner.creation_time)
}
if ($Serve) {
    $taskHeld = $false
    try {
        try { $taskHeld = $taskMutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $taskHeld = $true }
        if (-not $taskHeld) { exit 0 }
        if (Test-TaskPort) { throw 'Port occupied before receiver ownership; not adopting or stopping another server.' }
        $taskSelf = Get-CimInstance Win32_Process -Filter "ProcessId=$PID"
        @{pid=$PID;project=$taskProject;port=$taskPort;creation_time=$taskSelf.CreationDate.ToUniversalTime().ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath $taskStatePath -Encoding UTF8
        $env:UV_CACHE_DIR = Join-Path $taskData 'uv-cache'
        $env:PYTHONUTF8 = '1'
        & $taskExe start-mcp-server --transport streamable-http --host 127.0.0.1 --port $taskPort --context codex --project $taskProject --enable-web-dashboard False --enable-gui-log-window False --open-web-dashboard False
        exit $LASTEXITCODE
    } finally { if ($taskHeld) { $taskMutex.ReleaseMutex() }; $taskMutex.Dispose() }
}
if (Test-TaskPort) {
    if (-not (Test-TaskOwner)) { throw 'Serena port has no matching receiver owner. Stop/reconfigure it explicitly; no automatic takeover.' }
    exit 0
}
if (-not (Test-TaskOwner)) {
    $taskPowerShell = Join-Path $PSHOME 'powershell.exe'
    # Owner processes inherit one append-free output file each, avoiding a
    # concurrent SessionStart racing to truncate a running server's log.
    $taskLog = [Guid]::NewGuid().ToString('N')
    Start-Process -FilePath $taskPowerShell -WindowStyle Hidden -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File', ('"' + $PSCommandPath + '"'), '-Serve') -RedirectStandardOutput (Join-Path $taskData ($taskLog + '.stdout.log')) -RedirectStandardError (Join-Path $taskData ($taskLog + '.stderr.log')) | Out-Null
}
$taskDeadline = [DateTime]::UtcNow.AddSeconds(120)
do {
    if (Test-TaskPort) { if (-not (Test-TaskOwner)) { throw 'A different server acquired the Serena port.' }; exit 0 }
    Start-Sleep -Milliseconds 300
} while ([DateTime]::UtcNow -lt $taskDeadline)
throw "Serena did not become ready. See the stderr logs in $taskData"

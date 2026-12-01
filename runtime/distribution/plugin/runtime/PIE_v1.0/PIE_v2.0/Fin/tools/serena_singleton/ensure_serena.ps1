param([switch]$Serve, [switch]$Hook, [switch]$InstallAutostart)
$ErrorActionPreference = 'Stop'
$serverRoot = $PSScriptRoot
$serenaExe = 'C:\Users\Administrator\.local\bin\serena.exe'
$serenaPython = 'C:\Users\Administrator\AppData\Roaming\uv\tools\serena-agent\Scripts\python.exe'
$projectRoot = 'C:\Users\Administrator\Downloads\11D\FIIIIIIn\PIE_v1.0'
$endpoint = 'http://127.0.0.1:9121/mcp'
$mutexName = 'Local\CodexSerenaPIEv1-' + [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$taskName = 'PIE-Serena-' + [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$taskDescription = 'PIE managed shared Serena HTTP singleton (127.0.0.1:9121)'

function Get-OwnedSerenaTask {
    $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    if ($task -and $task.Description -ne $taskDescription) {
        throw "Refusing to replace foreign scheduled task $taskName."
    }
    return $task
}

function Set-SerenaStartupBudget {
    param([string]$ConfigPath, [string]$BackupRoot, [int]$Seconds = 240)
    $text = [IO.File]::ReadAllText($ConfigPath)
    $pattern = '(?ms)^\[mcp_servers\.serena\][ \t]*\r?\n(?<body>.*?)(?=^\[|\z)'
    $sections = [regex]::Matches($text, $pattern)
    if ($sections.Count -ne 1) { throw 'Bind exactly one existing mcp_servers.serena section.' }
    $section = $sections[0]
    $body = $section.Groups['body'].Value
    if ($body -notmatch '(?m)^url\s*=\s*"http://127\.0\.0\.1:9121/mcp"\s*$') {
        throw 'Refusing to change another Serena endpoint.'
    }
    if ($body -match '(?m)^enabled\s*=\s*false\s*$') { throw 'Serena was explicitly disabled; do not override it.' }
    $budget = [regex]::Match($body, '(?m)^startup_timeout_sec[ \t]*=[ \t]*(\d+)[ \t]*(?:#[^\r\n]*)?(?=\r?$)')
    if ($budget.Success -and [int]$budget.Groups[1].Value -ge $Seconds) { return }
    $newline = if ($text.Contains("`r`n")) { "`r`n" } else { "`n" }
    $replacement = "startup_timeout_sec = $Seconds"
    $newBody = if ($budget.Success) {
        $number = $budget.Groups[1]
        $body.Substring(0, $number.Index) + [string]$Seconds + $body.Substring($number.Index + $number.Length)
    } else { $replacement + $newline + $body }
    $newSection = $section.Value.Substring(0, $section.Groups['body'].Index - $section.Index) + $newBody
    $updated = $text.Substring(0, $section.Index) + $newSection + $text.Substring($section.Index + $section.Length)
    New-Item -ItemType Directory -Path $BackupRoot -Force | Out-Null
    Copy-Item -LiteralPath $ConfigPath -Destination (Join-Path $BackupRoot 'config.toml.before') -ErrorAction Stop
    [IO.File]::WriteAllText($ConfigPath, $updated, [Text.UTF8Encoding]::new($false))
}

function Register-SerenaAutostart {
    $null = Get-OwnedSerenaTask
    $windowsPowerShell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $arguments = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Serve'
    $action = New-ScheduledTaskAction -Execute $windowsPowerShell -Argument $arguments
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $sid
    $principal = New-ScheduledTaskPrincipal -UserId $sid -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description $taskDescription -Force | Out-Null
}

function Test-SerenaPort {
    try {
        # Don't open/abort probe connections on the IOCP accept loop.
        $listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
        return @($listeners | Where-Object { $_.Port -eq 9121 -and $_.Address.ToString() -eq '127.0.0.1' }).Count -gt 0
    } catch { return $false }
}

if ($Serve) {
    $ownerLock = [Threading.Mutex]::new($false, $mutexName)
    $ownsLock = $false
    try {
        try { $ownsLock = $ownerLock.WaitOne(0) }
        catch [Threading.AbandonedMutexException] { $ownsLock = $true }
        if (-not $ownsLock) { exit 0 }
        if (Test-SerenaPort) { throw 'Port 9121 is occupied without this launcher owning it.' }
        $env:UV_CACHE_DIR = 'C:\Users\Administrator\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\uv\cache'
        $env:PYTHONUTF8 = '1'
        $env:PYTHONIOENCODING = 'utf-8'
        Set-Location -LiteralPath $projectRoot
        # Versioned integration; the Python supervisor owns/cleans only its child
        # tree, including LSPs, and never restarts on query latency alone.
        & $serenaPython -u (Join-Path $serverRoot 'serena_runtime_guard.py') supervise --project $projectRoot --log-root $serverRoot
        if ($LASTEXITCODE -ne 0) { throw "Serena exited with code $LASTEXITCODE." }
    } finally {
        if ($ownsLock) { $ownerLock.ReleaseMutex() }
        $ownerLock.Dispose()
    }
    exit 0
}

if ($InstallAutostart) {
    $backup = Join-Path $serverRoot ('config-backups/' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffffffZ'))
    Set-SerenaStartupBudget -ConfigPath (Join-Path $env:USERPROFILE '.codex/config.toml') -BackupRoot $backup
    Register-SerenaAutostart
}

if (-not (Test-SerenaPort)) {
    $launchTag = [guid]::NewGuid().ToString('N')
    $errorLog = Join-Path $serverRoot "server.$launchTag.stderr.log"
    $ownerArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $PSCommandPath + '"'), '-Serve')
    $owner = $null
    $task = Get-OwnedSerenaTask
    if ($task) {
        # Task Scheduler owns this process, outside the editor's lifetime/job.
        # The existing named mutex still permits exactly one supervisor tree.
        Start-ScheduledTask -TaskName $taskName
    } else {
        # Compatible explicit/manual launch before receiver installation.
        $owner = Start-Process -FilePath 'powershell.exe' -ArgumentList $ownerArgs -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $serverRoot "server.$launchTag.stdout.log") -RedirectStandardError $errorLog
    }
    $readyDeadline = [DateTime]::UtcNow.AddSeconds(150)
    while (-not (Test-SerenaPort)) {
        if ($owner -and $owner.HasExited -and $owner.ExitCode -ne 0) { throw "Serena startup failed; see $errorLog." }
        if ([DateTime]::UtcNow -ge $readyDeadline) { throw "Serena did not listen at $endpoint within 150 seconds; see $errorLog." }
        Start-Sleep -Milliseconds 500
    }
}

if ($Hook) {
    @{ hookSpecificOutput = @{ hookEventName = 'SessionStart'; additionalContext = 'Serena connects to one persistent Codex-owned server at http://127.0.0.1:9121/mcp, shared across Codex chats and bound to PIE_v1.0. The active Serena project is shared, not per-chat. Do not launch another stdio Serena.' } } | ConvertTo-Json -Depth 4 -Compress
} else {
    @{ ready = $true; listener_ready = $true; capability_readiness = 'MCP_CLIENT_MUST_VERIFY'; endpoint = $endpoint; project = $projectRoot } | ConvertTo-Json -Compress
}

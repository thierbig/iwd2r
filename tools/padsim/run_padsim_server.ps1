$ErrorActionPreference = 'Continue'
$root = $PSScriptRoot
$ready = Join-Path $root 'server.ready'
$log = Join-Path $root 'server.log'
$exe = Join-Path $root 'dist\padsim.exe'
$taskName = 'iwd2r-padsim-serve'
$userSid = $env:PADSIM_USER_SID
if (-not $userSid) {
  # Prefer the logged-on desktop user (the game's session), not an SSH caller.
  $explorer = Get-CimInstance Win32_Process -Filter "Name='explorer.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.SessionId -ne 0 } | Select-Object -First 1
  if ($explorer) {
    $owner = Invoke-CimMethod -InputObject $explorer -MethodName GetOwnerSid -ErrorAction SilentlyContinue
    if ($owner -and $owner.Sid) { $userSid = $owner.Sid }
  }
}
if (-not $userSid) {
  $userSid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
}
$ps = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'

if (-not (Test-Path $exe)) {
  Write-Output "padsim.exe not found at $exe"
  Write-Output "publish it first: dotnet publish `"$root`" -c Release -o `"$root\dist`""
  exit 1
}

# find any existing server process and stop it cleanly first (only padsim.exe serve)
$existing = Get-CimInstance Win32_Process -Filter "Name='padsim.exe'" -ErrorAction SilentlyContinue
foreach ($p in $existing) {
  if ($p.CommandLine -match 'serve') {
    Write-Output "stopping existing padsim server pid=$($p.ProcessId)"
    & $exe stop | Out-Null
    Start-Sleep -Milliseconds 800
  }
}
Stop-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 300
Remove-Item $ready -ErrorAction SilentlyContinue

$a = New-ScheduledTaskAction -Execute $exe -Argument 'serve' -WorkingDirectory $root
$p = New-ScheduledTaskPrincipal -UserId $userSid -LogonType Interactive -RunLevel Limited
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 0) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $taskName -Action $a -Principal $p -Settings $s -Force | Out-Null
Start-ScheduledTask -TaskName $taskName

for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $ready) { break }
}
Write-Output "ready file: $(Get-Content $ready -ErrorAction SilentlyContinue)"
$t = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
$info = Get-ScheduledTaskInfo -TaskName $taskName -ErrorAction SilentlyContinue
Write-Output "task=$($t.State) lastResult=$($info.LastTaskResult)"
Get-Process padsim -ErrorAction SilentlyContinue | ForEach-Object { Write-Output "proc pid=$($_.Id) session=$($_.SessionId)" }
Write-Output '--- server.log ---'
Get-Content $log -ErrorAction SilentlyContinue | Select-Object -Last 10
Write-Output '--- status ---'
& $exe status

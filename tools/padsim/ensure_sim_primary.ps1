$ErrorActionPreference = 'Continue'
# If the game is holding a physical pad, briefly disable the physical controller
# devices so its 500 ms SDL scan drops them and picks the connected virtual pad,
# then re-enable them. The game stays on the virtual pad while padsim serve runs.
$physical = Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object {
  $_.FriendlyName -match 'Xbox Wireless Controller|XInput compatible input device|8BitDo|DualSense|DualShock|Xbox Controller' -and
  $_.InstanceId -notmatch 'VIGEM|VID_045E&PID_028E\\01'
}
if (-not $physical) {
  Write-Output 'no physical pad candidates found; virtual pad should be the only gamepad'
  exit 0
}
Write-Output 'physical candidates:'
$physical | ForEach-Object { Write-Output "  $($_.InstanceId) :: $($_.FriendlyName)" }
foreach ($d in $physical) {
  Disable-PnpDevice -InstanceId $d.InstanceId -Confirm:$false -ErrorAction SilentlyContinue
}
Write-Output 'disabled physical pads; waiting 2.5 s for the game to rebind to the virtual pad...'
Start-Sleep -Milliseconds 2500
foreach ($d in $physical) {
  Enable-PnpDevice -InstanceId $d.InstanceId -Confirm:$false -ErrorAction SilentlyContinue
}
Start-Sleep -Milliseconds 800
Write-Output 're-enabled physical pads. Check status with padsim.cmd status and send a test input.'

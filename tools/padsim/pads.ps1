$ErrorActionPreference = 'Continue'
Write-Output '=== present game-ish PnP devices ==='
Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object {
  $_.Class -match 'HIDClass|XnaComposite|XboxComposite|USB|Bluetooth' -and
  ($_.FriendlyName -match 'Xbox|Controller|Gamepad|Joystick|DualSense|DualShock|Xinput|XInput|HID game|8BitDo|Flydigi|Nintendo|Switch|Sony')
} | Select-Object Status,Class,FriendlyName,InstanceId | Format-Table -AutoSize | Out-String -Width 250
Write-Output '=== present XnaComposite / XInput child devices ==='
Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.Class -match 'XnaComposite|XboxComposite' -or $_.InstanceId -match 'VID_045E' } | Select-Object Status,Class,FriendlyName,InstanceId | Format-Table -AutoSize | Out-String -Width 250
Write-Output '=== SDL / xinput related registry joystick names ==='
Get-ChildItem 'HKCU:\System\CurrentControlSet\Control\MediaProperties\PrivateProperties\Joystick\OEM' -ErrorAction SilentlyContinue | ForEach-Object { $_.PSChildName + ' = ' + (Get-ItemProperty $_.PSPath).'(default)' }
Write-Output '=== screens ==='
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.Screen]::AllScreens | ForEach-Object { Write-Output "$($_.DeviceName) primary=$($_.Primary) bounds=$($_.Bounds) working=$($_.WorkingArea)" }
Write-Output "session=$((Get-Process -Id $PID).SessionId)"

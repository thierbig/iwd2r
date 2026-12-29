$ErrorActionPreference = 'Continue'
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class XInputProbe {
  [StructLayout(LayoutKind.Sequential)]
  public struct XINPUT_STATE {
    public uint dwPacketNumber;
    public ushort wButtons;
    public byte bLeftTrigger;
    public byte bRightTrigger;
    public short sThumbLX;
    public short sThumbLY;
    public short sThumbRX;
    public short sThumbRY;
  }
  [DllImport("xinput1_4.dll")]
  public static extern uint XInputGetState(uint dwUserIndex, out XINPUT_STATE pState);
  public static string Dump() {
    var sb = new System.Text.StringBuilder();
    for (uint i = 0; i < 4; i++) {
      XINPUT_STATE st;
      uint r = XInputGetState(i, out st);
      if (r == 0) sb.AppendLine("slot " + i + ": connected packet=" + st.dwPacketNumber + " buttons=0x" + st.wButtons.ToString("X4") + " lt=" + st.bLeftTrigger + " rt=" + st.bRightTrigger + " lx=" + st.sThumbLX + " ly=" + st.sThumbLY + " rx=" + st.sThumbRX + " ry=" + st.sThumbRY);
      else sb.AppendLine("slot " + i + ": empty (err " + r + ")");
    }
    return sb.ToString();
  }
}
"@
Write-Output '=== XInput slots (xinput1_4) ==='
Write-Output ([XInputProbe]::Dump())
Write-Output '=== SDL3 raw device names via SetupAPI/registry (HID game controllers) ==='
Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.FriendlyName -match 'game controller|Xbox|Gamepad' } | ForEach-Object { Write-Output "$($_.InstanceId) :: $($_.FriendlyName)" }

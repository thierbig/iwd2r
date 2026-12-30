---
address: 0x5CEDE0
name: CInfinity::PostRender
kind: trace
trace_source: emu c5cede0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:65757073b9de0fb7a340a8c8954e3e359a0e73e0cde86bb3a69659dc888e0d78 at:a61e9e6a0d16 sets=10 equal=10
ghidra_version: 12.1.4
parity_waiver: "asm 2026-12-26 claude: CVidMode_RenderBlackFade3d (0x7BD9D0) is CVidMode::RenderBlackFade3d, called by that name at the end; the two storms' Render calls are in a loop over the camera zoom's WeatherViews, which gives the one original clip without a zoom."
---

# 0x5CEDE0 CInfinity::PostRender

## Decompiled (Ghidra)

```c
undefined4 CInfinity::PostRender(int param_1,undefined4 param_2)

{
  undefined4 uVar1;
  int iVar2;
  int iVar3;
  int in_ECX;
  int iVar4;
  int local_10;
  int local_c;
  int local_8;
  int local_4;
  
  iVar3 = *(int *)(DAT_008cf6dc + 0x1c88);
  *(int *)(in_ECX + 0x1c) = param_1;
  if (param_1 == 0) {
    return 0;
  }
  if ((*(int *)(in_ECX + 0x128) != 0) && (*(int *)(iVar3 + 0xf9e) != 0)) {
    uVar1 = CVidMode::ApplyFadeAmount(*(undefined4 *)(in_ECX + 0x1a6));
    local_10 = *(int *)(in_ECX + 0x90);
    local_c = *(int *)(in_ECX + 0x94);
    local_8 = (*(int *)(in_ECX + 0x50) - *(int *)(in_ECX + 0x48)) + local_10;
    local_4 = (*(int *)(in_ECX + 0x54) - *(int *)(in_ECX + 0x4c)) + local_c;
    uVar1 = CVidMode::ApplyBrightnessContrast(uVar1);
    CRainStorm::Render(param_1,param_2,&local_10,uVar1);
  }
  if ((*(int *)(in_ECX + 0x130) != 0) && (*(int *)(iVar3 + 0xf68) != 0)) {
    local_10 = *(int *)(in_ECX + 0x90);
    local_c = *(int *)(in_ECX + 0x94);
    local_8 = (*(int *)(in_ECX + 0x50) - *(int *)(in_ECX + 0x48)) + local_10;
    local_4 = (*(int *)(in_ECX + 0x54) - *(int *)(in_ECX + 0x4c)) + local_c;
    uVar1 = CVidMode::ApplyBrightnessContrast(*(undefined4 *)(in_ECX + 0x1b2));
    CSnowStorm::Render(param_1,param_2,&local_10,uVar1);
  }
  if (*(int *)(in_ECX + 0x148) != 0) {
    iVar3 = *(int *)(in_ECX + 0x4c);
    iVar2 = (*(int *)(in_ECX + 0x48) - *(int *)(in_ECX + 0x40)) + *(int *)(in_ECX + 0x150);
    iVar4 = (iVar3 - *(int *)(in_ECX + 0x44)) + *(int *)(in_ECX + 0x154);
    if ((((*(int *)(in_ECX + 0x48) <= iVar2) && (iVar2 <= *(int *)(in_ECX + 0x50))) &&
        (iVar3 <= iVar4)) && ((iVar4 <= *(int *)(in_ECX + 0x54) && (iVar2 != -1)))) {
      RenderLightning(param_2,in_ECX + 0x48,iVar2,iVar3,iVar2,iVar4,0xffffff,0xffc800,0xc83200);
    }
  }
  if (*(int *)(DAT_008cf6d8 + 0x3c4) == 0) {
    iVar3 = 0;
  }
  else {
    iVar3 = *(int *)(*(int *)(DAT_008cf6d8 + 0x3c4) + 4);
  }
  if (*(char *)(iVar3 + 0x49) != DAT_008ba322) {
    CVidMode_RenderBlackFade3d();
  }
  return 1;
}
```

## Callers

- 0x477740 CGameArea::Render (call at 0x477B61)

## Callees

- 0x557D90 CRainStorm::Render
- 0x558310 CSnowStorm::Render
- 0x5CFB40 CInfinity::RenderLightning
- 0x795E00 CVidMode::ApplyBrightnessContrast
- 0x795FB0 CVidMode::ApplyFadeAmount
- 0x7BD9D0 CVidMode_RenderBlackFade3d

## Notes

FINDING (fixed in 8492e19f2): the exe's inline copy of
GetScreenCoordinates inside PostRender rejects only STRICTLY-outside
points — 0x5CEF63/65 `cmp eax,rViewPort.left` + jl, 0x5CEF67/6A
`cmp eax,rViewPort.right` + jg, 0x5CEF6C/6E `cmp ecx,top` + jl,
0x5CEF70/73 `cmp ecx,bottom` + jg — so right/bottom are INCLUSIVE.
Ours routed the clip through user32 PtInRect (right/bottom-EXCLUSIVE),
dropping the seam points (x==right, y==bottom): the exe rendered
lightning one pixel wider/taller than ours.  Sets s7 (x==right) and
s8 (y==bottom) pin the seam; s6/s10 pin the strictly-outside miss
reporting (-1,-1) (0x5CEF75/78 `cmp eax,-1` + je).

Suspected same-seam bug, NOT fixed here: GetWorldCoordinates
(0x5CDFC0, src/CInfinity.cpp:1749) uses `rViewPort.PtInRect(ptScreen)`
POSITIVELY and would exclude the right/bottom seam the same way —
not in this run's rows, flagged for the driver.

Storm fixture shape: CWeather/CStorm are INLINE members of
CScreenWorld — the exe computes the rain/snow Render call's this with
`lea ecx,[world+off]` (probe: ECX == world+0xF9E rain / world+0xF68
snow), so the case plants the IsInitialized sentinel dword directly
into the member; the stub arg_cstr derefs slot0 so both sides compare
the same planted bytes rather than per-side object addresses.

## Emulation

- `s1-all-on`: EQUAL(layout)
- `s2-null-vm`: EQUAL(layout)
- `s3-rain-off-fade-eq`: EQUAL(layout)
- `s4-rain-not-init`: EQUAL(layout)
- `s5-snow-off`: EQUAL(layout)
- `s6-bolt-out-left`: EQUAL(layout)
- `s7-bolt-x-right-boundary`: EQUAL(layout)
- `s8-bolt-y-bottom-boundary`: EQUAL(layout)
- `s9-fade-only`: EQUAL(layout)
- `s10-bolt-out-both`: EQUAL(layout)

Case module: tools/emu/cases/c5cede0.py


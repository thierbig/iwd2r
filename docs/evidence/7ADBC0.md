---
address: 0x7ADBC0
name: CVidCell::GetFrameCenterPoint
kind: trace
trace_source: emu c7adbc0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:f1063338f6d0d1e5fb477c7874e4dbba228315146e854c87f7967116356f2616 at:29f4daca27ce sets=14 equal=14
ghidra_version: 12.1.4
---

# 0x7ADBC0 CVidCell::GetFrameCenterPoint

## Decompiled (Ghidra)

```c
bool CVidCell::GetFrameCenterPoint(short param_1,short param_2,int *param_3,char param_4)

{
  undefined4 uVar1;
  char cVar2;
  int iVar3;
  int in_ECX;
  bool bVar4;
  
  if (param_1 == -1) {
    param_1 = *(short *)(in_ECX + 0xc6);
  }
  if (param_2 == -1) {
    param_2 = *(short *)(in_ECX + 0xc4);
    param_1 = *(short *)(in_ECX + 0xc6);
  }
  if (*(int *)(in_ECX + 0xa8) == 0) {
    CUtil::UtilAssert(0x498,s_C__Projects_Icewind2_src_chitin__008bac90,s_pRes____NULL_008afc08,0);
  }
  cVar2 = Demand(&param_4);
  if (cVar2 != '\0') {
    iVar3 = CResRef::operator!=(&DAT_008c5cf8);
    if (iVar3 == 0) {
      iVar3 = *(int *)(in_ECX + 0xa8);
      if (*(int *)(iVar3 + 0x7e) == 0) {
        iVar3 = *(int *)(iVar3 + 0x54);
      }
      else {
        iVar3 = *(int *)(iVar3 + 0x58);
      }
    }
    else {
      iVar3 = *(int *)(*(int *)(in_ECX + 0xb8) + 0x58);
    }
    if ((short)(ushort)*(byte *)(iVar3 + 10) <= param_1) {
      CUtil::UtilAssert(0x4a5,s_C__Projects_Icewind2_src_chitin__008bac90,
                        s_nSequence_<_GetResBamHeader()_>n_008bad14,0);
    }
    iVar3 = CResRef::operator!=(&DAT_008c5cf8);
    if (iVar3 == 0) {
      iVar3 = *(int *)(*(int *)(in_ECX + 0xa8) + 0x60);
    }
    else {
      iVar3 = *(int *)(*(int *)(in_ECX + 0xb8) + 0x60);
    }
    if (*(short *)(iVar3 + param_1 * 4) <= param_2) {
      CUtil::UtilAssert(0x4a6,s_C__Projects_Icewind2_src_chitin__008bac90,
                        s_nFrame_<_GetResSequences()[nSequ_008bace4,0);
    }
    uVar1 = *(undefined4 *)(in_ECX + 0xd6);
    iVar3 = CResRef::operator!=(&DAT_008c5cf8);
    if (iVar3 == 0) {
      iVar3 = CResCell::GetFrame(param_1,param_2,uVar1);
    }
    else {
      iVar3 = CResCellHeader::GetFrame(param_1,param_2,uVar1);
    }
    bVar4 = iVar3 != 0;
    if (bVar4) {
      *param_3 = (int)*(short *)(iVar3 + 4);
      param_3[1] = (int)*(short *)(iVar3 + 6);
    }
    if (param_4 == '\0') {
      iVar3 = CResRef::operator!=(&DAT_008c5cf8);
      if (iVar3 != 0) {
        CResCellHeader::Release();
        return bVar4;
      }
      CResCell::Release();
    }
    return bVar4;
  }
  return false;
}
```

## Callers

- 0x4E52B0 CUIControlScrollBar::Render (call at 0x4E54D6)
- 0x4E52B0 CUIControlScrollBar::Render (call at 0x4E5711)
- 0x69CC10 CScreenWorldMap::GetAreaRect (call at 0x69CCDE)

## Callees

- 0x77F520 CResCell::GetFrame
- 0x77F820 CResCell::Release
- 0x77FDA0 CResCellHeader::GetFrame
- 0x77FE40 CResCellHeader::Release
- 0x780C00 CUtil::UtilAssert
- 0x78AB40 CResRef::operator!=
- 0x7AD490 CVidCell::Demand

## Notes

Checked against the decompile. Matches: -1 picks the current sequence (and frame, which also takes the current sequence), the pRes assert (line 1176), FALSE when the demand fails, the signed sequence and frame asserts (1189, 1190), the frame's centre from the header or cell resource with m_bDoubleSize, released unless demanded. Only the comment on the frame assert's line changed: 1190 (0x4A6), not 1189.

## Emulation

- `A-current-both`: EQUAL
- `B-current-seq`: EQUAL
- `C-current-frame`: EQUAL
- `D-happy-dem0`: EQUAL
- `E-happy-dem1`: EQUAL
- `F-frame-null`: EQUAL
- `G-demand-false`: EQUAL
- `H-edge-last`: EQUAL
- `I-seq-oob-assert`: EQUAL
- `J-frame-oob-assert`: EQUAL
- `K-pres-null-assert`: EQUAL
- `L-resdiff-arm`: EQUAL
- `M-dbl-flag`: EQUAL
- `N-center-extremes`: EQUAL

Case module: tools/emu/cases/c7adbc0.py

exe: thiscall, ret 0x10; (nSequence WORD, nFrame WORD, ptCtr CSize&,
bDemanded BYTE).  Decode: -1 sequence -> current (this+0xC6) 0x7ADBD8;
-1 frame -> current frame (this+0xC4) AND current sequence 0x7ADBE9;
pRes (this+0xA8) NULL -> UtilAssert(0x498) 0x7ADC01; Demand(&bDemanded)
0x7AD490 FALSE -> return 0 0x7ADC2A.  Then the resref branch -- three
operator!= calls (0x78AB40, this=this+0xBC vs global 0x8C5CF8) at
0x7ADC41/0x7ADC94/0x7ADD3E pick this->field_B8 (m_pCurrent) over pRes
when the cell's current resref differs from the global:

  BAM header 0x7ADC4A-0x7ADC67: differs -> [B8+0x58]; else pRes+0x7E
  (double-size dword) != 0 -> pRes+0x58 else pRes+0x54; nSequences is
  a BYTE at hdr+0xA (0x7ADC6A); seq >= nSeqs -> UtilAssert(0x4A5).
  Sequences 0x7ADC9D-0x7ADCAE: [B8+0x60] / pRes+0x60; frames is a WORD
  at seq*4 (0x7ADCB4); frame >= nFrames -> UtilAssert(0x4A6).
  Frame 0x7ADCED-0x7ADD06: differs -> CResCellHeader::GetFrame
  (0x77FDA0) on [B8], else CResCell::GetFrame (0x77F520) on pRes --
  (nSequence WORD, nFrame WORD, dword at this+0xD6), returns the
  FRAMEENTRY*; centre = movsx of the WORDs at +4/+6 into *ptCtr and
  ptCtr+4 (0x7ADD0F-0x7ADD22); NULL -> bSuccess=0, ptCtr untouched.
  Release (0x7ADD2B-0x7ADD62): only when bDemanded == 0, and the
  resref branch picks CResCellHeader::Release (0x77FE40 on [B8]) vs
  CResCell::Release (0x77F820 on pRes).  Return bSuccess (edi).

Ours (src/CVidCell.cpp:361, ours 0x81F1E0) is arm-for-arm the same
with identical member offsets (verified in the compiled binary:
m_nCurrentFrame +0xC4, m_nCurrentSequence +0xC6, pRes +0xA8 -- the
assert compares re-store movsx'd nSequence at [ebp+8] and use a 32-bit
cmp against the movzx'd BYTE, equivalent to the exe's 16-bit signed
cmp for every value that can pass; the negative-sequence hole below).
Our compile folds the resref/double-size selection into the inlined
helpers GetResBamHeader/GetResSequences/GetResFrame (ILT thunks
0x4179B3/0x41BD1F/0x412DE6 -> 0x81F4E0/0x81F5A0/0x81F530), so per side
the case stubs the OTHER side's callees inline_ok:

  exe-only: operator!= (ret driven by the set's 'resdiff'), the two
  GetFrame leaves and the two leaf Releases (thiscall, target = [B8]
  or pRes exactly as decoded).
  ours-only: the three helpers (fixed rets = the same fixture blocks)
  and the CVidCell::Release(BOOLEAN&) wrapper 0x81F820 -- the exe
  checks bDemanded at the CALL SITE and releases via a 0-arg leaf,
  ours checks it INSIDE the wrapper and calls it unconditionally;
  same condition, different call granularity -> both excluded from
  the compared stream (c48b600 GetInfinity precedent), the release
  condition is carried by the identical Demand/assert/return/ptCtr
  surface.

Fixture aliasing: pRes+0x54/+0x58 and [B8]+0x58 all point at ONE
header block and pRes+0x60/[B8]+0x60 at ONE sequences block, so both
resref arms and both double-size arms select the same memory; the
resref/double-size branch is unobservable by construction and driven
consistently by the set ('resdiff' flips the exe arm, 'dbl' flips
pRes+0x7E).  Asserts: UtilAssert stubbed noreturn on BOTH sides
(c595eb0 treatment; the exe FALLS THROUGH after each assert
0x7ADC8A->0x7ADC8D etc. -- real but unreachable code around an
aborting call, not exercised by any set).  Demand is the one
symmetric callee and is compared for real: both sides pass the
ADDRESS of the bDemanded argument slot (exe lea [esp+0x20],
ours lea [ebp+0x14] -- the same address A+0x10 in the machine stack),
so its recorded pointer and per-set return pin the gate.

Not driven: negative nSequence/nFrame other than -1.  The exe's
signed 16-bit compares admit them past both asserts and then index
sequences[seq] with a movsx'd negative (reads garbage BEFORE the
block, assert outcome fixture-dependent) -- exe-only UB on unowned
memory, the ApplyToTargets junk-sentinel class, not copyable into a
deterministic set, so no set pins it.  (An earlier note claimed ours
truncates the sequence to a BYTE for GetResFrame: wrong -- the helper
takes WORD,WORD (@@GG@Z) and ours pushes the whole register; its index
is the same movsx'd value, word ptr [seqs+seq*4], 0x85EC7D/0x85EC80.)

Second read (2026-12-29), whole listing 0x7ADBC0-0x7ADD6E against
src/CVidCell.cpp:362 and ours' compiled 0x85EC10: same, store for store.
New set O: resref differs AND nothing demanded, so the release leaves
through the header leaf on [this+0xB8] (0x7ADD47-0x7ADD59; set L
stopped in front of it with bDemanded 1).  NOT TESTED: the bodies of
ours' four helpers (stubbed here; read by eye at 0x85EF10/0x85EFC0/
0x85EF50/0x85F240 against the exe's inline code 0x7ADC4A-0x7ADD62:
same member offsets, ours' Release keeps its own NULL guard on
m_header.pRes).  Current build addresses: ours 0x85EC10, helper thunks
0x41B4CD/0x4203AB/0x415D52.

Layout: no field map -- the CVidCell offsets above are literal and
identical on both sides (exe disasm + ours disasm of 0x81F1E0);
this_size 0x120 covers the deepest read this+0xD6.  CVidCell's vptr
at +0 is never read here. The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

---
address: 0x7ADAE0
name: CVidCell::GetSequenceLength
oracle_case: c7adae0
kind: trace
trace_source: emu c7adae0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:a8e4846c59e52532129acf89a77f3fc98e2b29f6d9d0259db5e3ad211259cd74 at:bb8f59172ed5 sets=8 equal=8
ghidra_version: 12.1.4
---

# 0x7ADAE0 CVidCell::GetSequenceLength

## Decompiled (Ghidra)

```c
undefined1 CVidCell::GetSequenceLength(ushort param_1,char param_2)

{
  char cVar1;
  int iVar2;
  int in_ECX;
  undefined1 uVar3;
  
  cVar1 = Demand(&param_2);
  if (cVar1 == '\0') {
    return 0;
  }
  iVar2 = CResRef::operator!=(&DAT_008c5cf8);
  if (iVar2 == 0) {
    iVar2 = *(int *)(in_ECX + 0xa8);
    if (*(int *)(iVar2 + 0x7e) == 0) {
      iVar2 = *(int *)(iVar2 + 0x54);
    }
    else {
      iVar2 = *(int *)(iVar2 + 0x58);
    }
  }
  else {
    iVar2 = *(int *)(*(int *)(in_ECX + 0xb8) + 0x58);
  }
  if (param_1 < *(byte *)(iVar2 + 10)) {
    iVar2 = CResRef::operator!=(&DAT_008c5cf8);
    if (iVar2 == 0) {
      uVar3 = *(undefined1 *)(*(int *)(*(int *)(in_ECX + 0xa8) + 0x60) + (uint)param_1 * 4);
    }
    else {
      uVar3 = *(undefined1 *)(*(int *)(*(int *)(in_ECX + 0xb8) + 0x60) + (uint)param_1 * 4);
    }
  }
  else {
    uVar3 = 0;
  }
  if (param_2 == '\0') {
    iVar2 = CResRef::operator!=(&DAT_008c5cf8);
    if (iVar2 != 0) {
      CResCellHeader::Release();
      return uVar3;
    }
    CResCell::Release();
  }
  return uVar3;
}
```

## Callers

- 0x4CA530 CGameStatic::CGameStatic (call at 0x4CA654)
- 0x4CA530 CGameStatic::CGameStatic (call at 0x4CA66A)
- 0x6A1F50 CGameAnimationTypeEffect::CGameAnimationTypeEffect (call at 0x6A21A9)
- 0x6A1F50 CGameAnimationTypeEffect::CGameAnimationTypeEffect (call at 0x6A23B3)
- 0x597EE0 CInfToolTip::Initialize (call at 0x597F96)
- 0x597EE0 CInfToolTip::Initialize (call at 0x597FAC)
- 0x5FBEF0 CScreenConnection::TimerSynchronousUpdate (call at 0x5FC052)
- 0x66A2D0 CScreenSpellbook::UpdateFlash (call at 0x66A2FE)
- 0x697D80 CUIControlButtonClock::TimerAsynchronousUpdate (call at 0x697DFE)
- 0x6A5850 CGameAnimationTypeTownStatic::SetSequence (call at 0x6A597A)
- 0x6A6CF0 CGameAnimationTypeAmbientStatic::SetSequence (call at 0x6A6E4A)
- 0x6A8780 CGameAnimationTypeAmbient::SetSequence (call at 0x6A8911)
- 0x6AC730 CGameAnimationTypeMonster::SetSequence (call at 0x6AD9A6)
- 0x6B0780 CGameAnimationTypeMonsterOld::SetSequence (call at 0x6B0974)
- 0x6B2130 CGameAnimationTypeMonsterLarge::SetSequence (call at 0x6B2322)
- 0x6B3F20 CGameAnimationTypeMonsterLarge16::SetSequence (call at 0x6B40F6)
- 0x6BC970 CGameAnimationTypeMonsterQuadrant::SetSequence (call at 0x6BCB9A)
- 0x6BF0F0 CGameAnimationTypeMonsterLayered::SetSequence (call at 0x6BF49F)
- 0x6C1EE0 CGameAnimationTypeMonsterLayeredSpell::SetSequence (call at 0x6C2232)
- 0x6C3D10 CGameAnimationTypeMonsterAnkheg::SetSequence (call at 0x6C3FEC)
- 0x6CDA00 CGameAnimationTypeCharacter::SetSequence (call at 0x6D0404)
- 0x6DFBB0 CGameAnimationTypeCharacterOld::SetSequence (call at 0x6E02FB)
- 0x6E7DF0 CGameAnimationTypeMonsterIcewind::SetSequence (call at 0x6E8101)
- 0x6EEE20 CGameAnimationTypeMonsterIcewindNew::SetSequence (call at 0x6EF368)
- 0x708280 CGameSprite::StartSpriteEffect (call at 0x70865C)
- 0x708280 CGameSprite::StartSpriteEffect (call at 0x70880E)
- 0x708280 CGameSprite::StartSpriteEffect (call at 0x7089C9)
- 0x708280 CGameSprite::StartSpriteEffect (call at 0x708BAD)
- 0x57CAC0 CProjectile850F9C::CProjectile850F9C (call at 0x57CDD5)
- 0x57CAC0 CProjectile850F9C::CProjectile850F9C (call at 0x57CDEF)
- 0x6B7660 CGameAnimationTypeMonsterMulti::SetSequence (call at 0x6B9B7D)
- 0x7105B0 CGameObject85BFE8::CGameObject85BFE8 (call at 0x710FE0)
- 0x7105B0 CGameObject85BFE8::CGameObject85BFE8 (call at 0x711297)
- 0x534C10 CProjectileShaft::AIUpdate (call at 0x534CAF)
- 0x57A970 CProjectile850DDC::sub_88 (call at 0x57AA57)
- 0x57EB30 CProjectileSunray::AIUpdate (call at 0x57EB98)
- 0x5357B0 CProjectile84E940::AIUpdate (call at 0x5359A6)

## Callees

- 0x77F820 CResCell::Release
- 0x77FE40 CResCellHeader::Release
- 0x78AB40 CResRef::operator!=
- 0x7AD490 CVidCell::Demand

## Notes
## Notes

Confirmed by differential emu (tools/emu/cases/c7adae0.py, 8/8 EQUAL).
Ours (src/CVidCell.cpp:339-360, ours body 0x820430-0x820493) is already
exact: Demand gate, unsigned WORD-vs-count-byte compare, stride-4
sequence-table byte read, gated release arm, BYTE return.

Exe shape (thiscall, ret 8):

- Demand 0x7ad490 at 0x7adae8 with VC6 arg-slot reuse --
  `lea eax,[esp+8]` 0x7adae0 passes the ADDRESS OF THE CALLER'S OWN
  bDemanded arg slot as Demand's BOOLEAN&; ours does the same with
  `lea eax,[ebp+0xc]` 0x82043a (call via ILT 0x40a81c).  FALSE arm:
  exe pops and `ret 8` returning Demand's al; ours has an explicit
  `xor al,al` 0x820443 -- identical because the Demand stub returns 0.
- Resref arm pick: CResRef::operator!= 0x78ab40 (ecx = this+0xBC via
  `lea ebp,[edi+0xbc]` 0x7adafd, arg &empty-global 0x8c5cf8) at
  0x7adb05.  Differ -> hdr = [pcur + 0x58] 0x7adb14; same -> dbl =
  [pRes + 0x7e] 0x7adb1f, hdr = [pRes+0x58] if dbl else [pRes+0x54]
  0x7adb26/0x7adb2b.  Ours picks via the out-of-line GetResBamHeader
  (ILT 0x41774c at 0x82044e) -- fixture stubs it inline_ok returning
  the same hdr cell the exe's picks land on (all five block slots
  aliased to one hdr/seqs pair).
- Count gate: `movzx dx, byte [eax+0xA]` 0x7adb2e (hdr+0xA =
  nSequences); arg WORD nSequence from [esp+0x14] 0x7adb33;
  `cmp si,dx` UNSIGNED `jae` 0x7adb74 -> nFrames = 0 (`xor bl,bl`
  0x7adb74).  Ours: `movzx eax, byte [eax+0xA]` 0x820457, same
  unsigned `jae` 0x82045e, `xor bl,bl` 0x820481.
- In-range read: exe re-picks seqs the same way (operator!= again
  0x7adb43; [pcur+0x60] via [esi&0xffff]*4 0x7adb52-5e / [pRes+0x60]
  0x7adb6c-6f).  Ours calls GetResSequences (ILT 0x41ba7c at
  0x820462, stubbed inline_ok -> seqs cell) then `mov bl,[eax+ecx*4]`
  0x82046a -- same stride-4 sequenceTableEntry_st {SHORT nFrames;
  WORD nStartingFrame;} first-byte read.
- Release arm: exe reads the bDemanded byte back from the arg slot
  `mov al,[esp+0x18]` 0x7adb76 (Demand may have updated it through
  the BOOLEAN&); 0 -> operator!= again 0x7adb85 and this=pcur call
  CResCellHeader::Release 0x77fe40 (0x7adb94) or this=pRes call
  CResCell::Release 0x77f820 (0x7adba8).  Ours calls its Release
  (ILT 0x4047e6 at 0x820473, stubbed inline_ok void) UNCONDITIONALLY
  -- the stub is filtered from lanes both sides, and in the demanded
  set the exe's `jne 0x7adbad` skips its call symmetrically.
- Return: `mov al,bl` 0x7adbae (exe) / 0x820479 (ours).  Declared
  'returns': 'u8' because the true return type is BYTE (mangle
  ?GetSequenceLength@CVidCell@@QAEEGE@Z, map row 0001:0041f430):
  upper eax bits are dead and differ by construction -- the exe's
  demanded path keeps the seqs block pointer's high bits into the
  final mov al,bl while ours' unconditional Release stub zeroes eax
  first; the compared low byte is identical in every set.

Fixture: this_size 0x120, pRes +0xA8 / pcur +0xB8 / resref +0xBC
(c7add80 idiom); pres+0x54/+0x58/+0x60, pcur+0x58/+0x60 all aliased
to one hdr/seqs pair so the exe's three pick arms and ours' two
stubs land identically; hdr+0xA = 3 sequences; stride-4 entries with
nFrames bytes 4/2/6.  Demand is the one PAIRED compared stub
(nargs 1 pop 4, ret inp['demand']); everything else inline_ok
single-side.  Kept writes 0/0 in all sets (pure read function).

Sets (8): A-same-undoubled (resdiff=0 dbl=0 dem=0 -> release via
pRes, nFrames 2); B-differ-resref (pcur blocks); C-same-doubled
(dbl=1 -> hdr=[pRes+0x58]); D-oob-at-count (nseq=3 == count -> 0);
E-oob-ffff (unsigned width -> 0); F-demanded (dem=1 -> no release);
G-demand-false (ret 0, calls 1/1); H-seq0 (first entry, nFrames 4).

Callers: CGameAnimationType*::SetSequence family, CGameSprite::
StartSpriteEffect (Bart's lane, read-only callers), CInfToolTip::
Initialize, CScreenConnection/CScreenSpellbook/clock UI -- no
changes needed anywhere; ours confirmed as-is.

## Emulation

- `A-same-undoubled`: EQUAL
- `B-differ-resref`: EQUAL
- `C-same-doubled`: EQUAL
- `D-oob-at-count`: EQUAL
- `E-oob-ffff`: EQUAL
- `F-demanded`: EQUAL
- `G-demand-false`: EQUAL
- `H-seq0`: EQUAL

Case module: tools/emu/cases/c7adae0.py

Exe (this = CVidCell, ret 8): VC6 arg-slot reuse -- Demand(&bDemanded)
gets the ADDRESS OF THE CALLER'S OWN bDemanded ARG SLOT (lea eax,[esp+8]
0x7adae0).  Demand 0x7ad490 FALSE -> pop edi; ret 8 with al = Demand's
return low byte (0).  Then CResRef::operator!= 0x78ab40 (this = this+0xBC,
arg &empty-global 0x8c5cf8) picks the header/sequences blocks:
  differ  -> hdr = [pcur 0xB8 + 0x58], seqs = [pcur + 0x60]
  same    -> dbl = [pRes 0xA8 + 0x7E]; hdr = [pRes+0x58] if dbl else
             [pRes+0x54]; seqs = [pRes+0x60]   (0x7adb0e-2b)
Count gate: movzx dx, byte [hdr+0xA] 0x7adb2e; arg nSequence (WORD,
[esp+0x14] after 4 pushes) cmp si,dx UNSIGNED jae 0x7adb74 -> nFrames
byte = 0.  In range (re-picking seqs the same way): nFrames = byte
[seqs + (nSequence & 0xffff)*4] 0x7adb5b/6f.  Release arm: byte
bDemanded ([esp+0x18], post-Demand slot read 0x7adb76) == 0 ->
operator!= again -> this=pcur call 0x77fe40 (0x7adb94) else this=pRes
call 0x77f820 (0x7adba8); both leaves inline_ok here.  Return al = bl =
the sequence's nFrames byte (0x7adbae).

Ours (0x85F000, ebp frame, src/CVidCell.cpp:339-360; addresses of the
build at the second read): identical shape -- Demand via ILT 0x40c1da
with &[ebp+0xc] (same arg slot, 0x85f00a), FALSE arm explicit xor al,al
0x85f013 (0 vs exe's Demand-al -- Demand stub ret 0 makes both 0);
GetResBamHeader 0x41b4cd 0x85f01e / GetResSequences 0x4203ab 0x85f032
stubbed inline_ok returning the SAME hdr/seqs cells the exe's block picks
land on (fixture aliases every slot: pres+0x54, pres+0x58, pres+0x60,
pcur+0x58, pcur+0x60); same movzx byte [eax+0xa] count gate 0x85f027,
same unsigned jae 0x85f02e, same byte [eax + n*4] 0x85f03a; Release
0x4051af 0x85f043 inline_ok void.  No field map: CVidCell offsets
identical both sides (c7add80 precedent).

SETS cover: same-resref undoubled (resdiff=0, dbl=0, hdr=pRes+0x54),
differ-resref (pcur blocks), same-resref doubled (dbl=1 -> pRes+0x58),
out-of-range == count (jae taken), out-of-range 0xffff (unsigned
width), demanded (no release), demand-false (return 0), and nSequence 0
(first entry).

Second read (listing 0x7ADAE0-0x7ADBC0 against the source and our
0x85F000): same.  What the eight sets above could NOT see: they stub
ours' GetResBamHeader, GetResSequences and CVidCell::Release inline_ok,
so on our side neither the three-way header pick, nor the sequences pick,
nor the choice between the header cell's and the resource cell's Release
ever ran, and the leaf Release calls were inline_ok on both sides (not
even the receiver compared).  The 'real' sets run them: ours'
GetResBamHeader (0x85EF10), GetResSequences (0x85EFC0) and CVidCell::Release
(0x85F240) un-stubbed, the resref test both share real on both sides
(ours CResRef::operator!= 0x72D5A0, exe 0x78AB40, reading the empty
string at 0x8C5CF8); only the leaves are stubbed -- CResCellHeader::Release
(exe 0x77FE40, ours 0x72A6E0) and CResCell::Release (exe 0x77F820, ours
0x729E10) -- inline_ok OFF, receiver unmasked.  Each pick slot owns a cell
(pRes+0x54: nSequences 0x11; pRes+0x58: 0x22; pcur+0x58: 0x33) and a
sequence table (pRes+0x60, pcur+0x60; stride 4, entry k nFrames = 0x0100+k
resp. 0x8200+0x40+k: the high byte is NOT what is returned).  So the gate
names the header slot and the returned byte the table: R1 -> 1, Release(pRes);
R2 / R3 (m_bCacheHeader 1 and 0x100, a dword test) -> 1; R4 -> 0x41,
Release(pcur); R8 nSequence 0x11 -> 0 (undoubled) but R9 -> 0x11 (doubled
slot); R10 nSequence 0x33 -> 0 in the pcur slot (== its count); R11 ->
0x43 (pcur entry 3 = 0x8243); R12 pRes entry 2 = 0xFF02 -> 2 (a byte, not
the word); R13 nSequence 0xFFFF -> 0.  R5-R7: demanded (the byte, no
Release) / demand FALSE (0).  Controls, each on our side only: nSequences
0x34 in the pcur slot -> R10 DIFF (0x73 vs 0); pcur+0x60 pointed at the
pRes table -> R4, R5, R11 DIFF (0x01 / 0x03 vs 0x41 / 0x43); the eight old
sets stay EQUAL in both.  Still not tested: the leaf Release bodies,
Demand's body, our NULL guard on the header cell (0x85F268). The callees are stand-ins that record their
receiver and arguments; what the function writes is compared byte by byte.

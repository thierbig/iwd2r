"""0x52E230 CProjectileExplodingWeapon::CProjectileExplodingWeapon() --
the SPFIREBL fireball-burst carrier (vtable 0x84DC68, evidence
docs/evidence/52E230.md; DecodeProjectile types 104/204; c52fc20.py is
the family fixture one leaf down and carries the full stubbing
rationale -- CResRef temp built IN PLACE by the real 0x78A9D0 and
forwarded implicitly to the by-value base-ctor slot, the empty
m_fireSoundRef op= left real on both sides).

Vanilla (exe disasm, listing /tmp/nsb3/exe-52E230.txt): SEH frame; temp
CResRef("SPFIREBL") through the real 0x78A9D0 at [esp] (0x52e256/5f)
forwarded IMPLICITLY -- the temp already sits where the by-value arg
belongs, `call 0x52cce0` (0x52e266) with no pushes; leaf vtable
0x84DC68 (0x52e278); m_animation(+0x192)->SequenceSet(0) 0x7AE290
(0x52e27e); master chain `mov ecx,[0x8cf6dc]; mov ecx,[ecx+0x1c54]; add
ecx,0x3672` INLINED (0x52e283-8e) -> m_palette(+0x19A).SetRange(0, 0x43,
master) 0x7BF7D0 (0x52e2a0); m_animation->SetPalette(&m_palette)
0x7AE300 (0x52e2ac); leaf stores +0x1CA=0xf (0x52e2ba) +0x1CE=0xb
(0x52e2ce) BYTE +0x4BA=0x43 (0x52e2de) +0x1BE=0 (0x52e2e5) +0x1C2=0
(0x52e2eb) +0x1C6=1 (0x52e2f1) WORD +0x1D2=0x80 (0x52e2fb) +0x1D4=0
(0x52e304) WORD +0x1D8=0x10 (0x52e30a); the m_fireSoundRef op= pushes
(0x8c5cf8 "" at 0x52e2c5, lea eax,[esp+0x18] -> the zeroed SEH scope
slot at 0x52e2ca) interleave early but `call 0x78ad40` executes late
(0x52e317) after the flag stores -- store ORDER only, invisible to the
compare (final_state); m_speed WORD +0x70 `shl dx,1` (0x52e2d4/313);
trail seven 0x41 bytes +0x4B2..+0x4B8 (0x52e31c-32e) + BYTE +0x4B9=0
(0x52e338); WORD +0x2A4=0x4E AGAIN (0x52e33f -- the base ctor already
stored it; ours keeps the redundant store, src/CProjectile.cpp:3351);
eax = this, bare ret (0x52e348).  Ours (src/CProjectile.cpp:3320-3410,
body 0x6bc2c0): identical callee set and store set through the family
ILTs -- CResRef ctor 0x6efe60 builds the prvalue DIRECTLY in the
base-ctor parameter slot (MSVC 2022 guaranteed copy elision; VC6's
in-place temp + implicit forwarding is the same object with the same
bytes, and the stubbed base's two recorded arg dwords witness the
identical "SPFIREBL" content -- the resref-bytes witness), base
0x6bbfa0 (two content-dword pushes, pop 8), SequenceSet/SetRange/
SetPalette via the mapped members, op= 0x6effb0 one-arg form with "",
speed `add ax,ax` = same <<1, trail/child stores at the mapped offsets.

this_size 0x4BC -- the decoder's operator-new size (evidence 52E230.md:
the base 0x4B2 plus the nine tail BYTEs); no members of ours past that
(our_end 1261 < 0x4BC).  field_mapped carries the tail stores through
the header's exe comments (m_trailColorRanges /* 04B2 */ / m_trailTick
/* 04B9 */ / m_explodeColorRange /* 04BA */, m_childProjectileType
/* 02A4 */; the standing +0x16 family drift puts ours at
0x4E4/0x4EB/0x4EC/0x2CC).  vptr_norm: the exe stamps 0x84DC68, ours
0xC62070 -- both vtable writes land in own-image zap and compare as
equal kept (this,0,4,0).  No CString in this leaf: m_sVisualEffect
stays at its base-ctor value, so no strings lane.

The zap also misfires on the trail: ours' `memset(m_trailColorRanges,
0x41, 7)` compiles to TWO INLINE dword stores (0x6bc3c8 `mov eax,
0x41414141; mov [edi+0x4e4],eax` + 0x6bc3d8 `mov dword
[edi+0x4e8],0x414141`, hexdump-verified -- no memset call), and the
fused second dword writes trail bytes 4..6 AND m_trailTick=0 in one
store (MSVC elided the separate `m_trailTick = 0` because the dword
covers it).  Its VALUE 0x414141 lands inside ours' own image span
(base 0x400000), so vptr_norm zeroes it in the compare snapshot while
the exe's word 0x4141 + BYTE 0x41 trail stores (values < 0x400000)
survive -> a phantom 3-byte final-state DIFF at +0x4e8..+0x4ea.  The
emulated memory itself is correct on both sides (41 41 41 41 41 41 41
00 at ours 0x4e4..0x4eb == exe 0x4b2..0x4b9, probe-verified), so this
is a compare-layer misclassification of a data immediate as a vtable
pointer -- the run_case docstring's 0x52CCE0 m_strikeRange/
m_preCheckRange case exactly: vptr_keep_members names both members and
run.py coalesces the touching 7+1-byte ranges into one 8-byte span per
side, so the fused dword (ours 0x4e4..0x4e7 also inside) and the exe's
dword+word+byte split all compare by value.

SetRange/SetPalette are pinned STRICTER than the family's inline_ok
(c52fc20 had to drop the whole call record): ECX holds &m_palette at
per-side offsets -> mask 0; the three SetRange stack args (0, 0x43,
master&) all compare -- master is the c5319a0/c52fc20 task-76b
fake-game rule: exe inline pushes game+0x3672, ours runs the REAL
GetObjectGame/GetMasterBitmap pair with ours' [chitin + m_pObjectGame]
seeded to fake = game + (EXE_MASTER 0x3672 - ours m_rgbMasterBitmap
0x3624, both resolved live via layout.our_offsets) so the real
GetMasterBitmap lea lands on the SAME pointer; SetPalette's ECX is the
m_animation vidcell sentinel (compared), its &m_palette arg1 masked.
A here-DIFF that is not a real divergence falls back to the family
inline_ok -- but the constants are part of the port and deserve the
pin.  The 0x78AD40 op= parity question is already settled in the
evidence front matter (task81 waiver): the exe's two-push staging with
the late 0x52e317 call is the spelled `m_fireSoundRef = ""`, both
sides write eight zero bytes into m_fireSoundRef, compared mapped.
(NB the evidence file's callee list still says the CResRef ctor is
0x78A860 -- stale; the fresh disassembly calls 0x78A9D0, which is what
runs unstubbed here.)

KNOWN-ABSORBED (not a new finding): ours' CInfGame m_rgbMasterBitmap
sits at 0x3624 vs exe 0x3672, net -78, bisected to CRuleTables -28
(exe next-member 0x1B58 vs ours 0x1B3C) + CMultiplayerSettings +6
(ours 0xCC vs exe 0xC6) + CInfButtonArray -58 (ours 0x19B0 vs exe
0x19EA).  Site 3 is Bart-lane (skipped), site 2 is multiplayer-lane
(no-multiplayer project), and a partial fix would ripple like the
historic 47-rows layout break -- so the drift stays and the family
fixture absorbs it live through the fake game above.

Verdicts land at EQUAL(state,layout), not EQUAL(layout): final state,
stub calls and return all compare equal, but the two schedulers
interleave the leaf stores differently (VC6: field_1CA/1CE, palette
byte, 1BE..1D8, speed, op=; MSVC 2022: speed first, then
1CA/1D2/1D8/1CE, palette byte, 1BE..1C6, 1D4) -- argument/store
evaluation order is C++-unspecified and the family fixture 52CCE0
carries the same verdict shape.

SETS seed m_speed with the *2 edges (0 -> 0; 3 -> 6; WORD 0x8000
self-wraps to 0x0000 AND doubles as the missing-store detector -- a
skipped ours store would leave the seeded 0x8000 against the exe's 0;
0xFFFF -> 0xFFFE; 0x4000 -> 0x8000, the wrap into SHORT-negative).  Set 6 (second read,
2026-12-29) starts the WHOLE object as 0xA5: the ctor has no branch and no
loop (0x52E230-0x52E356 read instruction by instruction against
src/CProjectile.cpp:3443 -- every store, call and constant the same), so
the only thing sets 1-5 could not see was a store of 0 that one side
leaves out (blk_alloc zero-fills the object): field_1BE, field_1C2,
field_1D4, m_trailTick and the eight zero resref bytes of the real op=
0x78AD40 are now proven on both sides (final_state replays onto
this_init, which is re-snapshotted after the fill; a one-sided fill is a
DIFF).  Not tested: the base ctor 0x52CCE0 body (stubbed, records the two
resref dwords), the callee bodies of SequenceSet/SetRange/SetPalette,
the SEH unwind.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (0x52e283-0x52e28e): the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectileExplodingWeapon::CProjectileExplodingWeapon',
    'short': 'CProjectileExplodingWeapon::ctor',
    'exe': 0x52E230,
    'ours': 'CProjectileExplodingWeapon::CProjectileExplodingWeapon',
    'convention': 'thiscall',
    'this_class': 'CProjectileExplodingWeapon',
    'this_size': 0x4BC,
    'members': ('m_speed', 'm_fireSoundRef', 'm_animation',
                'field_1BE', 'field_1C2', 'field_1C6', 'field_1CA',
                'field_1CE', 'field_1D2', 'field_1D4', 'field_1D8',
                'm_childProjectileType', 'm_trailColorRanges',
                'm_trailTick', 'm_explodeColorRange'),
    'field_mapped': True,
    'vptr_norm': True,
    # trail data compares by value: ours' fused second trail dword has
    # VALUE 0x414141 (inside ours' image span) and would be zapped by
    # vptr_norm -- see the docstring; coalescing needs BOTH names (7+1
    # touching bytes -> one 8-byte span covering the fused store)
    'vptr_keep_members': ('m_trailColorRanges', 'm_trailTick'),
    'extra': {'base_orig': 0x52CCE0,
              'base_ours': ('map', '??0CProjectileExploding@@QAE@VCResRef@@@Z'),
              'seqset_orig': 0x7AE290,
              'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
              'setrange_orig': 0x7BF7D0,
              'setrange_ours': ('map',
                                '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
              'setpalette_orig': 0x7AE300,
              'setpalette_ours': ('map',
                                  '?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    # set6: every byte of the object starts 0xA5 before the ctor runs
    # (blk_alloc zero-fills, so a zero store one side leaves out -- the four
    # FALSE/0 members, the trail tick, the eight zero resref bytes of the
    # real op= 0x78AD40 -- was invisible in sets 1-5); m_speed, m_animation
    # and the planted chain are written over it below
    if inp.get('seed'):
        m.set_this(0, b'\xa5' * size)
    m.set_this(off['m_speed'], struct.pack('<H', inp['speed'] & 0xFFFF))
    m.set_this(off['m_animation'],
               struct.pack('<I', ctx['sent']['vidcell']))
    # final_state replays the write log onto the this_init snapshot taken in
    # Machine.__init__ (all zero): re-snapshot after the fill, else the seed
    # is invisible to the compare
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    # master-bitmap chain (c5319a0/c52fc20): task-76b layout rule -- no
    # ours-side member offset hard-coded.  The exe inline is `mov
    # ecx,[g_chitin]; mov ecx,[ecx+0x1C54]; add ecx,0x3672`; ours runs the
    # real GetObjectGame/GetMasterBitmap pair, so the fixture seeds ours'
    # [chitin + m_pObjectGame] with a fake game chosen so the real
    # GetMasterBitmap's `lea eax,[ecx+m_rgbMasterBitmap]` returns the SAME
    # pointer the exe's inline pushes (fake = game + EXE_MASTER - ours
    # m_rgbMasterBitmap, both resolved live).
    game = blk_alloc(0x4000)               # covers the +0x3672 member either way
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER,
                       struct.pack('<I', game))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        master = layout.our_offsets(pdb, 'CInfGame')['m_rgbMasterBitmap'][0]
        m.uc.mem_write(chitin + gog,
                       struct.pack('<I', game + (EXE_MASTER - master)))
    # base ctor records the two forwarded CResRef temp dwords (nargs 2,
    # pop 8) -- the resref-bytes witness, c5806c0's waiver; the real
    # CResRef ctor 0x78A9D0 / op= 0x78AD40 pair runs UNSTUBBED on both
    # sides (c52fc20 precedent)
    m.add_stub({'name': 'CProjectileExploding::CProjectileExploding',
                'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    # stricter than the family inline_ok: ECX = &m_palette (per-side,
    # mask 0); the three stack args (0, 0x43, master&) all compare --
    # master is equal via the fake-game planting above
    m.add_stub({'name': 'CVidPalette::SetRange', 'kind': 'code',
                'addr': addrs['setrange_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None]})
    # ECX = m_animation = the vidcell sentinel (compared); arg1 =
    # &m_palette at per-side offsets (mask 0)
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['setpalette_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0]})
    return m


SETS = {
    'set1-speed0': dict(speed=0),
    'set2-speed-pos': dict(speed=3),        # 3 -> 6
    # WORD 0x8000 self-wraps to 0x0000; also the missing-store detector:
    # a skipped ours store would leave the seeded 0x8000 vs exe's 0
    'set3-speed-neg': dict(speed=-32768),
    'set4-speed-max': dict(speed=0xFFFF),   # -1 as SHORT: 0xFFFE after *2
    'set5-speed-wrap': dict(speed=0x4000),  # wraps to 0x8000 (SHORT-neg)
    # whole object 0xA5: every store of the ctor must land on both sides
    'set6-seed-a5': dict(speed=0x2A, seed=0xA5),   # 0x2A -> 0x54
}

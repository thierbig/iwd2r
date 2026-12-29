"""0x52E9F0 CProjectileExplodingFlame::CProjectileExplodingFlame() --
the SPFLMARR flame-arrow carrier (vtable 0x84DCF4, evidence
docs/evidence/52E9F0.md; DecodeProjectile type 3; c52e230.py is the
sibling-leaf fixture one member over and carries the full stubbing
rationale -- CResRef temp built IN PLACE by the real 0x78A9D0 and
forwarded implicitly to the by-value base-ctor slot, the empty
m_fireSoundRef op= left real on both sides).

Vanilla (exe disasm, evidence 52E9F0.md listing): SEH frame; temp
CResRef("SPFLMARR", 0x8AD0A0) forwarded IMPLICITLY to `call 0x52cce0`
(CProjectileExploding::CProjectileExploding, CResRef by value); leaf
vtable 0x84DCF4; m_animation(+0x192)->SequenceSet(0) 0x7AE290; master
chain `mov ecx,[0x8cf6dc]; mov ecx,[ecx+0x1c54]; add ecx,0x3672`
INLINED -> m_palette(+0x19A).SetRange(0, 0x43, master) 0x7BF7D0 then
SetRange(2, 0x39, master) -- the TWO-range recolour (the weapon leaf
has one range); m_animation->SetPalette(&m_palette) 0x7AE300; speed
WORD +0x70 `imul cx,cx,3` -- TRIPLED (signed 16-bit, wraps at 0x10000;
the weapon leaf doubles); the four clears DWORD +0x1BE/+0x1C2/+0x1C6/
+0x1D4 = 0 (the weapon stores 0x1C6=1 -- here untinted AND unmirrored);
WORD +0x1D8 = 0x10; the m_fireSoundRef op= "" (0x78AD40 on +0x152)
pushes interleave early but `call` executes late (0x52EACB, the task81
waiver in the evidence front matter) -- store ORDER only, invisible to
the compare; trail seven 0x41 bytes +0x4B2..+0x4B8 + BYTE +0x4B9=0; WORD
+0x2A4=0x4E AGAIN (the base ctor already stored it); eax = this, bare
ret.  NO +0x1CA/+0x1CE/+0x1D2 tint stores and NO +0x4BA explode-colour
byte (the weapon's; the flame's op-new size 0x4BA ends at the tick --
Task 79's table row 53).  Ours (src/CProjectile.cpp:3379, body via the
family ILTs): identical callee set and store set -- base ctor stub
records the two forwarded "SPFLMARR" temp dwords (the resref-bytes
witness), SequenceSet/SetRange x2/SetPalette via the mapped members,
`m_speed = static_cast<SHORT>(m_speed * 3)` (low-16 truncation, the
imul's wrap), four FALSE clears, 0x10 dirs, op= "" real unstubbed,
memset trail + tick 0, child type re-store (src/CProjectile.h:173 class,
trail at exe 0x4B2/0x4B9 comments, ours after the base).

this_size 0x4BA -- the decoder's operator-new size; no members past it
either side (family sizing max(this_size, our_end)).  field_mapped
carries the trail stores through the header's exe comments.  vptr_norm:
exe stamps 0x84DCF4, ours its own -- both own-image zaps compare kept.
vptr_keep_members ('m_trailColorRanges', 'm_trailTick'): ours'
`memset(...,0x41,7); m_trailTick = 0` compiles to TWO INLINE dword
stores, the second FUSED over trail bytes 4..6 AND the tick (value
0x414141 sits inside ours' image span and vptr_norm would zap it while
the exe's word+byte split survives -- the c52e230 phantom, coalesced
into one 8-byte span per side by run.py).

SetRange is pinned STRICTER than the family inline_ok: ECX = &m_palette
per-side (mask 0); ALL SIX stack args compare (0, 0x43, master&) and
(2, 0x39, master&) -- master equal via the task-76b fake-game rule:
exe inline pushes game+0x3672, ours runs the REAL GetObjectGame/
GetMasterBitmap pair with ours' [chitin + m_pObjectGame] seeded to
fake = game + (EXE_MASTER 0x3672 - ours m_rgbMasterBitmap, both
resolved live via layout.our_offsets).  The -78 CInfGame
m_rgbMasterBitmap drift is the family KNOWN-ABSORBED (c52e230
docstring).  SetPalette ECX = the m_animation vidcell sentinel
(compared), &m_palette arg1 masked.

Verdicts land at EQUAL(state[,layout]) like c52e230: final state, stub
calls and return compare, but the schedulers interleave the leaf stores
(VS the exe's order) -- argument/store evaluation order is C++-
unspecified and the family fixture 52CCE0 carries the same shape.

SETS seed m_speed with the *3 edges (0 -> 0; 1 -> 3; WORD 0x8000
self-wraps to 0x8000 (-32768*3 = -98304, low 16 bits) AND doubles as
the missing-store detector -- a skipped ours store would leave the
seeded 0x8000 against the exe's 0x8000?  no -- against NOTHING: exe
also seeds 0x8000; the detector is 0xFFFF -> 0xFFFD (-1*3), a skipped
store leaves 0xFFFF; 0x2AAB -> 0x8001 wraps into SHORT-negative).
Everything else this ctor stores is unconditional, so the zeroed emu
`this` is the missing-store detector for the whole tail.  (Wrong, see set 6.)

Set 6 (second read, 2026-12-29): the whole object starts 0xA5.  The ctor
was read again instruction by instruction (0x52E9F0-0x52EB0A against
src/CProjectile.cpp:3474): same stores, calls and constants, and no
branch -- the only thing sets 1-5 could not see was a store of 0 that one
side leaves out, because blk_alloc zero-fills the object (a missing store
leaves 0, the value the exe writes).  With the fill -- final_state
replays onto this_init, re-snapshotted after the seeds -- field_1BE,
field_1C2, field_1C6, field_1D4, m_trailTick and the eight zero resref
bytes of the real op= 0x78AD40 are proven on both sides; a one-sided
fill is a DIFF.  Not tested: the base ctor 0x52CCE0 body (stubbed,
records the two resref dwords), the callee bodies of SequenceSet /
SetRange / SetPalette, the SEH unwind.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (evidence 52E9F0.md: the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# -- same two as every exploding-family leaf).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectileExplodingFlame::CProjectileExplodingFlame',
    'short': 'CProjectileExplodingFlame::ctor',
    'exe': 0x52E9F0,
    'ours': 'CProjectileExplodingFlame::CProjectileExplodingFlame',
    'convention': 'thiscall',
    'this_class': 'CProjectileExplodingFlame',
    'this_size': 0x4BA,
    'members': ('m_speed', 'm_fireSoundRef', 'm_animation',
                'field_1BE', 'field_1C2', 'field_1C6', 'field_1D4',
                'field_1D8', 'm_childProjectileType', 'm_trailColorRanges',
                'm_trailTick'),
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
    # set6-seed-a5: every byte of the object starts 0xA5 before the function runs
    # (blk_alloc zero-fills, so a store of 0 that one side leaves out was
    # invisible); the member seeds and plants below are written over it
    if inp.get('seed'):
        m.set_this(0, b'\xa5' * (size))
    off = ctx['off'][side]
    m.set_this(off['m_speed'], struct.pack('<H', inp['speed'] & 0xFFFF))
    m.set_this(off['m_animation'],
               struct.pack('<I', ctx['sent']['vidcell']))
    # master-bitmap chain (c5319a0/c52fc20/c52e230): task-76b layout rule --
    # no ours-side member offset hard-coded.  The exe inline is `mov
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
    # pop 8) -- the "SPFLMARR" resref-bytes witness, c5806c0's waiver; the
    # real CResRef ctor 0x78A9D0 / op= 0x78AD40 pair runs UNSTUBBED on both
    # sides (c52fc20/c52e230 precedent)
    m.add_stub({'name': 'CProjectileExploding::CProjectileExploding',
                'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    # stricter than the family inline_ok: ECX = &m_palette (per-side,
    # mask 0); all six stack args compare -- (0, 0x43, master&) and
    # (2, 0x39, master&), master equal via the fake-game planting above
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
    # final_state replays the write log onto the this_init snapshot taken in
    # Machine.__init__ (all zero): re-snapshot after every seed, else the fill
    # is invisible to the compare (a one-sided fill must read as a DIFF)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    'set1-speed0': dict(speed=0),
    'set2-speed-pos': dict(speed=1),        # 1 -> 3
    # WORD 0x8000 self-wraps (-32768*3 low 16 = 0x8000)
    'set3-speed-neg': dict(speed=-32768),
    # -1*3 = 0xFFFD; the missing-store detector: a skipped ours store
    # leaves the seeded 0xFFFF against the exe's 0xFFFD
    'set4-speed-max': dict(speed=0xFFFF),
    'set5-speed-wrap': dict(speed=0x2AAB),  # 10923*3 = 32769 -> 0x8001

    # whole object 0xA5 (second read): every store of the function must land on both sides
    'set6-seed-a5': dict(speed=0x2A, seed=0xA5),
}

"""0x532CA0 CProjectileSPBRNHND::CProjectileSPBRNHND() -- the SPBRNHND
projectile leaf (vtable 0x84E69C, evidence docs/evidence/532CA0.md;
listings /tmp/nsb3/exe-532CA0.txt / ours-532CA0.txt): a CProjectileBAM
on the SPBRNHND animation, full palette SetRange(0, 0x47) off the
master bitmap, `field_E6 |= 8`, m_fireSoundRef = "", the five tail
zero/0x10 stores, WORD m_animationLifetime = 0x37 (55), m_callBackProjectile
= INVALID_INDEX, m_sVisualEffect = "", INVALID_INDEX again at field_182,
field_174 = 0x17, field_178 = 0x32.  Fixture = c52e230's build skeleton
(fake-game master chain, strict SetRange/SetPalette arg_masks, real
CResRef pair) + c52fc20's string lane (this very member, m_sVisualEffect).

this_size 0x2A2 -- the decoder's operator-new size (evidence 532CA0.md
lines 134-136: `push $0x2a2; call 0x7fc95b`, NULL-checked, ctor called
on it; WORD +0x2A0 is the last member, src/CProjectileBAM.h:424
`/* 02A0 */ WORD m_animationLifetime;`, named by the leaf because the
BAM ctor leaves +0x2A0 to its subclasses).  Ours runs one family-drift
step deeper: the same member sits at 0x2C8..0x2CA, so build() uses the
family `max(this_size, our_end)` sizing.

NEEDS-STATE: the master chain `mov eax,[0x8cf6dc]; mov ecx,[eax+0x1c54];
add ecx,0x3672` (0x532cf3-fe) is the task-76b fake game -- ours runs the
REAL GetObjectGame/GetMasterBitmap pair with [chitin + m_pObjectGame]
seeded so the real `lea eax,[ecx+m_rgbMasterBitmap]` lands on the SAME
pointer the exe's inline pushes (fake = game + EXE_MASTER 0x3672 - ours
m_rgbMasterBitmap, both offsets resolved live via layout.our_offsets;
the -78 CInfGame m_rgbMasterBitmap drift 0x3624-vs-0x3672 is the family
KNOWN-ABSORBED, c52e230 docstring).  INVALID_INDEX needs NO planting:
exe reads its .data static 0x851878 twice, ours its own 0xC56844 twice,
and both PEs really hold 0xFFFFFFFF there (pefile-verified this
worktree's binaries); 0xFFFFFFFF is above both image spans so
vptr_norm keeps the stores and they compare by value.

The two string seams run as c52fc20's lane: `m_sVisualEffect = ""` is
operator-spelled on both sides (exe 0x7FCD57 at 0x532d82, ours 0x420243)
but NEITHER can run real -- ours' compat CString op=("") goes
Assign->Release->std::free(NULL), a CRT call the emu cannot execute
(machine.py's 'free' action documents exactly this lane) -- so both are
stubbed with assign_ecx and the CASE['strings'] lane compares the
member by CONTENT (both decode "").  The stub's pointer store lands in
own image on each side and vptr_norm zaps it symmetrically.  The lane's
ours offset is patched LIVE in build() from layout.our_offsets -- the
CASE literal below is a validation-time placeholder only (machine.py
validates the ints before build() and consumes the lane after both
builds, c4f8fa0 precedent).  m_fireSoundRef = "" is the SAME waiver
shape: exe 0x78AD40 op= at 0x532d61, ours 0x407405 -- but CResRef is
the plain 8-byte struct op with no CRT, so ctor 0x78A9D0 + op= 0x78AD40
run REAL UNSTUBBED on both sides (c52fc20/c52e230 precedent), writing
eight zero bytes into the mapped member.  Both operator-spelled
assignments are already covered by the task81 parity waiver in
docs/evidence/532CA0.md's front matter (checker cannot token-match
operator= call syntax; no named game call missing).

Stub pins (c52e230's strict form, constants are part of the port):
base ctor nargs 2/pop 8 records the forwarded CResRef temp dwords (exe
builds the temp IN PLACE at [esp] via the real 0x78A9D0 and calls the
base with no pushes; ours' MSVC 2022 guaranteed copy elision builds the
prvalue directly in the parameter slot and pushes -- same two dwords,
the "SPBRNHND" witness); SequenceSet(0) nargs 1/pop 4; SetRange ECX =
&m_palette per-side (mask 0) with all three stack args compared (0,
0x47, master& -- master equal via the fake game); SetPalette ECX = the
m_animation vidcell sentinel (compared), &m_palette arg masked.  No
vptr_keep_members: every other data immediate here is small or the
0xFFFFFFFF above both spans, so nothing else trips the zap.

Verdict shape: expect EQUAL(state,layout) like c52e230/52CCE0 -- final
state, stub calls and return all compare, but the schedulers interleave
(the exe stores its vtable BEFORE SequenceSet at 0x532ce8, ours AFTER;
exe orders 1BE..1D8 then op=/0x2A0/0x17E, ours 1E0..1FC then
0x2C8/0x1A0; field_174/178 tail the same on both) and argument/store
evaluation order is C++-unspecified.  eax = this on both sides,
'returns': 'ptr'.

SETS sweep field_E6's read-modify-write edges (seeded per set; the ctor
is its only reader): 0 -> 8 (the real decoder-fresh value), 0x8 -> 0x8
(idempotent -- bit already set), 0xF7 -> 0xFF, 0x07 -> 0x0F (low-bit
neighbours must survive), 0xFFFFFFF7 -> 0xFFFFFFFF (the OR absorbs into
all-ones).  Everything else this ctor stores is unconditional, so the
zeroed emu `this` is the missing-store detector for the whole tail.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (0x532cf3-0x532cfe): the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# (CInfGame::m_rgbMasterBitmap, src/CInfGame.h frozen header comment).
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectileSPBRNHND::CProjectileSPBRNHND',
    'short': 'CProjectileSPBRNHND::ctor',
    'exe': 0x532CA0,
    'ours': 'CProjectileSPBRNHND::CProjectileSPBRNHND',
    'convention': 'thiscall',
    'this_class': 'CProjectileSPBRNHND',
    'this_size': 0x2A2,
    'members': ('m_animation', 'field_E6', 'm_fireSoundRef',
                'field_1BE', 'field_1C2', 'field_1C6', 'field_1D4',
                'field_1D8', 'm_animationLifetime', 'm_callBackProjectile',
                'm_sVisualEffect', 'field_182', 'field_174', 'field_178'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane (c52fc20): m_sVisualEffect, compared by CONTENT; the
    # ours offset is patched live in build() -- placeholder passes the
    # run_case int validation only
    'strings': [{'orig': 0x17E, 'ours': 0}],
    'extra': {'base_orig': 0x52AD60,
              'base_ours': ('map', '??0CProjectileBAM@@QAE@VCResRef@@@Z'),
              'seqset_orig': 0x7AE290,
              'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
              'setrange_orig': 0x7BF7D0,
              'setrange_ours': ('map',
                                '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
              'setpalette_orig': 0x7AE300,
              'setpalette_ours': ('map',
                                  '?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z'),
              'cstr_assign_orig': 0x7FCD57,
              'cstr_assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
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
    m.set_this(off['m_animation'],
               struct.pack('<I', ctx['sent']['vidcell']))
    m.set_this(off['field_E6'],
               struct.pack('<I', inp['e6'] & 0xFFFFFFFF))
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
        # string lane ours-side offset, live (c52fc20/c4f8fa0): never
        # hard-coded -- see the CASE['strings'] note
        CASE['strings'][0]['ours'] = layout.our_offsets(
            pdb, CASE['this_class'])['m_sVisualEffect'][0]
    # base ctor records the two forwarded CResRef temp dwords (nargs 2,
    # pop 8) -- the resref-bytes witness; the real CResRef ctor 0x78A9D0 /
    # op= 0x78AD40 pair runs UNSTUBBED on both sides (c52fc20/c52e230
    # precedent -- plain 8-byte struct ops, no CRT)
    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    # ECX = &m_palette (per-side, mask 0); the three stack args (0, 0x47,
    # master&) all compare -- master is equal via the fake-game planting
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
    # m_sVisualEffect = "": ours' compat op= hits std::free (CRT), exe's
    # 0x7FCD57 stubbed for symmetry -- content compared by the strings lane
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cstr_assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    return m


SETS = {
    # the decoder-fresh zero: 0 | 8 = 8
    'set1-e6-0': dict(e6=0x00000000),
    # bit already set: idempotent OR
    'set2-e6-bit3': dict(e6=0x00000008),
    # low-bit neighbours survive: 0x07 -> 0x0F
    'set3-e6-07': dict(e6=0x00000007),
    # 0xF7 -> 0xFF
    'set4-e6-f7': dict(e6=0x000000F7),
    # the OR absorbs into all-ones
    'set5-e6-neg': dict(e6=0xFFFFFFF7),
}

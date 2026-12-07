"""0x5300E0 CProjectile84DF1C::CProjectile84DF1C() -- DecodeProjectile type
79, the secondary projectile of every CProjectileArea (vtable 0x84DF1C,
evidence docs/evidence/5300E0.md; decoder op-new 0x2A0 at 0x520F7D).
Family shape shared with CProjectileAxe 0x531BE0 (c531be0.py carries the
CString-op= rationale) -- this row ADDS the master-palette recolour pair
that the Axe lacks.

Vanilla (exe disasm): SEH frame; temp CResRef("SPFIREBL", 0x8ACEFC) via
the real 0x78A9D0, forwarded BY VALUE to the CProjectileBAM base ctor
0x52AD60 (stubbed both sides: 2 dword args, pop 8, ret ecx); leaf
vtable 0x84DF1C stamped; m_animation(+0x192, seeded vidcell sentinel)
-> SequenceSet(0) 0x7AE290; master chain `mov eax,[0x8cf6dc]; mov ecx,
[eax+0x1c54]; add ecx,0x3672` INLINED -> m_palette(+0x19A).SetRange(0,
0x43, master) 0x7BF7D0 -- ONE range (the exploding flame 0x52E9F0 has
two); m_animation->SetPalette(&m_palette) 0x7AE300; +0x1DE = 0
(invisible); WORD +0x1D8 = 0x10; m_callBackProjectile(+0x7A) =
[0x851878] and +0x182 = [0x851878] (INVALID_INDEX, verified 0xffffffff
in the image; ours lowers the static-const immediate -- same value);
m_sVisualEffect(+0x17E) = "" via VC6 CString::operator= 0x7FCD57;
+0x29D = 1 (limited lifetime); eax = this, bare ret.  NO speed store
(the base ctor's speed survives -- unlike every ammo sibling).
Ours (src/CProjectileBAM.cpp, CProjectile84DF1C ctor): identical callee
set and store set.

Stubbing (c531be0/c52e9f0 precedent):
- base ctor: NOT inline_ok -- the by-value CResRef dwords must agree,
  which also pins that both temp ctors zero-pad the 8-byte buffer.
- SequenceSet / SetPalette: the recorded `this` pins m_animation's
  offset through the seeded sentinel; SetPalette's &m_palette arg is
  masked (per-side offset).
- SetRange: STRICTER than inline_ok -- ECX = &m_palette per-side
  (masked), ALL THREE stack args compare (0, 0x43, master&): master
  equal via the task-76b fake-game rule -- exe inline pushes
  game+0x3672, ours runs the REAL GetObjectGame/GetMasterBitmap pair
  with ours' [chitin + m_pObjectGame] seeded to
  fake = game + (EXE_MASTER - ours m_rgbMasterBitmap), both resolved
  live via layout.our_offsets.
- CString operator=: 'assign_ecx' + deref=False + inline_ok on BOTH
  sides -- the exe's real 0x7FCD57 reads the refcount header at
  m_pchData-4 and the zeroed member would fault; ours stores
  EmptyData().  operator=(const char*) shape (deref'ing the char*
  would read past the NUL -- fixture artifact).  Both real
  implementations store an own-image string pointer, zapped by
  vptr_norm.
- CResRef ctor: real, un-stubbed -- stack temps compare through state.

field_mapped through CProjectileBAM (this_class CProjectileBAM: the
leaf adds no members, the offsets live in the base header comments).
this_size 0x2A0 -- the decoder's operator-new size; our_end enlarges if
ours' CProjectileBAM layout has grown.

SETS: the ctor is fully deterministic (no branches past SEH), so the
zeroed emu `this` is the missing-store detector for the whole tail, and
each seeded set plants garbage in ONE destination member that the ctor
must overwrite (a skipped store leaves the seed against the exe's
overwritten value).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (evidence 5300E0.md: the chitin
# member holding CInfGame* and the inlined GetMasterBitmap lea displacement
# -- same two as every exploding-family leaf)
EXE_G_GAME_MEMBER = 0x1C54
EXE_MASTER = 0x3672

CASE = {
    'name': 'CProjectile84DF1C::CProjectile84DF1C',
    'short': 'CProjectile84DF1C::ctor',
    'exe': 0x5300E0,
    'ours': 'CProjectile84DF1C::CProjectile84DF1C',
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2A0,
    'members': ('m_callBackProjectile', 'm_sVisualEffect', 'm_animation',
                'm_palette', 'field_1D8', 'field_1DE', 'm_bLimitedLifetime',
                'field_182'),
    'field_mapped': True,
    'vptr_norm': True,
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
    for name, fmt, mask in (('field_1D8', '<H', 0xFFFF),
                            ('field_1DE', '<I', 0xFFFFFFFF),
                            ('m_bLimitedLifetime', '<B', 0xFF),
                            ('m_callBackProjectile', '<I', 0xFFFFFFFF),
                            ('field_182', '<I', 0xFFFFFFFF)):
        if inp.get(name) is not None:
            m.set_this(off[name], struct.pack(fmt, inp[name] & mask))
    m.set_this(off['m_animation'],
               struct.pack('<I', ctx['sent']['vidcell']))
    # master-bitmap chain (c52e9f0): task-76b layout rule -- no ours-side
    # member offset hard-coded.  The exe inline is `mov ecx,[g_chitin];
    # mov ecx,[ecx+0x1C54]; add ecx,0x3672`; ours runs the real
    # GetObjectGame/GetMasterBitmap pair, so the fixture seeds ours'
    # [chitin + m_pObjectGame] with a fake game chosen so the real
    # GetMasterBitmap's lea returns the SAME pointer the exe's inline
    # pushes (fake = game + EXE_MASTER - ours m_rgbMasterBitmap, both
    # resolved live).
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
    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    # stricter than inline_ok: ECX = &m_palette (per-side, mask 0); all
    # three stack args compare -- (0, 0x43, master&), master equal via the
    # fake-game planting above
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
    # the zeroed CString member would fault the real operator= on both
    # sides (exe reads the m_pchData-4 header): primitive store;
    # deref=False = operator=(const char*) shape, own-image pointers
    # normalized by vptr_norm/inline_ok (c531be0 rationale verbatim)
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cstr_assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    return m


SETS = {
    'set1-zeroed': dict(),                    # all-zero this: full detector
    'set2-seed-1d8': dict(field_1D8=0x55AA),  # must become 0x10
    'set3-seed-1de': dict(field_1DE=0x33333333),   # must become 0
    'set4-seed-lifetime': dict(m_bLimitedLifetime=0xAA),   # must become 1
    'set5-seed-callback': dict(m_callBackProjectile=0x12345678),  # -> -1
    'set6-seed-182': dict(field_182=0x4711),  # -> -1
}

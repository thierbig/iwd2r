"""0x7C1C20 CVidPoly::SetHLineFunction(DWORD dwFlags) [thiscall].

Picks the horizontal-span renderer from the video depth and the draw
flags: exe reads WORD [g_pChitin+0x7EA] (cVideo::m_nBpp, CChitin.h:244
pin), tests ==0x18 (24bpp, je 0x7C1CE1) then ==0x20 (32bpp), else the
16bpp default; within each depth the flag ladder is test al,1 ->
(al&4 ? DrawHLine{,Mirrored}<bpp>), else test al,0x10 -> (al&4 ?
DrawHLineShaded{Mirrored,}<bpp>), else (al&4 ?
DrawHLineDithered{Mirrored,}<bpp>) -- twelve store arms, each a single
`mov dword [ecx+0x14], <fn>` then `ret 4`.  ours src/CVidPoly.cpp:850
SetHLineFunction is branch-for-branch identical (3-way bpp switch, same
1/0x10/0x4 ladder, same twelve targets, same +0x14 slot).

Every arm's store is a one-word own-image code pointer (ExePmf: MSVC
stores the one-word address) -- vptr_norm zeroes it per side, so each
set proves "arm (bpp,flags) stored a fn pointer at +0x14 and returned",
not which address.  WHICH function each arm stores is pinned by the
listing comparison above (twelve exe literals vs twelve ours
assignments in the same ladder order); the pointer is stored, never
called, so there is no dispatch-case trick here -- the slot is
exercised for real by DrawHLine* cases (c7D6AF0 family).

Fixture: g_pChitin planted to a chitin blk, m_nBpp written 4 bytes at
cVideo+0x7EA (ours' offset asserted from the PDB nested layout); this
seeded with junk (unused -- a read would DIFF); dwFlags is the one
stack arg (byte read at [esp+4] / DWORD masked in ours).  24 sets = the
full flag truth table x three depths.
"""

import struct

CASE = {
    'name': 'CVidPoly::SetHLineFunction',
    'short': 'VidPoly::span-fn select',
    'exe': 0x7C1C20,
    'ours': 'CVidPoly::SetHLineFunction',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from layout import nested_offset, our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = our_offsets(pdb, 'CVidPoly')
        assert oo['m_pDrawHLineFunction'][0] == 0x14
        off_bpp = nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp'))
    else:
        off_bpp = 0x7EA
    assert off_bpp == 0x7EA
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(size)
    chi = blk_alloc(0x800)
    flg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('dwFlags', flg, 4, 'val')])
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    m.uc.mem_write(a('chitin'), struct.pack('<I', chi))
    m.uc.mem_write(chi + off_bpp, struct.pack('<I', inp['bpp']))
    m.uc.mem_write(this, b'\x77' * size)
    return m


SETS = {}
for bpp, tag in ((16, 'b16'), (24, 'b24'), (32, 'b32')):
    for f in (0x0, 0x1, 0x4, 0x5, 0x10, 0x11, 0x14, 0x15):
        SETS['%s-f%02x' % (tag, f)] = dict(bpp=bpp, flags=f)

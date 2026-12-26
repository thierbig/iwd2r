"""0x7B6960 CVidBlitter::Init(void) [thiscall].

Writes the six blitter-slot BltFunc members (+0xE8..+0xFC) from the five
soft-blitter flag bytes (+0..+4) and the video depth: exe reads WORD
[g_pChitin+0x7EA] (cVideo::m_nBpp, CChitin.h:244 pin) and compares against
0x10 at 0x7b6966 / je 0x7b69a0; !=16 -> all six slots DxBlt 0x7b67e0 /
DxBltFast 0x7b6810 (0x7b6975). ==16 mixes SoftBlt 0x7b7280 / SoftSrcKeyBlt
0x7b74f0 per flag byte, branch order per the annot:
  m_bSoftMirrorBlt(+4) !=0 -> 0xF0=SoftBlt, 0xF4=SoftSrcKeyBlt (0x7b69a8);
  else m_bSoftSrcKeyBlt(+2): 0xF0=DxBlt (0x7b69b7), 0xF4=SoftSrcKeyBlt
  (0x7b69bc) else DxBlt (0x7b69c5);
  m_bSoftSrcKeyBltFast(+0) -> 0xFC=SoftSrcKeyBlt (0x7b69d9/0x7b69de) else
  DxBltFast (0x7b69d9 fall);
  m_bSoftSrcKeyBlt(+2) -> 0xEC=SoftSrcKeyBlt (0x7b69e6) else DxBlt
  (0x7b69e9);
  m_bSoftBltFast(+1) -> 0xF8=SoftBlt (0x7b69f0) else DxBltFast (0x7b69f3);
  m_bSoftBlt(+3) -> 0xE8=SoftBlt (0x7b69fa) else DxBlt (0x7b69fd).
Ours src/CVidBlitter.cpp:74 Init is branch-for-branch identical.

Every store is a one-word own-image code pointer (ExePmf: MSVC stores the
one-word address) -- vptr_norm zeroes them per side, so the comparison asks
"was a fn pointer stored at slot X", not which address.  WHICH slot holds
WHICH function is pinned by the listing comparison above and exercised by
the dispatch cases c7B6840/c7B68B0, whose per-function stub names make the
call stream record the slot contents.

Fixture: g_pChitin planted to a chitin blk, m_nBpp written 4 bytes at
cVideo+0; five flag bytes written at this+0..+4 (ours' offsets asserted
from the PDB layout; exe literals 0..4 per CVidBlitter.h:22-26 pack(2),
slots 0xE8..0xFC per CVidBlitter.h:36-41).
"""

CASE = {
    'name': 'CVidBlitter::Init',
    'short': 'blitter-init',
    'exe': 0x7B6960,
    'ours': ('map', '?Init@CVidBlitter@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path

    from layout import nested_offset, our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = our_offsets(pdb, 'CVidBlitter')
        assert oo['m_bSoftSrcKeyBltFast'][0] == 0x0
        assert oo['m_bSoftBltFast'][0] == 0x1
        assert oo['m_bSoftSrcKeyBlt'][0] == 0x2
        assert oo['m_bSoftBlt'][0] == 0x3
        assert oo['m_bSoftMirrorBlt'][0] == 0x4
        assert oo['m_pfnBltNoFX'][0] == 0xE8
        assert oo['m_pfnSrcKeyBltNoFX'][0] == 0xEC
        assert oo['m_pfnBltFX'][0] == 0xF0
        assert oo['m_pfnSrcKeyBltFX'][0] == 0xF4
        assert oo['m_pfnBltFast'][0] == 0xF8
        assert oo['m_pfnSrcKeyBltFast'][0] == 0xFC
        off_bpp = nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp'))
    else:
        off_bpp = 0x7EA
    assert off_bpp == 0x7EA
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(size)
    chi = blk_alloc(0x800)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(a('chitin'), struct.pack('<I', chi))
    m.uc.mem_write(chi + off_bpp, struct.pack('<I', inp['bpp']))
    m.uc.mem_write(this, bytes(inp['flags']))
    return m


SETS = {
    'set1-dx8':        dict(bpp=8,  flags=(0, 0, 0, 0, 0)),
    'set2-16-plain':   dict(bpp=16, flags=(0, 0, 0, 0, 0)),
    'set3-16-mirror':  dict(bpp=16, flags=(0, 0, 0, 0, 1)),
    'set4-16-srckey':  dict(bpp=16, flags=(0, 0, 1, 0, 0)),
    'set5-16-srfast':  dict(bpp=16, flags=(1, 0, 0, 0, 0)),
    'set6-16-fastblt': dict(bpp=16, flags=(0, 1, 0, 1, 0)),
    'set7-16-all':     dict(bpp=16, flags=(1, 1, 1, 1, 1)),
}

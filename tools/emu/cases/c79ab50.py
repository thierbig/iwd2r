"""CVidMode::ReduceColor (exe 0x79AB50) vs ours.

exe decode (0x79AB50..0x79AC11, thiscall ret 4; 1 stack arg rgbColor):
- gate 0x79AB59: ecx = [g_pChitin + 0x91C] (m_bIs3dAccelerated);
  nonzero -> `or eax, 0xFF000000; ret 4` (0x79AB63..6E).
- bpp check 0x79AB71: `cmp word [g_pChitin + 0x7EA], 0x10` (m_nBpp).
- 16bpp arm 0x79AB7B..CF: per-channel (c >> shift_hi << shift_lo) OR:
  green byte (ah) >> [this+0xC6] << [this+0xAE], blue byte
  ((arg>>16)&0xFF) >> [this+0xCA] << [this+0xB2], red byte
  (arg&0xFF) >> [this+0xC2] << [this+0xAA].
- 24/32 arm 0x79ABD2..11: same OR with the LOW shifts only --
  g << [+0xAE], b << [+0xB2], r << [+0xAA]; the >> fields are NOT read.
  Any non-16 bpp value lands here (the cmp only tests 0x10).

Ours: src/CVidMode.cpp ReduceColor -- same three fields named
m_dwRBitShift/m_dwGBitShift/m_dwBBitShift (+0xAA/+0xAE/+0xB2) and the
>> fields field_C2/field_C6/field_CA; g_pChitin->cVideo paths for the
gate + bpp.

Fixture: `this` seeded per side with all six shift fields (ctx['off']
-- exe offsets from the src header comments, ours from the PDB) and a
chitin block with is3d + bpp (exe literals +0x91C / +0x7EA word; ours
via layout.nested_offset CChitin cVideo).  No virtual calls happen, so
no fake vtable is planted -- the case never reads slot 0.  Sets pin the
16bpp channel arithmetic with 565-style shifts, the 24/32 arm with the
>> fields seeded NONZERO (a wrong >> in that arm must DIFF), the is3d
early-out with everything seeded, a non-16 bpp value (8) through the
else arm, and the 0-color / 0-shift edge.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::ReduceColor',
    'short': 'c79ab50',
    'exe': 0x79AB50,
    'ours': '?ReduceColor@CVidMode@@UAEII@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,    # spans the +0xAA..+0xCA shift fields
    'members': ('m_dwRBitShift', 'm_dwGBitShift', 'm_dwBBitShift',
                'field_C2', 'field_C6', 'field_CA'),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': True,     # `this` carries only a vptr + the shift fields
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

_OFFS = {}

_EXE_OFFS = {
    'is3d': 0x91C,   # mov ecx,[eax+0x91c] gate 0x79AB59
    'bpp': 0x7EA,    # cmp word [eax+0x7ea],0x10 0x79AB71
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'is3d': layout.nested_offset(pdb, 'CChitin',
                                         ('cVideo', 'm_bIs3dAccelerated')),
            'bpp': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp')),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


# 565-style mask pair seeds (>> field, << field) per channel.
_SEED_565 = {'field_C2': 3, 'm_dwRBitShift': 11,
             'field_C6': 2, 'm_dwGBitShift': 5,
             'field_CA': 3, 'm_dwBBitShift': 0}

# 24/32-style seeds: low shifts r16/g8/b0, >> fields deliberately
# NONZERO -- the else arm must ignore them.
_SEED_24 = {'field_C2': 3, 'm_dwRBitShift': 16,
            'field_C6': 2, 'm_dwGBitShift': 8,
            'field_CA': 3, 'm_dwBBitShift': 0}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)
    toff = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    cells = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('rgbColor', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', inp['color']))

    # g_pChitin -> shared chitin block; seed gate + bpp.
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['is3d'], pack('<I', inp['is3d']))
    m.uc.mem_write(chitin + off['bpp'], pack('<H', inp['bpp']))

    # `this`: the six shift fields (all named members must seed).
    for name, val in inp['seeds'].items():
        m.uc.mem_write(this + toff[name], pack('<I', val))
    return m


_SETS_BASE = {'is3d': 0}

SETS = {k: dict(_SETS_BASE, **v) for k, v in {
    # 16bpp 565: r=0x78>>3<<11, g=0x56>>2<<5, b=0x34>>3<<0.
    'bpp16':       dict(bpp=16, color=0x12345678, seeds=_SEED_565),
    # 16bpp edge: zero color and zero shifts -> 0.
    'bpp16-zero':  dict(bpp=16, color=0, seeds={
        k: 0 for k in _SEED_565}),
    # 24bpp else arm: >> fields seeded nonzero, plain << only.
    'bpp24':       dict(bpp=24, color=0x12345678, seeds=_SEED_24),
    # 32bpp else arm, different color; alpha byte must be dropped.
    'bpp32':       dict(bpp=32, color=0xFF89ABCD, seeds=_SEED_24),
    # non-16 odd bpp (8) takes the same else arm.
    'bpp8':        dict(bpp=8, color=0x12345678, seeds=_SEED_24),
    # 3d-accelerated gate: color | 0xFF000000, shifts seeded but unused.
    'is3d':        dict(bpp=32, color=0x12345678, is3d=1, seeds=_SEED_24),
}.items()}

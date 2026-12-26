"""CVidMode::ConvertToSurfaceRGB (exe 0x795D50) vs ours.

exe decode (0x795D50..0x795DFA, thiscall ret 4; 1 stack arg rgbColor at
[esp+0xC] with the push esi/edi pair live):
- NO is3d gate -- the first body instruction after the prologue is the
  bpp check 0x795D59: `cmp word [g_pChitin + 0x7EA], 0x10` (m_nBpp);
  jne else 0x795D61.
- 16bpp arm 0x795D63..BB: g' = ((arg>>8)&0xFF) >> [this+0xC6] <<
  [this+0xAE] -> edx (0x795D67..8A), b' = ((arg>>16)&0xFF) >>
  [this+0xCA] << [this+0xB2] -> edi (0x795D81..9A), red = arg&0xFF >>
  [this+0xC2] in al (0x795D9C..A2), `or edx,edi` 0x795DAA, then the RED
  TERM CLAMP: `movzx ax,al` 0x795DAE, `shl eax,cl` [this+0xAA]
  0x795DB2, `and eax,0xffff` 0x795DB4, `or eax,edx` 0x795DB9.  Only the
  red term is masked to 16 bits; g'/b' are not.
- else arm 0x795DBE..FA (any bpp != 16): same three channels, LOW
  shifts only ([+0xAE]/[+0xB2]/[+0xAA]), the >> fields are NOT read,
  and there is NO 0xFFFF mask on any term.

FINDING (fixed in src/CVidMode.cpp): ours' 16bpp arm returned the red
term UNMASKED -- exe masks it (& 0xFFFF) at 0x795DAE/0x795DB4.  Sets
bpp16-redclamp / bpp16-redclamp2 pin the mask (red term >= 0x10000 must
wrap through the mask, not carry into bits 16+).

Fixture: same shape as c79ab50 (ReduceColor) -- `this` seeded per side
with all six shift fields (ctx['off']), chitin block with m_nBpp (exe
literal +0x7EA word; ours layout.nested_offset CChitin cVideo) and
m_bIs3dAccelerated (+0x91C, seeded ONLY in the is3d set to prove the
gate is absent).  No virtual calls; no fake vtable.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::ConvertToSurfaceRGB',
    'short': 'c795d50',
    'exe': 0x795D50,
    'ours': '?ConvertToSurfaceRGB@CVidMode@@QAEII@Z',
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
    'is3d': 0x91C,   # NOT read here (no gate) -- seeded in the is3d set only
    'bpp': 0x7EA,    # cmp word [eax+0x7ea],0x10 0x795D59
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

# Red-clamp seeds: red byte 0xFF with >> 0 << 16 -> 0xFF0000, which the
# exe wraps to 0x0000 via the 0xFFFF mask (ours pre-fix kept 0xFF0000).
_SEED_CLAMP = {'field_C2': 0, 'm_dwRBitShift': 16,
               'field_C6': 2, 'm_dwGBitShift': 5,
               'field_CA': 3, 'm_dwBBitShift': 0}

# Clamp2: red term 0xFF<<12 = 0xFF000 -- survives the mask partially.
_SEED_CLAMP2 = dict(_SEED_CLAMP, m_dwRBitShift=12)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)
    toff = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    cells = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('rgbColor', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', inp['color'] & 0xFFFFFFFF))

    # g_pChitin -> shared chitin block; seed bpp (+ is3d in its set only).
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['bpp'], pack('<H', inp['bpp']))
    if inp.get('is3d'):
        m.uc.mem_write(chitin + off['is3d'], pack('<I', inp['is3d']))

    # `this`: the six shift fields (all named members must seed).
    for name, val in inp['seeds'].items():
        m.uc.mem_write(this + toff[name], pack('<I', val))
    return m


_SETS_BASE = {'is3d': 0}

SETS = {k: dict(_SETS_BASE, **v) for k, v in {
    # 16bpp 565: r=0x78>>3<<11 | g=0x56>>2<<5 | b=0x34>>3<<0.
    'bpp16':            dict(bpp=16, color=0x12345678, seeds=_SEED_565),
    # 16bpp edge: zero color and zero shifts -> 0.
    'bpp16-zero':       dict(bpp=16, color=0, seeds={
        k: 0 for k in _SEED_565}),
    # red clamp: red term 0xFF<<16 -> exe masks to 0; g/b small.
    'bpp16-redclamp':   dict(bpp=16, color=0x001122FF, seeds=_SEED_CLAMP),
    # red clamp 2: 0xFF<<12 = 0xFF000 survives the mask partially.
    'bpp16-redclamp2':  dict(bpp=16, color=0x001122FF, seeds=_SEED_CLAMP2),
    # is3d set: gate ABSENT in the exe -- result identical to bpp16.
    'bpp16-is3d':       dict(bpp=16, color=0x12345678, is3d=1,
                             seeds=_SEED_565),
    # 24bpp else arm: >> fields seeded nonzero, plain << only.
    'bpp24':            dict(bpp=24, color=0x12345678, seeds=_SEED_24),
    # 32bpp else arm, different color; alpha byte must be dropped.
    'bpp32':            dict(bpp=32, color=0xFF89ABCD, seeds=_SEED_24),
    # non-16 odd bpp (8) takes the same else arm.
    'bpp8':             dict(bpp=8, color=0x12345678, seeds=_SEED_24),
}.items()}

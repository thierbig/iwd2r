"""CGameArea::SetListenPosition (0x474F00) vs ours.

Drives the explore-scan: ptListen = viewport centre (nNew + rViewPort size/2);
centre tile explored -> SetListenPosition(ptListen); else row scan (y fixed at
ptListen.y, x = nNewX + SX/2 + k*SX, k over Width/SX as an unsigned BYTE), then
column scan (x fixed at ptListen.x, y = nNewY + SY/2 + k*SY, k over Height/SY);
when nothing is found the exe STILL calls SetListenPosition(-1, -1, 0)
(exe 0x4750bb: push 0 / push -1 / push -1 -> 0x4750c1). Both scans divide
width/height SIGNED (cdq/idiv) but compare the byte quotient UNSIGNED
(test al,al; jbe / cmp bl,al; jb) -- a negative width of -64/SX loops 254
times, so 'neg-width' pins that on both sides.

Receiver: g_pBaldurChitin (exe 0x8CF6DC) is seeded to a shared blob on both
sides; CSoundMixer::SetListenPosition is stubbed with all-arg compare (arg0
is the receiver = blob + 0x3C8, CChitin::cSoundMixer -- no mask needed).
CVisibilityMap::IsTileExplored (exe 0x553BD0) runs REAL on both sides over a
seeded m_pMap block (EXPLORED_FLAG = bit 7); m_nMapSize 0x1000 gives the
out-of-range FALSE arm ('oob-tiles').

Deliberately below the 16-bit truncation zone: exe inlines PointToTile as
imul cx, m_nWidth (product truncated to 16 bits before the add), ours truncates
only at the final cast -- identical whenever (y/SY)*m_nWidth stays < 0x10000,
which every set here keeps true. That zone belongs to PointToTile, not this row.

Exe literals (frozen listing): CGameArea m_cInfinity 0x4CC, nNewX 0x50C,
nNewY 0x510, rViewPort 0x514, m_visibility 0x860, m_visibility.m_nWidth 0x866,
m_nMapSize 0x86A; ours must match -- every offset is read live via
layout.nested_offset and asserted.
"""

from struct import pack

CASE = {
    'name': 'CGameArea::SetListenPosition',
    'short': 'c474f00',
    'exe': 0x474F00,
    'ours': 'CGameArea::SetListenPosition',
    'convention': 'thiscall',
    'this_class': None,  # field_map: none; per-side offsets via _OFFS below
    'this_size': 0xA00,  # covers m_visibility 0x860..0x8BC + 0x5C
    'members': [],
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'setlisten_orig': 0x7ABA90,
        'setlisten_ours': ('map', '?SetListenPosition@CSoundMixer@@QAEXHHH@Z'),
        'istileexp_orig': 0x553BD0,
        'istileexp_ours': ('map', '?IsTileExplored@CVisibilityMap@@QAEEH@Z'),
    },
    'returns': 'void',
}


_OFFS = {}   # side -> offset dict; runner-owned ctx['off'] is off-limits


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    if side not in _OFFS:
        _OFFS[side] = off = {}
        for name, path, exe_off in (
            ('inf', ('CGameArea', ('m_cInfinity',)), 0x4CC),
            ('nNewX', ('CGameArea', ('m_cInfinity', 'nNewX')), 0x50C),
            ('nNewY', ('CGameArea', ('m_cInfinity', 'nNewY')), 0x510),
            ('l', ('CGameArea', ('m_cInfinity', 'rViewPort', 'left')), 0x514),
            ('t', ('CGameArea', ('m_cInfinity', 'rViewPort', 'top')), 0x518),
            ('r', ('CGameArea', ('m_cInfinity', 'rViewPort', 'right')), 0x51C),
            ('b', ('CGameArea', ('m_cInfinity', 'rViewPort', 'bottom')), 0x520),
            ('vis', ('CGameArea', ('m_visibility',)), 0x860),
            ('pmap', ('CGameArea', ('m_visibility', 'm_pMap')), 0x860),
            ('width', ('CGameArea', ('m_visibility', 'm_nWidth')), 0x866),
            ('msize', ('CGameArea', ('m_visibility', 'm_nMapSize')), 0x86A),
        ):
            if side == 'ours':
                import layout
                from pathlib import Path
                pdb = Path(pe.path).with_suffix('.pdb')
                val = layout.nested_offset(pdb, *path)
                assert val == exe_off, (name, hex(val), hex(exe_off))
            else:
                val = exe_off
            off[name] = val

    off = _OFFS[side]
    this = blk_alloc(0xA00)    # CGameArea: m_cInfinity 0x4CC..0x524, m_visibility 0x860..0x8BC
    vmap = blk_alloc(0x1000)   # m_pMap block, m_nMapSize 0x1000
    chitin = blk_alloc(0x800)  # g_pBaldurChitin target; receiver = blob+0x3C8, no deref
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xA00, [])

    m.set_this(off['nNewX'], pack('<ii', inp['nNewX'], inp['nNewY']))
    m.set_this(off['l'], pack('<iiii', inp['l'], inp['t'], inp['r'], inp['b']))
    m.set_this(off['vis'], pack('<I', vmap))
    m.set_this(off['width'], pack('<h', inp['width']))
    m.set_this(off['msize'], pack('<i', 0x1000))
    for idx in inp['explored']:
        m.uc.mem_write(vmap + idx, pack('<B', 0x80))  # EXPLORED_FLAG bit 7

    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))

    m.add_stub({
        'name': 'CSoundMixer::SetListenPosition',
        'kind': 'func',
        'addr': addrs['setlisten_' + side],
        'conv': 'thiscall',
        'nargs': 3,
        'pop': 0xC,
        'arg_masks': [0, 0, 0, 0],  # receiver blob+0x3C8 and x,y,z all compared
    })
    return m


def geom(nNewX=0, nNewY=0, l=0, t=0, r=256, b=128, width=64):
    return {'nNewX': nNewX, 'nNewY': nNewY, 'l': l, 't': t, 'r': r, 'b': b,
            'width': width, 'explored': []}


SETS = {
    # centre tile (y/32)*64 + x/32 = 2*64 + 4 = 132 explored -> (128, 64, 0)
    'center-found': {**geom(), 'explored': [132]},
    # row scan k=3: tile = 2*64 + (16+3*32)/32 = 131 -> still (128, 64, 0)
    'row-scan-hit': {**geom(), 'explored': [131]},
    # column scan k=3: tile = (16+3*32)/32*64 + 128/32 = 196
    'col-scan-hit': {**geom(), 'explored': [196]},
    # tile in row 5: exe column range Height/SY=4 stops at row 3 (0x47501c
    # mov cl,[0x84edd7]; 0x475022 sub eax,ebx; 0x47502d idiv) -> (-1,-1,0);
    # old ours range Width/SX=8 would have reached row 5
    'col-range-tail': {**geom(), 'explored': [5 * 64 + 4]},
    # no tile explored -> exe (0x4750bb) calls (-1,-1,0); ours must too
    'nothing-found': geom(),
    # Width 0 -> row range byte 0 skips (test al,al; jbe); column still scans
    'row-range-zero': {**geom(r=0), 'explored': []},
    # Height 0 -> column range 0 skips; row scan runs unexplored
    'col-range-zero': {**geom(b=0), 'explored': []},
    # nNew 0x4000: every tile index lands past m_nMapSize 0x1000 -> FALSE arm
    'oob-tiles': {**geom(nNewX=0x4000, nNewY=0x4000), 'explored': []},
    # Width -64 -> byte range 0xFE loops 254 times (unsigned byte counters)
    'neg-width': {**geom(l=100, r=36), 'explored': []},
}

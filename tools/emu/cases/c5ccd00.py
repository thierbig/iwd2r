"""0x5CCD00 CInfinity::AttachVRamPool.

thiscall ret 4, BOOL.  NULL pool -> xor eax,eax / ret 4 with NOTHING stored
(0x5ccd0a).  Otherwise [this+0x18] = pool (pVRPool, the dtor-wiped member,
0x5ccd10) and a 5-iteration loop (0x5ccd13 mov ecx,5 / 0x5ccd1d dec / 0x5ccd24
jne) storing the pool into every pTileSets[i]->m_pVRamPool: exe pTileSets at
this+0x0, CInfTileSet::m_pVRamPool at +0xB0.  Returns eax=1 (0x5ccd26).

Zero stubs: no calls at all.  this-class lanes resolve per side through
ctx['off'] (field_mapped False); the exe pins CInfTileSet::m_pVRamPool at
+0xB0 while ours reads it live from the build PDB (layout.our_offsets).
Sets drive the NULL gate (junk proves nothing is written), the attach over
junk, the 0<-0 lane, and a second junk pattern.
"""

import struct

CASE = {
    'name': 'CInfinity::AttachVRamPool',
    'short': 'store pool in pVRPool + all 5 tilesets; NULL pool -> FALSE',
    'exe': 0x5CCD00,
    'ours': '?AttachVRamPool@CInfinity@@QAEHPAVCVRamPool@@@Z',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('pTileSets', 'pVRPool'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    pool = blk_alloc(0x10)
    cell = blk_alloc(4)               # holds the pNewVRPool VALUE
    ts = [blk_alloc(0xB8) for _ in range(5)]

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        mvp = layout.our_offsets(pdb, 'CInfTileSet')['m_pVRamPool'][0]
    else:
        mvp = 0xB0

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('pNewVRPool', cell, 4, 'val')])
    m.uc.mem_write(cell, p('<I', pool if inp.get('pool') else 0))

    m.uc.mem_write(inf + off['pVRPool'], p('<I', 0x2222))
    for i in range(5):
        m.uc.mem_write(inf + off['pTileSets'] + 4 * i, p('<I', ts[i]))
        if inp.get('junk'):
            m.uc.mem_write(ts[i] + mvp, p('<I', 0x11110000 + i))
        elif inp.get('junk2'):
            m.uc.mem_write(ts[i] + mvp, p('<I', 0xDEAD0000 + i))
    return m


SETS = {
    # NULL pool: gate closes, ret 0, every junk lane stays untouched
    'A-null-pool':   dict(pool=False, junk=True),
    # attach over junk: pVRPool + 5 tileset lanes observed junk->pool
    'B-attach-junk': dict(pool=True, junk=True),
    # attach on a zeroed object: the 0<-0 lane, ret 1
    'C-attach-clean': dict(pool=True),
    # second junk pattern, same verdicts
    'D-attach-junk2': dict(pool=True, junk2=True),
}

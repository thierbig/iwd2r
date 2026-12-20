# 0x5595C0 CWorldMap::GetArea (exe) / CWorldMap::GetArea (ours).
#
# Two-assert index lookup: UTIL_ASSERT(nMap < m_cHeader.m_nMapCount) at
# exe 0x5595c9/0x5595df (line 0x22f = 559), then
# UTIL_ASSERT(nArea < m_pData[nMap].m_nAreas) reading the 0xB8-stride
# CWorldMapData blob's count at +0x20 (exe 0x5595f6, line 0x230 = 560),
# then &m_ppAreas[nMap][nArea] (exe 0x559615-28: one deref of
# m_ppAreas[nMap], + nArea*0xF0, ret 8).  Ours matches shape for shape
# (src/CWorldMap.cpp:285-297 comments carry the same original lines).
#
# Fixture (from c559b40's world-map plant, pruned to the members these
# two functions touch): TWO maps planted so the nMap*0xB8 assert-index
# math and the m_ppAreas[nMap] row deref both exercise -- m_nMapCount=2
# at this+0x8, two 0xB8 data blobs (nAreas 3 / 1 at +0x20), m_ppAreas
# +0x14 -> 2-entry row table (rows of 0xF0-byte areas; contents never
# read, only the row base + index leave as 'ptr').
#
# Stubbing: util_assert on both sides, noreturn (any assert FIRING in a
# driven set is a loud terminated-DIFF, per the c4022e0/c559b40 policy
# -- the assert arm itself stays undriven).  Slots via the shared shape:
# exe pushes (line 0x22f/0x230, __FILE__ 0x8ae980, cond 0x8ae9ec/0x8aea0c,
# NULL); ours is UtilAssert(__LINE__, __FILE__, #cond, NULL) with its own
# compile-time line numbers -- arg_cstr derefs file/cond (content
# compares), arg_masks zeroes __LINE__ (per-image) and keeps NULL.
#
# Sets: (0,0) first row base, (0,2) last row of map 0 (3 areas),
# (1,0) row-table deref at nMap=1 (1 area).  All assert-passing;
# returns='ptr' pins each returned &areas[nArea] address.

import struct
from pathlib import Path

CASE = {
    'name': 'CWorldMap::GetArea',
    'short': 'CWorldMap::GetArea',
    'exe': 0x5595C0,
    'ours': 'CWorldMap::GetArea',
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x40,
    'members': ('m_pData', 'm_ppAreas'),
    'field_mapped': True,
    'extra': {
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'ptr',
}


def w32(uc, a, *dw):
    for i, v in enumerate(dw):
        uc.mem_write(a + 4 * i, struct.pack('<I', v & 0xFFFFFFFF))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CWorldMap')
        assert off['m_pData'][0] == 0x10, off
        assert off['m_ppAreas'][0] == 0x14, off

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    # ONE contiguous data blob: m_pData[nMap] indexes +0xB8 per map
    # (map1 first run proved both sides walk d0+0xB8, not a row table).
    data = blk_alloc(2 * 0xB8)
    rows = blk_alloc(8)
    a0 = blk_alloc(3 * 0xF0)
    a1 = blk_alloc(0xF0)
    nm = blk_alloc(4)
    na = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('nMap', nm, 4, 'val'), ('nArea', na, 4, 'val')])
    uc = m.uc
    w32(uc, nm, inp['nmap'])
    w32(uc, na, inp['narea'])

    w32(uc, this + 0x8, 2)      # m_nMapCount
    w32(uc, this + 0x10, data)  # m_pData
    w32(uc, this + 0x14, rows)  # m_ppAreas
    w32(uc, data + 0x20, 3)       # data[0].m_nAreas
    w32(uc, data + 0xB8 + 0x20, 1)  # data[1].m_nAreas
    w32(uc, rows, a0, a1)

    m.add_stub({'name': 'util_assert',
                'addr': 0x780C00 if side == 'orig' else addrs['ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_cstr': [False, True, True, False],
                'arg_masks': [0, 0, 0, None],
                'noreturn': True})
    return m


SETS = {
    'area0': {'nmap': 0, 'narea': 0},
    'area2': {'nmap': 0, 'narea': 2},
    'map1': {'nmap': 1, 'narea': 0},
}

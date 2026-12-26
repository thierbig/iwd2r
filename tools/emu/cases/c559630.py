# 0x559630 CWorldMap::GetLink (exe) / CWorldMap::GetLink (ours).
#
# Clone of c5595c0's shape (same two-assert index lookup, same 0xB8-stride
# CWorldMapData blob) with the link half of the world map: assert1
# UTIL_ASSERT(nMap < m_cHeader.m_nMapCount) at exe 0x559639/0x55964f
# (line 0x24a = 586, cond 0x8ae9ec), assert2
# UTIL_ASSERT(nLink < m_pData[nMap].m_nLinks) reading the blob count at
# +0x2C (exe 0x559666, line 0x24b = 587, cond 0x8aea2c), then
# &m_ppLinks[nMap][nLink] (exe 0x559685-93: m_ppLinks at this+0x18, one
# row deref, + nLink*0xD8 via lea *3/*9/*8, ret 8).  Ours matches shape
# for shape (src/CWorldMap.cpp GetLink, asserts at lines 586/587).
#
# Fixture: m_nMapCount=2 at this+0x8, ONE contiguous 2*0xB8 data blob
# (m_nLinks 3 / 1 at +0x2C), m_ppLinks +0x18 -> 2-entry row table
# (rows of 0xD8-byte links; contents never read, only row base + index
# leave as 'ptr').
#
# Stubbing: util_assert both sides, noreturn -- a fired assert in a
# driven set is a loud terminated-DIFF (c4022e0/c559b40 policy); shape
# parity pinned statically by the stub record (exe pushes line/file/cond/
# NULL cdecl; ours the same 4-arg macro, __LINE__ masked per image).
#
# Sets: (0,0) first link of map 0, (0,2) last link of map 0 (3 links),
# (1,0) row-table deref at nMap=1 (1 link).  All assert-passing;
# returns='ptr' pins each returned &links[nLink] address.

import struct
from pathlib import Path

CASE = {
    'name': 'CWorldMap::GetLink',
    'short': 'CWorldMap::GetLink',
    'exe': 0x559630,
    'ours': 'CWorldMap::GetLink',
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x40,
    'members': ('m_pData', 'm_ppLinks'),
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
        assert off['m_ppLinks'][0] == 0x18, off

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    # ONE contiguous data blob: m_pData[nMap] indexes +0xB8 per map
    # (same math the exe uses at 0x55965e-66).
    data = blk_alloc(2 * 0xB8)
    rows = blk_alloc(8)
    l0 = blk_alloc(3 * 0xD8)
    l1 = blk_alloc(0xD8)
    nm = blk_alloc(4)
    nl = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('nMap', nm, 4, 'val'), ('nLink', nl, 4, 'val')])
    uc = m.uc
    w32(uc, nm, inp['nmap'])
    w32(uc, nl, inp['nlink'])

    w32(uc, this + 0x8, 2)      # m_nMapCount
    w32(uc, this + 0x10, data)  # m_pData
    w32(uc, this + 0x18, rows)  # m_ppLinks
    w32(uc, data + 0x2C, 3)         # data[0].m_nLinks
    w32(uc, data + 0xB8 + 0x2C, 1)  # data[1].m_nLinks
    w32(uc, rows, l0, l1)

    m.add_stub({'name': 'util_assert',
                'addr': 0x780C00 if side == 'orig' else addrs['ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_cstr': [False, True, True, False],
                'arg_masks': [0, 0, 0, None],
                'noreturn': True})
    return m


SETS = {
    'link0': {'nmap': 0, 'nlink': 0},
    'link2': {'nmap': 0, 'nlink': 2},
    'map1': {'nmap': 1, 'nlink': 0},
}

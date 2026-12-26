# 0x55A230 CWorldMap::FindSourceAreaIndex (exe) / CWorldMap::FindSourceAreaIndex
# (ours, ?FindSourceAreaIndex@CWorldMap@@QAEIII@Z).
#
# Linear search: for nArea in [0, m_pData[nMap].m_nAreas): pLinks =
# GetAllLinks(nMap, nArea); walk the CList for nLink; delete pLinks (virtual
# deleting dtor through the object's vtable slot +4, flag 1); if the walk
# matched, return nArea; exhausted -> -1.  The exe INLINES the Find walk
# (head at list+4, next at node+0, data at node+8; count reloaded from
# [m_pData + nMap*0xB8 + 0x20] every iteration, count-0 exits straight to
# `or eax,-1` at 0x55a2ad with zero GetAllLinks calls); ours calls its
# out-of-line CList::Find (?Find@?$CList@II@@QBEPAU__POSITION@@IPAU2@@Z),
# which walks the same planted chain natively -- unstubbed on both sides,
# so neither side records a Find lane and the recorded content is the
# (nMap, nArea) GetAllLinks sequence + the per-area deleting-dtor calls.
#
# - GetAllLinks 0x559840 / ours ?GetAllLinks@CWorldMap@@QAEPAV?$CList@II@@II@Z
#   stubbed on BOTH sides returning planted CList objects (header 0x1C:
#   vptr, head@4, tail@8, count@0xC, free@0x10, blocks@0x14, blockSize@0x18;
#   node 0xC: next, prev, data -- same fixture as c559b40/c559630).
# - The deleting dtor is reached through the planted object's OWN vtable
#   slot +4 per side (exe 0x84EBCC literal vs ours
#   ??_7?$CList@II@@6B@ from the map), and the stub lands on exactly the
#   address each side's vtable carries: the slot content is READ FROM THE
#   EMULATED IMAGE at build time (uc.mem_read(vt+4)) instead of
#   map-resolved -- the map's LAST ??_E?$CList@II@@UAEPAXI@Z row resolves
#   to a different COMDAT instance than the vtable at +4 points at (ours'
#   vtable carries 0x40cea0; the map's last ??_E row is 0x6f5b20), so a
#   ('map', '??_E...') stub would never fire.  Recorded paired lane:
#   (dtor, [flag=1]) once per consumed GetAllLinks call, matching the exe's
#   always-delete-even-on-hit shape (ours deletes then tests the position).
# - nMap is fixed at 0: the 0xB8 CWorldMapData stride never participates
#   (exe computes nMap*0xB8 = 0).  m_pData planted at this+0x10 both sides
#   (ours asserted via layout), m_nAreas at data+0x20 both sides (ours
#   asserted via layout, CWorldMapData::m_nAreas == 0x20 == exe).
# - No live allocation: the lists are planted blks and the dtor stub is
#   action-less, so operator new/delete never fire on either side.
#
# Sets: first (hit in area 0, one GetAllLinks, return 0), second (hit in
# area 1, two GetAllLinks, return 1), none (miss everywhere, return -1),
# count0 (m_nAreas = 0, zero calls, return -1).

import struct
from pathlib import Path

VT_EXE = 0x84EBCC

CASE = {
    'name': 'CWorldMap::FindSourceAreaIndex',
    'short': 'CWorldMap::FindSourceAreaIndex',
    'exe': 0x55A230,
    'ours': ('map', '?FindSourceAreaIndex@CWorldMap@@QAEIII@Z'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x40,
    'members': ('m_pData',),
    'field_mapped': True,
    'extra': {
        'vt_ours': ('map', '??_7?$CList@II@@6B@'),
        'ga_ours': ('map', '?GetAllLinks@CWorldMap@@QAEPAV?$CList@II@@II@Z'),
    },
    'returns': 'u32',
}


def w32(uc, a, *dw):
    for i, v in enumerate(dw):
        uc.mem_write(a + 4 * i, struct.pack('<I', v & 0xFFFFFFFF))


def build(side, inp, pe, addrs, ctx):
    # lazy import: the contract test loads case modules without unicorn
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CWorldMap')
        assert off['m_pData'][0] == 0x10, off
        doff = layout.our_offsets(pdb, 'CWorldMapData')
        assert doff['m_nAreas'][0] == 0x20, doff

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    data = blk_alloc(0xB8)
    bn = blk_alloc(4)
    bl = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('nMap', bn, 4, 'val'), ('nLink', bl, 4, 'val')])
    uc = m.uc
    w32(uc, bn, 0)
    w32(uc, bl, inp['link'])

    # Each side's planted vtable and the deleting dtor it actually names.
    vt = VT_EXE if side == 'orig' else addrs['vt_ours']
    dt = struct.unpack('<I', uc.mem_read(vt + 4, 4))[0]

    def clist(vals):
        hdr = blk_alloc(0x1C)
        nodes = [blk_alloc(0xC) for _ in vals]
        for i, n in enumerate(nodes):
            nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
            prv = nodes[i - 1] if i > 0 else 0
            w32(uc, n, nxt, prv, vals[i])
        w32(uc, hdr, vt,
            nodes[0] if nodes else 0,
            nodes[-1] if nodes else 0,
            len(vals), 0, 0, 10)
        return hdr

    w32(uc, this + 0x10, data)
    w32(uc, data + 0x20, inp['n_areas'])
    l0 = clist(inp['l0'])
    l1 = clist(inp['l1'])

    m.add_stub({'name': 'getalllinks',
                'addr': 0x559840 if side == 'orig' else addrs['ga_ours'],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'rets': [l0, l1]})
    m.add_stub({'name': 'dtor', 'addr': dt,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    return m


SETS = {
    'first': {'link': 7, 'n_areas': 2, 'l0': [7], 'l1': [9]},
    'second': {'link': 7, 'n_areas': 2, 'l0': [1, 2], 'l1': [7]},
    'none': {'link': 7, 'n_areas': 2, 'l0': [1], 'l1': [2]},
    'count0': {'link': 7, 'n_areas': 0, 'l0': [], 'l1': []},
}

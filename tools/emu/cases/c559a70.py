# 0x559A70 CWorldMap::GetLinkIndex (exe) / CWorldMap::GetLinkIndex (ours).

# GetAllLinks(nMap, nSrcArea) at 0x559a81 (stubbed BOTH sides -- the recorded
# (nMap, nSrcArea) pair is THE differential), then a native walk of the
# planted CWorldMapList: head at header+4 (0x559a86, je 0x559a97 on empty),
# per node the exe has GetLink(nMap, nLink) INLINED -- assert nMap <
# m_nMapCount at 0x559ab2 (UTIL_ASSERT line 586, 0x780c00 call at 0x559acb)
# and nLink < m_pData[nMap].m_nLinks at 0x559ada (line 587; data offset =
# nMap*0xB8 computed at 0x559a9d-a8), then &m_ppLinks[nMap][nLink*0xD8]
# (0x559af9-b09) and cmp m_nArea (offset 0) against nDstArea (0x559b09).
# Ours keeps GetLink OUT-OF-LINE on purpose (src/CWorldMap.cpp:426 "NOTE:
# Uninline") -- its compiled GetLink/GetLinkIndex run natively over the same
# planted state (GetLink's own asserts are the exe's inlined ones; none fire
# in a driven set).  nFoundLink is written into the DEAD nSrcArea argument
# slot (0x559a8f -> [esp+0x1c] == entry+8) and loaded back at 0x559b30;
# stride temp lands in the dead nMap slot (0x559aa8).  Teardown: the list is
# deleted through its vtable slot +4 with bRet=1 (0x559b2d) -- each side's
# own vtable resolves its own deleting dtor natively; the frees inside are
# inline_ok stubs.  A NULL list is undrivable: the exe derefs the head at
# 0x559a86 BEFORE the 0x559b1f NULL test -- GetAllLinks never returns NULL,
# the guard only protects the dtor (a crashing set yields ERROR, not a
# comparison; same policy as c559b40).
#
# Fixture: one world map with 2 maps (m_nMapCount=2, data blob 2*0xB8,
# m_nLinks=3 at +0x2C of both blobs), m_ppLinks[0]/[1] = two identical link
# tables; the clist holds LINK INDEXES (0..n) and the tables hold each
# link's m_nArea at offset 0 -- the hit sets exercise first/last iteration,
# break, and the drain-to--1 miss; 'empty' covers the je 0x559a97 arm (dtor
# still runs); 'map1' exercises the 0xB8*nMap stride in the assert and the
# m_ppLinks[1] table fetch.

import struct
from pathlib import Path

VT_EXE = 0x84EBCC

CASE = {
    'name': 'CWorldMap::GetLinkIndex',
    'short': 'CWorldMap::GetLinkIndex',
    'exe': 0x559A70,
    'ours': 'CWorldMap::GetLinkIndex',
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x40,
    # Nothing on `this` is written by either side; the three pointers/
    # counters are planted raw (m_ppLinks +0x18 is PDB-unannotated, see
    # c559b40).
    'members': (),
    'field_mapped': True,
    'extra': {
        'vt_ours': ('map', '??_7?$CList@II@@6B@'),
        'ga_ours': ('map', '?GetAllLinks@CWorldMap@@QAEPAV?$CList@II@@II@Z'),
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # ours' deleting-dtor teardown reaches both scalar-delete flavors
        # (sized ??3@YAXPAXI@Z and plain ??3@YAXPAX@Z) depending on the
        # compat path; same modeling as c559b40.
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        'opdel2_ours': ('map', '??3@YAXPAX@Z'),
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
        assert off['m_ppLinks'][0] == 0x18, off

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    data = blk_alloc(2 * 0xB8)
    larr = blk_alloc(2 * 4)
    lk = [blk_alloc(3 * 0xD8) for _ in range(2)]

    bn = blk_alloc(4)
    bs = blk_alloc(4)
    bd = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('nMap', bn, 4, 'val'), ('nSrc', bs, 4, 'val'),
                 ('nDst', bd, 4, 'val')])
    uc = m.uc
    w32(uc, bn, inp['map'])
    w32(uc, bs, inp['src'])
    w32(uc, bd, inp['dst'])
    vt = VT_EXE if side == 'orig' else addrs['vt_ours']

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

    # World map: 2 maps, m_nLinks=3 per data blob, two identical link
    # tables (m_nArea at link offset 0 = inp['areas'][i]).
    w32(uc, this + 0x8, 2)
    w32(uc, this + 0x10, data)
    w32(uc, this + 0x18, larr)
    for mi in range(2):
        w32(uc, data + mi * 0xB8 + 0x2C, 3)
        w32(uc, larr + 4 * mi, lk[mi])
        for i, area in enumerate(inp['areas']):
            w32(uc, lk[mi] + i * 0xD8, area)

    # The list holds link indexes; GetAllLinks (stubbed) returns it once.
    links = clist(list(range(len(inp['areas']))))

    m.add_stub({'name': 'util_assert',
                'addr': 0x780C00 if side == 'orig' else addrs['ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_cstr': [False, True, True, False], 'noreturn': True})
    m.add_stub({'name': 'getalllinks',
                'addr': 0x559840 if side == 'orig' else addrs['ga_ours'],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'rets': [links]})
    if side == 'orig':
        # deleting dtor frees the list header itself (bRet=1)
        m.add_stub({'name': 'opdel', 'addr': 0x7FC984,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'inline_ok': True})
        # m_pBlocks.FreeDataChain() with the planted blocks=NULL
        m.add_stub({'name': 'plex_free', 'addr': 0x7FB7C8,
                    'conv': 'thiscall', 'nargs': 1, 'pop': 0,
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'opdel', 'addr': addrs['opdel_ours'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'opdel2', 'addr': addrs['opdel2_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'inline_ok': True})

    return m


SETS = {
    'hit-first':  {'areas': [5, 7],    'dst': 5,  'map': 0, 'src': 0},
    'hit-second': {'areas': [5, 7],    'dst': 7,  'map': 0, 'src': 0},
    'hit-last':   {'areas': [5, 7, 9], 'dst': 9,  'map': 0, 'src': 0},
    'miss':       {'areas': [5, 7],    'dst': 99, 'map': 0, 'src': 2},
    'empty':      {'areas': [],        'dst': 1,  'map': 0, 'src': 0},
    'map1':       {'areas': [5, 7],    'dst': 7,  'map': 1, 'src': 1},
}

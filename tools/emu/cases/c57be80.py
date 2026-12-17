"""0x57BE80 IcewindCProjectileScorcher::GatherTargets(this) -- the Scorcher
wave target gather (evidence docs/evidence/57BE80.md).

Exe 0x57BE80 (thiscall): reads the signed SHORT direction m_nDirection
(+0x1DC), indexes the static CPoint table m_offsets (exe _Myfirst at
0x8E52D4), builds the four wave corners around m_pos / m_targetPos,
computes their bounding rect, constructs the local CPtrList targets
(CPtrList_Construct(10), vtable 0x847B78), calls
m_pArea->GetAllInPoly(rect, corners, 4, CAIObjectType::ANYONE,
m_pArea->m_visibleTerrainTable, targets, TRUE) (0x46D7E0); walks the
returned nodes (next +0, id +8): for each id not in m_struckTargets
(VC6 std::set at +0x2B6: _Myhead +4, _Multi +8, _Mysize +0xC; lower_bound
0x577D90) and != m_sourceId, calls Strike(id, FALSE) via vtable slot
0x8C and inserts id into the set. Destroys the list (CObList_Destruct
0x7FB298). No this writes.

Ours (src/CProjectile.cpp:4927) is the same body at the live layout
(m_nDirection +0x1EE, m_offsets static vector _Myfirst at the map
symbol ?m_offsets@IcewindCProjectileScorcher@@... = VA 0xEECAB0, tree
set at +0x2CC). Fixture: static offset tables planted at shared BLK
entries at each side's own vector first pointer; local found-list header
written by the GetAllInPoly stub (nodes shared BLK; stack/list/terrain/
ANYONE args masked, count and flag compared); empty-tree sentinels
planted at each side's std::set so the real lower_bound walks terminate
and skip. Sets cover empty list and source-id-only lists (Strike not
called). The non-source target insertion arm is NOT driven: the VC6
16-byte set at +0x2B6 and the MSVC 8-byte set at +0x2CC are an
irreconcilable representation (no field_map rows) -- the same
stdlib-representation family as c57AEB0/c57C510. returns 'void'.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'IcewindCProjectileScorcher::GatherTargets',
    'short': 'Scorcher::GatherTargets',
    'exe': 0x57BE80,
    'ours': ('map', '?GatherTargets@IcewindCProjectileScorcher@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileScorcher',
    'this_size': 0x300,
    'members': ('m_nDirection', 'm_pos', 'm_targetPos', 'm_pArea',
                'm_sourceId'),
    'field_mapped': True,
    'extra': {
        'gip_orig': 0x46D7E0,
        'gip_ours': ('map',
                     '?GetAllInPoly@CGameArea@@QAEXABVCRect@@PAVCPoint@@FABVC'
                     'AIObjectType@@PBEAAV?$CTypedPtrList@VCPtrList@@PAH@@E@Z'),
        'pctl_orig': 0x7FB239,
        'odl_orig': 0x7FB298,
        'dels_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}


def _ours_offsets_va(pe, pdb):
    import truth
    from machine import IMAGE_BASE
    maptext = Path(pdb).with_suffix('.map').read_text(errors='replace')
    pub = truth.parse_map(maptext)
    key = '?m_offsets@IcewindCProjectileScorcher@@2V?$vector@VCPoint@@V?$allocator@VCPoint@@@std@@@std@@A'
    return IMAGE_BASE + pub[key]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x500)
    table = blk_alloc(0x100)
    vt = blk_alloc(0x40)
    p = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    o = ctx['off'][side]
    def O(n):
        return o[n]
    # 16 CPoint offsets: entry d = (dx, dy)
    for d in range(16):
        m.uc.mem_write(table + 8 * d, p('<ii', inp.get('ox', 3) + d,
                                        inp.get('oy', -2) - d))
    m.set_this(O('m_nDirection'), p('<h', inp['dir']))
    m.set_this(O('m_pos'), p('<ii', inp['px'], inp['py']))
    m.set_this(O('m_targetPos'), p('<ii', inp['tx'], inp['ty']))
    m.set_this(O('m_pArea'), p('<I', area))
    m.set_this(O('m_sourceId'), p('<i', inp['source']))

    if side == 'orig':
        m.uc.mem_write(0x8E52D4, p('<I', table))
        # empty VC6 set sentinel: set+4 _Myhead -> node, head+4 -> nil,
        # global nil 0x8E28C8 -> node
        node = blk_alloc(0x20)
        m.uc.mem_write(node, p('<III', node, node, node))
        setoff = O('m_struckTargets')
        m.uc.mem_write(this + setoff + 4, p('<I', node))
        m.uc.mem_write(0x8E28C8, p('<I', node))
        m.add_stub({'name': 'CPtrList::CPtrList', 'kind': 'code',
                    'addr': addrs['pctl_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
        m.add_stub({'name': 'CObList::~CObList', 'kind': 'code',
                    'addr': addrs['odl_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
    else:
        va = _ours_offsets_va(pe, ctx['pdb'])
        m.uc.mem_write(va, p('<I', table))
        node = blk_alloc(0x20)
        m.uc.mem_write(node, p('<III', node, node, node))
        m.uc.mem_write(node + 0xC, p('<H', 0x0101))
        setoff = O('m_struckTargets')
        m.uc.mem_write(this + setoff, p('<II', node, 0))
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dels_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})

    # fake this vtable slot 0x8C = Strike stub
    m.uc.mem_write(vt + 0x8C, p('<I', STUB_PAGE + 0x100))
    m.set_this(0, p('<I', vt))
    m.add_stub({'name': 'IcewindCProjectileScorcher::Strike', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, 0xFF],
                'default': {'ret': 0}})

    # found-list nodes
    ids = list(inp.get('ids', []))
    nodes = [blk_alloc(0x10) for _ in ids]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, p('<III', nxt, 0, ids[i] & 0xFFFFFFFF))
    lh = [0, nodes[0] if nodes else 0, nodes[-1] if nodes else 0, len(nodes)]
    m.add_stub({'name': 'CGameArea::GetAllInPoly', 'kind': 'code',
                'addr': addrs['gip_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28,
                'arg_masks': [0, 0, 0, None, 0, 0, 0, None],
                'default': {'writes': [(5, lh)], 'ret': 0}})
    return m


SETS = {
    'A-empty-list': dict(dir=0, px=100, py=100, tx=300, ty=200,
                         source=0x1000, ids=[]),
    'B-source-only': dict(dir=3, px=100, py=100, tx=300, ty=200,
                          source=0x1000, ids=[0x1000]),
    'C-two-source-entries': dict(dir=15, px=-50, py=60, tx=250, ty=-40,
                                 source=0x42, ids=[0x42, 0x42]),
    'D-dir-mid': dict(dir=7, px=0, py=0, tx=0, ty=0, source=0,
                      ids=[], ox=0, oy=0),
}

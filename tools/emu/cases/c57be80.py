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
(VC6 std::set<DWORD> at +0x2B6: _Myhead +4, _Multi +8, _Mysize +0xC;
lower_bound 0x577D90, compares at 0x57C09B unsigned) and != m_sourceId
(+0x72, 0x57C0B6), calls Strike(id, FALSE) via vtable slot 0x8C
(0x57C0C7) and THEN inserts id (inlined insert_unique 0x57C0CD..
0x57C16B, _Insert 0x55C510). Destroys the list (CObList_Destruct
0x7FB298). No this writes of its own.

Ours (src/CProjectile.cpp:5398) is the same body at the live layout
(every member offset comes from the live PDB through ctx['off'];
m_offsets static vector _Myfirst at the map symbol
?m_offsets@IcewindCProjectileScorcher@@...; MSVC std::set<DWORD> at the
m_struckTargets offset: probe _Find_lower_bound 0x6EF870 twice, node
init in the body, _Tree_val::_Insert_node 0x70C620).  Fixture: static
offset tables planted at shared BLK entries at each side's own vector
first pointer; local found-list header written by the GetAllInPoly
stub (nodes shared BLK; list/terrain/ANYONE args masked, count and
flag compared).  The rect and the corner array live on each side's
own stack, so the stub records what the callee reads: left/top/right/
bottom and the four corners (arg_dwords lane).  Sets O-Q are the other
arms of the unrolled min / max trees (0x57BF1B..0x57BFE8): an offset
with a negative x, a target left of / right of the source, above /
below, all-negative and equal positions.  Flip proofs of that lane:
exe 0x57BEB7 add -> sub -> O, Q DIFF; exe 0x57BF2B (left arm) NOPed
-> O DIFF.

The struck set is DRIVEN (second read): each side holds one Python key
model (seeded with 'struck', unsigned DWORD order) planted as a
right-leaning chain of black nodes under the head, so every probe runs
REAL code -- exe lower_bound 0x577D90 with the compares at 0x57C08F /
0x57C09B, the inlined insert_unique walk 0x57C0CD..0x57C150 with the
real iterator decrement 0x55CC10; ours _Find_lower_bound with the
_Isnil / key compares at 0x70932E / 0x709334 and 0x709384 / 0x70938A.
Only the allocating inserts are inline_ok model stubs (exe _Insert
0x55C510; ours operator new + _Insert_node): a new key gets its node
planted into the chain, so the NEXT walk round's own probe finds it (a
target listed twice is struck once).  The compared stream is
Strike(id, FALSE) in order + GetAllInPoly.  Flip proofs (set J runs
exe 0x57C087 x4 / 0x57C09B x3 / 0x57C0C7 x3, ours 0x70932E x4 /
0x709334 x3): NOP of the exe's source skip 0x57C0B9 -> B, C DIFF; NOP
of the exe's struck skip 0x57C0B0 -> G, L DIFF; ours' insert model not
linking the new node -> I, N DIFF.  Ours initialises its node
in the function body (0x7093C7..0x7093DC) where the exe makes one
call, so the write sequences differ by construction: the verdict is
EQUAL(state), never plain EQUAL.  NOT TESTED: the insert bodies
themselves (allocation, rebalancing, head/size bookkeeping -- 0x57C510
has its own row) and the callee bodies (Strike 0x57C1D0, GetAllInPoly
0x46D7E0, list ctor/dtor).  returns 'void'.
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
        'ins_orig': 0x55C510,
        'ins_ours': ('map',
                     '?_Insert_node@?$_Tree_val@U?$_Tree_simple_types@I@std@@@std@@'
                     'QAEPAU?$_Tree_node@IPAX@2@U?$_Tree_id@PAU?$_Tree_node@IPAX@'
                     'std@@@2@QAU32@@Z'),
        'new_ours': ('map', '??2@YAPAXI@Z'),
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
    # 0x100: slot 0x8C must not fall into the blocks allocated after it
    vt = blk_alloc(0x100)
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
    setoff = O('m_struckTargets')

    # The struck set: one Python key model per side (seeded with
    # 'struck', unsigned DWORD order -- both sides compare unsigned).
    # Exe (VC6 _Tree, 16 bytes): the keys are planted as a chain of black
    # nodes {_Left, _Parent, _Right, _Value +0xC, _Color +0x10} hanging
    # right off the root, left = the NIL node behind [0x8E28C8]; the head
    # {_Left = leftmost, _Parent = root, _Right = rightmost} sits at
    # set+4.  Ours (MSVC _Tree, 8 bytes {_Myhead, _Mysize}): the same
    # chain {_Left, _Parent, _Right, _Color +0xC, _Isnil +0xD, key +0x10}
    # with the head (black, _Isnil) as the nil.  A right chain keeps every
    # probe's answer exact: one node per key, order = unsigned.
    model = sorted(set(k & 0xFFFFFFFF for k in inp.get('struck', [])))
    blocks = {k: blk_alloc(0x20) for k in model}
    head = blk_alloc(0x20)
    nil = blk_alloc(0x20)

    def plant_tree():
        chain = [blocks[k] for k in model]
        first = chain[0] if chain else head
        last = chain[-1] if chain else head
        if side == 'orig':
            for i, k in enumerate(model):
                m.uc.mem_write(blocks[k], p('<IIII', nil,
                                            chain[i - 1] if i else head,
                                            chain[i + 1] if i + 1 < len(chain) else nil,
                                            k) + p('<I', 1))
            m.uc.mem_write(head, p('<IIII', first, chain[0] if chain else nil,
                                   last, 0) + p('<I', 0))
            m.uc.mem_write(this + setoff + 4, p('<III', head, 0, len(chain)))
        else:
            for i, k in enumerate(model):
                m.uc.mem_write(blocks[k], p('<III', head,
                                            chain[i - 1] if i else head,
                                            chain[i + 1] if i + 1 < len(chain) else head)
                               + b'\x01\x00\x00\x00' + p('<I', k))
            m.uc.mem_write(head, p('<III', first, chain[0] if chain else head,
                                   last) + b'\x01\x01\x00\x00')
            m.uc.mem_write(this + setoff, p('<II', head, len(chain)))

    if side == 'orig':
        m.uc.mem_write(0x8E52D4, p('<I', table))
        m.uc.mem_write(nil, p('<III', 0, 0, nil) + p('<I', 0) + p('<I', 1))
        m.uc.mem_write(0x8E28C8, p('<I', nil))
        plant_tree()
        m.add_stub({'name': 'CPtrList::CPtrList', 'kind': 'code',
                    'addr': addrs['pctl_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
        m.add_stub({'name': 'CObList::~CObList', 'kind': 'code',
                    'addr': addrs['odl_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
    else:
        va = _ours_offsets_va(pe, ctx['pdb'])
        m.uc.mem_write(va, p('<I', table))
        plant_tree()
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dels_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})

    # The inserting step is a model on both sides (stdlib code whose
    # shapes differ): a key the model does not hold gets a node planted
    # into the chain, so the next walk round's own probe finds it.  The
    # probe itself is REAL on both sides (see the docstring).
    def ins_action(mm, raw):
        # exe _Insert(this, &pair, &key, parent, child) -> &pair
        # raw = this, &pair, _W, _Lonode, &key (0x57C107..0x57C127)
        key = struct.unpack('<I', mm.uc.mem_read(raw[4], 4))[0]
        if key not in blocks:
            model.append(key)
            model.sort()
            blocks[key] = blk_alloc(0x20)
            plant_tree()
        mm.uc.mem_write(raw[1], p('<I', blocks[key]) + b'\x01')
        return raw[1], None

    def new_action(mm, raw):
        # ours operator new(size): a node block the body then initialises
        node = blk_alloc(0x20)
        mm.uc.mem_write(node, bytes(0x20))
        return node, None

    def node_action(mm, raw):
        # ours _Insert_node(this, id.lo, id.hi, node); key at node+0x10
        node = raw[3]
        key = struct.unpack('<I', mm.uc.mem_read(node + 0x10, 4))[0]
        if key not in blocks:
            model.append(key)
            model.sort()
            blocks[key] = node
            plant_tree()
        return node, None

    if side == 'orig':
        m.add_stub({'name': 'std::set<DWORD>::_Insert', 'kind': 'code',
                    'addr': addrs['ins_orig'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16, 'action': ins_action,
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': new_action,
                    'inline_ok': True})
        m.add_stub({'name': 'std::set<DWORD>::_Insert_node', 'kind': 'code',
                    'addr': addrs['ins_ours'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'action': node_action,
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
                # what the callee reads: the bounding rect and the four
                # corners (stack addresses differ by frame -- their content
                # is the claim)
                'arg_dwords': {1: [0, 4, 8, 12], 2: [0, 4, 8, 12, 16, 20, 24, 28]},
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
    # the main arm: Strike(id, FALSE) then the insert
    'E-one-new': dict(dir=1, px=100, py=100, tx=300, ty=200,
                      source=0x1000, ids=[0x2000]),
    'F-two-new': dict(dir=2, px=100, py=100, tx=300, ty=200,
                      source=0x1000, ids=[0x2000, 0x3000]),
    'G-struck-skip': dict(dir=3, px=100, py=100, tx=300, ty=200,
                          source=0x1000, struck=[0x2000],
                          ids=[0x2000, 0x3000]),
    'H-source-between': dict(dir=4, px=100, py=100, tx=300, ty=200,
                             source=0x1000, ids=[0x1000, 0x2000, 0x1000,
                                                 0x3000]),
    # the second walk round: the first round's insert makes round 2 and 3
    # skip the same id
    'I-repeat-in-list': dict(dir=5, px=100, py=100, tx=300, ty=200,
                             source=0x1000, ids=[0x2000, 0x2000, 0x2000]),
    # keys below / between / above the struck ones: the exe's real
    # iterator decrement 0x55CC10 runs when the attach point is not the
    # leftmost node
    'J-around-struck': dict(dir=6, px=100, py=100, tx=300, ty=200,
                            source=0x1000, struck=[5, 9],
                            ids=[3, 9, 7, 10]),
    'K-negative-hibit': dict(dir=8, px=-100, py=-100, tx=100, ty=100,
                             source=-1, struck=[-3, 2],
                             ids=[0x80000000, 0xFFFFFFFF, 1, -3, 2]),
    'L-struck-many': dict(dir=9, px=100, py=100, tx=300, ty=200,
                          source=0x1000, struck=[1, 2, 3, 4, 5, 6],
                          ids=[0, 3, 6, 7, 5]),
    'M-dir15-struck': dict(dir=15, px=-50, py=60, tx=250, ty=-40,
                           source=0x42, struck=[0x42, 0x41],
                           ids=[0x42, 0x43, 0x40, 0x41]),
    'N-new-first-then-struck': dict(dir=10, px=100, py=100, tx=300,
                                    ty=200, source=0x1000,
                                    struck=[0x2000],
                                    ids=[0x3000, 0x2000, 0x3000, 0x4000,
                                         0x4000]),
    # geometry: the corners and their bounding rect for an offset that
    # points the other way (the table entry is the fixture's, sign
    # free) and a target on the other side of the source -- the other
    # arms of the unrolled min / max trees (0x57BF27..0x57BFE8)
    'O-left-above': dict(dir=0, px=100, py=200, tx=90, ty=100, source=0x1000,
                         ox=-3, oy=2, ids=[0x2000]),
    'P-right-below': dict(dir=0, px=100, py=100, tx=104, ty=300,
                          source=0x1000, ox=-3, oy=2, ids=[0x2000]),
    'Q-neg-zero-off': dict(dir=2, px=-7, py=-9, tx=-7, ty=-9, source=0,
                           ox=0, oy=-5, ids=[]),
}

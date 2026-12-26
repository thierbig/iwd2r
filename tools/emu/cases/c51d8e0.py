"""0x51D8E0 CPathSearch::InsertOpenList(CPathNode*)

exe 0x51D8E0 (thiscall, ecx=this, arg push [esp+0x10]=insertNode, ret 0x4):

- null-insert assert: `cmp esi,ebx(0); jne 0x51d908` else UtilAssert
  (0x162, 0x8AC644, 0x8AC6C4, 0) at 0x51D900 (line 354).
- node prep 0x51D908-0x51D90F: byte TRUE -> [esi+0x1C] (m_fIsOpen),
  [esi+4] = 0 (m_listOpenLeft), [esi+8] = 0 (m_listOpenRight).
- `inc WORD PTR [edi+0xe]` (m_nOpenList) at 0x51D912; level grow:
  ebp = 1 << (byte) m_openListLevel [edi+0xC]; movsx of the new count
  vs ebp, equal -> `inc eax; mov WORD PTR [edi+0xC],ax` (0x51D930).
- bit-walk 0x51D935-0x51D98B: start ebp = m_openList [edi+8]; level-2
  down to 1: test (1<<bit) & m_nOpenList -> right [+8] / left [+4];
  NULL hop -> UtilAssert(0x175, 0x8AC644, 0x8AC6B0, hop) at 0x51D979
  (line 373).
- link 0x51D98D-0x51D99F: node->parent [esi+0xC] = slot; slot != 0 and
  `test BYTE PTR [edi+0xE],0x1` (count LSB) -> slot->right [+8] else
  slot->left [+4].
- bubble 0x51D9A4-0x51D9C6: while prev (eax) != NULL: insert->costTotal
  [esi+0x18] > prev->costTotal [eax+0x18] -> done; equal and
  insert->costStart [esi+0x14] < prev->costStart [eax+0x14] -> done;
  else SwapOpenListEntries(this, prev, insert) CALL 0x51D7A0 at
  0x51D9BC (real call on both sides, not inlined) and prev =
  insert->parent.
- tail: prev == NULL -> m_openList [edi+8] = insert (0x51D9C8 /
  0x51D9D6 / 0x51D9D9 all three exit paths).

ours: real SwapOpenListEntries (0x6B3DF0) executes too; CPathNode layout
is shared (header offsets == exe listing: left +4, right +8, parent +0xC,
costStart +0x14, costTotal +0x18, fIsOpen +0x1C -- asserted against ours'
PDB in build()), so node blocks are one blk_alloc per node at the SAME
address both sides. Only the CPathSearch this-side offsets go through
ctx['off'] (m_openList / m_openListLevel / m_nOpenList).

Sets drive: null-insert assert, empty tree (becomes root), bubble past
the root (one swap + rotation), walk-right then stay (larger cost),
double bubble through a 3-level chain (three swaps), and the costStart
tie-break stay arm (0x51D9B6). All verdicts expected EQUAL: no statics,
no image-span stores, tree state identical.
"""
import struct


CASE = {
    'name': 'CPathSearch::InsertOpenList',
    'short': 'PathSearch::InsertOpenList',
    'exe': 0x51D8E0,
    'ours': ('map', '?InsertOpenList@CPathSearch@@QAEXPAVCPathNode@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CPathSearch',
    'this_size': 0x18,
    'members': ('m_openList', 'm_openListLevel', 'm_nOpenList'),
    'field_mapped': False,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}

# shared CPathNode offsets (exe listing == ours' header; asserted vs PDB)
N_LEFT, N_RIGHT, N_PARENT = 0x4, 0x8, 0xC
N_COSTSTART, N_COSTTOTAL, N_FISOPEN = 0x14, 0x18, 0x1C

# node graphs per set: (addr keys, fields) rooted at nroot with optional
# nR (root->right) and nRL (R->left); nins is the inserted node.
TREES = {
    's2-empty-tree-becomes-root': dict(
        nOpenList=0, level=0,
        root=dict(), ins=dict(costTotal=50)),
    's3-bubble-past-root': dict(
        nOpenList=1, level=1,
        root=dict(costTotal=100), ins=dict(costTotal=50)),
    's4-walk-right-stay': dict(
        nOpenList=5, level=3,
        root=dict(costTotal=1),
        R=dict(costTotal=10), ins=dict(costTotal=99)),
    's5-double-bubble-3swaps': dict(
        nOpenList=11, level=4,
        root=dict(costTotal=30),
        R=dict(costTotal=20), RL=dict(costTotal=10),
        ins=dict(costTotal=5)),
    's6-tiebreak-coststart-stay': dict(
        nOpenList=1, level=1,
        root=dict(costTotal=100, costStart=5),
        ins=dict(costTotal=100, costStart=3)),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]

    # shared CPathNode offsets: ours' PDB must agree with the exe listing
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        uo = layout.our_offsets(pdb, 'CPathNode')
        assert uo['m_listOpenLeft'][0] == N_LEFT
        assert uo['m_listOpenRight'][0] == N_RIGHT
        assert uo['m_listOpenParent'][0] == N_PARENT
        assert uo['m_costStart'][0] == N_COSTSTART
        assert uo['m_costTotal'][0] == N_COSTTOTAL
        assert uo['m_fIsOpen'][0] == N_FISOPEN

    nodes = {k: blk_alloc(0x20)
             for k in ('nroot', 'nR', 'nRL', 'nins')}

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('insertNode', blk_alloc(4), 4, 'val')])
    m.set_arg('insertNode', 0,
              struct.pack('<I', 0 if inp.get('nullnode') else nodes['nins']))

    def seed(node, fields):
        for k, v in fields.items():
            a = node + dict(left=N_LEFT, right=N_RIGHT, parent=N_PARENT,
                            costStart=N_COSTSTART, costTotal=N_COSTTOTAL,
                            fIsOpen=N_FISOPEN)[k]
            m.uc.mem_write(a, struct.pack('<B' if k == 'fIsOpen' else '<i', v))

    def link(child, parent):
        # parent's left/right down-pointer + child's parent up-pointer
        side_key = 'left' if child is nodes.get('nRL') else 'right'
        if parent is not None:
            m.uc.mem_write(parent + (N_LEFT if side_key == 'left' else N_RIGHT),
                           struct.pack('<I', child))
            m.uc.mem_write(child + N_PARENT, struct.pack('<I', parent))

    t = TREES[inp['set']]
    root = nodes['nroot']
    seed(root, t.get('root', {}))
    if 'R' in t:
        r = nodes['nR']
        seed(r, t.get('R', {}))
        link(r, root)
        if 'RL' in t:
            rl = nodes['nRL']
            seed(rl, t.get('RL', {}))
            m.uc.mem_write(r + N_LEFT, struct.pack('<I', rl))
            m.uc.mem_write(rl + N_PARENT, struct.pack('<I', r))
    seed(nodes['nins'], t.get('ins', {}))

    # this-side open-list state (offsets via ctx['off'])
    m.uc.mem_write(this + off['m_openList'],
                   struct.pack('<I', 0 if inp.get('noTree') else root))
    m.uc.mem_write(this + off['m_openListLevel'],
                   struct.pack('<h', t['level']))
    m.uc.mem_write(this + off['m_nOpenList'],
                   struct.pack('<h', t['nOpenList']))

    if inp.get('asserting'):
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['assert_orig' if side == 'orig'
                                  else 'assert_ours'],
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                    'arg_masks': [0, 0, 0, None]})
    return m


SETS = {
    # null insertNode -> UTIL_ASSERT(354) noreturn on both sides
    's1-null-insert-assert': dict(nullnode=1, asserting=1,
                                  set='s2-empty-tree-becomes-root'),
    # empty tree: ++count, no walk, slot NULL -> m_openList = insert
    's2-empty-tree-becomes-root': dict(noTree=1, set='s2-empty-tree-becomes-root'),
    # insert cheaper than the single root: one swap, rotation to root
    's3-bubble-past-root': dict(set='s3-bubble-past-root'),
    # walk right (bit 1 of 6), slot->left link, higher cost -> stay
    's4-walk-right-stay': dict(set='s4-walk-right-stay'),
    # walk right+left (bits of 12), three swaps to the root
    's5-double-bubble-3swaps': dict(set='s5-double-bubble-3swaps'),
    # equal costTotal, lower costStart -> stay (exe jl 0x51D9B6)
    's6-tiebreak-coststart-stay': dict(set='s6-tiebreak-coststart-stay'),
}

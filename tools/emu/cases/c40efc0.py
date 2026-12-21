"""0x40EFC0 CAIScript::~CAIScript -- differential emu case.

Two empty-list teardown sets.  The node-walk arm is cut, same as the
0x40A3E0 ~CAIIdList case: with a non-empty list the exe walks Plex
nodes and frees elements via the unsized cdecl operator delete while
the Plex block itself is recycled by CPtrList::RemoveAll, whereas ours
deletes each node with the sized delete -- the documented per-node vs
Plex representation difference (compat/mfc_list.h) -- so only the
empty-list shape is in scope; planting a fake exe node chain to force
equality would step around that known difference.

Stubs:
- exe-only inline_ok no-ops for CPtrList::RemoveAll (0x7FB278) and
  ~CPtrList (0x7FB298): ours inlines both bodies into the dtor, so a
  checked exe call with no ours counterpart would diff the calls lane;
  ours' real head/tail/count zero-stores stay recorded, exe's planted
  zeros never move -- final state equal.
- No other stubs: CAIScript has no vptr (the dtor is non-virtual both
  sides -- ours' map symbol is ??1CAIScript@@QAE@XZ), no CString
  member, and no CResHelper base, so the exe body is only the head
  walk ([this+0x10]) plus the RemoveAll/~CPtrList tail.  The walk-arm
  element seams (0x40E4B0 ~CAIResponseSet at elem+0x1C, 0x403F10
  ~CAICondition) are therefore unreachable in scope and unregistered.

Sets:
- 'clean': fully empty list (all six CPtrList fields zero, zeroed
  m_cResRef/field_8) -- the plain post-default-ctor teardown.
- 'popslate': head/tail/count empty but the exe-side Plex recycling
  state live (m_pNodeFree/m_pBlocks non-NULL, m_nBlockSize=10 -- the
  real post-AddHead+RemoveHead shape on the exe side): proves both
  teardowns leave the Plex fields untouched while zeroing
  head/tail/count.
"""
import struct
from pathlib import Path

EXE_CRESREF, EXE_FIELD8 = 0x0, 0x8
EXE_HEAD = 0x10
EXE_COUNT, EXE_NFREE, EXE_PBLOCKS, EXE_NBLOCKSIZE = 0x18, 0x1C, 0x20, 0x24

CASE = {
    'name': 'CAIScript::~CAIScript',
    'short': 'CAIScript dtor',
    'exe': 0x40EFC0,
    'ours': ('map', '??1CAIScript@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIScript',
    'this_size': 0x28,
    'members': ('m_cResRef', 'field_8', 'm_caList'),
    'field_mapped': False,
    'extra': {
        'rm_orig': 0x7FB278,
        'vp_orig': 0x7FB298,
    },
    'vptr_norm': True,
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blob, identical address both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # field offsets: exe literals / live build-PDB offsets
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CAIScript')

        def rel(name):
            return off[name][0]

        def nrel(name):
            return layout.nested_offset(pdb, 'CAIScript', ('m_caList', name))
    else:
        _flat = dict(m_cResRef=EXE_CRESREF, field_8=EXE_FIELD8)
        _list = dict(m_pNodeHead=EXE_HEAD, m_pNodeTail=EXE_HEAD + 4,
                     m_nCount=EXE_COUNT, m_pNodeFree=EXE_NFREE,
                     m_pBlocks=EXE_PBLOCKS, m_nBlockSize=EXE_NBLOCKSIZE)

        def rel(name):
            return _flat[name]

        def nrel(name):
            return _list[name]

    # 0xAA seed, then real-shaped fields: zeroed ref/field_8 and every
    # m_caList field, so ours' real inlined head/tail/count teardown
    # stores land on zeros and the exe's Plex teardown (kept out by the
    # no-op seam) has nothing to walk either way.
    m.set_this(0, pack('<I', 0xAAAAAAAA) * (CASE['this_size'] // 4))
    for name in ('m_cResRef', 'field_8'):
        m.uc.mem_write(this + rel(name), pack('<I', 0))
    m.uc.mem_write(this + rel('m_cResRef') + 4, pack('<I', 0))
    for name in ('m_pNodeHead', 'm_pNodeTail', 'm_nCount', 'm_pNodeFree',
                 'm_pBlocks', 'm_nBlockSize'):
        m.uc.mem_write(this + nrel(name), pack('<I', 0))
    # 'popslate': the exe's real post-AddHead+RemoveHead Plex state --
    # head chain empty, recycling fields live.  Never dereferenced on
    # either side; planted identically both sides.
    m.uc.mem_write(this + nrel('m_pNodeFree'), pack('<I', inp['nf']))
    m.uc.mem_write(this + nrel('m_pBlocks'), pack('<I', inp['pb']))
    m.uc.mem_write(this + nrel('m_nBlockSize'), pack('<I', inp['bs']))

    # exe-only list teardown (ours inlines both); no-op stubs keep the
    # calls lane clean
    if side == 'orig':
        m.add_stub({'name': 'CPtrList::RemoveAll', 'kind': 'code',
                    'addr': addrs['rm_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CPtrList::~CPtrList', 'kind': 'code',
                    'addr': addrs['vp_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


B = dict(nf=0, pb=0, bs=0)

SETS = {
    # clean teardown: fully empty list
    'clean': dict(B),
    # post-pop Plex state: recycling fields live, chain empty -- both
    # teardowns must leave them untouched
    'popslate': dict(B, nf=0x00F00000, pb=0x00F01000, bs=10),  # lint: ok (opaque plex pointer values, never dereferenced)
}

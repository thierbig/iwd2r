"""0x40F050 CAIScript::Add(const CAICondition&, const CAIResponseSet&) --
differential emu case.

exe 0x40F050 (SEH-framed, ret 8): operator new(0x3C) via 0x7FC95B
(checked, elem = NULL skips the init), CPtrList_Construct(10) 0x7FB239
at elem+0 and elem+0x1C with the CAICondition/CAIResponseSet vtables
(0x847D58/0x847D4C) and m_weightTotal = 0 at elem+0x38 -- the inlined
CAIConditionResponse ctor -- then the real CAICondition::Set 0x403FB0
and CAIResponseSet::Set 0x40E6C0 with the two reference args, and the
tail CPtrList::AddTail(this+0xC, elem) 0x7FBE4E.

ours (src/CAIScript.cpp: m_caList.AddTail(new CAIConditionResponse(
condition, responseSet))): operator new -> the real out-of-line
CAIConditionResponse ctor 0x46bb90 (list ctors + both Sets inside it,
where the exe inlined them -- the documented call-shape asymmetry,
c40a1d0 class; row 7 / c40f960 proved both bodies byte-equal on these
sources) -> CTypedPtrList::AddTail.

Stub treatment:
- 'operator new' symmetric checked pair (exe 0x7FC95B, ours
  ??2@YAPAXI@Z) with action='bump_new': each side allocates the
  0x3C-byte element exactly once, so the bump arena hands out the same
  address on both sides and every downstream receiver/arg (ctor this,
  Set receivers, AddTail element) compares byte-for-byte.
- 'CPtrList::AddTail' symmetric checked seam (exe 0x7FBE4E, ours
  ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z 0x902000 -- ours calls the
  POSITION-returning overload via the IC thunk 0x41df0c, proven from
  the build disasm of ?Add@CAIScript@@...): the insert representation
  differs by the documented Plex vs per-node CNode allocation
  (compat/mfc_list.h -- the exe carves the node from a Plex block,
  ours news it individually, so node addresses cannot match), the
  c46a360/c406110 treatment: neither real body runs, the calls lane
  proves receiver this+0xC and the same element pointer on both sides.
- The ctor machinery runs REAL on both sides and is unstubbed:
  CPtrList_Construct(0x7FB239), both Sets, ours' ctor/list-ctor/Set
  internals.  With both sources empty both Set bodies take their
  loop-skip branch (row 7's both-empty fixture).

Sets:
- both-empty / weight-flip: sources zero except the weight-flip set's
  0x3039 in the source CAIResponseSet m_weightTotal, proving the copy
  carries a nonzero value into the new element (write lane on the elem
  block).
- one-trigger: cut, inherited from row 7 (c40f960): a source trigger
  node drives ours' real CAITrigger copy into compat CString
  operator= whose COW internals throw on synthetic fields -- fixture
  gap, not a behaviour difference; not re-attempted here.
"""
import struct
from pathlib import Path

EXE_HEAD, EXE_COUNT = 0x10, 0x18
EXE_NFREE, EXE_PBLOCKS, EXE_NBLOCKSIZE = 0x1C, 0x20, 0x24
EXE_TAIL = 0x14

CASE = {
    'name': 'CAIScript::Add',
    'short': 'CAIScript Add: news the element, Set-copies both sources, '
             'AddTail',
    'exe': 0x40F050,
    'ours': ('map', '?Add@CAIScript@@QAEXABVCAICondition@@'
             'ABVCAIResponseSet@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIScript',
    'this_size': 0x28,
    'members': ('m_cResRef', 'field_8', 'm_caList'),
    'field_mapped': False,
    'extra': {
        'nw_orig': 0x7FC95B,    # exe operator new (scalar/array folded)
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'at_orig': 0x7FBE4E,    # exe CPtrList::AddTail(void*)
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

# exe-side offsets, frozen listing literals
EXE = {'head': EXE_HEAD, 'tail': EXE_TAIL, 'count': EXE_COUNT,
       'nfree': EXE_NFREE, 'pblocks': EXE_PBLOCKS, 'nblocksize': EXE_NBLOCKSIZE,
       'weight': 0x1C}

W = dict(weight=0)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x28)
    src_cond = blk_alloc(0x20)
    src_set = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28,
                [('src_cond', src_cond, 4, 'ref'),
                 ('src_set', src_set, 4, 'ref')])
    # 0xAA seed, then real-shaped fields: zeroed ref/field_8 and every
    # m_caList field (the insert seam is stubbed, so nothing writes the
    # list on either side)
    m.set_this(0, b'\xAA' * 0x28)
    m.uc.mem_write(this + 0x0, pack('<I', 0))
    m.uc.mem_write(this + 0x4, pack('<I', 0))
    m.uc.mem_write(this + 0x8, pack('<I', 0))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'head': layout.nested_offset(pdb, 'CAIScript',
                                         ('m_caList', 'm_pNodeHead')),
            'tail': layout.nested_offset(pdb, 'CAIScript',
                                         ('m_caList', 'm_pNodeTail')),
            'count': layout.nested_offset(pdb, 'CAIScript',
                                          ('m_caList', 'm_nCount')),
            'nfree': layout.nested_offset(pdb, 'CAIScript',
                                          ('m_caList', 'm_pNodeFree')),
            'pblocks': layout.nested_offset(pdb, 'CAIScript',
                                            ('m_caList', 'm_pBlocks')),
            'nblocksize': layout.nested_offset(pdb, 'CAIScript',
                                               ('m_caList', 'm_nBlockSize')),
            'weight': layout.our_offsets(
                pdb, 'CAIResponseSet')['m_weightTotal'][0],
        }
    else:
        off = EXE

    for name in ('head', 'tail', 'count', 'nfree', 'pblocks', 'nblocksize'):
        m.uc.mem_write(this + off[name], pack('<I', 0))
    m.uc.mem_write(src_set + off['weight'], pack('<I', inp['weight']))

    # element allocation: symmetric checked pair, one 0x3C call per
    # side, same bump address both sides
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})

    # insert seam: symmetric checked, neither real body runs (Plex vs
    # per-node node allocation cannot match addresses)
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    'both-empty': dict(W),
    'weight-flip': dict(W, weight=0x3039),
}

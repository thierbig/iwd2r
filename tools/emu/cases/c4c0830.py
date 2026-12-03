"""0x4C0830 CGameEffectList::sub_4C0830(this, CGameEffect*) -- remove the
first list entry whose effect compares equal (CompareTo 0x4A4FC0), then
delete it through vtable slot 0; TRUE on a hit, FALSE otherwise.

Vanilla (annotate): walks the MFC CPtrList at ecx (head at [ecx+4],
node next at [node], value at [node+8]); per node calls
CGameEffect::sub_4A4FC0(pEffect, value, 0) with pEffect = [esp+0x18];
on a hit calls CPtrList_RemoveAt (0x7FB3E3 -- REAL code: relinks
head/tail, FreeNode 0x7FBE35 recycles the node into the free list:
[node]=old m_pNodeFree, count--, [this+0x10]=node) and vcalls
`call dword ptr [eax]` (slot 0, the scalar deleting dtor) on non-null
value.  Ours (src/CGameEffectList.cpp): GetHeadPosition/GetNext walk,
sub_4A4FC0, RemoveAt, `delete pNode` -- the compiled RemoveAt is
inlined with the identical relink writes (head [this+4], tail [this+8],
count-- at [this+0xC]) plus an operator delete call the exe has not
(MFC FreeNode recycles the node instead).

Fixture: one shared CPtrList object as thiscall this works directly --
exe reads head at [ecx+4], ours at 0x4(%ebx) with ebx=this: same
offsets (unlike the std::list rows, where VC6 vs MSVC2022 object
layouts differ).  Nodes are NULL-terminated (NOT a ring): first.prev=0,
last.next=0, value at node+8.  Each node's value is a distinct fake
effect block (vptr at [e] -> table at e+0x10, slot 0 = the side's dtor
stub) so the recorded delete argument identifies which node was hit.

Reconciliations: (1) the exe object is 0x1C bytes (free-list head at
+0x10), ours 16 -- this_size is kept 0x10 so the snapshot covers
exactly the fields both sides share (vptr/head/tail/count); exe's
[this+0x10]=node recycle write lands outside it (write-sequence only),
preseeded 0 so FreeNode's [node]=old-m_pNodeFree stores 0.  Hit sets
therefore land EQUAL(state) -- final head/tail/count equal, the exe's
two extra free-list writes show only in the write sequence.  (2) ours'
operator delete stubs are inline_ok (freed-node identity is still
pinned by the relink writes and the count write; the MFC free list vs
immediate-delete divergence is established project scope, cf. the
CPtrList measurement in the 0x515010 row).  The exe-side
RemoveAt/FreeNode runs REAL: its count-- must match ours' inlined one.

Dtor stub: the fixture vtables' slot 0 holds a stub hook, exe 0x499BE0
-- the real shared CGameEffect scalar deleting dtor, per the four
vtable instances 0x84BCF0/0x84BD18/0x84BC00/0x848848 whose slot 0
Ghidra labels PTR_CGameEffect__scalar_deleting_destructor (docs
4A08C0/4A09B0/4A02E0/48C310); ours ('map', '??1CGameEffect@@UAE@XZ').
The real bodies never run: the case compares the dispatch (this=value,
flag 1, once per non-null hit), not dtor internals.

Stubbed both sides, NOT inline_ok: sub_4A4FC0 (rets scripted per set
via inp['cmp'] -- the return sequence drives the walk and is compared
on every call) and the slot-0 dtor.  Returns 'u32' (TRUE/FALSE).
"""

import struct

CASE = {
    'name': 'CGameEffectList::sub_4C0830',
    'short': 'EffectList::sub_4C0830',
    'exe': 0x4C0830,
    'ours': ('map', '?sub_4C0830@CGameEffectList@@QAEHPAVCGameEffect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameEffectList',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {'cmp_orig': 0x4A4FC0,
              'cmp_ours': ('map', '?sub_4A4FC0@CGameEffect@@QAEHPAV1@H@Z'),
              'dtor_orig': 0x499BE0,
              'dtor_ours': ('map', '??1CGameEffect@@UAE@XZ'),
              'del_orig': 0x7FC984,
              'del_ours': ['??3@YAXPAXI@Z', '??3@YAXPAX@Z']},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)      # CPtrList object; +0x10 = exe free-list head
    eff = blk_alloc(0x20)       # the pEffect argument, fake vtable inside
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('effect', eff, 0x20, 'ref')])
    m.set_this(0, struct.pack('<I', this + 0x100))   # vptr stand-in, no vcall
    m.uc.mem_write(this + 0x10, struct.pack('<I', 0))  # MFC m_pNodeFree: empty

    nodes = []
    for i in range(inp['n']):
        n = blk_alloc(0x10)
        nodes.append(n)
        if i == inp.get('null', -1):
            data = 0
        else:
            e = blk_alloc(0x20)
            m.uc.mem_write(e + 0x00, struct.pack('<I', e + 0x10))
            m.uc.mem_write(e + 0x10, struct.pack('<I', addrs['dtor_' + side]))
            data = e
        m.uc.mem_write(n + 8, struct.pack('<I', data))    # node value
    for i, n in enumerate(nodes):     # NULL-terminated, NOT a ring
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i else 0
        m.uc.mem_write(n + 0, struct.pack('<I', nxt))
        m.uc.mem_write(n + 4, struct.pack('<I', prv))
    m.set_this(4, struct.pack('<I', nodes[0] if nodes else 0))
    m.set_this(8, struct.pack('<I', nodes[-1] if nodes else 0))
    m.set_this(0xC, struct.pack('<I', inp['n']))

    m.add_stub({'name': 'CGameEffect::sub_4A4FC0', 'kind': 'code',
                'addr': addrs['cmp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'rets': list(inp['cmp'])})
    m.add_stub({'name': 'CGameEffect::~CGameEffect (scalar deleting)',
                'kind': 'code', 'addr': addrs['dtor_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'action': 'free'})
    dels = addrs['del_' + side]
    if not isinstance(dels, list):
        dels = [dels]
    for a in dels:                    # ours hooks sized+unsized ??3
        m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    return m


SETS = {
    'set1-empty':        dict(n=0, cmp=()),
    'set2-hit-single':   dict(n=1, cmp=(1,)),
    'set3-hit-second':   dict(n=2, cmp=(0, 1)),
    'set4-hit-last-of3': dict(n=3, cmp=(0, 0, 1)),
    'set5-no-match':     dict(n=3, cmp=(0, 0, 0)),
    'set6-null-data-hit': dict(n=1, cmp=(1,), null=0),
    'set7-hit-first-of3': dict(n=3, cmp=(1, 0, 0)),
    'set8-hit-middle-of3': dict(n=3, cmp=(0, 1, 0)),
}

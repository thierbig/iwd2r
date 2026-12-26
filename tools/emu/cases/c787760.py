"""Differential emu case: CDimm::MoveRequests(int nOldPriority,
int nNewPriority, int nCount)  exe 0x787760 / ours ?MoveRequests@CDimm@@QAEXHHH@Z.

Walks one of the three m_lRequested* CObLists (selected by nOldPriority:
0 LOW / 1 MEDIUM / 2 HIGH) and calls SetNewPriority(pRes, nNewPriority)
on each non-NULL entry, at most nCount times; any other nOldPriority is
UTIL_ASSERT(FALSE).

Both sides compile the CObList walk INLINE (exe: head `mov esi,[ebx+0x9a]`
0x78779d, next `mov esi,[esi]` 0x7877b6, data `mov eax,[eax+8]` 0x7877ba;
ours: `mov edi,0x9a(%ebx)` 0x4b8dd1, `mov (%edi),%edi` 0x4b8e8, data
`mov 0x8(%edi),%eax` 0x4b8de4) with the count decrement before the
NULL-data test on both sides, so there are no accessor stubs.  The node
chains are planted on the heap and pointed at the list-head fields
(m_pNodeHead at CObList base+4: exe/ours agreed LOW +0x62, MEDIUM +0x7E,
HIGH +0x9A -- ours' bases live-checked against the build PDB).  The node
data pointers go to planted blobs; SetNewPriority is stubbed WATCHED on
both sides (exe 0x788BE0 / ours via map, thiscall 2 args pop 8) so the
compared stream is exactly the sequence of (pRes, nNewPriority) calls.

CUtil::UtilAssert is stubbed NORETURN on both sides (c4022e0 precedent,
c782470 fixture): the default arm dies at the call on both sides and
compares only the termination record; arg_cstr pins the expression
CONTENT ("FALSE", both 0x8a636c / ours), while the line number (exe
0x110d vs ours 0x765) and __FILE__ pointer are masked -- legitimate
source-position divergence.

Sets cover: all three list arms, a NULL-data node skipped mid-chain, the
nCount guard stopping the walk early, an empty list, and the default-arm
assert.  Ours' MoveRequests has no security-cookie epilogue and neither
side touches a crit section, so no substrate stubs are needed.

Precedents: c788be0 (CDimm this fixture, six-list layout, SetNewPriority
stub), c782470 (UtilAssert noreturn-both-sides with arg_masks/arg_cstr).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'snp': 0x788BE0,   # CDimm::SetNewPriority(CRes*, unsigned)
    'ua': 0x780C00,    # CUtil::UtilAssert(int, char const*, char const*, int)
}

OURS = {
    'snp': ('map', '?SetNewPriority@CDimm@@QAEXPAVCRes@@I@Z'),
    'ua': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
}

CASE = {
    'name': 'CDimm::MoveRequests',
    'short': 'CDimm::MoveRequests',
    'exe': 0x787760,
    'ours': 'CDimm::MoveRequests',
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('m_lRequestedLow', 'm_lRequestedMedium', 'm_lRequestedHigh'),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',
}

# Ours walks the list under the list lock (field_2FC); the exe does not.
CASE.setdefault('extra', {}).update({
    'own0_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'own1_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
})
_OWN = (('EnterCriticalSection', 'own0_ours', 1, 0),
        ('LeaveCriticalSection', 'own1_ours', 1, 0),)

# CObList object bases inside CDimm (exe literals, c788be0's _EXE_LISTS);
# m_pNodeHead sits at base+4.  Ours live-checks the base via the PDB.
_HEADS = {'low': 0x62, 'med': 0x7E, 'high': 0x9A}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        di = layout.our_offsets(pdb, 'CDimm')
        # exe literals: head loads [ebx+0x62]/[ebx+0x7e]/[ebx+0x9a]
        # 0x7877fe / 0x7877cf / 0x78779d (ours 0x4b8e34/0x4b8e04/0x4b8dd1)
        assert di['m_lRequestedLow'][0] + 4 == _HEADS['low'], \
            di['m_lRequestedLow']
        assert di['m_lRequestedMedium'][0] + 4 == _HEADS['med'], \
            di['m_lRequestedMedium']
        assert di['m_lRequestedHigh'][0] + 4 == _HEADS['high'], \
            di['m_lRequestedHigh']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    old_cell = blk_alloc(4)
    new_cell = blk_alloc(4)
    cnt_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('nOldPriority', old_cell, 4, 'val'),
                 ('nNewPriority', new_cell, 4, 'val'),
                 ('nCount', cnt_cell, 4, 'val')])

    m.uc.mem_write(this + _HEADS['low'], struct.pack('<I', 0))
    m.uc.mem_write(this + _HEADS['med'], struct.pack('<I', 0))
    m.uc.mem_write(this + _HEADS['high'], struct.pack('<I', 0))

    # Entry data blobs: only the POINTER is compared (SetNewPriority is
    # stubbed), any mapped address distinguishes the calls in the stream.
    cres = {r: blk_alloc(0x50) for r in set(inp.get('res', []))}

    # Plant the CNode chain ([0]=next, [4]=prev, [8]=data) for the list
    # arm this set exercises; res entries of None are NULL-data nodes.
    chain = [cres.get(r) for r in inp.get('res', [])]
    nodes = []
    for _ in chain:
        nodes.append(blk_alloc(0xC))
    for i, data in enumerate(chain):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, 0, data or 0))
    if nodes:
        head_key = {0: 'low', 1: 'med', 2: 'high'}[inp['old']]
        m.uc.mem_write(this + _HEADS[head_key],
                       struct.pack('<I', nodes[0]))

    m.uc.mem_write(old_cell, struct.pack('<I', inp['old']))
    m.uc.mem_write(new_cell, struct.pack('<I', inp['new']))
    m.uc.mem_write(cnt_cell, struct.pack('<I', inp['count']))

    # --- watched, scripted callees (the compared stream) ---------------
    # SetNewPriority(pRes, nNewPriority): void thiscall, ret discarded.
    stub = {'name': 'CDimm::SetNewPriority', 'kind': 'code', 'addr': a['snp'],
            'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'default': {'ret': 0}}
    m.add_stub(stub)

    # --- CUtil::UtilAssert: noreturn on both sides (c4022e0) -----------
    # cdecl 4 args: line masked to 0 (exe 0x110d vs ours 0x765 --
    # legitimate source-position divergence), __FILE__ ptr masked to 0,
    # expression ptr via arg_cstr (both "FALSE"), 4th arg 0 compares.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': a['ua'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 16, 'noreturn': True,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [None, None, True, None]})

    if side == 'ours':
        for name, key, nargs, ret in _OWN:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': ret}})
    return m


SETS = {
    # HIGH arm, three entries with a NULL-data node in the middle: the
    # walk calls SetNewPriority on blobs 'a' and 'c' and skips the NULL.
    'high-move': dict(old=2, new=1, count=10, res=['a', None, 'c']),
    # MEDIUM arm: both entries dispatched in list order.
    'med-move': dict(old=1, new=0, count=5, res=['b', 'a']),
    # LOW arm with nCount=1: only the first entry is re-prioritized.
    'low-move': dict(old=0, new=2, count=1, res=['b', 'c']),
    # nCount=0: the jle guard exits before the first data read.
    'count-zero': dict(old=2, new=1, count=0, res=['a']),
    # Empty list: head NULL exits immediately, no calls at all.
    'empty-list': dict(old=2, new=1, count=4, res=[]),
    # nOldPriority 3 -> the UTIL_ASSERT(FALSE) default terminates both.
    'assert-default': dict(old=3, new=1, count=4, res=[]),
}

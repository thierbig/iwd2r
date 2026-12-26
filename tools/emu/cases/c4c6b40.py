"""0x4C6B40 CGameJournal::ClearAllEntries(this) -- empty all 7 chapter lists.

exe decode (0x4C6B40-0x4C6B9F, /tmp/t116/4C6B40.txt): loop edi=0..0x1C
step 4 over the slot array at [ebx+4] (m_pData -- exe CGameJournal has
the CTypedPtrArray as base subobject, ours m_aChapters member after the
vptr; offset resolved LIVE as in c4c6ba0).  Per slot: NULL ->
UtilAssert 0x780C00 (0x4C6B61, line 0x26F, file 0x8AB118, expr
0x8AB160); else walk the CObList chain from [list+4] m_pNodeHead,
operator_delete 0x7FC984 on [node+8] (0x4C6B7A), then CObList::RemoveAll
0x7FB278 (0x4C6B8E) with ecx = list.

Stub policy: UtilAssert noreturn both sides (c47e970 rule) -- DRIVEN by
set2; line/file/text args are masked to 0 (ours passes its own __LINE__
literal) but the expr string is compared by CONTENT (arg_cstr):
"m_aChapters[i] != NULL" from each side's own .rdata.  The exe's
RemoveAll 0x7FB278 runs FOR REAL (empty lists: both sides reduce to the
three field stores head/tail/count = 0 at +4/+8/+0xC -- ours inline
compat CList::RemoveAll, compat/mfc_list.h).  operator_delete is left
unstubbed because no set drives it: ours' compat RemoveAll heap-frees
its nodes with operator delete while the exe's recycles them onto
m_pNodeFree -- a compat/ allocator divergence (compat is off-limits to
this task) that would DIFF any fixture reaching RemoveAll with live
nodes, so chain-walk observables are documented out of scope here; the
run-based contract pinned is the 7-slot loop bounds/stride (set1 write
stream) and the NULL-slot assert arm (set2 termination, same site).

Sets: set1-empty7 (all 7 lists empty -- full pass to ret), set2-null3
(slot 3 NULL -- both sides terminate inside UtilAssert with equal
masked args and equal expr cstr).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameJournal::ClearAllEntries',
    'short': 'CGameJournal::ClearAllEntries',
    'exe': 0x4C6B40,
    'ours': 'CGameJournal::ClearAllEntries',
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,          # exe 0x14 (array is base), ours 0x18 (member)
    'members': (),
    'field_mapped': False,
    'extra': {
        'ua_orig': 0x780C00,    # CUtil::UtilAssert
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'void',
}

EXE_PD_OFF = 0x4              # exe m_aChapters base: m_pData at this+4

SETS = {
    'set1-empty7': dict(null_at=None),
    'set2-null3':  dict(null_at=3),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    if side == 'orig':
        off_pd = EXE_PD_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        member = layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
        pd_in_array = layout.our_offsets(
            pdb, 'CArray<CObject *,CObject *>', sizeof=0x14)['m_pData'][0]
        off_pd = member + pd_in_array

    # 7 slots of list pointers (list blocks zeroed = empty CObList: head
    # NULL at +4, tail +8, count +0xC); NULL at null_at, if any
    slots = blk_alloc(7 * 4)
    for i in range(7):
        if inp['null_at'] == i:
            continue
        lst = blk_alloc(0x1C)
        m.uc.mem_write(slots + i * 4, struct.pack('<I', lst))
    m.uc.mem_write(this + off_pd, struct.pack('<I', slots))

    # UtilAssert: noreturn both sides (c47e970 rule).  set2 drives it:
    # drop line/file/text (ours carries its own __LINE__/__FILE__
    # literals), compare the expr string by content -- it names the site.
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True,
                'default': {'ret': 0}})
    return m

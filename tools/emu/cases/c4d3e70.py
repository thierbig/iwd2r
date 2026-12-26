"""0x4D3E70 CUIManager::ReorderPanelAfter(nID1, nID2) -- move nID1's node
after nID2's node in m_lPanels.

Exe (0x4D3E70, thiscall ret 8): `mov eax,[ecx+4]` m_bInitialized guard;
two INLINE node walks over [ecx+0xB2] reading data [node+8] and comparing
`cmp dword [data+0x20], nID` (CUIPanel::m_nID at 0x20) -- nID1 not found
-> `ret 8` at 0x4d3e9a, nID2 not found -> `ret 8` at 0x4d3ec1, both
BEFORE any mutation.  Then Find/RemoveAt/InsertAfter as real out-of-line
statically-linked MFC calls on the embedded list (receiver lea
[ecx+0xAE]): `push 0; push ebx; call 0x7fb41a` (Find(pPanel1,NULL)),
`push eax; call 0x7fb3e3` (RemoveAt(pos)), `push ebx; push 0; push edi;
call 0x7fb41a` (Find(pPanel2,NULL) -- the compiler pre-pushed
InsertAfter's arg2), `push eax; call 0x7fb3a6` (InsertAfter(pos2,
pPanel1)).  The stubs key the call-target VAs; the MFC bodies run REAL
against the planted list.

Ours (src/CUIManager.cpp ReorderPanelAfter, VA 0x815c10) is the same
algorithm, but MSVC inlined the compat CList template members
(compat/mfc_list.h Find/RemoveAt/InsertAfter are header-inline; only
AddTail stayed out of line): the two GetPanel lookups are real
out-of-line calls (ILT 0x40dbe3 -> ?GetPanel@CUIManager@@QAEPAVCUIPanel@
@I@Z, Task c4d4000), then inline Find walk 1 (cmp [edx+8],ebx = node
data vs pPanel1), inline RemoveAt unlink (head/tail/prev/next fixups),
`push 0xc; push edx; call 0x404b92` (ILT -> ??3@YAXPAXI@Z sized
operator delete) at 0x815c8d, `dec [edi+0xBA]`, inline Find walk 2, then
`push 0xc; call 0x4086f2` (ILT -> ??2@YAPAXI@Z operator new) and an
inline relink with tail fixup, `ret 8`.

The node-source strategy inside the list differs by construction: the
exe's MFC recycles the removed node through m_pNodeFree (FreeNode pushes
it at this+0xBE, NewNode pops it back), while ours' inline compat news a
fresh 0xC node and deletes the removed one through the real heap.  The
real CRT heap does not exist in the emulated flat address space, so the
delete call is stubbed (ours-side only, inline_ok: it is dropped from
the compared call list because the exe side makes no allocator call at
all) and operator new is stubbed to hand back exactly the node the exe's
free list recycles (nodes[0] = the node RemoveAt freed -> identical LIFO
reuse).  With that mirror in place both sides converge on the same
final state: head=NODE_B, tail=NODE_A, count=2, NODE_A={next=0,
prev=NODE_B, data=pPanel1}, NODE_B={next=NODE_A, prev=0, data=pPanel2},
m_pNodeFree back to 0.  The intermediate write streams differ (the exe's
+0xBE free-list churn and the MFC node-init order are exe-only), so the
go-set verdict is EQUAL(state) -- state compared, sequence not.  The
notinit/empty/nofind sets are zero-mutation on both sides and compare
EQUAL outright.

Sets: 'go' full reorder on a two-node list [P_A, P_B] -> [P_B, P_A];
'notinit' guard skip (list planted to prove it is not read); 'empty'
zero-node list; 'nofind1'/'nofind2' prove each early exit is
pre-mutation (nID=0x99 matches nothing).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIManager::ReorderPanelAfter(UINT,UINT)',
    'short': 'ReorderPanelAfter: guard + pre-mutation nID1/nID2 walks + move',
    'exe': 0x4D3E70,
    'ours': ('map', '?ReorderPanelAfter@CUIManager@@QAEXII@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': ('m_bInitialized', 'm_lPanels'),
    'field_mapped': False,
    'extra': {
        # ours-side only (the exe side runs the real MFC list code and
        # makes no allocator calls); inline_ok drops them from the
        # compared call list while their rets still drive ours' flow.
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    ids = [] if inp.get('empty') else [0x11, 0x22]
    panels = [blk_alloc(0x40) for _ in ids]
    nodes = [blk_alloc(12) for _ in ids]
    h1 = blk_alloc(4)
    h2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nID1', h1, 4, 'val'), ('nID2', h2, 4, 'val')])
    m.uc.mem_write(h1, struct.pack('<I', inp['nID1']))
    m.uc.mem_write(h2, struct.pack('<I', inp['nID2']))

    # m_bInitialized dword at this+4 (both sides read [this+4] as a dword)
    m.uc.mem_write(this + 4, struct.pack('<I', 1 if inp.get('init', 1) else 0))
    # m_lPanels at 0xAE: full compat list layout (vptr, head, tail, count,
    # free, blocks, blocksize) -- the exe's real MFC Find/RemoveAt/
    # InsertAfter and ours' inline walks both operate on it
    m.uc.mem_write(this + 0xAE, struct.pack(
        '<7I', 0, nodes[0] if nodes else 0,
        nodes[-1] if nodes else 0, len(nodes), 0, 0, 10))
    for i, panel in enumerate(panels):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, panel))
    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        off, _sz = our_offsets(pdb, 'CUIPanel')['m_nID']
    else:
        off = 0x20
    for panel, nid in zip(panels, ids):
        m.uc.mem_write(panel + off, struct.pack('<I', nid))

    if side == 'ours':
        # sized operator delete(void*, size_t) -- cdecl, caller pops.
        # Void: the freed node's memory is never re-read before the
        # stubbed new hands it back.
        m.add_stub({'name': 'operator delete(void*,size_t)',
                    'kind': 'code', 'addr': addrs['del_ours'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                    'inline_ok': True,
                    'default': {'ret': 0}})
        # operator new(size_t) -- hands back nodes[0], exactly the node
        # the exe's MFC free list recycles after RemoveAt (identical LIFO
        # reuse), so both sides converge on the same final state.
        m.add_stub({'name': 'operator new',
                    'kind': 'code', 'addr': addrs['new_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'inline_ok': True,
                    'default': {'ret': 0 if inp.get('newnull')
                                else (nodes[0] if nodes else 0)}})

    # re-snapshot so the planted list/panels are the initial state
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    # full path: move P_A after P_B -> list order [P_B, P_A]
    'go': dict(nID1=0x11, nID2=0x22),
    # m_bInitialized == 0: both sides exit before touching the list
    'notinit': dict(nID1=0x11, nID2=0x22, init=0),
    # empty list: walk 1 falls off the head, return with zero mutation
    'empty': dict(nID1=0x11, nID2=0x22, empty=1),
    # nID1 matches nothing: exit before any mutation
    'nofind1': dict(nID1=0x99, nID2=0x22),
    # nID1 found, nID2 matches nothing: exit before any mutation
    'nofind2': dict(nID1=0x11, nID2=0x99),
}

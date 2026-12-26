"""0x442F10 CColorRanges::operator= -- ClearAll() then deep-copy other's
range/color nodes (src/CColorEffects.cpp:89, "NOTE: Uninline").

Vanilla 0x442F10-0x442F83 (thiscall ret 4): walk this's head chain
deleting each element [node+8] via `call 0x7fc984` (VC6 UNSIZED operator
delete, cdecl caller-cleans `add esp,4`); `call 0x7fb278` (real MFC
CObList::RemoveAll) empties the list; other = stack arg, head at
[other+4]; walk: element = [node+8], next = [node]; `push 2` +
`call 0x7fc95b` (operator new, cdecl pop 0) with NULL-check arm
(eax=0 when new fails), zero [eax]/[eax+1] inline (the CColorRange
default ctor is INLINED in the exe); copy `mov dx,word [edi]` /
`mov [eax],dx` (ONE word store); `push eax` + `mov ecx,ebp` + `call
0x7fbe4e` (AddTail, callee pops the arg -- NO `add esp,4` at either
0x442f6b or the loop back-edge); return this in eax.

Ours 0x4a7cf0-0x4a7d48 (map ??4CColorRanges@@QAEAAV0@ABV0@@Z, thiscall
ret 4): `call 0x401fc3` -> jmp ?ClearAll@CColorRanges@@QAEXXZ 0x4a7fc0
(OUT-OF-LINE ours ClearAll: element loop deletes [node+8] size 2, node
loop deletes each node size 0xC -- both head->tail via [node], then
zeroes ONLY +4/+8/+0xC); same inline walk; `push 2` + `call 0x408710`
-> jmp ??2@YAPAXI@Z 0xba31d5 (SCALAR operator new); `call 0x41f17c` ->
jmp ??0CColorRange@@QAE@XZ 0x4a7bb0 (OUT-OF-LINE ctor where the exe
zeroes inline); two byte-copy stores; `push ecx` + `mov ecx,ebx` +
`call 0x41e1e6` -> jmp ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z
0x9091d0 (compat AddTail, also callee-pops -- no `add esp,4` at
0x4a7d3e); return this.

Fixture: this AND other are blk 0x1C CPtrList objects planted with real
node chains (CNode {pNext@0, pPrev@4, data@8}); elements are 2-byte
blocks; other pushed by 'ref'.  operator new stubbed bump_new on BOTH
sides (cdecl nargs 1 pop 0) so allocations land at identical addresses
(c4808a0 rule, c442e50 precedent).  operator delete is stubbed on both
sides (recorded, cdecl nargs 1 pop 0): real CRT delete walks heap
control blocks beyond the fixture's planted heap (READ_UNMAPPED at exe
0x4a3bd3 via 0x7fc984's free-list validate path).  exe frees elements
with 1-arg cdecl 0x7fc984 (VC6 unsized spelling); ours frees elements
AND nodes with 2-arg cdecl ??3@YAXPAXI@Z (ptr, size) -- the stub
declares nargs=1 so the recorded call matches the exe's spelling
(callee-spelling waiver family, Task 213); pop 0 both (caller cleans:
`add esp,4`/`add esp,8`).

Call-shape bridge (c529f10 doctrine): the exe CALLS real MFC
CObList::RemoveAll 0x7fb278 -- which walks nodes onto MFC's m_pNodeFree
free list and stamps list fields ours' compat CPtrList does not model --
while ours' ClearAll 0x4a7fc0 heap-frees the nodes itself.  The free
list is compat-layer behaviour, not the row under test, so the exe
RemoveAll stub is a normalisation hook (callable action): walk the node
chain, emit one 'operator delete' record per node (matching ours'
node-loop ??3 records), zero +4/+8/+0xC with recorded stores, return
rec=None so the RemoveAll call itself is inline_ok-dropped.  Both
AddTails are hooked the same way (shared action, name 'CObList::AddTail',
pop 4 per the callee-cleans call sites): allocate the node from the
shared bump cursor, write {0, old-tail, data} + head/tail/count updates
with recorded stores, and record the (list, data) args.  The COMPARED
lanes are the element deletes, the new calls, the AddTail call stream,
the copy stores, the three list zero stores, and final state.  Node
blocks keep their planted bytes on both sides (exe hook only walks
them); +0x10/+0x14 stay at planted 0 on both sides.

Verdict: EQUAL / EQUAL(state) expected -- exe's ClearAll is inlined flat
in the operator= body while ours calls out-of-line ClearAll (nested call
records, Task-214 shape) and zero-inits inline where ours calls a real
ctor (write-granularity diff only).  vptr_norm off: no vptr/image
pointers are stored (CColorRanges is all data, c442e50 rule).  Returns
'u32' (this pointer compared).  Sets vary (this,other) occupancy:
empty/empty, 1/1, 3/3, 2/5 (count flip set), 5/empty (pure ClearAll
arm).
"""

import struct

CASE = {
    'name': 'CColorRanges::operator=',
    'short': 'CColorRanges::operator=',
    'exe': 0x442F10,
    'ours': '??4CColorRanges@@QAEAAV0@ABV0@@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    # no vptr or image pointer stored (see docstring).
    'vptr_norm': False,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'ra_orig': 0x7FB278,
        'tail_orig': 0x7FBE4E,
        'tail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'u32',
}


def _add_tail(mach, raw):
    # Shared normalisation hook (both sides -- see module docstring).
    # raw = [list this, data]; callee pops the stack arg (pop 4).
    lst, data = raw[0], raw[1]
    # mach._bump (per-Machine cursor, fresh each run) NOT blk_alloc: the
    # module-global BLK_PTR is only reset at build() top, so hook-time
    # allocations leak across the two sides' sequential runs (node
    # addresses would differ by the other side's runtime consumption).
    node = mach._bump(0xC)
    head = struct.unpack('<I', mach.uc.mem_read(lst + 4, 4))[0]
    tail = struct.unpack('<I', mach.uc.mem_read(lst + 8, 4))[0]
    count = struct.unpack('<I', mach.uc.mem_read(lst + 0xC, 4))[0]
    if tail:
        mach.uc.mem_write(tail, struct.pack('<I', node))
        mach._rec_write(tail, 4, node)
    if not head:
        mach.uc.mem_write(lst + 4, struct.pack('<I', node))
        mach._rec_write(lst + 4, 4, node)
    mach.uc.mem_write(lst + 8, struct.pack('<I', node))
    mach._rec_write(lst + 8, 4, node)
    mach.uc.mem_write(lst + 0xC, struct.pack('<I', count + 1))
    mach._rec_write(lst + 0xC, 4, count + 1)
    mach.uc.mem_write(node, struct.pack('<III', 0, tail, data))
    mach._rec_write_bytes(node, struct.pack('<III', 0, tail, data))
    rec = mach._rec_args({'nargs': 1, 'arg_masks': [None]}, raw)
    return node, rec


def _remove_all(mach, raw):
    # Exe-side normalisation hook (see module docstring).  raw[0] = list
    # `this` (thiscall, no stack args).  Walk the node chain, emit one
    # 'operator delete' record per node so the call stream matches ours'
    # ClearAll node-loop ??3 records, then zero head/tail/count with
    # recorded stores.  rec=None drops the RemoveAll call itself.
    lst = raw[0]
    head = struct.unpack('<I', mach.uc.mem_read(lst + 4, 4))[0]
    nodes = []
    for _ in range(256):
        if not head:
            break
        nodes.append(head)
        head = struct.unpack('<I', mach.uc.mem_read(head, 4))[0]
    for node in nodes:
        mach.calls.append(['operator delete', [mach._norm(node)],
                           mach._norm(0), False])
    for off in (4, 8, 12):
        mach.uc.mem_write(lst + off, struct.pack('<I', 0))
        mach._rec_write(lst + off, 4, 0)
    return 0, None


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C)
    other = blk_alloc(0x1C)
    tnodes = [blk_alloc(0xC) for _ in inp['this_recs']]
    onodes = [blk_alloc(0xC) for _ in inp['other_recs']]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('other', other, 4, 'ref')])

    def plant_list(base, nodes, recs):
        n = len(recs)
        head = nodes[0] if n else 0
        tail = nodes[-1] if n else 0
        # CObList: +4 head, +8 tail, +0xC count, +0x10 free, +0x14 blocks
        # (c4808a0 layout precedent, planted identically both sides).
        elems = [blk_alloc(2) for _ in recs]
        for i, (rng, color) in enumerate(recs):
            pnext = nodes[i + 1] if i + 1 < n else 0
            pprev = nodes[i - 1] if i > 0 else 0
            m.uc.mem_write(nodes[i], struct.pack('<III', pnext, pprev,
                                                 elems[i]))
            m.uc.mem_write(elems[i], struct.pack('<BB', rng, color))
        return head, tail, n

    th, tt, tn = plant_list(this, tnodes, inp['this_recs'])
    oh, ot, on = plant_list(other, onodes, inp['other_recs'])
    m.uc.mem_write(this + 4, struct.pack('<IIIII', th, tt, tn, 0, 0))
    m.uc.mem_write(other + 4, struct.pack('<IIIII', oh, ot, on, 0, 0))

    # operator new -- bump_new keeps allocations at identical addresses
    # on both sides (c4808a0 rule); see docstring for the delete and
    # list-helper stub rationale.
    new_common = {'name': 'operator new', 'kind': 'code', 'conv': 'cdecl',
                  'nargs': 1, 'pop': 0, 'arg_masks': [None],
                  'action': 'bump_new'}
    m.add_stub(dict(new_common, addr=addrs['new_orig']))
    m.add_stub(dict(new_common, addr=addrs['new_ours']))
    for addr in (addrs['del_orig'], addrs['del_ours']):
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': 0},
                    'addr': addr})
    m.add_stub({'name': 'CObList::RemoveAll', 'kind': 'code',
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': _remove_all, 'default': {'ret': 0},
                'addr': addrs['ra_orig']})
    tail_common = {'name': 'CObList::AddTail', 'kind': 'code',
                   'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                   'arg_masks': [None, None], 'action': _add_tail}
    m.add_stub(dict(tail_common, addr=addrs['tail_orig']))
    m.add_stub(dict(tail_common, addr=addrs['tail_ours']))
    return m


SETS = {
    # both empty: ClearAll hits an empty chain, copy loop adds nothing.
    'empty_empty': {'this_recs': (), 'other_recs': ()},
    # single replaces single.
    'one_one': {'this_recs': ((0x30, 0x40),),
                'other_recs': ((0x12, 0x34),)},
    # three replaces three (0xFF extremes, all-zero).
    'three_three': {'this_recs': ((1, 2), (3, 4), (5, 6)),
                    'other_recs': ((0xFF, 0xFF), (0, 0), (0x7F, 0x80))},
    # two grows to five (reuse of freed nodes is up to each side's heap).
    'two_five': {'this_recs': ((0xAA, 0x11), (0x22, 0xBB)),
                 'other_recs': ((2, 0x10), (0x3F, 0xC0), (0, 0xFF),
                                (0xFF, 0), (0x7F, 0x81))},
    # five shrinks to zero: pure ClearAll arm, copy loop adds nothing.
    'five_empty': {'this_recs': ((9, 8), (7, 6), (5, 4), (3, 2), (1, 0)),
                   'other_recs': ()},
}

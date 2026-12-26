"""0x443130 CColorEffects::operator= -- ClearAll() then deep-copy other's
effect nodes (src/CColorEffects.cpp:211, "NOTE: Uninline").  Clone of
c442f10 (CColorRanges::operator=) with 8-byte elements.

Vanilla 0x443130-0x4431B2 (thiscall ret 4): element-delete walk
(`call 0x7fc984` VC6 UNSIZED operator delete, caller `add esp,4`);
`call 0x7fb278` (real MFC CObList::RemoveAll); copy loop: `push 8` +
`call 0x7fc95b` (operator new, pop 0 via `add esp,4`) with NULL-check
arm (eax=0 when new fails), then the INLINED CColorEffect default ctor:
`mov dl, byte ptr [0x8483d0] / mov [eax],dl` (m_effectType from an
image global -- 0x8483d0 holds 0xFF, matching ours' -1 literal),
`mov byte [eax+1],bl` (m_range=0), `mov dword [eax+2],ebx`
(m_tintColor=0), `mov byte [eax+6],1` (m_periodLength=1); then the four
field copies FUSED into two dword loads/stores ([edi]->[eax],
[edi+4]->[eax+4], byte 7 pad carried along); `push eax` + `mov
ecx,ebp` + `call 0x7fbe4e` (AddTail, callee pops -- no `add esp,4` at
0x44319d); return this.

Ours 0x4a7c70 (map ??4CColorEffects@@QAEAAV0@ABV0@@Z, thiscall ret 4):
`call 0x40ee76` -> jmp ?ClearAll@CColorEffects@@QAEXXZ 0x4a7f40
(OUT-OF-LINE; element loop deletes [node+8] size 8, node loop deletes
nodes size 0xC, then zeroes +4/+8/+0xC only); `push 8` + `call
0x408710` -> jmp ??2@YAPAXI@Z scalar new; `call 0x405d53` -> jmp
??0CColorEffect@@QAE@XZ (OUT-OF-LINE ctor: m_effectType=-1 byte,
m_range=0, m_tintColor=0 dword, m_periodLength=1 -- same values as the
exe's inlined ctor incl. the 0x8483d0 global's 0xFF); four per-field
copy stores (movzx bytes at 0x4a7ca8/0x4a7cad/0x4a7cba, dword at
0x4a7cb4 -- exe fuses them into two dwords); `push eax` + `call
0x41e1e6` -> jmp ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z compat
AddTail at 0x4a7cc4, callee pops (no `add esp` before the loop
back-edge `jne 0x4a7c87`); ret 4.

Fixture: this AND other are blk 0x1C CPtrList-shaped objects (CObList:
+4 head, +8 tail, +0xC count, +0x10 free, +0x14 blocks) with real node
chains (CNode {pNext@0, pPrev@4, data@8}); elements are 8-byte blocks
planted pack('<BBIBB', effectType, range, tintColor, periodLength, 0).
The pad byte MUST stay 0: the exe's fused dword copies carry bytes 7
while ours copies fields individually (a nonzero pad would read as a
state diff that is pure compiler shape).  other pushed by 'ref'.
operator new stubbed bump_new on BOTH sides (cdecl nargs 1 pop 0) so
allocations land at identical addresses (c4808a0 rule).  operator
delete stubbed on both sides (recorded, cdecl nargs 1 pop 0): real CRT
delete walks heap control blocks beyond the planted heap; exe frees
elements with 1-arg cdecl 0x7fc984 (VC6 unsized spelling), ours frees
elements AND nodes with 2-arg cdecl ??3@YAXPAXI@Z -- the stub declares
nargs=1 so the recorded shape matches (callee-spelling waiver family,
Task 213); pop 0 both (caller cleans).

Call-shape bridge (c529f10 doctrine, identical to c442f10): the exe
CALLS real MFC CObList::RemoveAll 0x7fb278 -- free-list behaviour ours'
compat CPtrList does not model, not the row under test -- so the exe
RemoveAll stub is a normalisation hook: walk the node chain, emit one
'operator delete' record per node (matching ours' ClearAll node-loop
??3 records), zero +4/+8/+0xC with recorded stores, return rec=None
(inline_ok-dropped).  Both AddTails share one hook (name
'CObList::AddTail', pop 4 per the callee-cleans call sites): allocate
the node via mach._bump (per-Machine cursor; module-global blk_alloc
would leak across the two sides' sequential runs), write {0, old-tail,
data} + head/tail/count updates with recorded stores, record the
(list, data) args.  Compared lanes: element deletes, new calls, the
AddTail call stream, copy stores, the three list zero stores, final
state.

Verdict: EQUAL / EQUAL(state) expected -- ours calls out-of-line
ClearAll and a real out-of-line ctor where the exe inlines both, so
write granularity/order differs (Task-214 family) while state matches.
vptr_norm off (no vptr or image pointer stored).  Returns 'u32' (this
pointer).  Sets vary (this,other) occupancy: empty/empty, 1/1, 3/3,
2/5 (count flip), 5/empty (pure ClearAll arm).
"""

import struct

CASE = {
    'name': 'CColorEffects::operator=',
    'short': 'CColorEffects::operator=',
    'exe': 0x443130,
    'ours': '??4CColorEffects@@QAEAAV0@ABV0@@Z',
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
        # elements are 8-byte CColorEffect records, pack(2):
        # +0 m_effectType, +1 m_range, +2 m_tintColor, +6 m_periodLength,
        # +7 pad (must stay 0 -- exe fused dword copies carry it, ours
        # copies fields; see docstring).
        elems = [blk_alloc(8) for _ in recs]
        for i, (et, rg, tint, per) in enumerate(recs):
            pnext = nodes[i + 1] if i + 1 < n else 0
            pprev = nodes[i - 1] if i > 0 else 0
            m.uc.mem_write(nodes[i], struct.pack('<III', pnext, pprev,
                                                 elems[i]))
            m.uc.mem_write(elems[i], struct.pack('<BBIBB', et, rg, tint,
                                                 per, 0))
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
    # single replaces single (tint dwords + 0xFF extremes).
    'one_one': {'this_recs': ((0x02, 0x40, 0x11223344, 3),),
                'other_recs': ((0xFF, 0x12, 0xAABBCCDD, 1),)},
    # three replaces three (0xFF extremes, all-zero).
    'three_three': {'this_recs': ((1, 2, 0x01020304, 4),
                                  (3, 4, 0x7F7F7F7F, 5),
                                  (5, 6, 0xFFFFFFFF, 6)),
                    'other_recs': ((0xFF, 0xFF, 0xCAFEBABE, 1),
                                   (0, 0, 0, 0),
                                   (0x7F, 0x80, 0xDEADBEEF, 0xFF))},
    # two grows to five (reuse of freed nodes is up to each side's heap).
    'two_five': {'this_recs': ((0xAA, 0x11, 0x11111111, 2),
                               (0x22, 0xBB, 0x22222222, 4)),
                 'other_recs': ((2, 0x10, 0x33333333, 1),
                                (0x3F, 0xC0, 0x44444444, 2),
                                (0, 0xFF, 0, 3),
                                (0xFF, 0, 0x55555555, 4),
                                (0x7F, 0x81, 0x66666666, 0xFF))},
    # five shrinks to zero: pure ClearAll arm, copy loop adds nothing.
    'five_empty': {'this_recs': ((9, 8, 0x10101010, 1),
                                 (7, 6, 0x20202020, 2),
                                 (5, 4, 0x30303030, 3),
                                 (3, 2, 0x40404040, 4),
                                 (1, 0, 0x50505050, 5)),
                   'other_recs': ()},
}

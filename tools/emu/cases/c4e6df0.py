"""emu case 0x4E6DF0 CImmunitiesProjectile::Unmarshal(BYTE* data, ULONG nSize).

exe (listing-verified /tmp/task118/exe_0x4E6DF0.txt, 0x4E6DF0..0x4E6E48):
entry `mov 0x8(%esp),%eax` = arg2 nSize; `test $0x3,%al` 0x4E6DFE ->
UTIL_ASSERT 0x780C00 (push $0x89 line 137, strings 0x8ABBC0/0x8ABBF0,
0x4E6E04..0x4E6E19) when (nSize & 3) != 0; count = nSize >> 2 0x4E6DFB;
count <= 0 -> done (0x4E6E1E jle 0x4E6E45); loop 0x4E6E25..0x4E6E42 per
element: `push $4; call 0x7fc95b` 0x4E6E27 allocates a 4-byte block, reads
the value 0x4E6E2F `mov (%ebp,%ecx,4),%ecx`, writes it into the block
0x4E6E36 `mov %ecx,(%eax)` and then DROPS the block (leaked by design --
eax never stored), `push %ecx` 0x4E6E38 pushes the VALUE itself (not the
pointer) and calls AddTail 0x7FBE4E 0x4E6E3B with this in ecx 0x4E6E39.
AddTail (verified: AddNode 0x7FB2C1 ends `ret $8` 0x7FB316, so its caller's
arg1 is AddTail's arg) carves a CNode {pNext@0, pPrev@4, data@8} from the
freelist/CPlex machinery (freelist [this+0x10], CPlex::Create 0x7FB7A8 for
[this+0x14] with block size [this+0x18], 12 B per node) and stores the ARG
into node->data; relink tail/head, count++ [this+0xC].  `ret $8`.  The list
therefore stores DWORD VALUES, not pointers.

ours (src/CImmunities.cpp Unmarshal // 0x4E6DF0 after fix 121dd3232,
compiled 0x61c520 in our build): identical assert + loop; per element
operator new scalar ??2@YAPAXI@Z 0x61c542 (ILT 0x40864d -> 0xb9bde5), store
the value into the block 0x61c54f `mov %ecx,(%eax)` (kept to mirror the
exe's write stream and its leak), push the VALUE 0x61c551 `push %ecx`, this
-> ecx 0x61c552, AddTail out-of-line 0x61c554 (ILT 0x41df0c ->
?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z 0x901df0, same node layout,
node->data = arg), `ret $8` 0x61c562.  Before the fix ours pushed the BLOCK
ADDRESS (pre-fix 0x61c553 `push %eax`) -- a genuine representation
divergence (ours' own operator= copy already used the value idiom).

Stubbed both sides: (1) operator new (exe 0x7FC95B / ours ??2@YAPAXI@Z)
with action bump_new -- identical call order and sizes give identical bump
addresses, so the per-element `mov %ecx,(%eax)` value writes land in the
same compared HEAP bytes and the leak is faithfully mirrored; (2)
CPtrList::AddTail (exe 0x7FBE4E / ours ?AddTail@CPtrList@@...@Z 0x901df0)
as a COMPARED stub (no inline_ok): the recorded arg0 stream IS the
verification -- exe pushes the element value 0x4E6E38; a side that pushed a
pointer DIFFs here (the pre-fix divergence).  Stubbing AddTail also removes
the allocator asymmetry (exe carves nodes from the CPlex freelist, ours
operator-new's each node) which is not part of this function's contract.
The harness maps the PE without binding imports, so the exe allocation
chain reaches the unbound HeapAlloc IAT slot `call *0x8471e8` -- bump_new
is the harness allocator (c4e7220/c4e7290 precedent).

Planted per side: the input DWORD buffer (arg1 'ref'), the nSize cell
(arg2 'val', m.set_arg), and a fresh zero 0x1C-byte this -- neither side
derefs this (it is only forwarded to AddTail's ecx, which is stubbed), so
nothing else needs planting.

Sets cover: empty (nSize 0, loop skipped, list untouched, no calls); one
element; three elements (loop continuation, value stream [v0, v1, v2]
compared through AddTail arg0).  Undriven arms: the misaligned-nSize
UTIL_ASSERT arms (exe 0x4E6E04 line 137, falls through to the loop guard;
ours 0x61c565 -> UtilAssert call 0x61c576); the operator-new NULL arms
(bump_new never returns NULL).
"""

import struct

CASE = {
    'name': 'CImmunitiesProjectile::Unmarshal',
    'short': 'CImmunitiesProjectile-Unmarshal',
    'exe': 0x4E6DF0,
    'ours': ('map', '?Unmarshal@CImmunitiesProjectile@@QAEXPAEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'at': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    values = inp['values']
    size = max(4 * len(values), 4)
    this = blk_alloc(0x1C)
    data = blk_alloc(size)     # arg1: BYTE* data buffer
    szcell = blk_alloc(4)      # arg2: ULONG nSize (read as value)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('data', data, size, 'ref'), ('nSize', szcell, 4, 'val')])
    m.uc.mem_write(data, struct.pack('<%dI' % (size // 4),
                                     *(values if values else [0])))
    m.set_arg('nSize', 0, struct.pack('<I', 4 * len(values)))
    # exe 0x4E6E27 call 0x7FC95B (size 4); ours 0x61c542 -> ??2@YAPAXI@Z.
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    # Compared stub: arg0 stream = the pushed element values (the finding).
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code', 'addr': a('at'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    return m


SETS = {
    'empty': dict(values=[]),
    'one': dict(values=[0x11223344]),
    'three': dict(values=[0x11223344, 0x55667788, 0xAABBCCDD]),
}

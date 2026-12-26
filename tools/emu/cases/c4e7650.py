"""emu case 0x4E7650 CImmunitiesProjectile::operator=(const
CImmunitiesProjectile&).

exe (listing /tmp/task202/4E7420.txt, 0x4E7650..0x4E7676): no EH frame,
arg `other` at [esp+4], walks the source CPtrList from [other+4]
(m_pNodeHead), node {pNext@0, pPrev@4, data@8}; per node (0x4E765F):
`mov eax,esi; mov ecx,[eax+8]; mov esi,[esi]` (payload dword from the
node's data slot, advance), `push ecx; mov ecx,edi; call 0x7FBE4E`
(CPtrList::AddTail -- the PAYLOAD is pushed as the void*, not a
record pointer), loop 0x4E766E; `mov eax,edi; ret 4` (returns this).
No operator new, no record ctor, no per-member copies -- the node
payload dword IS the payload (Marshal comment src/CImmunities.cpp:518
"with no dereference").

ours (src/CImmunities.cpp:493): same walk via GetHeadPosition/GetNext
(c4e7590 precedent: ours inlines the typed-list iteration), casts the
payload back from the pointer slot and `AddTail((DWORD*)payload)` --
the same reinterpretation, only AddTail calls.  The FIXME (missing
ClearAll) matches the exe.

Stubbed on both sides (fixture doctrine c403fb0): CPtrList::AddTail
(thiscall pop 4) -- the pushed payload values are distinctive per set
and compared through the stub's recorded args; identical pushed values
on both sides also keep the lists equal.

Planted per side: the 0x10-byte this (vptr 0, head@+4, tail@+8,
count@+0xC -- exe CPtrList ctor 0x7fb239 == compat/mfc_list.h), the
source chain (0..2 nodes) with distinctive payload dwords at +8.
Heap addresses land at identical pool offsets both sides, so the
returned `this` compares too ('returns': 'u32').

Sets: two-node plain; empty source; two-node extreme/negative payloads.
"""

import struct

CASE = {
    'name': 'CImmunitiesProjectile::operator=',
    'short': 'CImmunitiesProjectile-op=',
    'exe': 0x4E7650,
    'ours': ('map', '??4CImmunitiesProjectile@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'addtail_orig': 0x7FBE4E,  # exe MFC import CPtrList::AddTail(void*)
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    src = blk_alloc(0x10)              # arg: const CImmunitiesProjectile&
    n1 = blk_alloc(12)
    n2 = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('other', src, 0x10, 'ref')])

    payloads = [inp['p1'], inp['p2']][:inp['n']]
    nodes = [n1, n2][:inp['n']]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0,
                                         payloads[i] & 0xFFFFFFFF))
    head = nodes[0] if nodes else 0
    m.uc.mem_write(src, struct.pack('<II', 0, head))

    which = 'orig' if side == 'orig' else 'ours'
    m.add_stub({'name': 'CPtrList::AddTail',
                'addr': addrs['addtail_' + which], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m


SETS = {
    'plain2': dict(n=2, p1=0x2B11, p2=0x2B22),
    'empty0': dict(n=0, p1=0, p2=0),
    'extreme': dict(n=2, p1=-1, p2=0x7FFFFFFF),
}

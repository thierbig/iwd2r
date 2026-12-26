"""emu case 0x4E7120 CImmunitiesProjectile::OnList(DWORD).

exe (0x4E7120..0x4E7142, disassembly-verified): eight-instruction walk of the
embedded CPtrList — head at [this+4], node {pNext@0, pPrev@4, data@8}; each
step compares the node's stored data DWORD against the stack arg
(`cmp dword ptr [ecx+8], edx`, 0x4e712d), returns 1 on the first match
(0x4e713d), 0 on empty or exhausted list (0x4e7138), `ret 4`.  The list
stores DWORD* payloads but the comparison uses the raw POINTER value
(caller's projective type codes parked in the pointers), so the fixture
plants the values directly in node->data and no backing DWORD objects exist.

ours (src/CImmunities.cpp:474): GetHeadPosition/GetNext loop over the compat
CTypedPtrList<CPtrList, DWORD*> (mfc_list.h: head@+4, CNode {pNext@0,
pPrev@4, data@8} — same layout as the exe per CPtrList ctor 0x7fb239); the
pointer→DWORD round trip (`static_cast<DWORD>(reinterpret_cast<INT_PTR>)`)
is the same raw-value comparison the exe emits.

No stubs: nothing is called on either side (both walks are fully inline).
Planted per side: the 0x10-byte this and the node chains.

Sets cover: empty list, hit at first/middle/last node, miss across 3 nodes,
single node hit/miss, boundary payload values (0, 0xFFFFFFFF, 0x80000000)
and matching arg edge (arg 0, arg 0xFFFFFFFF).
"""

import struct

CASE = {
    'name': 'CImmunitiesProjectile::OnList',
    'short': 'CImmunitiesProjectile-OnList',
    'exe': 0x4E7120,
    'ours': ('map', '?OnList@CImmunitiesProjectile@@QAEHI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    vals = inp['vals']          # payload values parked in node->data slots
    nodes = [blk_alloc(0xC) for _ in vals]
    arg = blk_alloc(4)
    arg_blocks = [('type', arg, 4, 'val')]

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                arg_blocks)

    def w(addr, data):
        m.uc.mem_write(addr, data)

    # this: vptr 0, head@+4, tail@+8, count@+0xC
    w(this, struct.pack('<IIII', 0, 0, 0, 0))
    for i, n in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        w(n, struct.pack('<III', nxt, prv, vals[i]))
    if nodes:
        w(this + 4, struct.pack('<I', nodes[0]))
        w(this + 8, struct.pack('<I', nodes[-1]))
    w(arg, struct.pack('<I', inp['arg'] & 0xFFFFFFFF))
    return m


def _w(vals, arg):
    return dict(vals=vals, arg=arg)


SETS = {
    # empty list (head NULL): both sides return 0 without dereferencing
    'empty': _w([], 7),
    # hit at the first node
    'hit-first': _w([3, 5, 9], 3),
    # hit in the middle
    'hit-mid': _w([3, 5, 9], 5),
    # hit at the last node
    'hit-last': _w([3, 5, 9], 9),
    # miss across all nodes
    'miss': _w([3, 5, 9], 4),
    # single node, hit and miss
    'one-hit': _w([11], 11),
    'one-miss': _w([11], 12),
    # boundary payloads / args
    'zero-val': _w([0, 1], 0),
    'val-max': _w([0xFFFFFFFF, 1], 0xFFFFFFFF),
    'val-high': _w([0x80000000, 1], 0x80000000),
    'arg-zero-miss': _w([1, 2], 0),
}

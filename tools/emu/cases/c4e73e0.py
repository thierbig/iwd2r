"""emu case 0x4E73E0 CImmunitiesAIType::ClearAll().

exe (listing /tmp/task202/4E7340.txt, 0x4E73E0..0x4E7415, 25 instrs):
walks the CPtrList chain from [this+4] (m_pNodeHead; this kept in ebx),
node {pNext@0, pPrev@4, data@8} with data = CAIObjectType* (0x3C
bytes).  Per node: `mov edi,[eax+8]; mov esi,[esi]` (data + next),
NULL-data guard `je 0x4E7407`; `mov ecx,edi; call 0x6F2D70`
(CAIObjectType dtor, thiscall -- an ILT jmp to the import thunk
0x7FCC1A) @0x4E73F9, then `push edi; call 0x7FC984; add esp,4`
(operator delete, cdecl caller-cleaned) @0x4E73FF.  Tail:
`mov ecx,ebx; call 0x7FB278` (CPtrList::RemoveAll import) @0x4E740E,
`ret` @0x4E7415.

ours (?ClearAll@CImmunitiesAIType@@QAEXXZ 0x61CC20): same inline walk
(head [ebx+4] @0x61CC24, data [esi+8] @0x61CC30, next [esi]
@0x61CC33, same NULL guard), then `mov ecx,edi; call 0x40FB64` (ILT ->
??1CAIObjectType@@QAE@XZ 0x472F60) + `push 0x3C; push edi; call
0x404B92; add esp,8` (ILT -> ??3@YAXPAXI@Z 0xBA1C93, the 2-arg
delete-scalar-size form).  RemoveAll is INLINED (the loop at
0x61CC50..0x61CC68 frees the 0xC-byte nodes through the same
delete-scalar-size helper, then three zero-stores [ebx+4]/[ebx+8]/
[ebx+0xC] @0x61CC6B..0x61CC79 -- the exe's stubbed RemoveAll plants
exactly those zero-stores via store_this).  Same bare `ret`.

Fixture doctrine (c4e7340): dtor, operator delete and RemoveAll are
out-of-scope contracts stubbed under shared names on BOTH sides.
Shape notes: ours' delete carries the size arg (nargs 2) while the
exe's is 1-arg, and ours' node-frees make two delete calls the exe
never makes (its RemoveAll is stubbed) -- both stubs carry
inline_ok=True so the call-SHAPE asymmetry drops from the compared
call lists while the recorded writes still match; the exe-side
RemoveAll stub is inline_ok for the mirror reason (ours inlines it).
The CAIObjectType::dtor stubs match 1:1 and stay in the compared
lists.  The delete stubs free nothing (action 'free') -- the node and
data blocks persist in the compared heap lanes on both sides.

Planted per side: the 0x10-byte this (vptr 0 -- the class is
polymorphic but ClearAll never loads it; head@+4, tail@+8,
count@+0xC), a 2-node chain, and 0x3C-byte data blocks whose content
is never read (the dtor is stubbed).  Sets: two populated nodes; a
NULL-data first node (both images skip dtor+delete for it); empty
list (loop skipped, zero-stores still land on both sides).
"""

import struct

CASE = {
    'name': 'CImmunitiesAIType::ClearAll',
    'short': 'CImmunitiesAIType-ClearAll',
    'exe': 0x4E73E0,
    'ours': ('map', '?ClearAll@CImmunitiesAIType@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': False,
    'extra': {
        'dtor_orig': 0x6F2D70,    # exe ILT jmp -> CAIObjectType dtor import
        'dtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'del_orig': 0x7FC984,     # exe operator delete (cdecl wrapper)
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'rmall_orig': 0x7FB278,   # exe MFC import CPtrList::RemoveAll
    },
}

THIS_SIZE = 0x10
OBJ_SIZE = 0x3C            # ours deletes data with size 0x3C @0x61CC40
NODE_SIZE = 12             # ours inlined RemoveAll frees 0xC-byte nodes


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    d1 = blk_alloc(OBJ_SIZE)
    d2 = blk_alloc(OBJ_SIZE)
    n1 = blk_alloc(NODE_SIZE)
    n2 = blk_alloc(NODE_SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])

    data = []
    if inp['n'] >= 1:
        data.append(0 if inp['null1'] else d1)   # NULL-data node skips dtor
    if inp['n'] >= 2:
        data.append(d2)
    nodes = [n1, n2][:len(data)]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, data[i]))
    head = nodes[0] if nodes else 0
    m.uc.mem_write(this + 4, struct.pack('<II', head, 0))

    which = 'orig' if side == 'orig' else 'ours'
    m.add_stub({'name': 'CAIObjectType::dtor',
                'addr': addrs['dtor_' + which], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'operator::delete',
                'addr': addrs['del_' + which], 'conv': 'cdecl',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'action': 'free', 'inline_ok': True})
    if side == 'orig':
        # ours inlines RemoveAll (node frees + the three zero-stores); the
        # exe calls the import -- plant the same zero-stores and mark the
        # shape difference inline_ok (mirrors the ours-side delete stubs).
        m.add_stub({'name': 'CPtrList::RemoveAll',
                    'addr': addrs['rmall_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'store_this',
                    'stores': [(4, 4, 0), (8, 4, 0), (0xC, 4, 0)],
                    'inline_ok': True})
    return m


SETS = {
    'plain2': dict(n=2, null1=False),
    'nullmid': dict(n=2, null1=True),
    'empty0': dict(n=0, null1=False),
}

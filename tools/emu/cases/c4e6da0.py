"""emu case 0x4E6DA0 CImmunitiesProjectile::Marshal(BYTE** ptrPtr).

exe (listing-verified /tmp/task118/exe_0x4E6DA0.txt, 0x4E6DA0..0x4E6DE9):
arg1 BYTE** at [esp+8]; `movl $0x0,(%ebx)` 0x4E6DA9 (*ptrPtr = NULL first);
length = [this+0xC] (count) << 2 (0x4E6DAF/0x4E6DB2, edi); if > 0 (0x4E6DB7
jle 0x4E6DDD): `push %edi; call 0x7fc95b` 0x4E6DBA allocates the output
buffer (operator new), walks the list from head [this+4] via node->pNext
0x4E6DCD `mov (%ecx),%ecx` copying node->data DIRECTLY to the output
0x4E6DCF `mov 0x8(%esi),%esi`; 0x4E6DD2 `mov %esi,(%edx)` -- ONE
dereference, no second: the list stores DWORD VALUES (exe Unmarshal pushes
values, 0x4E6E38); 0x4E6DDB `mov %eax,(%ebx)` (*ptrPtr = buffer); returns
edi = length 0x4E6DDD, `ret $4` 0x4E6DE2.  Inconsistent arm (count > 0,
head NULL, 0x4E6DC7 je 0x4E6DDD): buffer allocated and leaked, *ptrPtr
stays NULL -- undriven (would need a planted corrupt list).

ours (src/CImmunities.cpp Marshal // 0x4E6DA0 after fix 121dd3232, compiled
0x61bf90 in our build): identical shape through the compat
CTypedPtrList<CPtrList, DWORD*> walk (head@+4, CNode {pNext@0, pPrev@4,
data@8} per c4808a0); the walk is inlined GetHeadPosition/GetNext, so the
ONLY out-of-line call is the buffer allocation: 0x61bfac -> ILT 0x40c536 ->
??_U@YAPAXI@Z (operator new[]).  Copies the node payload with the value
idiom (static_cast<DWORD>(reinterpret_cast<INT_PTR>(GetNext(pos)))) -- no
dereference.  Before the fix ours dereferenced the payload as a pointer
(pre-fix 0x61bfc8 `mov (%ecx),%ecx`), diverging from the exe's single-deref
copy on identical planted fixtures (finding, fixed per the exe listing;
ours' operator= copy already used the value idiom).

Stubbed both sides: operator new (exe 0x7FC95B / ours ??_U@YAPAXI@Z) with
action bump_new -- identical call order and sizes on both sides give
identical bump addresses, so the *ptrPtr = buffer store and the payload
writes land in the same compared HEAP bytes.  (Stubbed because the harness
maps the PE without binding imports: the exe chain 0x7FC95B -> malloc
0x7E9772 -> __heap_alloc 0x7E97B0 reaches `call *0x8471e8` HeapAlloc, an
unbound IAT slot; bump_new is the harness allocator, c4e7220 precedent.)

Planted per side: the 0x1C-byte this (vptr 0, head@+4, tail@+8, count@+0xC,
freelist@+0x10/blocks@+0x14 = 0, +0x18 = 10 exe ctor block size -- identical
fields per c4808a0; Marshal touches no freelist, it walks nodes directly),
a real CNode chain per node with node->data = the VALUE (both sides
post-fix), and the BYTE** out-cell pre-filled with sentinel 0x5A5A5A5A
(proves the *ptrPtr = NULL store on the empty set and the buffer store on
the others).

Sets cover: empty (count 0 -> length 0, *ptrPtr = NULL, ret 0, no alloc);
two values (buffer allocation, walk continuation, head->tail order preserved
into the output bytes); one value.  Undriven arms: exe inconsistent-list
0x4E6DC7 (leaks the buffer, *ptrPtr NULL); both operator-new NULL arms
(bump_new never returns NULL).
"""

import struct

CASE = {
    'name': 'CImmunitiesProjectile::Marshal',
    'short': 'CImmunitiesProjectile-Marshal',
    'exe': 0x4E6DA0,
    'ours': ('map', '?Marshal@CImmunitiesProjectile@@QAEIPAPAE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??_U@YAPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    values = inp['values']
    this = blk_alloc(0x1C)
    outcell = blk_alloc(4)     # arg1: BYTE** ptrPtr
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('ptrPtr', outcell, 4, 'ref')])
    m.uc.mem_write(outcell, struct.pack('<I', 0x5A5A5A5A))

    chain = [blk_alloc(0xC) for _ in values]
    for i, nd in enumerate(chain):
        m.uc.mem_write(nd, struct.pack('<III',
                                       chain[i + 1] if i + 1 < len(chain) else 0,
                                       chain[i - 1] if i > 0 else 0,
                                       values[i]))
    m.set_this(4, struct.pack('<IIIIII',
                              chain[0] if chain else 0,
                              chain[-1] if chain else 0, len(values),
                              0, 0, 10))
    # exe 0x4E6DBA call 0x7FC95B; ours 0x61bfac -> ??_U@YAPAXI@Z (array new).
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    return m


SETS = {
    'empty': dict(values=[]),
    'one': dict(values=[0x11223344]),
    'two': dict(values=[0x11223344, 0x55667788]),
}

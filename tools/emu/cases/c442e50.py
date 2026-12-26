"""0x442E50 CColorRanges::Marshal -- pack the list into a 2-byte-per-record
buffer (inverse of 0x442EA0).

Vanilla 0x442E50-0x442E95 (72 B, thiscall ret 4):
`mov dword [ebx],0` @0x442e59 (ppData = NULL first);
`mov edi,[esi+0xC]` @0x442e5f, `shl edi,1` @0x442e62 (nSize = count*2);
`test edi,edi; jle 0x442e90` @0x442e64 (SIGNED compare, empty arm skips
allocation and returns 0);
`push edi` + `call 0x7fc95b` (operator new, cdecl `add esp,4` @0x442e71)
@0x442e69;
head `mov ecx,[esi+4]` @0x442e6e, NULL-list guard `test ecx,ecx; je
0x442e8e` @0x442e74 (allocated-but-unwritten buffer possible only with
count>0 && head==0 -- unreachable from a consistent list);
walk @0x442e78: element = [node+8] @0x442e7c, next = [node] @0x442e7f,
ONE word copy `mov si,[esi]` / `mov [edx],si` @0x442e81/0x442e84 (the
packed record layout equals the packed struct layout: m_range at +0,
m_color at +1), `add edx,2` @0x442e87;
`mov dword [ebx],eax` @0x442e8e (ppData = buffer);
`mov eax,edi` @0x442e90, ret 4 @0x442e95.
No RemoveAll, no element mutation -- pure read of (count, head-chain).

Ours 0x4a7850-0x4a78a2 (map ?Marshal@CColorRanges@@QAEIPAPAE@Z, thiscall
ret 4): `mov dword [eax],0` @0x4a785a; `mov edi,[esi+0xC]` @0x4a7860,
`add edi,edi` @0x4a7863, `test edi,edi; jle 0x4a789d` @0x4a7865;
`push edi` + `call 0x40c536` (jmp ??_U@YAPAXI@Z 0xb9cd17 -- operator
new[], NOT the scalar ??2 the Unmarshal row used) @0x4a786a-0x4a7873;
head `mov edx,[esi+4]` @0x4a7870, NULL guard `je 0x4a7897` @0x4a7878;
walk @0x4a7880: element = [node+8], next = [node] @0x4a7886, per-record
stores byte [ecx] @0x4a7888/0x4a788a and byte [ecx+1] @0x4a788d/0x4a7890
(two byte stores == the exe's ONE word copy); `mov [eax],ebx` @0x4a789a,
`mov eax,edi` @0x4a789d, ret 4 @0x4a78a2.

Fixture: `this` = blk 0x1C CPtrList planted with a real node chain
(CNode {pNext@0, pPrev@4, data@8}, c4808a0 layout precedent) whose
elements are 2-byte blocks; ppData = a 4-byte out cell pushed by 'ref';
operator new stubbed bump_new on BOTH sides (cdecl nargs 1 pop 0) so the
nSize-byte buffers land at identical addresses (c4808a0 rule;
c4430a0/c442ea0 precedent).  No other stubs: the walk is real code on
both sides.

Verdict: EQUAL(state) expected -- same final bytes in the buffer, but
the copy granularity differs (exe ONE word copy @0x442e81/0x442e84 vs
ours two byte stores) -> store-sequence compare falls to state.
vptr_norm is OFF: Marshal stores no vptr/image pointer (row-7 lesson --
the zap pass would corrupt record-copy VALUES that happen to fall in
the image range; for 2-byte records all values are < 0x400000 so this
is belt-and-braces, kept uniform with c443050).
Returns 'int' (ULONG nSize compared).  Sets vary the planted chain
(count 0/1/3/5, 0x00/0xFF extremes, high-bit colors).
"""

import struct

EXE_NEW = 0x7FC95B

CASE = {
    'name': 'CColorRanges::Marshal',
    'short': 'CColorRanges::Marshal',
    'exe': 0x442E50,
    'ours': '?Marshal@CColorRanges@@QAEIPAPAE@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    # Marshal stores no vptr or image pointer (see docstring).
    'vptr_norm': False,
    'extra': {
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??_U@YAPAXI@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C)
    recs = inp['recs']
    n = len(recs)
    nodes = [blk_alloc(0xC) for _ in recs]
    elems = [blk_alloc(2) for _ in recs]
    out = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('pData', out, 4, 'ref')])
    head = nodes[0] if n else 0
    tail = nodes[-1] if n else 0
    # CObList fields at +4 head, +8 tail, +0xC count, +0x10 free,
    # +0x14 blocks (c4808a0 layout precedent, planted identically both
    # sides).
    m.set_this(4, struct.pack('<IIIII', head, tail, n, 0, 0))
    for i, (rng, color) in enumerate(recs):
        pnext = nodes[i + 1] if i + 1 < n else 0
        pprev = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', pnext, pprev,
                                             elems[i]))
        m.uc.mem_write(elems[i], struct.pack('<BB', rng, color))

    # operator new -- bump_new keeps the nSize-byte buffer allocation
    # at identical addresses on both sides (c4808a0 rule).
    new_common = {'name': 'operator new', 'kind': 'code', 'conv': 'cdecl',
                  'nargs': 1, 'pop': 0, 'arg_masks': [None],
                  'action': 'bump_new'}
    m.add_stub(dict(new_common, addr=addrs['new_orig']))
    m.add_stub(dict(new_common, addr=addrs['new_ours']))
    return m


SETS = {
    # count 0: jle arm, no allocation, ppData stays NULL, return 0.
    'empty': {'recs': ()},
    # one record.
    'one': {'recs': ((0x30, 0x40),)},
    # three records: all-zero fields, 0xFF extremes.
    'three': {'recs': ((0xFF, 0xFF), (0, 0), (1, 0x80))},
    # five records: high-bit colors, range 0xFF (SetColorRangeAll
    # sentinel), color 0xFF with range 0.
    'five': {'recs': ((2, 0x10), (0x3F, 0xC0), (0, 0xFF), (0xFF, 0),
                      (0x7F, 0x81))},
}

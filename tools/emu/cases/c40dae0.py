"""0x40DAE0 CAIResponse::~CAIResponse -- the action-list teardown.

exe 0x40DAE0 (listing): SEH frame (dropped), then the CPtrList walk
INLINED -- `mov edi,[ebp+0xc]` (m_pHead; the list member sits at
this+8: 4 SHORTs +0..6, list vptr +8, head +0xC, tail +0x10, count
+0x14, free +0x18, blocks +0x1C, blocksize +0x20), per node:
`mov esi,[node+8]` (data), `edi=[node]` (pNext); when data != NULL the
member ~CAIAction is inlined too (five CString_Destruct 0x7fcc1a calls
at action +2/+0x3e/+0x7a/+0xc2/+0xc6, then operator delete 0x7fc984);
finally RemoveAll 0x7fb278 and the list dtor 0x7fb298, both with
ecx = this+8.  No vtable store into this+0 by ~CAIResponse itself (the
class has no virtuals; the only vptr is the list's own at +8, written
by 0x7fb298).

ours is the same body over compat CTypedPtrList (deliberately
MFC-shaped, same 0x1C list layout) with its own real teardown code.
Everything runs REAL on both sides: the planted CStrings all share one
LOCKED buffer (CStringData header nRefs = -1) so neither side's CString
dtor frees or writes anything, and the planted action blocks + nodes
come from the case allocator so both sides' real operator delete frees
the same addresses.  Compared: write lanes + final state of `this`
(head/tail/count zeroed by RemoveAll, list vptr normalized via
vptr_norm) + the frees themselves.

Sets: empty list (head NULL -> straight to RemoveAll), one action,
NULL-only head node (walk visits, skips the delete), three nodes with
a NULL in the middle (NULL-skip arm between two real deletes).
"""

import struct

CASE = {
    'name': 'CAIResponse::~CAIResponse',
    'short': 'CAIResponse dtor',
    'exe': 0x40DAE0,
    'ours': ('map', '??1CAIResponse@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIResponse',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # one LOCKED CString buffer for every planted CString: nRefs < 0
    # makes both images' CString dtors return without freeing/writing
    sbuf = blk_alloc(0x20)
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, 4, 4))
    m.uc.mem_write(sbuf + 12, b'AC\x00\x00')
    PCH = sbuf + 12

    acts = inp.get('acts', [])
    nodes = [blk_alloc(12) for _ in acts]
    for i, live in enumerate(acts):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        data = 0
        if live:
            data = blk_alloc(0xE0)
            # the five exe CStrings (+2/+0x3e/+0x7a/+0xc2/+0xc6): all
            # point at the locked buffer; ours' CAIAction shares the
            # exe layout (src/CAIAction.h pins +0xC2/+0xC6 et al)
            for off in (2, 0x3E, 0x7A, 0xC2, 0xC6):
                m.uc.mem_write(data + off + 12, struct.pack('<I', PCH))
        m.uc.mem_write(node := nodes[i],
                       struct.pack('<III', nxt, prv, data))

    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    m.uc.mem_write(this + 8, struct.pack('<7I', 0, head, tail, len(acts),
                                         0, 0, 10))
    return m


SETS = {
    'empty-list': dict(acts=[]),
    'one-action': dict(acts=[1]),
    'null-only': dict(acts=[0]),
    'two-with-null-mid': dict(acts=[1, 0, 1]),
}

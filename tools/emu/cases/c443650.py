"""0x443650 CImmunitiesItemTypeEquipList::~CImmunitiesItemTypeEquipList -- scalar dtor body.

Vanilla 0x443650-0x4436A7 (79 B): EH frame (fs:[0] TIB stores -- dropped by
keep()), vptr `mov [esi],0x8484e4` at 0x44366D, scope flag [esp+0x10]=0,
`call 0x4e71b0` (ClearAll -- ICF-folded body shared with the sibling
immunity lists) at 0x44367B, then `call 0x7FB298`
(CObList::~CObList) at 0x44368A, fs:[0] restore, `ret` (thiscall, no
stack args).  0x4e71b0 on an EMPTY list (head=0) skips the node walk
(whose per-node `push 1; call *(%eax)` deleting dtor is the only
non-runnable machinery) and tail-calls 0x7FB278 CObList::RemoveAll:
zeroes +4/+8/+0xC/+0x10, calls 0x7FB7C8 (block freer, `test %ecx,%ecx;
je` -- a no-op on the planted NULL m_pBlocks), zeroes +0x14.  0x7FB298
itself is EH_prolog (fs-only), vptr `mov [ecx],0x85F9A0`, `call
0x7FB278` again -- all real, no stubs.  Ours (compiler-emitted
??1CImmunitiesItemTypeEquipList@@UAE@XZ at the map name): vptr store first, REAL call to its ClearAll
(empty -> compat RemoveAll inline: walk skipped, head/tail/count
zeroed), then a tail-jmp through the ILT to the real ~CList (RemoveAll
again).  No fs:[0] on ours (no EH frame).

NO stubs on either side: every call on the empty-list path is real on
both sides and only zeroes fields (exe 0x7FB7C8 verified NULL-safe).
The node-walk/delete arm's mechanics are already emu-verified for this
family (0x4E6EB0/0x4E7460/0x4E7590 OnList rows: same CNode
{pNext@0,pPrev@4,data@8} and CList offsets planted identically both
sides -- c4808a0 precedent); exercising it here would need a stubbed
deleting-dtor pair (exe vtable-slot pocket + ours' real ??_G dtor which
calls heap machinery), out of scope for a 79-byte dtor row.

Verdict: EQUAL(state) expected -- the write ORDER diverges (exe stores
its derived vptr, then CObList's vptr via 0x7FB298; ours stores its
vptr then the base vptr via the tail-jmp'd ~CList) and the sequences
differ, so the verdict falls to the state compare (machine.py:1240-1276
calls_eq + empty final-state diff); vptr_norm zeroes every image-pointer
store into this+0 per the engine's per-image contract (c4670c0
precedent).  The exe additionally zeroes +0x10/+0x14 (VC6 MFC keeps
m_pNodeFree/m_pBlocks; ours' compat RemoveAll does not touch them) --
planted 0 so final state compares equal; that is a compat-shim scope
decision, not a behavioral difference on any reachable path (a non-empty
list never leaves this dtor without having been emptied by ClearAll
first).

this_size 0x1C both sides (vptr + head/tail/count/free/blocks,
c4808a0's verified CList layout).  Returns 'void'.  The body has one
arm (no branches), so sets vary only the planted list state.
"""

import struct

CASE = {
    'name': 'CImmunitiesItemTypeEquipList::~CImmunitiesItemTypeEquipList',
    'short': 'CImmunitiesItemTypeEquipList-dtor',
    'exe': 0x443650,
    'ours': '??1CImmunitiesItemTypeEquipList@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C, [])
    # CObList fields at +4 head, +8 tail, +0xC count, +0x10 free,
    # +0x14 blocks (c4808a0 layout precedent, planted identically both
    # sides).  head must be 0: the ClearAll walk is not exercised.
    m.set_this(4, struct.pack('<IIIII',
                              0, 0, inp['count'], 0, 0))
    return m


SETS = {
    # fully empty list, nothing planted
    'empty0': dict(count=0),
    # stale count with NULL head: both teardowns must still reset it
    'count-set': dict(count=0x2A),
}

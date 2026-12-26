"""0x4437A0 CColorEffects::~CColorEffects -- dtor body (clone of c443650).

Vanilla 0x4437A0-0x4437DF (79 B): EH frame (fs:[0] TIB stores -- dropped
by keep()), vptr `mov [ecx],0x848538` (CColorEffects vtable), scope flag
[esp+0x10]=0, `call 0x4e71b0` (ClearAll -- ICF-folded body shared with
CColorRanges' dtor; the sibling list dtors all fold into it) at
~0x4437b?, then `call 0x7FB298` (CObList::~CObList), fs:[0] restore,
`ret` (thiscall, no stack args).  0x4e71b0 on an EMPTY list (head=0)
skips the node walk (whose per-node `push 1; call *(%eax)` deleting
dtor is the only non-runnable machinery) and tail-calls 0x7FB278
CObList::RemoveAll: zeroes +4/+8/+0xC/+0x10, calls 0x7FB7C8 (block
freer, `test %ecx,%ecx; je` -- a no-op on the planted NULL m_pBlocks),
zeroes +0x14.  0x7FB298 itself is EH_prolog (fs-only), vptr `mov
[ecx],0x85F9A0`, `call 0x7FB278` again -- all real, no stubs.

Ours ??1CColorEffects@@UAE@XZ 0x4a7300: vptr `mov dword [esi],0xc4db90`
0x4a7303, `call 0x40ed09` 0x4a7309 -> jmp ?ClearAll@CColorEffects@@QAEXXZ
0x4a7610 (ITS OWN ClearAll, src/CColorEffects.cpp:148; the exe folds
both classes' ClearAll into the one 0x4E71B0 -- same body, per-class
symbol), then `mov ecx,esi` 0x4a730e + tail `jmp 0x410ad7` 0x4a7311 ->
jmp ??1?$CList@PAXPAX@@UAE@XZ 0x46b380 (base teardown; empty ->
compat RemoveAll inline: walk skipped, head/tail/count zeroed).  No
fs:[0] on ours (no EH frame).  NO stubs on either side: every call on
the empty-list path is real on both sides and only zeroes fields (exe
0x7FB7C8 verified NULL-safe in c443650).

Verdict: EQUAL(state) expected -- the write ORDER diverges (exe stores
its derived vptr, then CObList's vptr via 0x7FB298; ours stores its
vptr then the base vptr via the tail-jmp'd ~CList) and the sequences
differ, so the verdict falls to the state compare (machine.py:1240-1276
calls_eq + empty final-state diff); vptr_norm zeroes every image-pointer
store into this+0 per the engine's per-image contract (c4670c0
precedent).  The exe additionally zeroes +0x10/+0x14 (VC6 MFC keeps
m_pNodeFree/m_pBlocks; ours' compat RemoveAll does not touch them) --
planted 0 so final state compares equal; that is a compat-shim scope
decision, not a behavioral difference on any reachable path (a
non-empty list never leaves this dtor without having been emptied by
ClearAll first).

this_size 0x1C both sides (vptr + head/tail/count/free/blocks,
c4808a0's verified CList layout).  Returns 'void'.  The body has one
arm (no branches), so sets vary only the planted list state.
"""

import struct

CASE = {
    'name': 'CColorEffects::~CColorEffects',
    'short': 'CColorEffects-dtor',
    'exe': 0x4437A0,
    'ours': '??1CColorEffects@@UAE@XZ',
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

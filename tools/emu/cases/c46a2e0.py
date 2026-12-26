"""Emulation case for exe CGameArea::SetListManipulationThreadId
0x46A2E0.

Nested-list lock: `mov eax,[esp+4]` reads ThreadID; `test eax,eax;
jne 0x46a314` 0x46a2e4/0x46a2e9 splits acquire (nonzero) from release.

Release (ThreadID == 0): counter `mov eax,[esi+0x22c]` 0x46a2eb;
`test eax,eax; jle 0x46a2fc` 0x46a2f1/0x46a2f3 skips the decrement at
<= 0 (`dec [esi+0x22c]` 0x46a2f5/0x46a2f6); reload 0x46a2fc;
`test eax,eax; jne 0x46a34d` 0x46a302/0x46a304 keeps the id while a
count remains, else `mov [esi+0x230],0` 0x46a306 clears it; both arms
return the counter (shared tail `mov eax,[esi+0x22c]` 0x46a34d, the
zero arm returns eax = 0 directly 0x46a311).

Acquire (ThreadID != 0): counter `mov ecx,[esi+0x22c]` 0x46a314;
`test ecx,ecx; jle 0x46a341` 0x46a31a/0x46a31c -- at <= 0 the id is
stored unconditionally `mov [esi+0x230],eax` 0x46a341; at > 0 the id
is compared `cmp [esi+0x230],eax; je 0x46a347` 0x46a31e/0x46a324; a
mismatch runs CUtil::UtilAssert 0x780C00 (`push 0 / 0x8a81ac
"m_ListManipulationThreadId == ThreadID" / 0x8a817c file / 0x127 line`,
`call` 0x46a337) which never returns (see Undriven below), so only the
matched path reaches `inc [esi+0x22c]` 0x46a347 and returns the
counter 0x46a34d.

Conventions:
1.  Fields: exe literals counter 0x22C / id 0x230; ours' live PDB
    offsets (CGameArea m_nListManipulationThreadCounter,
    m_ListManipulationThreadId -- src/CGameArea.h 022C/0230).
2.  UtilAssert seam: stubbed name-matched on both sides with all four
    args masked 0 -- the exe pushes line literal 0x127 and its own
    string blobs (0x8a817c/0x8a81ac) while ours passes its own
    __LINE__/string addresses -- but no driven set reaches it (see
    Undriven below); the stub exists so a stray entry stays legible
    instead of decoding real assert text.
3.  Everything else is register/state arithmetic compared by the
    kept-write sequence and the returned counter; no other calls.

Undriven: the fired-assert arm (acquire with counter > 0 and a
mismatched id, exe cmp 0x46a324 falling into the UtilAssert call
0x46a337) is not driven as a set.  In the shipped exe UtilAssert
terminates the process: its tail calls FUN_007e9bb9, which is
`FUN_007f2b6e(10); FUN_007f2cc1(0x16); __exit(3);` (decompiles
780C00.c / 7E9BB9.c), so the caller's `add esp,0x10` 0x46a33c and
`jmp 0x46a347` 0x46a33f are unreachable leftovers and the counter is
never inc'd past a fired assert.  ours matches: UTIL_ASSERT expands to
CUtil::UtilAssert, declared __declspec(noreturn) (src/CUtil.h:12) with
a body ending in abort() (src/CUtil.cpp), so ours' build emits no
fallthrough after the call site -- a returning stub faults there
(ours 0x533975, UC_ERR_EXCEPTION).  Both images die on a fired assert;
the emulator cannot express process death as an EQUAL kept-write
trace, so the arm stays undriven and the six sets cover the rest of
the state machine (fresh/same acquire, dec/zero/at-zero release).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (tmp/t122/46A2E0.txt)
EXE_COUNTER = 0x22C   # m_nListManipulationThreadCounter
EXE_TID = 0x230       # m_ListManipulationThreadId

CASE = {
    'name': 'CGameArea::SetListManipulationThreadId',
    'short': 'SetListManipulationThreadId nests the list-lock counter',
    'exe': 0x46A2E0,
    'ours': 'CGameArea::SetListManipulationThreadId',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB00,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',       # resulting counter in EAX
    'extra': {
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    b1 = blk_alloc(4)           # ThreadID (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('tid', b1, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CGameArea')
        counter_rel = oo['m_nListManipulationThreadCounter'][0]
        tid_rel = oo['m_ListManipulationThreadId'][0]
    else:
        counter_rel, tid_rel = EXE_COUNTER, EXE_TID

    m.uc.mem_write(this + counter_rel, pack('<i', inp['counter']))
    m.uc.mem_write(this + tid_rel, pack('<I', inp['tid']))
    m.uc.mem_write(b1, pack('<I', inp['arg'] & 0xFFFFFFFF))

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                # line literal / string blob addresses differ per image
                'arg_masks': [0, 0, 0, 0],
                'default': {'ret': 0}})
    return m


W = dict(counter=0, tid=0, arg=0x111)

SETS = {
    # fresh acquire: counter 0 -> id stored, counter 1
    'acquire-fresh': dict(W),
    # reentrant same thread: assert skipped, counter nests to 2
    'acquire-same': dict(W, counter=1, tid=0x111),
    # release from 2: counter 1, id kept, eax 1
    'release-dec': dict(W, counter=2, tid=0x111, arg=0),
    # release to zero: counter 0 AND id cleared, eax 0
    'release-zero': dict(W, counter=1, tid=0x111, arg=0),
    # release at zero: no decrement (jle), id cleared, eax 0
    'release-at-zero': dict(W, counter=0, tid=0x111, arg=0),
    # tid 0 on a fresh area: release arm, nothing to clear but id is 0
    'tid-zero-fresh': dict(W, counter=0, tid=0, arg=0),
}

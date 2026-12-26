"""emu case 0x533DE0 CProjectileFollowUp::CallBack -- the slot 0x7C flag set.

exe body (0x533DE0..0x533DEF, docs/evidence/533DE0.md): ten bytes --
0x533DE0 `mov DWORD PTR [ecx+0x2AE],1` (BOOL m_ready = TRUE, a full dword
store) and 0x533DEA `ret`, nops to 0x533DEF.  thiscall, no stack args, no
callees, no SEH, nothing else read or written: the whole behaviour is the
+0x2AE dword.

ours (src/CProjectile.cpp, declared src/CProjectileBAM.h:510 as the
/* 02AE */ BOOL m_ready override of the /* 007C */ slot): `m_ready = TRUE;`
-- one store, no base call.  Reachable only through vtable slot 0x7C
(leaf vtable 0x84E7B0+0x7C holds 0x533DE0); the dispatchers are
CProjectile::OnArrival 0x529FB0 (via m_callBackProjectile +0x7A) and
CProjectileFollowUp::AIUpdate 0x534140 (whose m_ready poll 0x53416B is
exactly what this store unblocks).  The case calls the function directly;
the slot plumbing is docs/evidence reading, not fixture work.

Fixture: bare this block, no stubs (the body makes no calls to intercept),
no vtable plant (slot 0 is never read).  m_ready preseeded per set so the
store's result value 1 is exercised from all starting states.

Sets drive the store edges:
- clear: 0 -> 1 (the real hand-off: AIUpdate polled FALSE, now unblocks)
- set:   1 -> 1 (idempotent re-entry, still a recorded dword store)
- junk:  0xDEADBEEF -> 1 (a full-dword overwrite, not an OR)
"""

import struct

CASE = {
    'name': 'CProjectileFollowUp::CallBack',
    'short': 'CProjectileFollowUp::CallBack',
    'exe': 0x533DE0,
    'ours': ('map', '?CallBack@CProjectileFollowUp@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileFollowUp',
    'this_size': 0x2B4,   # covers the BOOL at +0x2AE with 4-align slack
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,   # slot 0 is never read; the block stays zero
    'returns': 'void',
    'extra': {},
}

SETS = {
    's01-clear': dict(ready=0),
    's02-set': dict(ready=1),
    's03-junk': dict(ready=0xDEADBEEF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    m.uc.mem_write(this + 0x2AE, struct.pack('<I', inp['ready']))

    # the planted flag is the INITIAL state
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m

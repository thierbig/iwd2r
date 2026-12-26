"""0x59A010 CGameObjectArray::ReleaseDeny(int index, BYTE threadNum,
DWORD dwTimeOut) -> u8, differential emu.

Vanilla (0x59A010-0x59A0EF, ret 0xC -- dwTimeOut is a live stack arg the
body never reads): entry asserts line 0x287 (0x59A015 test bl,bl ->
threadNum != THREAD_ASYNCH, call 0x59A02E) and line 0x289 (0x59A036
cmp bl,3 -> threadNum >= MAXTHREADS, call 0x59A04C) both CONTINUE past
(0x780C00 returns); unreached here -- every set uses threadNum 0.
index == -1 -> BAD_INDEX 3 before anything else (0x59A058 -> 0x59A0E4).
NO LOCK ANYWHERE: the exe takes no CSingleLock and has no TIMEOUT exit
(the documented ours-side DEVIATION adds the lock; the Lock/Unlock
dispatches ours makes are registered inline_ok so they drop from the
compared stream, c599c70 precedent, and no timeout set exists).  Range
checks 0x59A061-0x59A07A (arrayIndex > m_nMaxArrayIndex, low word
negative = test dx,dx, m_nNextObjectId <= id) -> al=3 at 0x59A0E4.
Entry id check 0x59A088-0x59A098: id == -1 (free slot) OR id == index
low word -> skip; otherwise al=2 DELETED at 0x59A09C with NO assert
(fixed 2800473e6 in ours' ReleaseShare, matching shape here).  deny
count byte at entry+3+threadNum (0x59A0AB mov cl, [edi+eax+3]):
zero -> line-0x2b3 assert call 0x59A0C4 then FALLS THROUGH into the
decrement 0x59A0CC-0x59A0DC (0 wraps to 0xFF -- compared byte write),
al=0 SUCCESS.  Fixed in ours 75d19d9dc (noreturn UTIL_ASSERT had elided
the whole tail).

Ours (map ?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z,
src/CGameObjectArray.cpp): same checks minus the lock deviation, plus
the CSingleLock ctor/Lock/dtor-Unlock around the middle.  UtilAssert is
stubbed per side (exe 0x780C00, ours map ?UtilAssert@CUtil@@SAXHPBD00@Z,
cdecl, arg_masks all 0 -- ours' real one is noreturn (src/CUtil.h,
c405140 precedent); the stub returns so the line-0x2b3 fall-through is
compared; only zero-deny reaches it, one call each, and ours reaches it
through the ReleaseShareAssertContinue trampoline).

Fixture: 0x2E receiver, m_pArray -> 4-entry arena bucket, m_nMaxArrayIndex
+0x28 per set (0 for the range sets), m_nNextObjectId +0x2A per set
(0x30 normally, 5 for the next-id set); entry1 id 5 (9 in mismatch, -1
in the free-slot set), fake object (4 bytes -> 0x18 fake CSyncObject
vtable, ours-side Lock +4 / Unlock +8 slots only -- the exe never
dispatches), denyCounts[0] entry+3 per set.  Args index/thread/timeout
as dword val cells (exe ignores timeout; ours passes it to the Lock
vstub).  vptr_norm; returns 'u8'.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObjectArray::ReleaseDeny',
    'short': 'CGameObjectArray::ReleaseDeny(int, BYTE, DWORD) -> u8',
    'exe': 0x59A010,
    'ours': ('map',
             '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'ua': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u8',
}

VT_LOCK = 0x800     # ours-only CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810   # ours-only CSingleLock::Unlock vstub (dtor)

N = 4               # entries in the planted bucket


def _idx(ai, oid):
    return (ai << 16) | (oid & 0xFFFF)


SETS = {
    'ok':          dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                        nnext=0x30, deny=2, oid=5),
    'badidx-nolock': dict(index=-1, thread=0, ok=1, maxidx=3,
                          nnext=0x30, deny=2, oid=5),
    'range-hi':    dict(index=_idx(1, 5), thread=0, ok=1, maxidx=0,
                        nnext=0x30, deny=2, oid=5),
    'neg-low':     dict(index=_idx(1, 5) | 0x8000, thread=0, ok=1,
                        maxidx=3, nnext=0x30, deny=2, oid=5),
    'next-id':     dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                        nnext=5, deny=2, oid=5),
    'mismatch':    dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                        nnext=0x30, deny=2, oid=9),
    'zero-deny':   dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                        nnext=0x30, deny=0, oid=5),
    'free-slot':   dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                        nnext=0x30, deny=1, oid=-1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    arr = blk_alloc(N * 12)
    obj = blk_alloc(4)
    vtbl = blk_alloc(0x18)
    icell = blk_alloc(4)
    tcell = blk_alloc(4)
    xcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('index', icell, 4, 'val'), ('thread', tcell, 4, 'val'),
                 ('timeout', xcell, 4, 'val')])

    # planted receiver state
    m.uc.mem_write(this + 0x00, pack('<I', vtbl))
    m.uc.mem_write(this + 0x20, pack('<I', arr))
    m.uc.mem_write(this + 0x24, pack('<h', N))
    m.uc.mem_write(this + 0x28, pack('<h', inp['maxidx']))
    m.uc.mem_write(this + 0x2A, pack('<h', inp['nnext']))
    m.uc.mem_write(arr + 12 + 6, pack('<h', inp['oid']))
    m.uc.mem_write(arr + 12 + 8, pack('<I', obj))
    m.uc.mem_write(arr + 12 + 3, pack('<B', inp['deny']))
    for i in (0, 2, 3):
        m.uc.mem_write(arr + i * 12 + 6, pack('<h', 1))
    m.uc.mem_write(obj, pack('<I', vtbl))

    # fake CSyncObject vtable for the CSingleLock ours builds around
    # the body; the exe has no lock at all so only the ours-side slots
    # are planted (ours single-dtor layout Lock +4 / Unlock +8,
    # c59b1c0 precedent).
    if side == 'ours':
        m.uc.mem_write(vtbl + 0x04, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(vtbl + 0x08, pack('<I', STUB_PAGE + VT_UNLOCK))

    # arg cells
    m.uc.mem_write(icell, pack('<i', inp['index']))
    m.uc.mem_write(tcell, pack('<i', inp['thread']))
    m.uc.mem_write(xcell, pack('<i', 500))

    # ours-only lock dispatches (the DEVIATION): inline_ok so the
    # records drop from the compared stream instead of diffing against
    # an exe side that makes no CSingleLock calls.
    m.add_stub({'name': 'CSingleLock_Lock', 'kind': 'code',
                'addr': STUB_PAGE + VT_LOCK, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['ok']}, 'inline_ok': True})
    m.add_stub({'name': 'CSingleLock_Unlock', 'kind': 'code',
                'addr': STUB_PAGE + VT_UNLOCK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}, 'inline_ok': True})
    # UtilAssert: only the zero-deny set reaches it (exe 0x59A0C4; ours
    # through the ReleaseShareAssertContinue trampoline).  ours' real
    # UtilAssert is noreturn (abort(), c405140); the stub RETURNS so the
    # exe's fall-through into the decrement is compared.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua' if side == 'orig' else 'ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})

    return m

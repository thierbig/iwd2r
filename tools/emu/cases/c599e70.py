"""0x599E70 CGameObjectArray::ReleaseShare(int index, BYTE threadNum,
DWORD dwTimeout) -> u8, differential emu.

Vanilla (0x599E70-0x59A006, ret 0xC): assert arm 0x599EA8 (line 0x202,
threadNum >= 3 -> UtilAssert 0x780C00) unreached.  index==-1 -> BAD_INDEX
3 before any lock (0x599EB4-0x599EB7, jumps past the unlock epilogue).
threadNum==0 (THREAD_ASYNCH): `mov al, byte ptr [0x85186C]` (0x599EC1) --
a global with NO .text writers (all 27 references are memory->register
reads) and static value 0, i.e. SUCCESS in every reachable state; ours
returns the constant SUCCESS.  Locked path: CSingleLock ctor
0x7E6CBB(local, this, FALSE) + Lock 0x7E6CE2 run NATIVE; the virtual
CSyncObject dispatch lands on the shared Lock vstub (fake CSyncObject
vtable at this+0: exe Lock +0xC/Unlock +0x14, ours +4/+8, c59b1c0
precedent); the Lock ret flips the branch (timeout -> 0x599EFC state=-1,
ONE non-dispatching Unlock wrapper call, al=1).  Range checks
0x599F14-0x599F2B -> exit 0x599FD8 (Unlock + non-dispatching dtor call,
al=3 BAD_INDEX).  Entry id check 0x599F40-0x599F4D (id==-1 or id==index
low word -> skip): otherwise assert arm line 0x22F (FALSE) at 0x599F60,
then exe 0x599F68-0x599F84 UNLOCKS and returns DELETED 2 -- the exe's
UtilAssert RETURNS, so this fallback is live code (fixed in ours,
2800473e6).  shareCounts assert arm line 0x236 at 0x599FA3
(shareCounts[threadNum] entry+threadNum == 0 fires, then FALLS THROUGH):
decrement 0x599FAB-0x599FB8 (compared byte write, 0 wraps to 0xFF on
both sides), Unlock 0x599FBE + non-dispatching dtor call 0x599FCF,
al=0 SUCCESS.

Ours (map ?ReleaseShare@CGameObjectArray@@... , ReleaseShare in
src/CGameObjectArray.cpp): same structure with the compat CSingleLock
(mfc_sync.h).  UtilAssert is stubbed per side (exe 0x780C00, ours map
?UtilAssert@CUtil@@SAXHPBD00@Z, cdecl, arg_masks all 0 -- ours' is
noreturn in reality (src/CUtil.h body ends in abort(), c405140
precedent), the stub returns so the line-0x22F/0x236 FALLBACK shapes
are compared; only lock-mismatch and lock-zero reach it, one call
each).

Fixture: 0x2E receiver, m_pArray -> 4-entry arena bucket, m_nArraySize
+0x24 = 4, m_nMaxArrayIndex +0x28 = 3 (0 for the bad-index sets),
m_nNextObjectId +0x2A = 0x30; entry1 id 5 (9 in the mismatch set),
fake object (4 bytes -> 0x18-byte fake vtable, only Lock/Unlock slots
planted per side), shareCounts[1] entry+1 per set.  Args:
index/thread/timeout as dword val cells (no out-ptr on this one).
vptr_norm; returns 'u8'.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObjectArray::ReleaseShare',
    'short': 'CGameObjectArray::ReleaseShare(int, BYTE, DWORD) -> u8',
    'exe': 0x599E70,
    'ours': ('map',
             '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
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

VT_LOCK = 0x800     # shared CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810   # shared CSingleLock::Unlock vstub

N = 4               # entries in the planted bucket


def _idx(ai, oid):
    return (ai << 16) | oid


SETS = {
    'asynch-ok':     dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                          share=3, oid=5),
    'badidx-nolock': dict(index=-1, thread=1, ok=1, maxidx=3,
                          share=3, oid=5),
    'lock-ok':       dict(index=_idx(1, 5), thread=1, ok=1, maxidx=3,
                          share=3, oid=5),
    'lock-timeout':  dict(index=_idx(1, 5), thread=1, ok=0, maxidx=3,
                          share=3, oid=5),
    'lock-badidx':   dict(index=_idx(1, 5), thread=1, ok=1, maxidx=0,
                          share=3, oid=5),
    'lock-mismatch': dict(index=_idx(1, 5), thread=1, ok=1, maxidx=3,
                          share=3, oid=9),
    'lock-zero':     dict(index=_idx(1, 5), thread=1, ok=1, maxidx=3,
                          share=0, oid=5),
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
    m.uc.mem_write(this + 0x2A, pack('<h', 0x30))
    m.uc.mem_write(arr + 12 + 6, pack('<h', inp['oid']))
    m.uc.mem_write(arr + 12 + 8, pack('<I', obj))
    m.uc.mem_write(arr + 12 + 1, pack('<B', inp['share']))
    for i in (0, 2, 3):
        m.uc.mem_write(arr + i * 12 + 6, pack('<h', 1))
    m.uc.mem_write(obj, pack('<I', vtbl))

    # fake CSyncObject vtable: vptr into m_cs at +0 on both sides.
    # exe full-dtor-pair layout Lock +0xC / Unlock +0x14; ours
    # single-dtor layout Lock +4 / Unlock +8 (c59b1c0 precedent).
    if side == 'orig':
        m.uc.mem_write(vtbl + 0x0C, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(vtbl + 0x14, pack('<I', STUB_PAGE + VT_UNLOCK))
    else:
        m.uc.mem_write(vtbl + 0x04, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(vtbl + 0x08, pack('<I', STUB_PAGE + VT_UNLOCK))

    # arg cells
    m.uc.mem_write(icell, pack('<i', inp['index']))
    m.uc.mem_write(tcell, pack('<i', inp['thread']))
    m.uc.mem_write(xcell, pack('<i', 500))

    # shared vstubs (see c599c70/c599a50): exe CSingleLock wrappers run
    # native, only the virtual dispatches land here.  No ours-side
    # extra Unlock on any ReleaseShare path (fixed 2800473e6) so the
    # Unlock records compare 1:1 and stay in the stream.
    m.add_stub({'name': 'CSingleLock_Lock', 'kind': 'code',
                'addr': STUB_PAGE + VT_LOCK, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['ok']}})
    m.add_stub({'name': 'CSingleLock_Unlock', 'kind': 'code',
                'addr': STUB_PAGE + VT_UNLOCK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})
    # UtilAssert: line-0x22F (mismatch) and line-0x236 (zero share)
    # arms.  ours' real UtilAssert is noreturn (abort(), c405140); the
    # stub RETURNS so the exe's live assert-fallback code is compared.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua' if side == 'orig' else 'ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})

    return m

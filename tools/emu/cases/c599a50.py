"""0x599A50 CGameObjectArray::GetShare(int index, BYTE threadNum,
CGameObject** ptr, DWORD dwTimeout) -> u8, differential emu.

Vanilla (0x599A50-0x599C61, ret 0x10): stack args arg1=index esi,
arg2=threadNum ebx (byte), arg3=ptr edi (CGameObject**), arg4=timeout
(assert arm 0x599A74/0x599A7A -> UtilAssert 0x780C00 line 0xE1 when
ptr==NULL || threadNum>=3, unreached).  *ptr = 0 (0x599A9F); index==-1 ->
BAD_INDEX 3 (0x599C4D).  threadNum==0 (THREAD_ASYNCH, 0x599AAF no-lock
path): arrayIndex=(index>>16)&0x7FFF; m_nMaxArrayIndex +0x28 < ai ->
BAD_INDEX; index<0 -> BAD_INDEX; m_nNextObjectId +0x2A <= id -> BAD_INDEX;
entry m_objectId +6 != id -> DELETED 2 (al=2, 0x599AE9); else
*ptr = m_objectPtr +8, SUCCESS 0 (0x599AF0-0x599AF7).  Locked path
(0x599AFC): CSingleLock ctor 0x7E6CBB(local, this, FALSE) and Lock
0x7E6CE2(local, timeout) run NATIVE; the Lock's virtual CSyncObject
dispatch goes through the vptr at this+0 -> fake vtable slot +0xC ->
shared vstub (returns inp lock_ok).  ret 0 -> TIMEOUT 1 + one dtor Unlock
(0x599B2D-0x599B3E).  Lock ok: same range checks -> BAD_INDEX/DELETED via
0x599C33 (Unlock 0x7E6CF7 x2: explicit + inlined-dtor call; only the
FIRST actually dispatches the vtable -- m_bAcquired already false -- so
the vstub record stream is 1 Unlock either way); denyCounts-of-others
loop 0x599B9E-0x599BB2 (skip self byte, entry+3+other != 0 -> DENIED 5);
assert shareCounts[self] < 0xFF (0x599BBC, unreached); shareCounts[self]
entry+threadNum++ (0x599BE0-0x599BEC, compared byte write); *ptr =
m_objectPtr (0x599BF5); Unlock (0x599BFB) + dtor Unlock (0x599C0C, no
second dispatch); SUCCESS 0.

Ours (map ?GetShare@CGameObjectArray@@... , GetShare in
src/CGameObjectArray.cpp): same structure with the compat CSingleLock
(mfc_sync.h) INLINED: explicit Unlock() + dtor guarded by m_locked -- so
exactly one Lock dispatch and one Unlock dispatch per success path,
matching the exe's record stream (c59b1c0 pattern).  Fake CSyncObject
vtable planted at this+0 on both sides: ours slots Lock +4 / Unlock +8,
exe +0xC/+0x14 (c405e00 precedent, disasm-proven in c59b1c0).  Lock vstub
returns inp['lock_ok'] so the timeout set flips the branch on both sides.
Compat divergence (c599870 disclosure): the critsect payload +4..+0x20 is
not touched by either side here (both Lock/Unlock dispatches hit vstubs),
no comparison needed beyond the planted vptr word.

Fixture: 0x2E receiver, m_pArray -> 4-entry arena bucket, m_nArraySize
+0x24 = 4, m_nMaxArrayIndex +0x28 = 3 (0 for the bad-index sets),
m_nNextObjectId +0x2A = 0x30; entry1 gets id 5 (9 in the deleted sets),
a fake object (4 bytes -> 0x18-byte fake vtable, only Lock/Unlock slots
planted per side), shareCounts[1] = 7 in the ok set, denyCounts[0] = 1 in
the denied set.  Args: index/thread/timeout as dword val cells, ptr as a
4-byte ref cell preseeded 0.  vptr_norm (the planted vptr is a fixture
artefact on both sides); returns 'u8' (BYTE ret -- EAX masked to
width by the machine, upper-byte garbage ignored).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObjectArray::GetShare',
    'short': ('CGameObjectArray::GetShare(int, BYTE, CGameObject**, '
              'DWORD) -> u8'),
    'exe': 0x599A50,
    'ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'u8',
}

VT_LOCK = 0x800     # shared CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810   # shared CSingleLock::Unlock vstub

N = 4               # entries in the planted bucket


def _idx(ai, oid):
    return (ai << 16) | oid


SETS = {
    'asynch-ok':      dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                           share=0, deny=0, oid=5),
    'asynch-badidx':  dict(index=_idx(1, 5), thread=0, ok=1, maxidx=0,
                           share=0, deny=0, oid=5),
    'asynch-deleted': dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                           share=0, deny=0, oid=9),
    'lock-ok':        dict(index=_idx(1, 5), thread=1, ok=1, maxidx=3,
                           share=7, deny=0, oid=5),
    'lock-timeout':   dict(index=_idx(1, 5), thread=1, ok=0, maxidx=3,
                           share=7, deny=0, oid=5),
    'lock-denied':    dict(index=_idx(1, 5), thread=1, ok=1, maxidx=3,
                           share=7, deny=1, oid=5),
    'lock-badidx':    dict(index=_idx(1, 5), thread=1, ok=1, maxidx=0,
                           share=7, deny=0, oid=5),
    'lock-deleted':   dict(index=_idx(1, 5), thread=1, ok=1, maxidx=3,
                           share=7, deny=0, oid=9),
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
    pcell = blk_alloc(4)
    xcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('index', icell, 4, 'val'), ('thread', tcell, 4, 'val'),
                 ('ptr', pcell, 4, 'ref'), ('timeout', xcell, 4, 'val')])

    # planted receiver state
    m.uc.mem_write(this + 0x00, pack('<I', vtbl))
    m.uc.mem_write(this + 0x20, pack('<I', arr))
    m.uc.mem_write(this + 0x24, pack('<h', N))
    m.uc.mem_write(this + 0x28, pack('<h', inp['maxidx']))
    m.uc.mem_write(this + 0x2A, pack('<h', 0x30))
    m.uc.mem_write(arr + 12 + 6, pack('<h', inp['oid']))
    m.uc.mem_write(arr + 12 + 8, pack('<I', obj))
    m.uc.mem_write(arr + 12 + 1, pack('<B', inp['share']))
    m.uc.mem_write(arr + 12 + 3, pack('<B', inp['deny']))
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
    m.uc.mem_write(pcell, pack('<I', 0))
    m.uc.mem_write(xcell, pack('<i', 500))

    # shared vstubs: the exe's CSingleLock ctor/Lock/Unlock wrappers
    # (0x7E6CBB/0x7E6CE2/0x7E6CF7) run native; only the virtual
    # CSyncObject dispatches land on these.  The Lock ret flips the
    # control-flow-driving branch per set (lock-timeout uses 0).
    m.add_stub({'name': 'CSingleLock_Lock', 'kind': 'code',
                'addr': STUB_PAGE + VT_LOCK, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['ok']}})
    m.add_stub({'name': 'CSingleLock_Unlock', 'kind': 'code',
                'addr': STUB_PAGE + VT_UNLOCK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})

    return m

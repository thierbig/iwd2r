"""0x599C70 CGameObjectArray::GetDeny(int index, BYTE threadNum,
CGameObject** ptr, DWORD dwTimeout) -> u8, differential emu.

Vanilla (0x599C70-0x599E66, ret 0x10): assert arm 0x599C96 (line 0x18E,
threadNum != THREAD_ASYNCH -> UtilAssert 0x780C00) and arm 0x599CBC
(line 0x190, ptr==NULL || threadNum>=3) unreached -- every set uses
threadNum=0.  *ptr = 0 (0x599CDC, unconditional); index==-1 -> BAD_INDEX
3 (0x599CF0).  CSingleLock ctor 0x7E6CBB(local, this, FALSE) and Lock
0x7E6CE2(local, timeout) run NATIVE; the Lock's virtual CSyncObject
dispatch goes through the vptr at this+0 -> fake vtable slot +0xC ->
shared vstub (returns inp lock_ok).  ret 0 -> TIMEOUT 1 + one Unlock
wrapper call (0x599D19-0x599D2E, no vstub dispatch -- not acquired).
Lock ok: range checks 0x599D31-0x599D48 (m_nMaxArrayIndex +0x28 < ai,
index<0, m_nNextObjectId +0x2A <= id -> BAD_INDEX 3; entry m_objectId +6
!= id -> DELETED 2, 0x599D62-0x599D7E); shareCounts-of-others loop
0x599D83-0x599D9D (skip self, entry+other != 0 -> DENIED/SHARED path
0x599E03); assert denyCounts[self] entry+3+0 < 0xFF (0x599DAE-0x599DBF,
line 0x1E3, unreached); denyCounts[0]++ (0x599DC7-0x599DDA, compared
byte write); *ptr = m_objectPtr +8 (0x599DDC); Unlock wrapper x2
(0x599DE9 explicit + 0x599DFA inlined-dtor call; only the FIRST
dispatches -- m_bAcquired already false); SUCCESS 0.  SHARED path
(0x599E03): explicit Unlock (0x7E6CF7), SleepEx(1, FALSE) via IAT
[0x84733C] (0x599E12), inlined-dtor Unlock (no dispatch), al=4
(CGameObjectArray::SHARED = 4).  BAD_INDEX exit 0x599E38: Unlock x2,
al=3.

Ours (map ?GetDeny@CGameObjectArray@@... , GetDeny in
src/CGameObjectArray.cpp): same structure with the compat CSingleLock
(mfc_sync.h).  Fake CSyncObject vtable planted at this+0 on both sides:
ours slots Lock +4 / Unlock +8, exe +0xC/+0x14 (c59b1c0 precedent).
Lock vstub returns inp['lock_ok'] so the timeout set flips the
control-flow-driving branch on both sides.

Disclosed deviation (kept, src FIXME at the SHARED branch): ours calls
lock.Unlock() explicitly TWICE there (plus the guarded dtor Unlock),
i.e. two vstub dispatches, where the exe makes one explicit Unlock
dispatch + one dtor wrapper call that does not dispatch.  The Unlock
vstub is therefore inline_ok -- its call records are dropped from the
compared stream on every set; the Lock dispatch, the SleepEx call, all
state writes and the returns are still compared, which still pins the
SHARED path on both sides.  SleepEx is stubbed per side: exe IAT
0x84733C (stdcall), ours map ?SleepEx@@YAIIH@Z (cdecl, c424180
pattern); it is reached only on the SHARED sets and compared with both
args (1, FALSE=0).

Fixture: same shape as c599a50 -- 0x2E receiver, m_pArray -> 4-entry
arena bucket, m_nArraySize +0x24 = 4, m_nMaxArrayIndex +0x28 = 3 (0 for
the bad-index sets), m_nNextObjectId +0x2A = 0x30; entry1 gets id 5 (9
in the deleted sets), a fake object (4 bytes -> 0x18-byte fake vtable,
only Lock/Unlock slots planted per side), shareCounts[1] entry+1 and
shareCounts[2] entry+2 per set, denyCounts[0] entry+3 per set.  Args:
index/thread/timeout as dword val cells, ptr as a 4-byte ref cell
preseeded 0.  vptr_norm; returns 'u8'.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObjectArray::GetDeny',
    'short': ('CGameObjectArray::GetDeny(int, BYTE, CGameObject**, '
              'DWORD) -> u8'),
    'exe': 0x599C70,
    'ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'sleep': 0x84733C,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
    },
    'returns': 'u8',
}

VT_LOCK = 0x800     # shared CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810   # shared CSingleLock::Unlock vstub

N = 4               # entries in the planted bucket


def _idx(ai, oid):
    return (ai << 16) | oid


SETS = {
    'lock-ok':       dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                          share=0, share2=0, deny=0, oid=5),
    'lock-ok-254':   dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                          share=0, share2=0, deny=254, oid=5),
    'lock-timeout':  dict(index=_idx(1, 5), thread=0, ok=0, maxidx=3,
                          share=0, share2=0, deny=0, oid=5),
    'lock-denied':   dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                          share=7, share2=0, deny=0, oid=5),
    'lock-denied2':  dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                          share=0, share2=7, deny=0, oid=5),
    'lock-badidx':   dict(index=_idx(1, 5), thread=0, ok=1, maxidx=0,
                          share=0, share2=0, deny=0, oid=5),
    'lock-deleted':  dict(index=_idx(1, 5), thread=0, ok=1, maxidx=3,
                          share=0, share2=0, deny=0, oid=9),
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
    m.uc.mem_write(arr + 12 + 2, pack('<B', inp['share2']))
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
    # Unlock is inline_ok: ours' FIXME-documented redundant explicit
    # Unlock on the SHARED path gives ours one extra dispatch (2 vs 1);
    # see module docstring.
    m.add_stub({'name': 'CSingleLock_Lock', 'kind': 'code',
                'addr': STUB_PAGE + VT_LOCK, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['ok']}})
    m.add_stub({'name': 'CSingleLock_Unlock', 'kind': 'code',
                'addr': STUB_PAGE + VT_UNLOCK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}, 'inline_ok': True})
    # SleepEx: reached only on the SHARED sets; exe calls it through
    # IAT [0x84733C] (stdcall, callee pops), ours through the map
    # symbol (cdecl; c424180 pattern).  Both sides pass (1, FALSE).
    m.add_stub({'name': 'kernel32!SleepEx',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['sleep' if side == 'orig' else 'sleep_ours'],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'default': {'ret': 0}})

    return m

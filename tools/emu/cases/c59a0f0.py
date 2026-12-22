"""0x59A0F0 CGameObjectArray::Add(LONG* index, CGameObject* ptr,
DWORD dwTimeOut) -> u8, differential emu.

Vanilla (0x59A0F0-0x59A508, ret 0xC): NULL assert arm 0x59A12F (UtilAssert
0x780C00, line 0x2d0) unreached with valid args.  CSingleLock ctor
0x59A13E + Lock 0x59A154: the exe wrappers 0x7E6CBB/0x7E6CE2/0x7E6CF7 run
NATIVE and only the virtual CSyncObject dispatches land on stubs (fake
CSyncObject vtable at this+0: exe Lock +0xC/Unlock +0x14, ours +4/+8,
c599e70 precedent).  Lock failure (ret 0) -> timeout exit: ONE wrapper
call 0x59A169 -> 0x7E6CF7 which does NOT dispatch when m_bAcquired==0
(0x7E6CFA `cmp dword ptr [esi+8], 0` / je), `mov al,1` 0x59A16E -> return
1 TIMEOUT; ours' inline timeout arm 0x59c31e-0x59c342 likewise makes no
dispatch (compat CSingleLock::Unlock is m_locked-guarded the same way,
compat/mfc_sync.h) -> 1 Lock record, 0 Unlock records, al=1 on BOTH
sides.  m_nNextObjectId >= 0x7FFF -> 6 with explicit Unlock 0x59A181
(DISPATCHES, 1 record) + non-dispatching dtor wrapper 0x59A192.  Deleted
pop 0x59A1A0-0x59A1B8 (new head = WORD [entry+8]); reuse keeps the
slot's stale count bytes (DEVIATION: ours zeroes the six count bytes on
reuse, 0x59c4ca-0x59c4dc).  Not compared here: final_state replays the
runtime write log onto the PRE-PLANT init snapshot (machine.py takes
heap_init/this_init in __init__ before build() plants), so planted
stale counts are invisible and a nonzero-count probe can never DIFF.
The deviation's observable fingerprint in this harness is the write
STREAM on reuse/newslot: ours emits four extra zero stores at entry+0..5
that the exe does not (kept 5 vs 9 writes) -- states equal, verdict
EQUAL(state), accepted as a store-shape difference.  New-slot path bumps
m_nMaxArrayIndex 0x59A1D3/0x59A1D4 while maxidx+1 < asize.  Grow path:
capacity ebp = grow+asize >= 0x7FFF -> 6 with Unlocks 0x59A1F0+0x59A201
(dispatch + non-dispatching dtor); operator new 0x59A215 (0x7FC95B,
stubbed, returns a preallocated block -- the exe's null-check exit is
NOT exercised because ours allocates via the throwing vector-new
??_U@YAPAXI@Z whose stub must return a valid block, so a returning-null
stub is only shape-valid on the exe side); ctor loop 0x59A234-0x59A249
calls 0x59A510 NATIVE per entry (ours: vector-new + native entry ctor
0x59c190, both zero-fill identically); copy loop 0x59A283-0x59A2B4;
operator delete 0x59A2BA (0x7FC984) stubbed inline_ok both sides (exe
1-arg cdecl vs ours 2-arg ??3@YAXPAXI@Z, per-side arity, Task 162);
asize += grow 0x59A2C3; slot = maxidx++, *index = (slot<<16)|nNext
0x59A2E3, entry+6 = nNext 0x59A2F2, nNext++ 0x59A2FA, entry+8 = ptr
0x59A2FE (blk_alloc addresses are identical across sides).

Temp object area: GetAIType dispatch [edx+0x10] 0x59A306 (sret), inline
temp ctor (vptr from 0x8c1758) 0x59A309-0x59A30F, CAIObjectType::Set
0x59A31D (0x40B6E0), SetAIType dispatch [edx+0x54] 0x59A338 (&temp, 0),
m_nInstance at temp+0xA 0x59A326 -- all stubbed/native and uncompared
(temps on the stack; stub receivers masked 0).  GetAIType's sret buffer
is left untouched (Set/SetAIType stubs read nothing, so its content is
inert).  MP block 0x59A33B-0x59A348 gated on byte [g_pChitin]+0x1032 ==
1 (exe global 0x8CF6D8; ours map ?g_pChitin@@3PAVCChitin@@A -> native
GetSessionOpen call on chitin+0x952 at 0x59c520-0x59c532): a zeroed
fake CChitin block keeps the gate false on BOTH sides (block unexercised
-- single-player Add only).  Success epilogue 0x59A4CC: explicit Unlock
0x59A4D0 (dispatches, 1 record), CString_Destruct 0x59A4DE (0x7FCC1A)
runs native as a no-op because the temp CString stays empty (nil
_afxDataNil on both sides, no CRT free), dtor wrapper 0x59A4EF
non-dispatching, xor al,al -> 0 SUCCESS.

Ours (map ?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z): same
structure, SUCCESS/TIMEOUT/NO_MEMORY = 0/1/6 (src/CGameObjectArray.cpp
11-29) matching the exe's al values.  EH funclets (throwing vector-new)
stay dormant with the new stub returning a valid block; security cookie
check is frame-self-consistent (all prior cases).  7 sets: new-slot,
reuse, reuse-chain, timeout, next-id cap (6), grow (4->8 entries), grow
capacity cap (6).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObjectArray::Add',
    'short': 'CGameObjectArray::Add(LONG*, CGameObject*, DWORD) -> u8',
    'exe': 0x59A0F0,
    'ours': ('map',
             '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'ua': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??_U@YAPAXI@Z'),
        'dl': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'cs': 0x40B6E0,
        'cs_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'gp': 0x8CF6D8,
        'gp_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u8',
}

VT_LOCK = 0x800     # CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810   # CSingleLock::Unlock vstub
VT_GAI = 0x900      # CGameObject::GetAIType vstub (fake obj vtable)
VT_SAI = 0x920      # CGameObject::SetAIType vstub

N = 4               # entries in the planted bucket (old array)
GMAX = 8            # preallocated grow target (asize 4 -> 8)


def _idx(ai, oid):
    return (ai << 16) | oid


SETS = {
    'newslot':  dict(ok=1, delhead=-1, maxidx=1, asize=4, gsize=4,
                     nnext=2, reuse=None),
    'reuse':    dict(ok=1, delhead=1, maxidx=2, asize=4, gsize=4,
                     nnext=5, reuse=dict(nxt=-1, oid=-1)),
    'chain':    dict(ok=1, delhead=0, maxidx=2, asize=4, gsize=4,
                     nnext=7, reuse=dict(nxt=2, oid=-1)),
    'timeout':  dict(ok=0, delhead=-1, maxidx=1, asize=4, gsize=4,
                     nnext=2, reuse=None),
    'nnextcap': dict(ok=1, delhead=-1, maxidx=1, asize=4, gsize=4,
                     nnext=0x7FFF, reuse=None),
    'grow':     dict(ok=1, delhead=-1, maxidx=3, asize=4, gsize=4,
                     nnext=8, reuse=None),
    'growcap':  dict(ok=1, delhead=-1, maxidx=3, asize=4, gsize=0x7FFB,
                     nnext=8, reuse=None),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    obj = blk_alloc(0x10)
    lockvt = blk_alloc(0x18)
    objvt = blk_alloc(0x80)
    icell = blk_alloc(4)
    ocell = blk_alloc(4)
    tcell = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    spare = blk_alloc(4)                 # array-cookie pad, if any

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('index', icell, 4, 'ref'), ('obj', ocell, 4, 'val'),
                 ('timeout', tcell, 4, 'val')])

    # bucket + grow target in the scratch HEAP so entry writes land in
    # the compared final_state (blk-area writes are 'other'-region and
    # invisible there -- Task 149 preseed_heap precedent; both sides
    # bump identically so the addresses match)
    arr = m.preseed_heap(N * 12, bytes(N * 12), 0)
    newarr = m.preseed_heap(GMAX * 12, bytes(GMAX * 12), 0)

    # planted receiver state
    m.uc.mem_write(this + 0x00, pack('<I', lockvt))
    m.uc.mem_write(this + 0x20, pack('<I', arr))
    m.uc.mem_write(this + 0x24, pack('<h', inp['asize']))
    m.uc.mem_write(this + 0x26, pack('<h', inp['gsize']))
    m.uc.mem_write(this + 0x28, pack('<h', inp['maxidx']))
    m.uc.mem_write(this + 0x2A, pack('<h', inp['nnext']))
    m.uc.mem_write(this + 0x2C, pack('<h', inp['delhead']))

    if inp['reuse'] is not None:
        slot = inp['delhead']
        # zero count bytes: pre-plant init snapshots make planted stale
        # counts unobservable to final_state, so zero is the only honest
        # plant; the DEVIATION fingerprint lives in the write stream
        m.uc.mem_write(arr + slot * 12,
                       inp['reuse'].get('cnt', bytes(6)))
        m.uc.mem_write(arr + slot * 12 + 6, pack('<h', inp['reuse']['oid']))
        m.uc.mem_write(arr + slot * 12 + 8, pack('<H', inp['reuse']['nxt'] & 0xFFFF))

    # fake object: vptr into the fake CGameObject vtable
    m.uc.mem_write(obj + 0x00, pack('<I', objvt))

    # fake CSyncObject vtable at m_cs (this+0): exe Lock +0xC /
    # Unlock +0x14, ours +4/+8 (c599e70 precedent).  The exe wrappers
    # 0x7E6CBB/0x7E6CE2/0x7E6CF7 run native.
    if side == 'orig':
        m.uc.mem_write(lockvt + 0x0C, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt + 0x14, pack('<I', STUB_PAGE + VT_UNLOCK))
    else:
        m.uc.mem_write(lockvt + 0x04, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt + 0x08, pack('<I', STUB_PAGE + VT_UNLOCK))

    # fake CGameObject vtable: GetAIType +0x10 / SetAIType +0x54 --
    # identical slots in both images (exe 0x59A306/0x59A338, ours
    # 0x59c4fe/0x59c51d)
    m.uc.mem_write(objvt + 0x10, pack('<I', STUB_PAGE + VT_GAI))
    m.uc.mem_write(objvt + 0x54, pack('<I', STUB_PAGE + VT_SAI))

    # arg cells
    m.uc.mem_write(icell, pack('<i', 0))
    m.uc.mem_write(ocell, pack('<I', obj))
    m.uc.mem_write(tcell, pack('<i', 500))

    # fake CChitin for the MP gate: zeroed block, gate byte 0 on both
    # sides (exe [g_pChitin]+0x1032; ours GetSessionOpen on chitin+0x952)
    m.uc.mem_write(addrs['gp' if side == 'orig' else 'gp_ours'],
                   pack('<I', chitin))

    m.add_stub({'name': 'CSingleLock_Lock', 'kind': 'code',
                'addr': STUB_PAGE + VT_LOCK, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['ok']}})
    m.add_stub({'name': 'CSingleLock_Unlock', 'kind': 'code',
                'addr': STUB_PAGE + VT_UNLOCK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})
    # GetAIType: NO stack args -- CAIObjectType is an 8-byte POD
    # returned in EAX:EDX (exe 0x59A306 `call [edx+0x10]` with no
    # push; the 0x8c1758 constant written at 0x59A309 is the CString
    # nil-data pointer, and 0x59A4D9 destructs the temp with it)
    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': STUB_PAGE + VT_GAI, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::SetAIType', 'kind': 'code',
                'addr': STUB_PAGE + VT_SAI, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    # CAIObjectType::Set(&temp, src): stubbed so the native CString
    # member copy never runs (empty CString stays empty either way)
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['cs' if side == 'orig' else 'cs_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    # UtilAssert: NULL assert arm 0x59A12F (unreached with valid args);
    # stub returns on both sides (ours' real one is noreturn, c599e70)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua' if side == 'orig' else 'ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    # operator new[] (grow path only): preallocated block; size arg
    # compared (grow*12 on both sides)
    m.add_stub({'name': 'operator new[]', 'kind': 'code',
                'addr': addrs['nw' if side == 'orig' else 'nw_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': newarr}})
    # operator delete of the old array: exe 1-arg vs ours 2-arg
    # (sized delete), so per-side arity and inline_ok on both
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['dl' if side == 'orig' else 'dl_ours'],
                'conv': 'cdecl',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'arg_masks': [None, None], 'inline_ok': True,
                'default': {'ret': 0}})

    return m

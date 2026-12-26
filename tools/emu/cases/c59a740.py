"""0x59A740 CGameObjectArray::ChangeEntry(LONG index, BYTE threadNum,
CGameObject* ptr, DWORD dwTimeOut) -> u8, differential emu.

Vanilla (0x59A740-0x59A9C1, ret 0x10): arg asserts arm 0x59A766 (line
0x3d3=979 `threadNum == THREAD_ASYNCH`, fires when nonzero), 0x59A786
(line 0x3d5=981 `threadNum < CGAMEOBJECTARRAYENTRY_MAXTHREADS`, fires
when >= 3), 0x59A7A7 (line 0x3d6=982 `ptr != NULL`, fires when null);
all call UtilAssert 0x780C00 and fall through.  index == -1 exits BEFORE
the CSingleLock ctor (0x59A7C3 je 0x59A9AD, mov al,3 BAD_INDEX -- no
lock records).  CSingleLock ctor 0x59A7D3 (0x7E6CBB(&m_cs, FALSE)) +
Lock 0x59A7F4 (0x7E6CE2(timeout)): failure (ret 0) -> one wrapper Unlock
0x59A809 which does NOT dispatch (m_bAcquired==0, c59a0f0 precedent),
mov al,1 TIMEOUT.  Bounds 0x59A815-0x59A82C vs this+0x28
(m_nMaxArrayIndex, jl) / bp slot sign (jl) / this+0x2A (m_nNextObjectId,
jle) -> 0x59A993 double Unlock (explicit 0x59A997 dispatches + dtor
wrapper 0x59A9A8 dead), mov al,3.  Entry id 0x59A83E
`cmp word [ecx+esi+6], bp` mismatch -> same double Unlock, mov al,2
DELETED.  Count loop 0x59A869-0x59A888 is per-thread INTERLEAVED (deny
byte [entry+3+ax] then share byte [entry+ax] per ax=0..2), so a bucket
with share[0]!=0 AND deny[1]!=0 exits share-first (mov al,4 at
0x59A98F).  Deny arm 0x59A8FB asserts (line 0x3f4=1012) when the
CONFLICTING THREAD equals the threadNum ARGUMENT (`movzx dx, byte
[esp+0x6c]; cmp ax, dx`), share arm 0x59A947 likewise (line 0x400=1024);
both then Unlock -> SleepEx(1, FALSE) via IAT [0x84733C] 0x59A92C /
0x59A978 -> dtor-wrapper Unlock, mov al,5 DENIED / 4 SHARED.  Success
0x59A88A-0x59A8F6: old ptr [vtable+0](1) virtual Release if nonzero
0x59A895 (null-old guard 0x59A88D), store new at [entry+8] 0x59A89A,
GetAIType [vtable+0x10] -> eax 0x59A8A2 (no stack args; c59a0f0), temp
CString = nil 0x8C1758 0x59A8AB, CAIObjectType::Set 0x40B6E0(&temp, eax)
0x59A8B9, INLINE m_nInstance = index store `mov dword [esp+0x2e], ebp`
0x59A8CE (temp+0xA -- no SetInstance call in the exe), SetAIType
[vtable+0x54](&temp, 0) 0x59A8D2, CString_Destruct 0x7FCC1A on the
still-empty temp (native no-op, uncompared), dtor-wrapper Unlock, xor
al,al -> 0 SUCCESS.

Ours (map ?ChangeEntry@CGameObjectArray@@QAEEHEPAVCGameObject@@I@Z,
src/CGameObjectArray.cpp 557-625): same skeleton (entry check order
matches: ours 561 threadNum == THREAD_ASYNCH via jne 0x59CBAC, ours
565 ptr != NULL via je 0x59CBC2 -- exe 0x59A766/0x59A7A7).  Two source
level gaps read off the exe are NOT fixed here because no input can
distinguish them (disclosed, no set compares them): (1) ours has NO
line-981 `threadNum < CGAMEOBJECTARRAYENTRY_MAXTHREADS` assert (exe
0x59A77F cmp byte [esp+0x6C],3 / 0x59A797, string 0x8B02E8) -- masked
by the 979/561 assert, which already fires for every threadNum >= 3
(= 0) in both images before 981 would be reached; (2) ours' conflict
asserts compare the loop thread against the CONSTANT THREAD_ASYNCH
(= 0, src line 32) while the exe compares it against the threadNum
ARGUMENT (`movzx dx, byte [esp+0x6C]; cmp ax, dx` 0x59A901 deny /
0x59A94D share) -- equivalent for every threadNum that survives the
979/561 entry assert (threadNum == 0).

Fixtures: fake CSyncObject vtable at &m_cs (this+0; exe Lock +0xC /
Unlock +0x14, ours +4/+8, wrappers 0x7E6CBB/0x7E6CE2/0x7E6CF7 run
native, c59a0f0/c599e70 precedent; VT_LOCK ret drives timeout vs
proceed).  Fake CGameObject vtable on the swapped object: slot 0
scalar-deleting Release (exe `push 1; call [edx]` 0x59A895, ours
`delete ptr` -> same slot, virtual dtor confirmed
`virtual ~CGameObject()` src/CGameObject.h:50), GetAIType +0x10
(no-arg), SetAIType +0x54 (2 stack args) -- identical slots in both
images.  SleepEx: exe call is indirect through IAT slot 0x84733C, so
the stub address is planted INTO the slot; ours calls its own compat
?SleepEx@@YAIIH@Z directly (iwd2r_platform:clock.obj) and is stubbed at
the map address (per-side spelling, same cdecl 2-arg shape).  The temp
CAIObjectType lives on the stack (uncompared; stub receivers masked 0):
Set 0x40B6E0 / ?Set@CAIObjectType@@QAEXABV1@@Z stubbed so the native
CString copy never runs; ours' OUT-OF-LINE
?SetInstance@CAIObjectType@@QAEXH@Z is stubbed ours-only inline_ok (exe
stores m_nInstance inline at 0x59A8CE -- call-SHAPE difference, writes
match: both land index at temp+0xA, which the harness does not compare);
the CString dtors 0x7FCC1A run native as no-ops on both empty temps.
UtilAssert is NORETURN-stubbed on both sides (ours' real one aborts;
ours' cold assert arms are a fall-through chain 0x59CBAC..0x59CBFF with
no return jumps, so a returning stub would walk into int3 padding --
machine noreturn terminations are compared instead of ret/state).
Assert-firing sets (th1/th3/ptrnull/deny_self/share_self) therefore
end at the FIRST fired assert on both sides with all four reporter
args masked (line numbers/files differ across images by convention).
The entry bucket is preseed_heap so the entry+8 store of the new
pointer lands in the compared final_state (index 0x00010001 means
arrayIndex 1, so the bucket sits at arr+12 of a 24-byte plant);
blk-area plants (receiver, fake vtables, arg cells) are input-only.
18 sets: success, timeout, m1 (early BAD_INDEX, zero lock records),
badthread, negslot, nnextcap, deleted, deny, deny_self (conflict
thread 0 -- terminates at the deny assert on both sides), deny_th1
(threadNum 1 -- terminates at the entry assert on both sides), share,
share_self, share_th1, mixed (share[0]+deny[1] -- share-first exit
proves the interleaved loop order on both sides), th1 (terminates at
the threadNum assert), th3 (same, exercising the 981-shaped input),
ptrnull (terminates at the ptr assert -- no deref), nullold (Release
guard).
"""

import struct

CASE = {
    'name': 'CGameObjectArray::ChangeEntry',
    'short': 'CGameObjectArray::ChangeEntry(LONG, BYTE, CGameObject*,'
             ' DWORD) -> u8',
    'exe': 0x59A740,
    'ours': ('map',
             '?ChangeEntry@CGameObjectArray@@QAEEHEPAVCGameObject@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'ua': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'cs': 0x40B6E0,
        'cs_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'si_ours': ('map', '?SetInstance@CAIObjectType@@QAEXH@Z'),
        'sx': 0x84733C,
        'sx_ours': ('map', '?SleepEx@@YAIIH@Z'),
    },
    'returns': 'u8',
}

VT_LOCK = 0x800     # CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810   # CSingleLock::Unlock vstub
VT_DTOR = 0x880     # CGameObject scalar-deleting Release vstub
VT_GAI = 0x900      # CGameObject::GetAIType vstub (fake obj vtable)
VT_SAI = 0x920      # CGameObject::SetAIType vstub
VT_SLEEP = 0x980    # SleepEx (exe side; planted into IAT slot 0x84733C)

DEFAULT = dict(index=0x00010001, th=0, ptrnull=0, maxidx=2, nnext=8,
               oid=1, old=1, ok=1, s0=0, s1=0, s2=0, d0=0, d1=0, d2=0)


def _s(**kw):
    d = dict(DEFAULT)
    d.update(kw)
    return d


SETS = {
    'success':    _s(),
    'timeout':    _s(ok=0),
    'm1':         _s(index=-1),
    'badthread':  _s(index=0x00050001),
    'negslot':    _s(index=0x00008001),
    'nnextcap':   _s(index=3, nnext=3),
    'deleted':    _s(oid=7),
    'deny':       _s(d1=1),
    'deny_self':  _s(d0=1),
    'deny_th1':   _s(th=1, d1=1),
    'share':      _s(s2=1),
    'share_self': _s(s0=1),
    'share_th1':  _s(th=1, s1=1),
    'mixed':      _s(s0=1, d1=1),
    'th1':        _s(th=1),
    'th3':        _s(th=3),
    'ptrnull':    _s(index=-1, ptrnull=1),
    'nullold':    _s(old=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    S = side == 'orig'

    this = blk_alloc(CASE['this_size'])
    lockvt = blk_alloc(0x18)
    obj = blk_alloc(0x10)
    objvt = blk_alloc(0x80)
    icell = blk_alloc(4)
    tcell = blk_alloc(4)
    ocell = blk_alloc(4)
    tmcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('index', icell, 4, 'val'), ('threadNum', tcell, 4, 'val'),
                 ('ptr', ocell, 4, 'val'), ('timeout', tmcell, 4, 'val')])

    # entry bucket in the compared heap: the entry+8 store of the new
    # pointer (exe 0x59A89A) lands in final_state.  index 0x00010001
    # means arrayIndex 1, so the bucket lives at arr+12 of a 24-byte
    # plant (sets that exit earlier leave it inert).
    arr = m.preseed_heap(24, bytes(24), 0)
    ent = arr + 12

    # planted receiver state
    m.uc.mem_write(this + 0x00, pack('<I', lockvt))
    m.uc.mem_write(this + 0x20, pack('<I', arr))
    m.uc.mem_write(this + 0x24, pack('<h', 4))
    m.uc.mem_write(this + 0x26, pack('<h', 4))
    m.uc.mem_write(this + 0x28, pack('<h', inp['maxidx']))
    m.uc.mem_write(this + 0x2A, pack('<h', inp['nnext']))
    m.uc.mem_write(this + 0x2C, pack('<h', 0))

    # entry: share bytes +0..2, deny bytes +3..5, id +6, old ptr +8
    m.uc.mem_write(ent + 0, pack('<6B', inp['s0'], inp['s1'], inp['s2'],
                                 inp['d0'], inp['d1'], inp['d2']))
    m.uc.mem_write(ent + 6, pack('<h', inp['oid']))
    m.uc.mem_write(ent + 8, pack('<I', obj if inp['old'] else 0))

    # fake object + its vtable: Release slot 0, GetAIType +0x10,
    # SetAIType +0x54 (identical slots in both images)
    m.uc.mem_write(obj + 0x00, pack('<I', objvt))
    m.uc.mem_write(objvt + 0x00, pack('<I', STUB_PAGE + VT_DTOR))
    m.uc.mem_write(objvt + 0x10, pack('<I', STUB_PAGE + VT_GAI))
    m.uc.mem_write(objvt + 0x54, pack('<I', STUB_PAGE + VT_SAI))

    # fake CSyncObject vtable at &m_cs (this+0): exe Lock +0xC /
    # Unlock +0x14, ours +4/+8 (c59a0f0 precedent).  The exe wrappers
    # 0x7E6CBB/0x7E6CE2/0x7E6CF7 run native.
    if S:
        m.uc.mem_write(lockvt + 0x0C, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt + 0x14, pack('<I', STUB_PAGE + VT_UNLOCK))
    else:
        m.uc.mem_write(lockvt + 0x04, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt + 0x08, pack('<I', STUB_PAGE + VT_UNLOCK))

    # arg cells
    m.uc.mem_write(icell, pack('<i', inp['index']))
    m.uc.mem_write(tcell, pack('<I', inp['th']))
    m.uc.mem_write(ocell, pack('<I', 0 if inp['ptrnull'] else obj))
    m.uc.mem_write(tmcell, pack('<i', 500))

    # SleepEx: the exe calls through IAT slot 0x84733C, so the stub
    # address is planted INTO the slot; ours calls its own compat
    # ?SleepEx@@YAIIH@Z directly and is stubbed at the map address.
    if S:
        m.uc.mem_write(addrs['sx'], pack('<I', STUB_PAGE + VT_SLEEP))

    m.add_stub({'name': 'CSingleLock_Lock', 'kind': 'code',
                'addr': STUB_PAGE + VT_LOCK, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['ok']}})
    m.add_stub({'name': 'CSingleLock_Unlock', 'kind': 'code',
                'addr': STUB_PAGE + VT_UNLOCK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})
    # scalar-deleting Release of the swapped-out object: exe `push 1;
    # call [edx]` 0x59A895, ours `delete ptr` -> same vtable slot
    m.add_stub({'name': 'CGameObject::~CGameObject', 'kind': 'code',
                'addr': STUB_PAGE + VT_DTOR, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    # GetAIType: NO stack args -- returned in EAX on both sides
    # (exe 0x59A8A2; c59a0f0 precedent)
    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': STUB_PAGE + VT_GAI, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::SetAIType', 'kind': 'code',
                'addr': STUB_PAGE + VT_SAI, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    # SleepEx(1, FALSE) at 0x59a92c is stdcall on the exe side: the
    # caller does NOT clean the stack after `call [0x84733c]` (no
    # `add esp,8` before 0x59a932's lea), so the callee must pop 8 --
    # a cdecl pop-0 stub desyncs ESP by +8 and the second dtor wrapper
    # 0x59a93e faults reading [eax+0x14] through a drifted frame (seen
    # as UC_ERR_READ_UNMAPPED at eip=0x7e6d04 in deny/share only: the
    # only sets that reach SleepEx).  ours' compat ?SleepEx@@YAIIH@Z is
    # __cdecl (caller pops): per-side pop.
    m.add_stub({'name': 'SleepEx', 'kind': 'code',
                'addr': STUB_PAGE + VT_SLEEP if S else addrs['sx_ours'],
                'conv': 'cdecl', 'nargs': 2, 'pop': 8 if S else 0,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    # CAIObjectType::Set(&temp, src): stubbed so the native CString
    # member copy never runs (empty CString stays empty either way)
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['cs' if S else 'cs_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    # UtilAssert: NORETURN on both sides (ours' arms call a thunk into
    # it; a returning stub would walk ours' cold chain into int3).
    # Machine compares the two terminations, args fully masked.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua' if S else 'ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True})
    if not S:
        # ours' out-of-line SetInstance vs the exe's inline m_nInstance
        # store 0x59A8CE: call-shape difference, matching writes (both
        # land index at temp+0xA, stack -- uncompared), so inline_ok
        m.add_stub({'name': 'CAIObjectType::SetInstance', 'kind': 'code',
                    'addr': addrs['si_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True, 'default': {'ret': 0}})

    return m

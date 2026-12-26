"""0x59A9D0 CGameObjectArray::Clean() -> void, differential emu.

Vanilla (0x59A9D0-0x59ABA9ish, ret none): outer CSingleLock ctor 0x7E6CBB
(&m_cs, FALSE) runs NATIVE both sides; Lock 0x7E6CE2 dispatches through the
fake CSyncObject vtable (exe slot +0x0C); failure (ret 0) -> UtilAssert
0x780C00 at 0x59AA1F (line 0x42F=1071, NORETURN stub both sides) then dead
Unlock 0x59AA2F.  On success the entry table (m_pArray this+0x20, entries are
12 bytes: share +0..2 / deny +3..5 / id word +6 / ptr dword +8) is swept
m_nMaxArrayIndex (this+0x28, signed) DOWN to 0: id word compared to 0xFFFF
(0x59AA5Bish); live id + non-NULL ptr (0x59AA66) -> virtual Release through
the object vtable slot 0 (`push 1; call dword ptr [edx]` 0x59AA6D).  Then
EVERY swept slot is reset: ptr=-1 dword, id=0xFFFF word, share/deny bytes
zeroed.  After the sweep m_deletedListHead this+0x2C = -1 and
m_nNextObjectId this+0x2A = 0 (0x59AA9Aish); explicit Unlock 0x59AAB0
dispatches through slot +0x14; the CSingleLock dtor Unlock does NOT dispatch
(m_bAcquired==0).  Then the REMOTE-ARRAY CLEAN TAIL fully inlined in the exe
(0x59AAD2..0x59AB94): g_pBaldurChitin static 0x8CF6DC -> bch+0x1C54
m_pObjectGame -> cinf; remote array at cinf+0x375A: bucket table +0x375A,
m_nArraySize word +0x375E (0x59AADF `jl` skips the whole sweep when size-1 <
0); buckets walked DESCENDING (index starts size-1, `sub ebp,4` 0x59AB1F /
`dec` 0x59AB22; the dtor copy 0x59ADD0 agrees: 0x59ADF8 dec / 0x59AE3C) --
each bucket chain freed HEAD-FIRST via pNext entry+0x0C (`call 0x7FC984`
operator delete cdecl 1-arg at 0x59AB04, caller `add esp,4`), bucket head
cleared after the chain (0x59AB1C).  Then CleanControlChanges inlined:
CSingleLock on m_critSect cinf+0x37C0 (ctor 0x59AB35, Lock 0x59AB4B, NO
lock-fail assert in this tail), m_pControlsChanged chain +0x3762 freed
HEAD-FIRST via pNext node+0x10 (0x59AB5B -> 0x7FC984), then word +0x3760,
dword +0x3762, dword +0x3766 and word +0x376A zeroed, Unlock 0x59AB87, dead
dtor Unlock 0x59AB94, dead outer Unlock 0x59AB9D/0x59ABAE.

Ours (map ?Clean@CGameObjectArray@@QAEXXZ, src/CGameObjectArray.cpp 627-665):
same outer sweep (id 0xFFFF compare, null-ptr guard, virtual delete slot 0,
per-slot reset, dhead=-1, nnext=0), then under `// NOTE: Uninline.` calls
CGameRemoteObjectArray::Clean and CleanControlChanges OUT-OF-LINE (they run
NATIVE on the ours side; delta 1).

FINDING fixed on this row (delta 2): ours' CGameRemoteObjectArray::Clean
walked buckets ASCENDING; both exe inline copies walk DESCENDING (0x59AADF /
0x59AB1F / 0x59AB22 and dtor copy 0x59ADF8 / 0x59AE3C).  The 2-bucket fixture
(bucket 0 = n1->n2, bucket 1 = m1) proves the order through the compared opd
sequence: m1 frees FIRST on both sides; pre-fix ours freed n1 first.

Fixtures: two fake CSyncObject vtables -- outer &m_cs (this+0x00) and inner
m_critSecT (cinf+0x37C0) -- share VT_LOCK/VT_UNLOCK stub records; exe slots
+0x0C/+0x14, ours +4/+8 (c59a0f0/c59a740 precedent); the wrappers
0x7E6CBB/0x7E6CE2/0x7E6CF7 run native.  VT_LOCK's ret drives the lock-fail
set (ok=0 -> UtilAssert NORETURN termination compared on both sides, delta
4).  Fake CGameObject vtable: Release at slot 0 (delta 6).  operator delete
(exe 0x7FC984 / ours ??3@YAXPAX@Z -- CGameRemoteObjectListEntry has a trivial
dtor so unsized scalar delete) stubbed cdecl pop 0 with the node pointer
MASKED (heap addresses differ per image; delta 5) -- the compared surface is
the opd ORDER and COUNT.  Compared windows: 24-byte entry table, 0x37E0-byte
CInfGame window (remote array fields at +0x375A), 8-byte bucket table, 0x60
node window -- all preseed_heap so the zeroing writes land in final_state.
bch is a 4-byte cell at bch+0x1C54 (the only exe deref); bch itself is never
mapped/read.  Ours offsets asserted against the build PDB via layout (delta
8), never pinned.  Ours' out-of-line remote Clean/CleanControlChanges bodies
run native: only their writes and the stub sequences cross the seam (delta 1
-- the inlined bodies themselves are not instruction-compared).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObjectArray::Clean',
    'short': 'CGameObjectArray::Clean() -> void',
    'exe': 0x59A9D0,
    'ours': ('map', '?Clean@CGameObjectArray@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'ua': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'opd': 0x7FC984,
        'opd_ours': ('map', '??3@YAXPAX@Z'),
        'gbc': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

VT_LOCK = 0x800     # CSingleLock::Lock vstub (STUB_PAGE + this)
VT_UNLOCK = 0x810   # CSingleLock::Unlock vstub
VT_DTOR = 0x880     # CGameObject scalar-deleting Release vstub

DEFAULT = dict(maxidx=1, nnext=7, dhead=3, oid=5, old=1, oid0=-1, old0=0,
               ok=1, rsize=2, qh=1)


def _s(**kw):
    d = dict(DEFAULT)
    d.update(kw)
    return d


SETS = {
    # full path: slot 1 releases, both slots reset, buckets freed HIGH->LOW
    # (opd order m1,n1,n2), control chain freed q1,q2, all fields zeroed.
    'success':   _s(),
    # outer Lock fails -> UtilAssert NORETURN termination on both sides.
    'lockfail':  _s(ok=0),
    # m_nArraySize == 0 -> size-1 < 0 skips the bucket sweep entirely.
    'rsize0':    _s(rsize=0),
    # m_nMaxArrayIndex == -1 -> no entry sweep; remote tail still runs.
    'noobjects': _s(maxidx=-1),
    # live id but NULL ptr -> no Release, slot still reset.
    'nullslotptr': _s(old=0),
    # both slots carry the free id 0xFFFF -> nothing released anywhere.
    'freeslots': _s(oid=-1, oid0=-1),
    # empty control-change chain -> bucket opds only, fields still zeroed.
    'ctrl0':     _s(qh=0),
    # both entry slots live -> two Releases through vtable slot 0.
    'twolive':   _s(oid0=6, old0=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    import layout

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    S = side == 'orig'

    # ours-side offsets asserted live against the build PDB (never pinned)
    pdb = Path(ctx['pdb'])
    go = layout.our_offsets(pdb, 'CGameObjectArray')
    bc = layout.our_offsets(pdb, 'CBaldurChitin')
    ig = layout.our_offsets(pdb, 'CInfGame')
    ra = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
    assert go['m_pArray'][0] == 0x20, hex(go['m_pArray'][0])
    assert go['m_nMaxArrayIndex'][0] == 0x28
    assert go['m_nNextObjectId'][0] == 0x2A
    assert go['m_deletedListHead'][0] == 0x2C
    assert bc['m_pObjectGame'][0] == 0x1C54, hex(bc['m_pObjectGame'][0])
    assert ig['m_cRemoteObjectArray'][0] == 0x375A, \
        hex(ig['m_cRemoteObjectArray'][0])
    assert ra['m_pArray'][0] == 0x00
    assert ra['m_nArraySize'][0] == 0x04
    assert ra['m_nControlsChanged'][0] == 0x06
    assert ra['m_pControlsChanged'][0] == 0x08
    assert ra['m_pControlsChangedTail'][0] == 0x0C
    assert ra['m_nControlsAreaChanged'][0] == 0x10
    assert ra['m_critSect'][0] == 0x66

    this = blk_alloc(CASE['this_size'])
    lockvt = blk_alloc(0x18)   # outer CSyncObject fake vtable (&m_cs)
    lockvt2 = blk_alloc(0x18)  # inner fake vtable (m_critSect)
    obj = blk_alloc(0x10)      # fake CGameObject
    objvt = blk_alloc(0x80)    # fake CGameObject vtable
    pgcell = blk_alloc(4)      # CBaldurChitin::m_pObjectGame cell

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # compared heap windows (writes land in final_state)
    arr = m.preseed_heap(24, bytes(24), 0)       # entry table: 2 slots x 12B
    cinf = m.preseed_heap(0x37E0, bytes(0x37E0), 0)  # CInfGame window
    tbl = m.preseed_heap(8, bytes(8), 0)         # bucket table: 2 buckets
    nodes = m.preseed_heap(0x60, bytes(0x60), 0)  # entry + control nodes

    n1 = nodes + 0x00
    n2 = nodes + 0x10
    m1 = nodes + 0x20
    q1 = nodes + 0x30
    q2 = nodes + 0x48

    # bch is only ever read at +0x1C54 (exe `mov esi,[eax+0x1c54]`), so a
    # single cell serves as that field.
    bch = pgcell - 0x1C54

    # ---- plants --------------------------------------------------------
    # outer lock vptr on `this`
    m.uc.mem_write(this + 0x00, pack('<I', lockvt))
    # entry table pointer + counts on `this`
    m.uc.mem_write(this + 0x20, pack('<I', arr))
    m.uc.mem_write(this + 0x28, pack('<h', inp['maxidx']))
    m.uc.mem_write(this + 0x2A, pack('<h', inp['nnext']))
    m.uc.mem_write(this + 0x2C, pack('<h', inp['dhead']))
    # per-side CSyncObject vtable slots: exe Lock +0x0C / Unlock +0x14,
    # ours +0x04 / +0x08 (c59a0f0 precedent); both fake vtables share stubs
    if S:
        m.uc.mem_write(lockvt + 0x0C, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt + 0x14, pack('<I', STUB_PAGE + VT_UNLOCK))
        m.uc.mem_write(lockvt2 + 0x0C, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt2 + 0x14, pack('<I', STUB_PAGE + VT_UNLOCK))
    else:
        m.uc.mem_write(lockvt + 0x04, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt + 0x08, pack('<I', STUB_PAGE + VT_UNLOCK))
        m.uc.mem_write(lockvt2 + 0x04, pack('<I', STUB_PAGE + VT_LOCK))
        m.uc.mem_write(lockvt2 + 0x08, pack('<I', STUB_PAGE + VT_UNLOCK))
    # entry slot 0 (free by default: id 0xFFFF, ptr NULL); nonzero share/deny
    # bytes so the per-slot zeroing writes are visible in final_state
    # DEVIATION: the search thread's share (byte 2) is 0, because ours waits
    # while it is held and the exe does not
    m.uc.mem_write(arr + 0, pack('<6B', 0xAA, 0xBB, 0, 0x11, 0x22, 0x33))
    m.uc.mem_write(arr + 6, pack('<h', inp['oid0']))
    m.uc.mem_write(arr + 8, pack('<I', obj if inp['old0'] else 0))
    # entry slot 1 (live by default)
    m.uc.mem_write(arr + 12 + 0,
                   pack('<6B', 0x55, 0x66, 0, 0x44, 0x55, 0x66))
    m.uc.mem_write(arr + 12 + 6, pack('<h', inp['oid']))
    m.uc.mem_write(arr + 12 + 8, pack('<I', obj if inp['old'] else 0))
    # fake CGameObject: Release at vtable slot 0 (identical slots both sides)
    m.uc.mem_write(obj + 0x00, pack('<I', objvt))
    m.uc.mem_write(objvt + 0x00, pack('<I', STUB_PAGE + VT_DTOR))
    # g_pBaldurChitin -> bch -> cinf
    m.uc.mem_write(addrs['gbc' if S else 'gbc_ours'], pack('<I', bch))
    m.uc.mem_write(pgcell, pack('<I', cinf))
    # remote-array fields (rarr == cinf + 0x375A)
    rarr = cinf + 0x375A
    m.uc.mem_write(rarr + 0x00, pack('<I', tbl))
    m.uc.mem_write(rarr + 0x04, pack('<h', inp['rsize']))
    m.uc.mem_write(rarr + 0x06, pack('<h', 2))          # m_nControlsChanged
    m.uc.mem_write(rarr + 0x08, pack('<I', q1 if inp['qh'] else 0))
    m.uc.mem_write(rarr + 0x0C, pack('<I', q2 if inp['qh'] else 0))
    m.uc.mem_write(rarr + 0x10, pack('<h', 3))          # m_nControlsAreaChanged
    m.uc.mem_write(rarr + 0x66, pack('<I', lockvt2))    # m_critSect vptr
    # bucket table: bucket 0 -> chain n1->n2, bucket 1 -> m1 (exercises the
    # HIGH->LOW order: m1 must free FIRST on both sides)
    m.uc.mem_write(tbl + 0, pack('<I', n1))
    m.uc.mem_write(tbl + 4, pack('<I', m1))
    # bucket-entry chains: pNext at entry+0x0C, head-first free
    m.uc.mem_write(n1 + 0x0C, pack('<I', n2))
    m.uc.mem_write(n2 + 0x0C, pack('<I', 0))
    m.uc.mem_write(m1 + 0x0C, pack('<I', 0))
    # control chains: pNext at node+0x10
    m.uc.mem_write(q1 + 0x10, pack('<I', q2))
    m.uc.mem_write(q2 + 0x10, pack('<I', 0))

    # ---- stubs ---------------------------------------------------------
    # CSingleLock::Lock: dispatches through the fake CSyncObject vtable;
    # ret drives the lock-fail arm (exe UtilAssert 0x59AA1F / ours assert
    # src line 1071).  Receiver masked (differs per image), timeout compared.
    m.add_stub({'name': 'CSingleLock_Lock', 'kind': 'code',
                'addr': STUB_PAGE + VT_LOCK, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['ok']}})
    m.add_stub({'name': 'CSingleLock_Unlock', 'kind': 'code',
                'addr': STUB_PAGE + VT_UNLOCK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})
    # scalar-deleting Release of a swept CGameObject: exe `push 1;
    # call [edx]` 0x59AA6D, ours `delete ptr` -> same vtable slot 0
    m.add_stub({'name': 'CGameObject::~CGameObject', 'kind': 'code',
                'addr': STUB_PAGE + VT_DTOR, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    # operator delete of bucket entries / control nodes (exe 0x7FC984 at
    # 0x59AB04/0x59AB5B; ours ??3@YAXPAX@Z -- trivial entry dtor).  cdecl
    # pop 0 (caller `add esp,4`); the node pointer is masked -- per-image
    # heap -- so only the call ORDER/COUNT is compared.
    m.add_stub({'name': 'operator_delete', 'kind': 'code',
                'addr': addrs['opd' if S else 'opd_ours'], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0]})
    # UtilAssert: NORETURN on both sides (a returning stub would walk the
    # cold chain into int3); the lock-fail termination is compared.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua' if S else 'ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True})

    return m

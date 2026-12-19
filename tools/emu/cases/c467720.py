"""0x467720 CGameAIBase::DetectSecretDoor(CGameDoor* target) -- secret-door probe.

SHORT DetectSecretDoor(CGameDoor* target)   thiscall, one stack arg, ret 4

NULL target -> word [0x8485CA] (ACTION_ERROR -2), nothing else (0x467742).
Non-NULL: do { rc = GetDeny 0x599C70(target->id [x+0x5C], THREAD_ASYNCH
byte [0x851873] = 0, &stack temp, INFINITE) } while rc == SHARED
[0x851870] = 4 || rc == DENIED [0x851871] = 5 -- the two backward
`je 0x46775B` (0x46778C / 0x467794) are the retry loop.  rc != SUCCESS
[0x85186C] = 0 -> ACTION_ERROR WITHOUT ReleaseDeny (0x46779E).

Door flags [door+0x5C4]: bit 0x80 clear -> straight to the tail.  Set:
bit 0x100 already set -> only SetDrawPoly(400) 0x48B350 (jmp 0x467838);
bit clear -> SetDrawPoly(400), RE-READ [door+0x5C4] (0x4677D4-D8), or
0x100, store (0x4677E5, interleaved with the new), operator new 0x16
(0x7FC95B), CMessageDoorStatus ctor 0x4FD370(door, [edi+0x5C] = this
m_id, [ecx+0x5C] = target id) on the heap block, then g_pBaldurChitin
cell -> lea ecx,[eax+0x4980] -> CMessageHandler::AddMessage(msg, FALSE)
0x4F7500.  Tail 0x46783D: ReleaseDeny 0x59A010(target id, THREAD_ASYNCH,
INFINITE), returns word [0x8485C4] (ACTION_DONE -1) in AX.

OURS (src/CGameAIBase.cpp:4913): identical structure.  The chitin chain
runs real out-of-line getters with the SAME offsets as the exe:
?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ = mov eax,[ecx+0x1C54]
(ours 0x48d3e0), ?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ =
lea eax,[ecx+0x372C].  The retry codes are real static consts with the
exe's values (CGameObjectArray.cpp: SUCCESS=0 SHARED=4 DENIED=5
THREAD_ASYNCH=0).  SetDrawPoly (?SetDrawPoly@CGameDoor@@QAEXF@Z) and the
ctor (??0CMessageDoorStatus@@QAE@PAVCGameDoor@@HH@Z) run out-of-line on
both sides; GetId = mov eax,[ecx+5C]; ret on both.  /GS cookie stubbed
(c44cc70 kit).

Fixtures:
- chitin chain planted on BOTH sides at exe addresses: [0x8CF6DC] -> C
  (0x2000), C+0x1C54 -> OG (0x4480), OG+0x372C -> ARRY (dummy 0x10).
  GetDeny/ReleaseDeny are stubbed so ARRY is never deref'd; the chain
  itself must resolve identically because ours' getters really run.
- this 0x530 (m_id +0x5C), door 0x600 (id +0x5C, flags +0x5C4), MSG 0x20
  (operator-new ret, both sides), all in identical allocation order.
- GetDeny stub: per-set `rets` + lockstep `rets_writes` writing the DOOR
  pointer through slot 3 (the out-ptr); slots 0 (this) and 3 (a stack
  temp address that differs per side) masked, id / threadNum / INFINITE
  compared.
- AddMessage stub's handler this masked (known CBaldurChitin layout
  delta: exe lea +0x4980 inline, ours getter leas +0x49A4 -- see the
  task-109b report); the msg pointer and FALSE flag still compare.
- the real CMessageDoorStatus ctor runs on both sides: vptr_norm absorbs
  the vtable stamp, the scalar fields (door ptr, caller m_id, target id)
  compare.  CMessageDoorStatus has no CString lanes (0x16 bytes of
  scalars, src/CMessage.h:947-961) so no CString machinery fires.
- SetDrawPoly stubbed quiet on both sides (display family); its time
  arg 0x190 = 400 compares, so a lost call or a wrong constant surfaces
  in m.calls.
- sets cover: NULL target, non-secret door (0x80 clear, noise 0x40),
  secret-new (0x80 -> flag write + ctor + AddMessage), secret-detected
  (0x180 -> SetDrawPoly only), retry (rets [SHARED, DENIED, SUCCESS]
  through the backward-je loop), deny-timeout (rets [TIMEOUT=1] ->
  ACTION_ERROR with NO ReleaseDeny call).

No ours-side struct offsets pinned; exe image constants are exe-side
literals (allowed).
"""
import struct

CHITIN = 0x1C000000  # planted g_pBaldurChitin cell value (never deref'd)

CASE = {
    'name': 'CGameAIBase::DetectSecretDoor', 'short': 'DetectSecretDoor',
    'exe': 0x467720,
    'ours': ('map', '?DetectSecretDoor@CGameAIBase@@QAEFPAVCGameDoor@@@Z'),
    'convention': 'thiscall', 'returns': 'u16',
    'this_class': None, 'this_size': 0x600,
    'members': (), 'field_mapped': False, 'vptr_norm': True,
    'extra': {
        # exe side (iwd2.exe literals are allowed)
        'gchitin_orig': 0x8CF6DC,      # g_pBaldurChitin cell
        'getdeny_orig': 0x599C70,      # CGameObjectArray::GetDeny
        'releasedeny_orig': 0x59A010,  # CGameObjectArray::ReleaseDeny
        'setpoly_orig': 0x48B350,      # CGameDoor::SetDrawPoly(short)
        'newobj_orig': 0x7FC95B,       # operator new
        'addmsg_orig': 0x4F7500,       # CMessageHandler::AddMessage
        # ours side (map symbols)
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getdeny_ours': ('map',
                         '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releasedeny_ours': ('map',
                             '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'setpoly_ours': ('map', '?SetDrawPoly@CGameDoor@@QAEXF@Z'),
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
    },
}

W = dict(doorid=0x1234, mid=0xBEEF000, flags=0x80)
SETS = {
    # NULL target -> ACTION_ERROR before any GetDeny call
    'null': dict(W, doorid=0, null=True),
    # bit 0x80 clear (noise bit 0x40 set) -> tail only, no flag write
    'notsecret': dict(W, flags=0x40),
    # secret, not yet detected: SetDrawPoly + |=0x100 + ctor + AddMessage
    'secret-new': W,
    # already detected: SetDrawPoly only, no second flag write, no message
    'secret-detected': dict(W, flags=0x180),
    # SHARED -> DENIED -> SUCCESS through the do-while retry loop
    'retry': dict(W, deny=[4, 5, 0]),
    # TIMEOUT (1) is not SUCCESS and not retried -> ACTION_ERROR, no
    # ReleaseDeny call
    'deny-timeout': dict(W, deny=[1]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    # g_pBaldurChitin cell -- exe literal / ours map symbol (it IS deref'd)
    GCHITIN = a('gchitin')

    # blk-band blobs; allocation order identical on both sides so the
    # planted pointers are cross-side stable
    THISD = blk_alloc(0x600)   # CGameAIBase this (m_id +0x5C, flags +0x5C4)
    DOOR = blk_alloc(0x600)    # target CGameDoor (id +0x5C, flags +0x5C4)
    NULLB = blk_alloc(4)       # null set: holds the literal 0 ('val')
    CHIT = blk_alloc(0x2000)   # CBaldurChitin band (GetObjectGame +0x1C54)
    OG = blk_alloc(0x4480)     # CInfGame band (GetObjectArray +0x372C)
    ARRY = blk_alloc(0x10)     # CGameObjectArray this (stubs only)
    MSG = blk_alloc(0x20)      # operator-new ret, both sides

    # -- blobs ----------------------------------------------------------
    th = bytearray(0x600)
    pack_into('<I', th, 0x5C, inp['mid'])
    dr = bytearray(0x600)
    pack_into('<I', dr, 0x5C, inp['doorid'])
    pack_into('<I', dr, 0x5C4, inp['flags'])

    deny = inp.get('deny', [0])

    m = Machine(side, pe, addrs[side], CASE['convention'], THISD, 0x600,
                [('target', NULLB, 4, 'val') if inp.get('null') else
                 ('target', DOOR, 0x600, 'ref')])
    m.uc.mem_write(THISD, bytes(th))
    m.uc.mem_write(DOOR, bytes(dr))
    m.uc.mem_write(NULLB, pack('<I', 0))
    # chitin chain: [gchitin] -> CHIT; CHIT+0x1C54 -> OG; OG+0x372C -> ARRY
    # (same offsets both sides -- ours' getters really run, see docstring;
    # unlike c4654c0 the chain IS deref'd here, so the cell holds the blob
    # address, not a never-deref'd constant)
    m.uc.mem_write(GCHITIN, pack('<I', CHIT))
    m.uc.mem_write(CHIT + 0x1C54, pack('<I', OG))
    m.uc.mem_write(OG + 0x372C, pack('<I', ARRY))
    m.this_init = bytes(m.uc.mem_read(THISD, 0x600))

    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # CGameObjectArray::GetDeny(id, THREAD_ASYNCH, &out, INFINITE):
    # scripted rc per set; every call writes the DOOR pointer through the
    # out-ptr slot -- NOTE rets_writes slots index the STACK args (this
    # excluded), so the out-ptr is slot 2; arg_masks DO include this at 0
    stub('GetDeny', a('getdeny'), 'thiscall', 4, 16,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF, 0, 0xFFFFFFFF],
         rets=deny,
         rets_writes=[[(2, [DOOR])] for _ in deny])
    # CGameObjectArray::ReleaseDeny(id, THREAD_ASYNCH, INFINITE): quiet;
    # a call in a set that must NOT call it surfaces in m.calls
    stub('ReleaseDeny', a('releasedeny'), 'thiscall', 3, 12,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
         default={'ret': 0})
    # CGameDoor::SetDrawPoly(400): quiet display stub; time arg compares
    stub('SetDrawPoly', a('setpoly'), 'thiscall', 1, 4,
         arg_masks=[0, 0xFFFFFFFF], default={'ret': 0})
    # CMessageHandler::AddMessage(msg, FALSE): handler this masked (known
    # CBaldurChitin layout delta, see docstring)
    stub('AddMessage', a('addmsg'), 'thiscall', 2, 8,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF], default={'ret': 0})
    # operator new: only the 0x16 CMessageDoorStatus
    stub('??2', a('newobj'), 'cdecl', 1, 0, rets=[MSG])
    # NOTE: the CMessageDoorStatus ctor itself is NOT stubbed -- real on
    # both sides (0x4FD370 vs ??0CMessageDoorStatus@@QAE@...).

    if side == 'orig':
        # MSVCRT/kernel32 IAT kit for the exe's real CString code
        # (c44cc70); DoorStatus has no strings so this stays idle
        stub('ii', 0x847138, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             action='interlocked_inc')
        stub('id', 0x847140, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             action='interlocked_dec')
        stub('ls', 0x84713C, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             action='strlen')
        stub('ecs', 0x8472CC, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('lcs', 0x8472C8, 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
    else:
        stub('malloc', a('malloc'), 'cdecl', 1, 0, kind='iat',
             inline_ok=True, default={'ret': 0})
        stub('free', a('free'), 'cdecl', 1, 0, kind='iat',
             inline_ok=True, default={'ret': 0})
        stub('mcpyiat', a('mcpyiat'), 'cdecl', 3, 0, kind='iat',
             action='copy', inline_ok=True, default={'ret': 0})
        stub('msetiat', a('msetiat'), 'cdecl', 3, 0, kind='iat',
             action='fill', inline_ok=True, default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m

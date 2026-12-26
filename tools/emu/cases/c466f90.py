"""0x466F90 CGameAIBase::MoveGlobal(CGameSprite* sprite) -- move-to-area post.

SHORT MoveGlobal(CGameSprite* sprite)   thiscall, one stack arg, ret 4

NULL sprite -> word [0x8485CA] (ACTION_ERROR -2), nothing else.  Non-NULL:
sArea = m_curAction.GetString1() (exe GetString1 0x41E1B0, sret thiscall,
sret buffer = stack temp esp+0x20), sArea.MakeUpper() (0x7FD0F0), news the
0x18 message (operator new 0x7FC95B, NULL-check -> skip), INLINES the
CMessageMoveGlobal ctor on the heap block (0x467001..0x467042): vtable
0x847B40 then re-stamped 0x848CAC, msg+4 = [pSprite+0x5C] (sprite id read
inline), msg+8 = [this+0x5C] (m_id), msg+0xC CString nil-init from
[0x8C1758] then op= 0x7FCD07 from sArea, msg+0x10/+0x14 = [this+0x540]/
[this+0x544] (m_dest POINT), then g_pBaldurChitin cell -> lea
ecx,[eax+0x4980] -> CMessageHandler::AddMessage(msg, FALSE) 0x4F7500,
~CString 0x7FCC1A on sArea, return word [0x8485C4] (ACTION_DONE -1) in AX.

OURS (src/CGameAIBase.cpp MoveGlobal): same sequence, everything the exe
inlined runs out of line through thunks: GetString1 0x41F39D -> 0x477440,
MakeUpper 0x41635B -> 0x944B50 (iwd2r_compat:mfc_string -- NOT rewritten,
compat rule), operator new 0x408E6D -> 0xC11CB5 (??2@YAPAXI@Z), the real
ctor 0x40F2EF -> 0x67B740 (??0CMessageMoveGlobal@@QAE@ABVCString@@
ABVCPoint@@HH@Z), GetMessageHandler 0x401613 -> 0x499A20, AddMessage
0x421E4A -> 0x680930, ~CString 0x422534 -> 0x943CE0.  VC6 slot-reuse: ours
computes the GetString1 sret as lea eax,[ebp+8] -- the INCOMING pSprite
argument slot, saved to esi first -- so the returned CString lives in the
caller's stack frame on both sides (exe: its own esp+0x20 temp).  The ctor
body: CMessage base ctor 0x40D28D -> 0x67A2F0 (param1=[ecx+8], param2=
[ecx+4], vtable ??_7CMessage@@6B@ 0xCB24EC -- caller pushes [ebp+0x14]
sprite-id then [ebp+0x10] m_id, so msg+8 = m_id / msg+4 = sprite id, the
exe's exact inline order), vtable re-stamp ??_7CMessageMoveGlobal@@6B@
0xCB32C0, CString default ctor on msg+0xC (0x4178DC -> 0x943CB0 ->
?EmptyData@?A0x670dcc0d@@YAPADXZ 0x944480 = hardcoded 0xF0007C), op= real
(0x40B712 -> 0x943CF0: src deref [src], len [src-8], AssignCopy), dest
stores from [CPoint&] into msg+0x10/+0x14.

Fixtures:
- blk-band blobs, identical allocation order both sides: this 0x5A0
  (m_id +0x5C, m_dest +0x540/+0x544 -- BOTH sides read 0x540/0x544), sprite
  block 0x540 (m_id +0x5C), the 0x18 message block (operator-new ret both
  sides).
- null set: sprite passed as a 4-byte 'val' block holding 0 -> the machine
  pushes a literal NULL pointer arg.
- the message ids and dest coords are distinct per set so a ctor arg-order
  swap (+4 vs +8, dest x/y) cannot hide; 0x67A2F0's param order is
  independently proven against the exe's inline stores above.
- MoveGlobal returns SHORT; exe writes only AX -> the case compares 'u16'.
- sArea lane: GetString1 is STUBBED both sides but rets_writes plants the
  shared locked literal pointer LANEP into the sret slot (slot 0) on the
  call -- both sides' sArea lives on the STACK (exe temp esp+0x20, ours the
  reused [ebp+8] arg slot), so the recorded writes normalize to STACK*
  lanes and compare.  MakeUpper is STUBBED both sides: the real MakeUpper
  would CopyBeforeWrite-fork the locked literal (an allocation), a fixture
  artifact, not MoveGlobal semantics.
- LANEP = CSTR1+0x10, a SHARED scratch literal at the same address on both
  sides, headered like a locked VC6 CStringData (nRefs=-1 at -0xC, len 0 at
  -8, alloc 0 at -4, NUL at ptr).  Per-side empty pointers (exe 0x8C5CF8 vs
  ours 0xF0007C) would leak the fixture into state_diff; both sides' real
  op= 0x7FCD07 / 0x943CF0 takes the locked-literal share path and writes
  the SAME pointer into msg+0xC.
- exe nil-CString globals planted for the inlined ctor's nil-init:
  0x8C1758 <- LANEP, 0x8C175C <- LANEP-12 (image constants, exe-side
  literals allowed).
- the AddMessage stub's handler `this` is masked: known CBaldurChitin
  layout delta, not MoveGlobal semantics -- exe leas g_pBaldurChitin+0x4980
  inline while ours' getter
  ?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ compiles to
  lea eax,[ecx+0x49A4]; ret (task-109b report).  The msg pointer and FALSE
  flag still compare.
- g_pBaldurChitin cell planted CHITIN on both sides (only ever lea'd -- the
  handler band stays unmapped because AddMessage is stubbed).
- ours ctor runs REAL out-of-line (base ctor, CString default ctor, op=) --
  vptr_norm absorbs the vtable stamp sequence difference (exe inlines the
  ctor and re-stamps 0x848CAC; ours base-ctor stamps 0xCB24EC then 0xCB32C0).
  verdict shape: EQUAL(state) is the expected green -- exe init-then-copy
  double-writes msg+0xC (nil-init then op=) while ours single-writes, and
  the store orders differ.
- ours-side malloc/free/memcpy/memset import kit + secchk for the real
  ctor/op=/dtor /GS paths; exe side runs the CString IAT kit (strlen,
  interlocked pair) from c44cc70/c4654c0 in case the real op= touches the
  COW path.

No ours-side struct offsets pinned; exe image constants are exe-side
literals (allowed).
"""
import struct

CSTR1 = 0x10050000  # +0x10 shared scratch literal; malloc rets from +0x40
CHITIN = 0x1C000000  # planted g_pBaldurChitin cell value (never deref'd)

CASE = {
    'name': 'CGameAIBase::MoveGlobal', 'short': 'MoveGlobal',
    'exe': 0x466F90,
    'ours': ('map', '?MoveGlobal@CGameAIBase@@QAEFPAVCGameSprite@@@Z'),
    'convention': 'thiscall', 'returns': 'u16',
    'this_class': None, 'this_size': 0x5A0,
    'members': (), 'field_mapped': False, 'vptr_norm': True,
    'extra': {
        # exe side (iwd2.exe literals are allowed)
        'gchitin_orig': 0x8CF6DC,     # g_pBaldurChitin cell
        'addmsg_orig': 0x4F7500,      # CMessageHandler::AddMessage(msg, BOOL)
        'newobj_orig': 0x7FC95B,      # operator new
        'gs1_orig': 0x41E1B0,         # CAIAction::GetString1 (sret thiscall)
        'mku_orig': 0x7FD0F0,         # CString::MakeUpper
        # ours side (map symbols)
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'mku_ours': ('map', '?MakeUpper@CString@@QAEXXZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
    },
}

SETS = {
    # NULL sprite -> ACTION_ERROR, no news, no AddMessage
    'null-sprite': dict(mid=0x1234, sid=0x5678, dx=100, dy=200, null=True),
    # distinct m_id / sprite id / dest so the ctor arg orders
    # (+4 vs +8, x vs y) cannot hide
    'baseline': dict(mid=0x1234, sid=0x5678, dx=100, dy=200),
    # zero boundary on every compared value
    'zero-ids': dict(mid=0, sid=0, dx=0, dy=0),
    # extreme ids / negative + max dest through both ctor paths
    'extreme': dict(mid=0xFFFFFFFF, sid=0x80000001, dx=-1, dy=0x7FFFFFFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    # exe image constants (exe-side literals are allowed)
    NILDATA = 0x8C1758    # exe CString Init nil-data global
    NILGUARD = 0x8C175C   # exe GetData() nil-compare global

    # sArea lane: shared locked scratch literal, same address on both sides
    LANEP = CSTR1 + 0x10

    # blk-band blobs; allocation order identical on both sides so the
    # planted pointers are cross-side stable
    THISD = blk_alloc(0x5A0)   # CGameAIBase this
    SPRD = blk_alloc(0x540)    # sprite argument object (m_id +0x5C)
    NULLB = blk_alloc(4)       # null set: holds the literal 0 ('val')
    MSG = blk_alloc(0x18)      # operator-new ret, both sides

    # -- this blob -----------------------------------------------------
    th = bytearray(0x5A0)
    pack_into('<I', th, 0x5C, inp['mid'])
    pack_into('<i', th, 0x540, inp['dx'])   # m_dest POINT
    pack_into('<i', th, 0x544, inp['dy'])
    spr = bytearray(0x540)
    pack_into('<I', spr, 0x5C, inp['sid'])

    m = Machine(side, pe, addrs[side], CASE['convention'], THISD, 0x5A0,
                [('sprite', NULLB, 4, 'val') if inp.get('null') else
                 ('sprite', SPRD, 0x540, 'ref')])
    m.uc.mem_write(THISD, bytes(th))
    m.uc.mem_write(SPRD, bytes(spr))
    m.uc.mem_write(NULLB, pack('<I', 0))
    # shared scratch literal backing LANEP, identical bytes on both sides:
    # slot0 dword, nRefs=-1 (locked) at LANEP-0xC, len 0 at -8, alloc 0 at
    # -4, NUL char at LANEP
    m.uc.mem_write(CSTR1, pack('<IiiIB', 0, -1, 0, 0, 0))
    # g_pBaldurChitin cell: only ever read + lea'd (handler band unmapped)
    m.uc.mem_write(a('gchitin'), pack('<I', CHITIN))
    if side == 'orig':
        m.uc.mem_write(NILDATA, pack('<I', LANEP))
        m.uc.mem_write(NILGUARD, pack('<I', LANEP - 12))
    m.this_init = bytes(m.uc.mem_read(THISD, 0x5A0))

    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # CAIAction::GetString1 (sret thiscall): stubbed both sides, but the
    # rets_writes plant LANEP into the sret slot so both sides' sArea is a
    # valid locked literal; the sret slot is stack on both sides -> the
    # recorded writes normalize to STACK*.  arg_masks [None, 0]: the
    # receiver (&m_curAction = this+0x476) compares, the sret pointer
    # (per-side stack address) is masked.
    stub('GetString1', a('gs1'), 'thiscall', 1, 4,
         arg_masks=[None, 0], rets_writes=[[(0, [LANEP])]],
         default={'ret': 0})
    # CString::MakeUpper: stubbed both sides (the real MakeUpper would
    # CopyBeforeWrite-fork the locked literal -- a fixture artifact)
    stub('MakeUpper', a('mku'), 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0})
    # CMessageHandler::AddMessage(msg, FALSE): stubbed both sides; the
    # handler this is masked (known CBaldurChitin layout delta: exe lea
    # +0x4980 inline, ours getter leas +0x49A4 -- see the docstring)
    stub('AddMessage', a('addmsg'), 'thiscall', 2, 8,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF], default={'ret': 0})
    # operator new: only the 0x18 message (sArea lives on the stack)
    stub('??2', a('newobj'), 'cdecl', 1, 0, rets=[MSG])

    if side == 'orig':
        # MSVCRT/kernel32 IAT kit for the exe's real op= / ~CString code
        # (c44cc70): strlen for the "" assign, interlocked pair for the COW
        # share path if a lane ever grows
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
        malloc_rets = [CSTR1 + 0x40 * (i + 1) for i in range(12)]
        stub('malloc', a('malloc'), 'cdecl', 1, 0, kind='iat',
             rets=malloc_rets, inline_ok=True)
        stub('free', a('free'), 'cdecl', 1, 0, kind='iat',
             inline_ok=True, default={'ret': 0})
        stub('mcpyiat', a('mcpyiat'), 'cdecl', 3, 0, kind='iat',
             action='copy', inline_ok=True, default={'ret': 0})
        stub('msetiat', a('msetiat'), 'cdecl', 3, 0, kind='iat',
             action='fill', inline_ok=True, default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m

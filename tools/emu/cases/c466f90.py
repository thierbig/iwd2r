"""0x466F90 CGameAIBase::MoveGlobal(CGameSprite* sprite) -- move-to-area post.

SHORT MoveGlobal(CGameSprite* sprite)   thiscall, one stack arg, ret 4

NULL sprite -> word [0x8485CA] (ACTION_ERROR -2), nothing else.  Non-NULL:
sArea = m_curAction.GetString1() (exe GetString1 0x41E1B0, sret thiscall,
sret buffer = stack temp esp+0x20), sArea.MakeUpper() (0x7FD0F0), news the
0x18 message (operator new 0x7FC95B called at 0x466FED; a NULL result jumps
to 0x467047, skips the ctor and hands the NULL on to AddMessage), INLINES the
CMessageMoveGlobal ctor on the heap block (0x467001..0x467042): vtable
0x847B40 then re-stamped 0x848CAC, msg+4 = [pSprite+0x5C] (sprite id read
inline), msg+8 = [this+0x5C] (m_id), msg+0xC CString nil-init from
[0x8C1758] then op= 0x7FCD07 from sArea, msg+0x10/+0x14 = [this+0x540]/
[this+0x544] (m_dest POINT), then g_pBaldurChitin cell -> lea
ecx,[eax+0x4980] -> CMessageHandler::AddMessage(msg, FALSE) 0x4F7500,
~CString 0x7FCC1A on sArea, return word [0x8485C4] (ACTION_DONE -1) in AX.

OURS (src/CGameAIBase.cpp MoveGlobal, addresses of the 2026-12-29 build):
same sequence, everything the exe inlined runs out of line through thunks:
GetString1 0x50E370 -> 0x4A1CD0, MakeUpper 0x50E37F -> 0x9B6E00
(iwd2r_compat:mfc_string -- NOT rewritten, compat rule), operator new
0x50E386 -> 0xC83F65 (??2@YAPAXI@Z) with test/je 0x50E399 for the NULL,
CGameObject::GetId 0x50E39D -> 0x5CD6F0 (reads sprite+0x5C), the real ctor
0x50E3B3 -> 0x6A5DF0 (??0CMessageMoveGlobal@@QAE@ABVCString@@ABVCPoint@@
HH@Z), GetMessageHandler 0x50E3C8 -> 0x4C4370, AddMessage 0x50E3D2 ->
0x6AAFE0, ~CString 0x50E3DA -> 0x9B5F90.  VC6 slot-reuse: ours computes
the GetString1 sret as lea eax,[ebp+8] -- the INCOMING pSprite argument
slot, saved to edi first -- so the returned CString lives in the caller's
stack frame on both sides (exe: its own esp+0x20 temp).  The ctor body:
CMessage base ctor 0x6A5E20 -> 0x6A49A0 (param1=[ecx+8], param2=[ecx+4],
vtable ??_7CMessage@@6B@ 0xD2DB9C -- caller pushes the GetId result then
m_id, so msg+8 = m_id / msg+4 = sprite id, the exe's exact inline order),
vtable re-stamp ??_7CMessageMoveGlobal@@6B@ 0xD2E970, CString default ctor
0x6A5E35 -> 0x9B5F60 on msg+0xC, op= real 0x6A5E52 -> 0x9B5FA0 (src deref
[src], len [src-8], Assign), dest stores from [CPoint&] into msg+0x10/+0x14
(y then x).

Fixtures (task 260: the message block used to be a blk-band blob, which the
verdict never replays, so the ids, the dest and the string were NOT compared
-- the old "cannot hide" claim was false while the note said so):

- blk-band blobs, identical allocation order both sides: this 0x5A0
  (m_id +0x5C, m_dest +0x540/+0x544 -- BOTH sides read 0x540/0x544), sprite
  block 0x540 (m_id +0x5C).
- THE MESSAGE IS COMPARED: the operator-new return is a preseed_heap block
  (0x18 zero bytes), so msg+4 (sprite id), msg+8 (m_id) and msg+0x10/+0x14
  (m_dest) land in the final state.  The vtable stamps and the CString
  pointer are own-image values -> vptr_norm zaps them.  The ids and dest
  are distinct per set: a ctor arg-order swap (+4 vs +8, x vs y) DIFFs.
- null set: sprite passed as a 4-byte 'val' block holding 0 -> the machine
  pushes a literal NULL pointer arg.
- new-null set: operator new hands back NULL on both sides -> 0x467047,
  AddMessage(NULL, FALSE), the message block stays zero (block 12 of 12).
- MakeUpper runs REAL on both sides (exe 0x7FD0F0 = CopyBeforeWrite 0x7FCBC3
  -- no fork for a locked source, nRefs -1 -- + CRT strupr 0x7EB13E on the
  CRT's own tables; ours 0x9B6E00, per character through g_case).  MakeUpper
  has no case of its own; this is the only place its result is compared.
  Two tables the emulator never gets: ours' g_case is a constexpr table
  built by a static constructor the emulator never runs -- the case plants
  it exactly as compat/mfc_string.cpp's Windows1252() builds it.  The exe's
  game start runs setSBUpLow 0x7EC098, which ORs 0x10 into the flag byte
  0xA1AD61[c] of an upper-case c and 0x20 of a lower-case one and fills the
  map 0xA1AC60[c] with the other case, 0 for the rest (0x7EC186..0x7EC1C8;
  its ASCII arm 0x7EC1D1..0x7EC218 does the same without Windows).  With
  the bare image the flags carry no lower-case mark and strupr changes
  NOTHING -- run so before this plant: orig "aR0129" vs ours "AR0129",
  DIFF.  The case plants those bytes for ASCII on the exe side; at or above
  0x80 the image bytes are left alone (there the real game has Windows'
  values for the user's ANSI code page) -- NOT TESTED: a non-ASCII area
  name.  The exe's CRT locale lock/unlock pair around strupr (_lock
  0x7EDDDD / _unlock 0x7EDE3E, cdecl, caller pops) is an inline_ok no-op.
- sArea lane: GetString1 is STUBBED both sides but rets_writes plants a
  shared locked literal pointer LANEP into the sret slot (slot 0) on the
  call -- both sides' sArea lives on the STACK (exe temp esp+0x20, ours the
  reused [ebp+8] arg slot), so the recorded writes normalize to STACK*
  lanes and compare.  GetString1's own body (which action string it is) is
  NOT tested here (it has its own case, c41e1b0).
- LANEP = CSTR1+0x10, a SHARED scratch literal at the same address on both
  sides, headered like a locked VC6 CStringData (nRefs=-1 at -0xC, len at
  -8, alloc at -4).
- text-short set: a locked six-character area name "aR0129" (upper-cased to
  "AR0129" before the copy).  Both sides' real op= copies it: the exe's
  AssignCopy 0x7FCCDA -> AllocBuffer 0x7FCA87 -> the MFC fixed-size
  allocator (a 0x40 node; its raw allocator call 0x7E729C is an inline_ok
  stub returning a blk-band blob) -> memcpy; ours' op= 0x9B5FA0 -> Assign ->
  NewBuffer -> malloc (stubbed to the same blob) -> memcpy.  msg+0xC
  (blob+12) compares as a pointer; the characters are compared by the
  AddMessage record below.  NOT compared: the CString header of that copy
  -- the exe stamps nAllocLength 0x40 (fixed node) where ours' exact-size
  buffer stamps 6.  That is the compat CString's allocation policy (a
  deliberate difference, compat rule), no player-visible effect.
- text-long set: the same with 513 characters.  Above 0x200 the exe's
  AllocBuffer leaves its fixed-size ladder and calls operator new
  (0x7FCAE7, nLen+13): an exact-size buffer with the header {1, nLen, nLen}
  like ours'.  Here the whole allocation is a preseed_heap block: header,
  characters and NUL compare byte for byte.  The exe allocates it through
  operator new 0x7FC95B, ours' NewBuffer through malloc: the malloc stub is
  recorded under the exe callee's name ('??2', not inline_ok in this set)
  so the two allocations line up -- size and pointer compared.  Allocation
  spelling only (compat rule), not a behaviour difference.
- AddMessage is STUBBED, but its stub records the consumer's view of what
  it is handed: msg+4, msg+8, msg+0x10, msg+0x14 and the NUL-terminated
  area name at [msg+0xC] -- a second lane on the message content.  The
  handler `this` is not recorded: known CBaldurChitin layout delta -- exe
  leas g_pBaldurChitin+0x4980 inline while ours' getter
  ?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ compiles to
  lea eax,[ecx+0x49A4]; ret (task-109b report).  The FALSE flag compares.
  AddMessage's body (the message queue) is NOT tested.
- NOT COMPARED, by design: a source string with nRefs >= 0 (what a real
  GetString1 hands back).  The exe's op= takes the share path (the literal
  pointer goes into msg+0xC, InterlockedIncrement on 0x847138); ours' compat
  CString always copies (compat/mfc_string.cpp operator=), so msg+0xC
  differs by pointer while the characters are equal.  No set for it.
- exe nil-CString globals stay at the image statics (0x8C1758 -> data
  0x8C176C, 0x8C175C -> header 0x8C1760): the inlined ctor's nil-init and
  ours' default ctor (EmptyData) both write an own-image pointer into
  msg+0xC.  The exe's FreeData 0x7FCB09 (the CRT free of the fixture
  literal at the end, ~CString 0x7FCC1A: nRefs -1 -> -2 -> free, which
  walks CRT heap structures that are not mapped) is an inline_ok no-op --
  the same no-op ours' free import already is.
- g_pBaldurChitin cell planted CHITIN on both sides (only ever lea'd -- the
  handler band stays unmapped because AddMessage is stubbed).
- ours ctor runs REAL out-of-line (base ctor, CString default ctor, op=) --
  vptr_norm absorbs the vtable stamp sequence difference (exe inlines the
  ctor and re-stamps 0x848CAC; ours base-ctor stamps 0xD2DB9C then 0xD2E970).
  verdict shape: EQUAL(state) is the expected green -- exe init-then-copy
  double-writes msg+0xC (nil-init then op=) while ours single-writes, and
  the store orders differ.
- MoveGlobal returns SHORT; exe writes only AX -> the case compares 'u16'.
- ours-side malloc/free/memcpy/memset import kit + secchk for the real
  ctor/op=/dtor /GS paths; exe side runs the CString IAT kit (strlen,
  interlocked pair) for the real op= / ~CString code.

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
        # ours side (map symbols)
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        # compat/mfc_string.cpp: the case tables, {unsigned char upper[256];
        # unsigned char lower[256];}, a constexpr built by a static ctor
        'gcase_ours': ('map', '?g_case@?A0x5615fb7a@@3UCaseTables@1@A'),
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
    # distinct m_id / sprite id / dest: the message block is compared
    'baseline': dict(mid=0x1234, sid=0x5678, dx=100, dy=200),
    # zero boundary on every compared value
    'zero-ids': dict(mid=0, sid=0, dx=0, dy=0),
    # extreme ids / negative + max dest through the inline ctor
    'extreme': dict(mid=0xFFFFFFFF, sid=0x80000001, dx=-1, dy=0x7FFFFFFF),
    # operator new fails: the NULL goes to AddMessage, the block stays zero
    'new-null': dict(mid=0x1234, sid=0x5678, dx=100, dy=200, newnull=1),
    # a six-character area name, lower case in the action: upper-cased by
    # the real MakeUpper, then copied -- the copy is read back at AddMessage
    'text-short': dict(mid=7, sid=9, dx=3, dy=4, text=b'aR0129'),
    # 513 characters: exact-size buffers on both sides, compared as a block
    'text-long': dict(mid=7, sid=9, dx=3, dy=4, text=b'ar' * 256 + b'9'),
}

# above this length the exe's CString::AllocBuffer (0x7FCA87) leaves its
# fixed-size node ladder (0x40/0x80/0x100/0x200) for operator new
LADDER_TOP = 0x200


def _case_tables():
    """g_case exactly as compat/mfc_string.cpp's Windows1252() builds it."""
    up = bytearray(range(256))
    lo = bytearray(range(256))
    for u, l in ([(n, n + 0x20) for n in range(0x41, 0x5B)] +
                 [(n, n + 0x20) for n in range(0xC0, 0xDF) if n != 0xD7] +
                 [(0x8A, 0x9A), (0x8C, 0x9C), (0x8E, 0x9E), (0x9F, 0xFF)]):
        up[l] = u
        lo[u] = l
    return bytes(up + lo)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    # sArea lane: shared locked scratch literal, same address on both sides
    LANEP = CSTR1 + 0x10
    t = inp.get('text')                      # the locked area name, or None
    big = bool(t) and len(t) > LADDER_TOP

    # blk-band blobs; allocation order identical on both sides so the
    # planted pointers are cross-side stable
    THISD = blk_alloc(0x5A0)   # CGameAIBase this
    SPRD = blk_alloc(0x540)    # sprite argument object (m_id +0x5C)
    NULLB = blk_alloc(4)       # null set: holds the literal 0 ('val')
    TXTB = blk_alloc(0x40) if t and not big else None   # short-string copy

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
    # slot0 dword, nRefs=-1 (locked) at LANEP-0xC, len at -8, alloc at -4
    if t:
        m.uc.mem_write(CSTR1, pack('<IiiI', 0, -1, len(t), len(t))
                       + t + b'\0' * 0x40)
    else:
        m.uc.mem_write(CSTR1, pack('<IiiIB', 0, -1, 0, 0, 0))
    # g_pBaldurChitin cell: only ever read + lea'd (handler band unmapped)
    m.uc.mem_write(a('gchitin'), pack('<I', CHITIN))
    # COMPARED blocks: the message (operator-new ret) and, for a long text
    # set, the string copy (exe: second operator-new ret; ours: malloc ret 1)
    MSG = m.preseed_heap(0x18, b'\x00' * 0x18, 0)
    STRB = (m.preseed_heap(12 + len(t) + 1, b'\0' * (12 + len(t) + 1), 0)
            if big else None)
    if side == 'ours':
        # the compat case tables (built by a static ctor the emulator
        # never runs)
        m.uc.mem_write(a('gcase'), _case_tables())
    else:
        # the CRT case tables the exe's game start leaves behind: its
        # setSBUpLow (0x7EC098) ORs 0x10 into 0xA1AD61[c] for an upper-case
        # c and 0x20 for a lower-case one, and fills 0xA1AC60[c] with the
        # other case, 0 for the rest (0x7EC186..0x7EC1C8; the ASCII arm
        # 0x7EC1D1..0x7EC218 does the same without Windows).  The image
        # alone has none of it: strupr (0x7EB13E) then changes nothing.
        # ASCII only; at or above 0x80 the image bytes are left alone.
        fl = bytearray(m.uc.mem_read(0xA1AD61, 256))
        mp = bytearray(m.uc.mem_read(0xA1AC60, 256))
        for c in range(0x80):
            mp[c] = 0
        for c in range(0x41, 0x5B):
            fl[c] |= 0x10
            mp[c] = c + 0x20
        for c in range(0x61, 0x7B):
            fl[c] |= 0x20
            mp[c] = c - 0x20
        m.uc.mem_write(0xA1AD61, bytes(fl))
        m.uc.mem_write(0xA1AC60, bytes(mp))
    m.this_init = bytes(m.uc.mem_read(THISD, 0x5A0))

    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def addmsg(machine, raw):
        # CMessageHandler::AddMessage(msg, flag): the handler is a stub, so
        # record what it is handed -- msg+4, msg+8, msg+0x10, msg+0x14 and
        # the NUL-terminated area name at [msg+0xC].  The handler this
        # (raw[0]) is not recorded: known CBaldurChitin layout delta.
        msg, flag = raw[1], raw[2]
        if not msg:
            return 0, [0, 0, flag & 0xFFFFFFFF]
        rd = machine.uc.mem_read
        u32 = lambda o: struct.unpack('<I', rd(msg + o, 4))[0]
        text = b''
        p = u32(0xC)
        while p and len(text) < 0x400:
            c = rd(p + len(text), 1)[0]
            if not c:
                break
            text += bytes([c])
        return 0, [u32(4), u32(8), u32(0x10), u32(0x14), text]

    # CAIAction::GetString1 (sret thiscall): stubbed both sides, but the
    # rets_writes plant LANEP into the sret slot so both sides' sArea is a
    # valid locked literal; the sret slot is stack on both sides -> the
    # recorded writes normalize to STACK*.  arg_masks [None, 0]: the
    # receiver (&m_curAction = this+0x476) compares, the sret pointer
    # (per-side stack address) is masked.
    stub('GetString1', a('gs1'), 'thiscall', 1, 4,
         arg_masks=[None, 0], rets_writes=[[(0, [LANEP])]],
         default={'ret': 0})
    # CMessageHandler::AddMessage(msg, FALSE): stubbed both sides, records
    # what it is handed (see addmsg above)
    stub('AddMessage', a('addmsg'), 'thiscall', 2, 8, action=addmsg)
    # operator new: only the 0x18 message (sArea lives on the stack), then
    # for a long text set the exact-size string copy (nLen + header 12 + NUL)
    nr = [0 if inp.get('newnull') else MSG] + ([STRB] if big else [])
    stub('??2', a('newobj'), 'cdecl', 1, 0, rets=nr)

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
        # CString::FreeData (ecx = CStringData*): the CRT free of the
        # fixture literal -- a no-op, like ours' free import
        stub('FreeData', 0x7FCB09, 'thiscall', 0, 0, inline_ok=True)
        # the CRT locale lock/unlock pair around strupr (0x7EB13E) in the
        # real CString::MakeUpper
        stub('_lock', 0x7EDDDD, 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})
        stub('_unlock', 0x7EDE3E, 'cdecl', 1, 0, inline_ok=True,
               default={'ret': 0})
        if TXTB is not None:
            # the MFC fixed-size allocator under CString::AllocBuffer's
            # node ladder (ecx = the 0x40 allocator object): its node is
            # the blk-band blob, the same one ours' malloc returns
            stub('CfxAlloc', 0x7E729C, 'thiscall', 0, 0, inline_ok=True,
                 rets=[TXTB])
    else:
        malloc_rets = (([STRB] if big else [TXTB] if TXTB is not None else [])
                       + [CSTR1 + 0x40 * (i + 1) for i in range(12)])
        # A long text: the exe's AllocBuffer asks operator new for the
        # buffer (0x7FCAE7 -> 0x7FC95B), ours' NewBuffer asks malloc --
        # the buffer allocation is then recorded under the exe callee's
        # name so the two allocations line up (size and pointer compared).
        # A short text: the exe's fixed-size node and ours' buffer are
        # both inline_ok (blk-band, see the note).
        stub('??2' if big else 'malloc', a('malloc'), 'cdecl', 1, 0,
             kind='iat', rets=malloc_rets, inline_ok=not big)
        stub('free', a('free'), 'cdecl', 1, 0, kind='iat',
             inline_ok=True, default={'ret': 0})
        stub('mcpyiat', a('mcpyiat'), 'cdecl', 3, 0, kind='iat',
             action='copy', inline_ok=True, default={'ret': 0})
        stub('msetiat', a('msetiat'), 'cdecl', 3, 0, kind='iat',
             action='fill', inline_ok=True, default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m

"""0x45FF40 CGameAIBase::SendTrigger(CGameAIBase* sprite) -- SENDTRIGGER post.

SHORT SendTrigger(CGameAIBase* sprite)   thiscall, one stack arg, ret 4

Clone of c4654c0 (GiveOrder): byte-for-byte the same shape, only the
trigger-type word differs -- exe SendTrigger reads word [0x847DE0] = 0x24
(SENDTRIGGER, 36) where GiveOrder reads [0x847DA4] = 0x06 (RECEIVEDORDER).
Each side reads the word from its own image, so no fixture change; ours'
port is src/CGameAIBase.cpp:3474 with its own constant.

NULL sprite -> word [0x8485CA] (ACTION_ERROR -2), nothing else.  Non-NULL:
builds CAITrigger(SENDTRIGGER=word [0x847DE0], m_typeAI, m_curAction.
m_specificID) in a stack temp via ctor 0x420D10 (11-default CAIObjectType
ctor 0x40AE80 on the type member, nil-plant CString init on its two tail
CStrings via [0x8C1758] + 0x7FCD57, zeros +0x42/46/4A, Set 0x40B6E0 from
m_typeAI), news 0x62 bytes (operator new 0x7FC95B), inlines the
CMessageSetTrigger construction on the heap block: CMessage vtable +
m_id/sprite->m_id (exe reads [x+0x5C] inline), CAITrigger(WORD,DWORD)
ctor 0x420DC0 on msg+0xC, then memberwise copies from the stack temp
(word, dword, Set, three raw dwords, two CString op= 0x7FCD07), vtable
re-stamped, then g_pBaldurChitin cell -> lea ecx,[edx+0x4980] ->
CMessageHandler::AddMessage(msg, FALSE) 0x4F7500, and returns word
[0x8485C4] (ACTION_DONE -1) in AX.

OURS (src/CGameAIBase.cpp SendTrigger): same sequence with the ctors out
of line (??0CAITrigger@@QAE@FABVCAIObjectType@@H@Z, ??0CMessageSetTrigger@@
QAE@ABVCAITrigger@@HH@Z) and CGameObject::GetId 0x595A70
(mov eax,[ecx+5C]; ret) + CBaldurChitin::GetMessageHandler running real
out-of-line getters; the stack temp trigger dtor runs real; /GS cookie
check stubbed (c44cc70 kit).

Fixtures:
- blk-band blobs, identical allocation order both sides: this 0x530
  (m_typeAI at +0x20 with its CString name lane first, m_id +0x5C,
  m_curAction.m_specificID +0x52C), sprite block 0x540 (m_id +0x5C),
  the 0x62 message block (operator-new ret both sides).
- null set: sprite passed as a 4-byte 'val' block holding 0 -> the
  machine pushes a literal NULL pointer arg.
- the message ids are pushed as full dwords and distinct per set so a
  CMessage ctor arg-order swap cannot hide.
- SendTrigger returns SHORT; exe writes only AX (upper EAX stale) -> the
  case compares 'u16'.
- the AddMessage stub's handler `this` is masked: it is a known
  CBaldurChitin layout delta, not SendTrigger semantics -- exe SendTrigger
  leas g_pBaldurChitin+0x4980 inline while ours' getter
  ?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ
  compiles to lea eax,[ecx+0x49A4]; ret (recorded in the task-109b
  report).  The msg pointer and FALSE flag still compare.
- g_pBaldurChitin cell planted CHITIN on both sides (only ever lea'd --
  the handler band itself stays unmapped because AddMessage is stubbed).
- m_typeAI's name lane plants a SHARED scratch literal (CSTR1+0x10,
  headered VC6 CStringData: nRefs=-1 at -0xC, len 0 at -8, alloc 0 at -4,
  NUL at ptr) at the SAME address on both sides.  A NULL lane is an
  impossible exe state -- op= 0x7FCD07 derefs [src-0xC] with no nil check
  -- and per-side empty pointers (exe 0x8C5CF8 vs ours g_empty+12) would
  leak the fixture into state_diff, whose replay starts from each side's
  own init snapshot.  Both sides take their share/locked-literal path and
  write the same pointer value into the message's type lane.
- COW waiver (c44cc70): all strings stay EMPTY so no allocation fires;
  the exe's nil-CString globals 0x8C1758/0x8C175C are planted with the
  image's own "" literal (0x8C5CF8 / literal-12) for the stack temp
  ctor's own two tail CString inits (stack writes, filtered).
- verdict shape: EQUAL(state) is the expected green -- the exe builds the
  trigger in a stack temp and memberwise-copies (init-then-copy
  double-writes) while ours constructs out of line (single writes), so
  the write sequences differ while final state, calls and ret match.
- 'typed' set plants the 14 scalar dwords of m_typeAI after the name
  lane (+0x24..+0x58) with distinct benign values so the Set copy into
  the message's type member is compared field-by-field (a CAIObjectType
  layout drift would surface in the msg trigger bytes).
- ours malloc/free/memcpy/memset import kit present for the /GS cookie
  path and silent compat copies; every string lane empty -> no
  allocation fires (c44cc70 kit).
- exe side runs the CString IAT kit (strlen for the "" assign,
  interlocked pair for the COW share path) from c44cc70/c584880.

No ours-side struct offsets pinned; exe image constants are exe-side
literals (allowed).
"""
import struct

CSTR1 = 0x10050000  # +0x10 shared scratch literal; malloc rets from +0x40
CHITIN = 0x1C000000  # planted g_pBaldurChitin cell value (never deref'd)

CASE = {
    'name': 'CGameAIBase::SendTrigger', 'short': 'SendTrigger',
    'exe': 0x45FF40,
    'ours': ('map', '?SendTrigger@CGameAIBase@@QAEFPAV1@@Z'),
    'convention': 'thiscall', 'returns': 'u16',
    'this_class': None, 'this_size': 0x530,
    'members': (), 'field_mapped': False, 'vptr_norm': True,
    'extra': {
        # exe side (iwd2.exe literals are allowed)
        'gchitin_orig': 0x8CF6DC,     # g_pBaldurChitin cell
        'addmsg_orig': 0x4F7500,      # CMessageHandler::AddMessage(msg, BOOL)
        'newobj_orig': 0x7FC95B,      # operator new
        # ours side (map symbols)
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
        'gempty_ours': ('map',
                        '?g_empty@?A0x2ad95fdc@@3UEmptyStringStorage@1@A'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
    },
}

W = dict(mid=0x1234, sid=0x5678, spec=0x9ABCDEF0)
SETS = {
    # NULL sprite -> ACTION_ERROR, no news, no AddMessage
    'null-sprite': dict(W, null=True),
    # distinct m_id / sprite id / specificID so the CMessage ctor
    # arg order (+4 vs +8) and the trigger fields cannot hide
    'baseline': W,
    # m_typeAI scalars planted -> the Set copy into the message's
    # type member compares field-by-field
    'typed': dict(W, typed=True),
    # extreme ids: full-dword push path through both ctors
    'extreme-ids': dict(mid=0xFFFFFFFF, sid=0x0000FFFF, spec=0x7FFFFFFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    # exe image constants (exe-side literals are allowed)
    EMPTYLIT = 0x8C5CF8   # "" literal the CAITrigger ctors push
    NILDATA = 0x8C1758    # exe CString Init nil-data global
    NILGUARD = 0x8C175C   # exe GetData() nil-compare global

    # m_typeAI's name lane: a SHARED scratch literal, same address on both
    # sides, headered like a locked VC6 CStringData (nRefs=-1 at -0xC, len 0
    # at -8, alloc 0 at -4, NUL at ptr).  A NULL lane is an impossible exe
    # state -- op= 0x7FCD07 derefs [src-0xC] with no nil check (real ctors
    # always plant the 0x8C5CF8 literal) -- and per-side literal pointers
    # (0x8C5CF8 vs g_empty+12) would leak the fixture into state_diff, whose
    # replay starts from each side's own init snapshot.  Both sides take
    # their share/locked-literal path and write the SAME pointer value.
    LANEP = CSTR1 + 0x10   # inside the malloc-ret band's unused slot 0

    # blk-band blobs; allocation order identical on both sides so the
    # planted pointers are cross-side stable
    THISD = blk_alloc(0x530)   # CGameAIBase this
    SPRD = blk_alloc(0x540)    # sprite argument object (m_id +0x5C)
    NULLB = blk_alloc(4)       # null set: holds the literal 0 ('val')
    MSG = blk_alloc(0x62)      # operator-new ret, both sides

    # -- this blob -----------------------------------------------------
    th = bytearray(0x530)
    pack_into('<I', th, 0x20, LANEP)    # m_typeAI name lane (shared literal)
    if inp.get('typed'):
        for off in range(0x24, 0x5C, 4):    # 14 scalar dwords of m_typeAI
            pack_into('<I', th, off, (off - 0x20) // 4 + 1)
    pack_into('<I', th, 0x5C, inp['mid'])
    pack_into('<I', th, 0x52C, inp['spec'])
    spr = bytearray(0x540)
    pack_into('<I', spr, 0x5C, inp['sid'])

    m = Machine(side, pe, addrs[side], CASE['convention'], THISD, 0x530,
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
        m.uc.mem_write(NILDATA, pack('<I', EMPTYLIT))
        m.uc.mem_write(NILGUARD, pack('<I', EMPTYLIT - 12))
    m.this_init = bytes(m.uc.mem_read(THISD, 0x530))

    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # CMessageHandler::AddMessage(msg, FALSE): stubbed both sides; the
    # handler this is masked (known CBaldurChitin layout delta: exe lea
    # +0x4980 inline, ours getter leas +0x49A4 -- see the docstring)
    stub('AddMessage', a('addmsg'), 'thiscall', 2, 8,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF], default={'ret': 0})
    # operator new: only the 0x62 message (the stack temp is on the stack)
    stub('??2', a('newobj'), 'cdecl', 1, 0, rets=[MSG])

    if side == 'orig':
        # MSVCRT/kernel32 IAT kit for the exe's real CString code
        # (c44cc70): strlen serves the "" literal assign, the interlocked
        # pair stays for the COW share path if a lane ever grows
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

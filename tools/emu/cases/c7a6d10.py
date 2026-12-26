"""Emu case 0x7A6D10 CNetwork::KickPlayer.

exe: BOOLEAN KickPlayer(PLAYER_ID dpID, BOOLEAN bAIResponsible), thiscall
(vanilla iwd2.exe listing addresses throughout).

Flow:
- prologue inlines two CString default-ctors: 0x7a6d26 `mov eax,[0x8c1758]`
  -> 0x7a6d33 `mov [esp+0x10],eax` (sKickedPlayerName) and again at
  0x7a6dd2/0x7a6dd7 for sText (declared inside the announce block).
  0x8c1758 is a pointer SLOT; its value 0x8c176c is the empty string's
  data byte; the CStringData header sits at 0x8c1760 -- nRefs=-1 at
  0x8c1760, nDataLength at 0x8c1764, nAllocLength at 0x8c1768, terminator
  0x8c176c (byte-verified: ff ff ff ff | 0 | 0 | 0).
- 0x7a6d31 `xor bl,bl` zero-fills the v1/v2 flag register (both source
  flags live in one `bl`; task-112 fixes initialized ours' separate v1
  and v2 locals to match).
- loop1 (0x7a6d3f-0x7a6d6f, ebp=6, edi=this+0x736): compares
  m_pPlayerID[n] (edi+0x18) and field_772[n] (edi+0x3c) as full dwords
  against the dpID spill [esp+0x24]; on a m_pPlayerID match calls
  CString::operator= 0x7fcd07 (0x7a6d5a) copying m_psPlayerName[n]; on a
  field_772 match sets bl=1 (0x7a6d68).
- 0x7a6d78 call RemovePlayerFromList 0x7a6ea0; FALSE -> 0x7a6d7f
  `jne 0x7a6dbe` `xor bl,bl` (v2=0).  TRUE: v1 set -> 0x7a6d85 `mov bl,al`
  (al=1, v2=1); else slot search 0x7a6d8f-0x7a6dbc over field_772 (index
  byte-clamped `and eax,0xff` @0x7a6d95; empty slot @0x7a6da1 -> store arm
  0x7a6e83 `mov dword [esi+ecx*4+0x772],edx` falling through to 0x7a6e94
  `mov bl,1`; the `==dpID -> je 0x7a6e94` branch at 0x7a6da9 is DEAD --
  loop1 already compared every field_772[i] full-dword against the same
  spill and RM can only clear slots, never mint dpID into one; exhaust
  `cmp dl,6 / jb` -> 0x7a6dbe v2=0).
- announce gate 0x7a6dca `cmp bl,al / jne 0x7a6e5b`: inlines the sText
  ctor, Format 0x7faee8 (0x7a6df6; variadic member, caller cleans
  `add esp,0x10`; args this=&sText, fmt 0x8ba930 " %s: %s",
  sKicked.m_pchData [esp+0x10], m_sLeftGame.m_pchData [esi+0x6f4] --
  NOT m_sDroppedGame [esi+0x6f0]; task-112 fix), SetAt 0x7fd114
  (0x7a6e0e, args (0, GetLength()-1); the exe computes GetLength from
  the image static's header [m_pchData-8] inline), CreateCopyMessage
  0x7a7df0 (0x7a6e24; push order 1,0,0,len,ptr -> args (ptr,len,0,0,1),
  pop 20) with null-guard `test eax,eax / je 0x7a6e4d`, and
  AddToIncomingQueue 0x7a1f50 (0x7a6e48; push order len+12,pData,
  m_idLocalPlayer [esi+0x6fa],0 -> args (0,m_idLocalPlayer,pData,len+12),
  pop 16).
- dtors sText (0x7a6e56) then sKicked (0x7a6e67) on announce paths,
  sKicked alone otherwise; return `mov al,bl / ret 8`.

Stub contract:
- CString_assign / CString_Format / RemovePlayerFromList /
  CreateCopyMessage / AddToIncomingQueue / CString_dtor: same stub NAME
  on both sides so call records compare.  compat keeps GetLength and
  SetAt header-inline (mfc_string.h 54/62) and the ctor/dtor/operator=
  out-of-line, matching the exe's split (inline GetLength reads +
  inlined SetAt vs calls 0x7fcd07/0x7faee8/0x7fd114/0x7fcc1a).
- No-arg thiscall stubs (CString_ctor/CString_dtor) use pop:0 -- a
  plain-ret callee cleans no stack args; pop>0 drifts esp upward per
  call and the epilog's `ret 8` then lands in the arg region (burned
  run 1: all six sets UC_ERR_FETCH_UNMAPPED, eips 0x0 / 0x78 / 0x3 =
  the bai/v2, dpID and v2 slots).
- CString_assign: action assign_ecx (deref arg0 = &m_psPlayerName[n],
  an interior-this address, normalized identically both sides; store
  through ECX).  Both real bodies reduce to that store.
- CString_Format: cdecl nargs 4 pop 0 on BOTH sides (variadic member,
  caller cleans; exe `add esp,0x10` at the caller, ours FormatPrintf
  + compat::FormatArg).  arg_cstr[1] compares the fmt bytes (" %s: %s"
  @0x8ba930 vs our literal); arg_masks[2]/[3] zero the sKicked/m_sLeftGame
  m_pchData args -- in sets where the exe never assigns sKicked it still
  points at its image static 0x8c176c, which _norm can never match.
  Ours' side additionally runs init_cstr to point its sText at the case
  fixture (the exe stub's ret-0 leaves the exe's sText on the image
  static, which nothing further reads: SetAt is redirected below).
- CString_SetAt (exe only): action setat_char with 'at'=stextptr -- the
  exe object's own m_pchData is its image static, so the fixture write
  is pinned to the shared heap block, giving the same write-seq entry as
  ours' inline `m_pchData[index] = ch`.  inline_ok: ours never calls.
- CString_ctor (ours only): init_cstr val=nameptr (our ctor stores the
  compat Empty() singleton, an own-image VA); inline_ok.  One spec
  serves both ctor calls -- the sText call stores the wrong pointer,
  but the Format stub's init_cstr rewrites before anything reads it.
- compat_FormatArg (ours only): plain ret 0, inline_ok; harmless if the
  build inlined it, load-bearing if it calls.
- RemovePlayerFromList: rets=[inp['rm']]; no arg_masks -- dpID/bai are
  clean full-width values on both sides (block-backed, not spills).
- CreateCopyMessage: rets=[pmsgblk or 0]; arg_masks[1]=0 (index 0 is
  this) -- arg1 sText.m_pchData is exe image static 0x8c176c vs ours
  stextptr.

Plants:
- Pre-run plain uc.mem_write planting is unrecorded.  Both sides get
  nDataLength=4 on their sText fixture: ours at stextptr-8, the exe at
  0x8c1764 (its real image static) so its inline `mov eax,[m_pchData-8]`
  GetLength reads feed SetAt's index, CreateCopyMessage's len arg and
  AddToIncomingQueue's len+12 with the same 4.
- preseed order (nameptr, droppedptr, stextptr) is identical on both
  sides, so the bump addresses match.  droppedptr's block is padded so
  the stextptr-8 header plant eats only its NUL tail, not "Server".
"""
import struct

# exe literals (call targets + empty-string static layout)
EXE_ASSIGN = 0x7FCD07
EXE_FORMAT = 0x7FAEE8
EXE_SETAT = 0x7FD114
EXE_RM = 0x7A6EA0
EXE_CC = 0x7A7DF0
EXE_AIQ = 0x7A1F50
EXE_DTOR = 0x7FCC1A
EXE_EMPTY_LEN = 0x8C1764  # nDataLength of the exe's empty CStringData

CASE = {
    'name': 'CNetwork::KickPlayer',
    'short': 'kick: name copy, field_772 search/store, v1/v2 flags, '
             'announce chain',
    'exe': 0x7A6D10,
    'ours': ('map', '?KickPlayer@CNetwork@@QAEEIE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_sLeftGame', 'm_idLocalPlayer', 'm_psPlayerName',
                'm_pPlayerID', 'field_772'),
    'field_mapped': True,
    'extra': {
        'assign': EXE_ASSIGN,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'format': EXE_FORMAT,
        'format_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'setat': EXE_SETAT,
        'rm': EXE_RM,
        'rm_ours': ('map', '?RemovePlayerFromList@CNetwork@@QAEEIE@Z'),
        'cc': EXE_CC,
        'cc_ours': ('map', '?CreateCopyMessage@CNetwork@@QAEPAEPBXIEEH@Z'),
        'aiq': EXE_AIQ,
        'aiq_ours': ('map', '?AddToIncomingQueue@CNetworkWindow@@'
                            'QAEXIIPAEI@Z'),
        'dtor': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctor_ours': ('map', '??0CString@@QAE@XZ'),
        'fa_ours': ('map', '??$FormatArg@PBD@detail@compat@@'
                           'YA?A_P$$QAPBD@Z'),
    },
    'returns': 'u8',
}

DPID = 0x78


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO  # same block addresses both sides
    this = blk_alloc(CASE['this_size'])
    dpblk = blk_alloc(4)
    baiblk = blk_alloc(1)
    pmsgblk = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('dpID', dpblk, 4, 'val'),
                 ('bAIResponsible', baiblk, 1, 'val')])

    # identical order both sides -> identical bump addresses
    nameptr = m.preseed_heap(8, b'Alice\x00', -1)
    droppedptr = m.preseed_heap(12, b'Server\x00\x00\x00\x00\x00\x00', -1)
    stextptr = m.preseed_heap(8, b'ABCD\x00', -1)

    # sText's CString header (nDataLength at m_pchData-8): both sides'
    # inline GetLength must read 4 (SetAt index, CC arg1, AIQ len+12)
    m.uc.mem_write(stextptr - 8, struct.pack('<I', 4))
    if side == 'orig':
        m.uc.mem_write(EXE_EMPTY_LEN, struct.pack('<I', 4))

    off = ctx['off'][side]['m_sLeftGame']
    m.set_this(off, struct.pack('<I', droppedptr))
    off = ctx['off'][side]['m_idLocalPlayer']
    m.set_this(off, struct.pack('<H', 0x2E))
    off_names = ctx['off'][side]['m_psPlayerName']
    off_pid = ctx['off'][side]['m_pPlayerID']
    off_f772 = ctx['off'][side]['field_772']
    for i in range(6):
        m.set_this(off_names + 4 * i, struct.pack('<I', nameptr))
        m.set_this(off_pid + 4 * i, struct.pack('<I', inp['pid'][i]))
        m.set_this(off_f772 + 4 * i, struct.pack('<I', inp['f772'][i]))
    m.set_arg('dpID', 0, struct.pack('<I', DPID))
    m.set_arg('bAIResponsible', 0, struct.pack('<B', inp['bai']))

    m.add_stub({'name': 'CString_assign', 'kind': 'code',
                'addr': addrs['assign'] if side == 'orig'
                else addrs['assign_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'default': {'ret': 0}})

    fmt_spec = {'name': 'CString_Format', 'kind': 'code',
                'addr': addrs['format'] if side == 'orig'
                else addrs['format_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [None, None, 0, 0],
                'arg_cstr': [False, True, False, False],
                'default': {'ret': 0}}
    if side == 'ours':
        fmt_spec['action'] = 'init_cstr'
        fmt_spec['val'] = stextptr
    m.add_stub(fmt_spec)

    if side == 'orig':
        m.add_stub({'name': 'CString_SetAt', 'kind': 'code',
                    'addr': addrs['setat'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'action': 'setat_char',
                    'at': stextptr, 'inline_ok': True,
                    'default': {'ret': 0}})

    m.add_stub({'name': 'RemovePlayerFromList', 'kind': 'code',
                'addr': addrs['rm'] if side == 'orig' else addrs['rm_ours'],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'rets': [inp['rm']], 'default': {'ret': 0}})

    m.add_stub({'name': 'CreateCopyMessage', 'kind': 'code',
                'addr': addrs['cc'] if side == 'orig' else addrs['cc_ours'],
                'conv': 'thiscall', 'nargs': 5, 'pop': 20,
                'arg_masks': [None, 0, None, None, None],
                'rets': [pmsgblk if inp['cc'] else 0],
                'default': {'ret': 0}})

    m.add_stub({'name': 'AddToIncomingQueue', 'kind': 'code',
                'addr': addrs['aiq'] if side == 'orig' else addrs['aiq_ours'],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'default': {'ret': 0}})

    m.add_stub({'name': 'CString_dtor', 'kind': 'code',
                'addr': addrs['dtor'] if side == 'orig'
                else addrs['dtor_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})

    if side == 'ours':
        m.add_stub({'name': 'CString_ctor', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'init_cstr',
                    'val': nameptr, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'compat_FormatArg', 'kind': 'code',
                    'addr': addrs['fa_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})

    return m


IDS = [0x11, 0x22, 0x33, 0x44, 0x55, 0x66]

SETS = {
    # pid[1] and f772[2] both hit: operator= copies slot 1, v1=TRUE,
    # v2=TRUE, full announce (Format+SetAt+CC+AIQ), dtor x2, ret 1
    'both-match-announce': dict(pid=[0x11, DPID, 0x33, 0x44, 0x55, 0x66],
                                f772=[0x11, 0x22, DPID, 0x44, 0x55, 0x66],
                                rm=1, cc=1, bai=0),
    # f772-only hit: v1 via field_772, no operator=, full announce, ret 1
    'field-match-announce': dict(pid=IDS,
                                 f772=[0x11, 0x22, DPID, 0x44, 0x55, 0x66],
                                 rm=1, cc=1, bai=0),
    # pid[0] hit (name copied) but RM fails: v2=FALSE, NO announce
    # (dtor x1 -- sText never constructed), ret 0
    'rm-fail': dict(pid=[DPID, 0x22, 0x33, 0x44, 0x55, 0x66],
                    f772=IDS, rm=0, cc=1, bai=1),
    # no hits at all, RM succeeds: search exhausts -> v2=FALSE
    # (pre-fix ours returned an uninitialized v2 here), ret 0, dtor x1
    'search-exhaust': dict(pid=IDS, f772=IDS, rm=1, cc=1, bai=1),
    # f772[3]=0: store arm 0x7a6e83 fires (dpID stored at slot 3),
    # announce gate on but CC returns NULL -> je 0x7a6e4d skips AIQ, ret 1
    'store-cc-null': dict(pid=IDS,
                          f772=[0x11, 0x22, 0x33, 0, 0x55, 0x66],
                          rm=1, cc=0, bai=0),
    # f772 all empty: store at slot 0 + full AIQ chain (args
    # (0, m_idLocalPlayer=0x2E, pmsg, 16)), ret 1
    'store-aiq': dict(pid=IDS, f772=[0] * 6, rm=1, cc=1, bai=0),
}

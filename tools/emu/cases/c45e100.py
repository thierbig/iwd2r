"""0x45E100 CGameAIBase::ApplyEffectToParty(CGameEffect* pEffect) -- party walk.

void ApplyEffectToParty(CGameEffect* pEffect)   thiscall, one stack arg, ret 4

LOOP 0x45E127: for nPortrait in 0..[OG+0x3846) (SHORT m_nCharacters
0x453020): nCharacterId = [OG + n*4 + 0x382E] (m_characterPortraits
0x452FE0 inline).  OG = [[0x8CF6DC]+0x1C54] (GetObjectGame inline),
re-read every iteration.

Gate [OG+0x43D8] (GetGameSave 0x453050 -> m_gameSave +0x422C, field_1AC
+0x1AC; exe folds to one dword load 0x45E13D): zero -> DIRECT apply, no
share.  Set: do GetShare 0x599A50(id, THREAD_ASYNCH byte [0x851873]=0,
&out, INFINITE) -- the out-ptr is the REUSED arg slot [E+4] (prologue
saved pEffect in ebp at 0x45E10B first).  rc != SUCCESS [0x85186C]=0 ->
skip, NO ReleaseShare (0x45E228).  rc == SUCCESS: InControl check --
SP word [0x8CF6D8 -> Chitin+0x96E] (cNetwork 0x952 + m_nServiceProvider
0x1C, GetServiceProvider inline): zero -> apply; else compare
[Chitin+0x104C] (cNetwork + m_idLocalPlayer 0x6FA) vs [sprite+0x62]
(CGameObject::m_remotePlayerID; [esp+0x18] = [E+4] = the sprite the
GetShare stub wrote) -- mismatch -> ReleaseShare 0x599E70 and skip
(0x45E1B9), match -> ReleaseShare then apply (0x45E1C0).

Apply 0x45E1E2: edi = pEffect->Copy() -- `mov edx,[ebp]; mov ecx,ebp;
call [edx+4]` = CGameEffect vtable slot 1 (Copy).  operator new 0x10
0x7FC95B (failed new still posts, 0x45E212 je), CMessageAddEffect
fields inline: [msg]=0x8487CC, [msg+4]=nCharacterId (target),
[msg+8]=[this+0x5C] m_id (caller), [msg+0xC]=edi (m_effect = THE COPY),
then AddMessage 0x4F7500 on [[0x8CF6DC]+0x4980] (msg, FALSE).

THE FIX (this row): ours (src/CGameAIBase.cpp:3048/3057) passed the
ORIGINAL pEffect to the ctor; the exe passes pEffect->Copy()
(0x45E1E2-E7 dispatch, 0x45E20D store).  CMessageAddEffect's dtor
deletes m_effect and the callers delete pEffect themselves (e.g.
src/CGameAIBase.cpp:3781 case 3) -- ours double-deleted.  Fixed to
`new CMessageAddEffect(pEffect->Copy(), m_id, nCharacterId)`.

OURS: same structure (src/CGameAIBase.cpp:3030-3061).  The chitin chain
runs real out-of-line getters with the SAME offsets as the exe
(c467720 kit): GetObjectGame = mov eax,[ecx+0x1C54], GetObjectArray =
lea eax,[ecx+0x372C], GetGameSave = lea [ecx+0x422C] (m_gameSave pin),
GetNumCharacters/GetCharacterId read +0x3846/+0x382E (pins 611/612),
GetMessageHandler = lea +0x49A4 (known CBaldurChitin handler delta,
masked at AddMessage).  InControl (?InControl@CGameObject@@QAEEXZ,
src/CGameObject.cpp:652) runs REAL on ours: g_pChitin->cNetwork
(static_assert CChitin+0x952).GetServiceProvider() (CNetwork+0x1C) vs
SERV_PROV_NULL, else m_remotePlayerID [+0x62, CGameObject.h comment]
vs cNetwork.m_idLocalPlayer (+0x6FA pin) -- same bytes the exe's inline
reads (Chitin+0x96E / +0x104C).

Fixtures:
- chitin chain planted BOTH sides: [0x8CF6DC]/g_pBaldurChitin -> CHIT
  (0x2000), CHIT+0x1C54 -> OG (0x4480), OG+0x372C -> ARRY (dummy 0x10);
  [0x8CF6D8]/g_pChitin -> CHIT too (InControl).
- this 0x600 (m_id +0x5C), effect 0x200 (vptr only -- Copy is stubbed),
  sprite 0x100 (m_remotePlayerID +0x62), MSG 0x20 (operator-new ret),
  COPYB 0x20 (Copy-stub ret), identical allocation order.
- effect vptr: orig 0x84B020 (exe ??_7CGameEffectAC@@6B@, slot 1 =
  0x493420 real Copy), ours ?Copy@CGameEffectAC@@UAEPAVCGameEffect@@XZ
  via ??_7CGameEffectAC@@6B@ -- planted AFTER Machine() so block_init
  snapshots (zeroed) never see the per-side image pointer; the dispatch
  itself reads it live on both sides and lands on the function-level
  Copy stub.  Stubbing Copy (a full new+ctor+CopyFromBase body on both
  sides) keeps the case about the caller: slot-1 dispatch, result into
  msg+0xC.  The stub's ecx = pEffect compares, so a lost or mis-targeted
  dispatch surfaces in m.calls.
- GetShare stub: per-set `share` rc + lockstep rets_writes writing the
  SPRITE pointer through slot 2 (the out-ptr; stack-arg indexing, this
  excluded).  rc != SUCCESS arms still write the pointer (the caller
  never derefs it there; both sides identical).
- AddMessage stub's handler this masked (layout delta above); msg
  pointer + FALSE flag compare.  ??2 rets MSG; the message object itself
  is built by real code both sides (exe inline stores vs ours
  CMessageAddEffect ctor), vptr_norm absorbs the vtable stamps.
- sets cover: empty party (count 0, zero calls), gate clear (direct
  apply, no GetShare), share SUCCESS + SP NULL (apply), share SUCCESS +
  SP set + idLocalPlayer == sprite m_remotePlayerID (apply), SP set +
  mismatch (ReleaseShare, NO apply -- no ??2/Copy/AddMessage), share
  DENIED [0x851871]=5 (NO ReleaseShare, NO apply).

READ AGAIN (src/CGameAIBase.cpp:3052, exe 0x45E100-0x45E248): no code
difference.  What the six sets never saw: every set had ONE portrait, so
the loop ran a single round -- m_characterPortraits[k] for k > 0, the count
re-read at the tail (0x45E233-0x45E23D) and the failed-new arm (0x45E212
xor eax,eax, then AddMessage(NULL)) were never taken -- and the state keeps
only the last message written into the one new block.  AddMessage now
records what it is handed at every call (target, caller, effect copy, or
NULL); GetShare hands back sprite k on call k ('rids'), 'pids' plants the
portrait table, 'news' scripts operator new (0 = fails), 'chg' changes the
party count or the gate while the first message is posted.
New sets: a negative count; three portraits answered SUCCESS / DENIED /
SUCCESS; the gate clear for two; in control for the first sprite only;
operator new failing on the second portrait (both sides post NULL); the
count cut 3 -> 1 and grown 1 -> 3, the gate cleared and set midway (both
sides re-read [OG+0x3846] at 0x45E127/0x45E233 and [OG+0x43D8] at
0x45E142 every round).
Not reached: 0x45E130, the out-of-range answer of the portrait table (dead
code: the tail has just compared bx with the same count).
Flips of ours, each caught (sets): the loop tail jl -> jle 13; the failed-new
test of the direct and of the share arm je -> jne 6 each (and an ERROR: the
message is then built at NULL); the caller id of each arm [+0x5C] -> [+0x58]
6 / 7; the portrait index for the id 13; the gate je -> jne 13; the
InControl answer je -> jne 7; the SUCCESS compare jne -> je 8; the portrait
index pushed (ebx -> edi) 6 -- only the multi-round sets see that one.

No ours-side address literals; ours' getters/vtables resolve via map
symbols, struct offsets are source pins; exe image constants are exe-side
literals (allowed).
"""
import struct

CASE = {
    'name': 'CGameAIBase::ApplyEffectToParty', 'short': 'ApplyEffectToParty',
    'exe': 0x45E100,
    'ours': ('map', '?ApplyEffectToParty@CGameAIBase@@QAEXPAVCGameEffect@@@Z'),
    'convention': 'thiscall', 'returns': 'void',
    'this_class': None, 'this_size': 0x600,
    'members': (), 'field_mapped': False, 'vptr_norm': True,
    'extra': {
        # exe side (iwd2.exe literals are allowed)
        'gchitin_orig': 0x8CF6DC,      # g_pBaldurChitin cell
        'gpchitin_orig': 0x8CF6D8,     # g_pChitin cell (InControl)
        'getshare_orig': 0x599A50,     # CGameObjectArray::GetShare
        'relshare_orig': 0x599E70,     # CGameObjectArray::ReleaseShare
        'copy_orig': 0x493420,         # CGameEffectAC::Copy (vft 0x84B020 slot 1)
        'effvtbl_orig': 0x84B020,      # exe ??_7CGameEffectAC@@6B@
        'newobj_orig': 0x7FC95B,       # operator new
        'addmsg_orig': 0x4F7500,       # CMessageHandler::AddMessage
        # ours side (map symbols)
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'relshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'copy_ours': ('map', '?Copy@CGameEffectAC@@UAEPAVCGameEffect@@XZ'),
        'effvtbl_ours': ('map', '??_7CGameEffectAC@@6B@'),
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

W = dict(mid=0xBEEF000, pid=0x1234, count=1, gate=1, sp=0,
         idl=0x5150, rid=0x5150, share=[0], pids=None, rids=None,
         news=None, chg=None)
SETS = {
    # count 0 -> loop body never runs, zero stub calls
    'empty': dict(W, count=0),
    # field_1AC clear -> direct apply, no GetShare/ReleaseShare
    'sp-direct': dict(W, gate=0),
    # share SUCCESS, SP NULL -> InControl shortcut TRUE -> Release+apply
    'share-apply': W,
    # SP set, idLocalPlayer == sprite m_remotePlayerID -> Release+apply
    'share-mp-apply': dict(W, sp=1),
    # SP set, mismatch -> ReleaseShare, NO apply (no new/Copy/AddMessage)
    'share-mp-skip': dict(W, sp=1, rid=0x999),
    # GetShare DENIED (5) -> skip with NO ReleaseShare
    'share-fail': dict(W, share=[5]),
    # a negative count: SHORT compare, the body never runs
    'negative-count': dict(W, count=-1),
    # three portraits, one answer each (SUCCESS, DENIED, SUCCESS): the
    # second round of the loop, a message for portraits 0 and 2 only
    'three-portraits': dict(W, count=3, pids=[0x1234, 0x5678, 0x9ABC],
                            share=[0, 5, 0]),
    # gate clear for two portraits: two messages, no share call at all
    'two-direct': dict(W, count=2, gate=0, pids=[0x1234, 0x5678]),
    # in control for the first sprite only: the second is released, not applied
    'mp-second-mismatch': dict(W, count=2, sp=1, share=[0, 0],
                               rids=[0x5150, 0x999]),
    # operator new fails on the second portrait: AddMessage(NULL) is posted
    'new-fails-second': dict(W, count=2, gate=0, news=[1, 0]),
    # a member leaves while the first message is posted (count 3 -> 1)
    'count-cut-midway': dict(W, count=3, gate=0, chg=('count', 1)),
    # the party grows while the first message is posted (count 1 -> 3)
    'count-grows-midway': dict(W, count=1, gate=0, chg=('count', 3),
                               pids=[0x1234, 0x5678, 0x9ABC]),
    # the gate clears while the first message is posted: the second
    # portrait takes the direct arm
    'gate-clears-midway': dict(W, count=2, chg=('gate', 0)),
    # the gate sets while the first message is posted: the second
    # portrait takes the share arm
    'gate-sets-midway': dict(W, count=2, gate=0, chg=('gate', 1)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    # cells deref'd by the exe inline and ours' real getters alike
    GCHITIN = a('gchitin')
    GPCHITIN = a('gpchitin')

    # blk-band blobs; allocation order identical on both sides so the
    # planted pointers are cross-side stable
    THISD = blk_alloc(0x600)   # CGameAIBase this (m_id +0x5C)
    EFF = blk_alloc(0x200)     # CGameEffectAC (vptr only; Copy stubbed)
    RIDS = inp.get('rids') or [inp['rid']]
    SPRITES = [blk_alloc(0x100) for _ in RIDS]   # GetShare's answer k (m_remotePlayerID +0x62)
    CHIT = blk_alloc(0x2000)   # CChitin band (0x1C54 OG, 0x96E SP, 0x104C idl)
    OG = blk_alloc(0x4480)     # CInfGame band (0x372C ARRY, 0x382E/3846/43D8)
    ARRY = blk_alloc(0x10)     # CGameObjectArray this (stubs only)
    MSG = blk_alloc(0x20)      # operator-new ret (message)
    COPYB = blk_alloc(0x20)    # Copy-stub ret (m_effect)

    th = bytearray(0x600)
    pack_into('<I', th, 0x5C, inp['mid'])
    sprites = []
    for rid in RIDS:
        sp = bytearray(0x100)
        pack_into('<I', sp, 0x62, rid)
        sprites.append(bytes(sp))

    share = inp.get('share', [0])
    news = inp.get('news') or [1]       # operator-new answers (0 = fails)
    chg = inp.get('chg')                # ('count'|'gate', value) while the first message is posted

    m = Machine(side, pe, addrs[side], CASE['convention'], THISD, 0x600,
                [('effect', EFF, 0x200, 'ref')])
    m.uc.mem_write(THISD, bytes(th))
    for k, sp in enumerate(sprites):
        m.uc.mem_write(SPRITES[k], sp)
    # chitin chain: [gchitin] -> CHIT; CHIT+0x1C54 -> OG; OG+0x372C -> ARRY
    # (ours' getters really run, same offsets both sides -- c467720 kit)
    m.uc.mem_write(GCHITIN, pack('<I', CHIT))
    m.uc.mem_write(GPCHITIN, pack('<I', CHIT))
    m.uc.mem_write(CHIT + 0x1C54, pack('<I', OG))
    m.uc.mem_write(OG + 0x372C, pack('<I', ARRY))
    # InControl lanes: SP word at cNetwork(0x952)+0x1C, idLocalPlayer
    # cNetwork+0x6FA == Chitin+0x104C -- the exe's inline reads the same
    m.uc.mem_write(CHIT + 0x96E, pack('<I', inp['sp']))
    m.uc.mem_write(CHIT + 0x104C, pack('<I', inp['idl']))
    # party: m_characterPortraits[k] + m_nCharacters + GetGameSave gate
    for k, pid in enumerate(inp['pids'] or [inp['pid']]):
        m.uc.mem_write(OG + 0x382E + 4 * k, pack('<I', pid))
    m.uc.mem_write(OG + 0x3846, pack('<H', inp['count'] & 0xFFFF))
    m.uc.mem_write(OG + 0x43D8, pack('<I', inp['gate']))
    # effect vptr planted AFTER Machine() -- block_init snapshots were
    # taken at construction (zeroed), so the per-side image pointer never
    # enters the state compare; the live dispatch reads it (see docstring)
    m.uc.mem_write(EFF, pack('<I', a('effvtbl')))
    m.this_init = bytes(m.uc.mem_read(THISD, 0x600))

    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # GetShare(id, THREAD_ASYNCH, &out, INFINITE): scripted rc per set;
    # call k writes the pointer of sprite k through the out-ptr slot 2
    # (stack-arg indexing); arg_masks: this + the per-side stack temp out.
    # threadNum (slot 2) masks to the LOW BYTE only: it is a BYTE parameter
    # (exe callee reads bl of [esp+0x24] at 0x599a6d and only `cmp bl,3` /
    # `test bl,bl` after); the exe caller zero-extends (xor ecx,ecx;
    # mov cl,[0x851873] at 0x45e150) while ours' caller is `mov cl,byte
    # ptr [<ours-side static>]` (no xor) so its upper 24 stack bits are
    # stale register garbage — ABI-indeterminate, not a semantic diff.
    stub('GetShare', a('getshare'), 'thiscall', 4, 16,
         arg_masks=[0, 0xFFFFFFFF, 0x000000FF, 0, 0xFFFFFFFF],
         rets=share,
         rets_writes=[[(2, [SPRITES[k % len(SPRITES)]])]
                      for k in range(len(share))])
    # ReleaseShare(id, THREAD_ASYNCH, INFINITE): quiet; a call in a set
    # that must NOT call it surfaces in m.calls
    stub('ReleaseShare', a('relshare'), 'thiscall', 3, 12,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
         default={'ret': 0})
    # CGameEffectAC::Copy -- function-level stub both sides (real bodies
    # are full new+ctor+CopyFromBase); ecx = pEffect compares
    stub('Copy', a('copy'), 'thiscall', 0, 0, default={'ret': COPYB})
    posted = []

    def add_message(machine, raw):
        # What the handler is HANDED, read at the call: the final state
        # keeps only the last message of a loop, the call record each one.
        if chg is not None and not posted:
            if chg[0] == 'count':
                machine.uc.mem_write(OG + 0x3846, pack('<H', chg[1]))
            else:
                machine.uc.mem_write(OG + 0x43D8, pack('<I', chg[1]))
        posted.append(1)
        msg = raw[1]
        if msg:
            target, caller, effect = struct.unpack(
                '<III', machine.uc.mem_read(msg + 4, 12))
            fields = 'target %08x caller %08x effect %s' % (
                target, caller, machine._norm(effect))
        else:
            fields = 'NULL'
        # handler this masked (known CBaldurChitin layout delta, docstring)
        return 0, ['handler', fields, machine._norm(raw[2])]

    # CMessageHandler::AddMessage(msg, FALSE)
    stub('AddMessage', a('addmsg'), 'thiscall', 2, 8, action=add_message)
    # operator new: only the 0x10 CMessageAddEffect (Copy is stubbed)
    stub('??2', a('newobj'), 'cdecl', 1, 0, **(
        {'rets': [MSG if n else 0 for n in news]} if inp.get('news')
        else {'default': {'ret': MSG}}))
    # the CMessageAddEffect construction itself is NOT stubbed: exe
    # inlines the four stores, ours runs the real ctor -- vptr_norm
    # absorbs the stamps, scalars compare

    if side == 'orig':
        # MSVCRT/kernel32 IAT kit for the exe's real CString code
        # (c44cc70); no strings fire on this path, kept idle for parity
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

"""0x409400 CAIGroup::FollowLeader(CPoint target, BOOL additive), emulated
against our port (src/CAIGroup.cpp CAIGroup::FollowLeader).

Shape (exe 0x409400..0x4097C8; ours ?FollowLeader@CAIGroup@@QAEXVCPoint@@H@Z):
guard (exe re-tests the MFC count at [this+0x12] == 0 then the head at
[this+0xA]; ours tests the equivalent MFC IsEmpty head==NULL then
GetHeadPosition()!=NULL -- identical on every consistent list, see Notes),
then with a non-empty head: operator-new a 0xD6 CAIAction(LEADER, target,
additive, -1) and AddTail it to a local CTypedPtrList, walk m_memberList for
its head memberId, and GetDeny(memberId, THREAD_ASYNCH, &pSprite, INFINITE)
in a do-while that retries on SHARED(4)/DENIED(5).  On SUCCESS(0):
pSprite->PlaySoundA(SOUND_SELECT_ACTION, TRUE, FALSE, FALSE); both arms write
pSprite->m_userCommandPause = USER_OVERRIDE_COUNT (word @+0x5576) and
pSprite->m_triggerId = INVALID_INDEX (dword @+0x50a2, reloaded from
0x851878); the additive arm sets pSprite->m_interrupt = TRUE (dword @+0x470)
only when the actionID word @+0x476 is none of 23/84/83/88, the non-additive
arm sets it unconditionally; then pSprite->m_inFormation = TRUE (dword
@+0x5628), ReleaseDeny, and one operator-new(0xC) CMessageStopFollow(memberId,
memberId) + CMessageHandler::AddMessage(msg, FALSE) per remaining member.  A
non-SUCCESS exit of the retry loop drives NO sprite writes, NO ReleaseDeny
and NO messages.

Stub seams:
1.  operator new is stubbed on both sides (exe thunk 0x7fc95b, cdecl --
    caller pops the size, `add esp, 4` at 0x409469; ours ??2@YAPAXI@Z) with
    the 'bump_new' action: both sides' allocations (0xD6 action blob, then
    0xC per CMessageStopFollow) come off the same deterministic bump pool in
    the same order, so the heap-constructed blobs are byte-compared in the
    heap snapshot.  vptr_norm zeroes the per-image CAIObjectType vptr cells
    (exe inlines three CAIObjectType ctors into the blob) and the CString
    m_pchData cells (exe stores its 0x8c1758 singleton; ours its compat
    singleton) -- the comparison then asks "was a vptr/string pointer stored,
    and at which offset", which is the portable contract; every scalar cell
    (actionID word, target coords, additive, order -1, instance, the
    CMessageStopFollow memberId pair at +4/+8) compares for real.
2.  AddTail is stubbed on both sides (exe thunk 0x7fbe4e; ours
    CPtrList::AddTail, the only out-of-line op in compat/mfc_list.h) with
    arg_masks [0, None]: the receiver is each side's own stack frame, the
    element (the bump-pool action pointer) compares for real.  The stub is
    action-less, so both local lists stay count 0 and both drain loops
    (`while (actions.GetCount() != 0)`) are dead -- the exe reads its count
    out of zero-filled stack RAM, ours' inline ctor wrote 0.  The exe-only
    MFC frame shims (CPtrList_Construct 0x7fb239 behind the 0x40a130
    wrapper, CObList_RemoveAll 0x7fb278 at 0x409744, CObList_Destruct
    0x7fb298 at 0x4097d7, CString_Destruct 0x7fcc1a in the dead non-additive
    drain's inlined delete) are inline_ok action-less stubs: their events
    are dropped from the sequence compare and ours' header-inline list ops
    (count 0 list) run with no stubs at all.
3.  GetDeny / ReleaseDeny (exe 0x599c70 / 0x59a010, ours map) carry the
    c4088c0 contract: the THREAD_ASYNCH byte slot is masked 0xFF (ours loads
    the planted constant over a dirty ECX), the &pSprite slot is masked 0
    (caller-stack address) and the stub delivers the sprite pointer through
    it via 'writes'; the timeout slot is masked 0 (INFINITE both sides); the
    CGameObjectArray receiver (game + 0x372C, ours' real GetObjectGame/
    GetObjectArray chain over the planted g_pBaldurChitin, ours' CInfGame
    pointer carrying the 0x372C - m_cObjectArray pad) is compared for real.
    GetDeny 'rets' scripts drive the retry loop (exhaust to SUCCESS 0) or a
    non-SUCCESS exit code 2.
4.  The AddMessage receiver is CMessageHandler, embedded in CBaldurChitin:
    the exe computes lea ecx, [gbc + 0x4980]; ours returns
    &m_cMessageHandler through its real (inline or out-of-line) getter.  The
    fixture plants ours' chitin block at chitin_exe + (0x4980 - our
    m_cMessageHandler offset) inside one scratch region, so both sides hand
    the stub the SAME receiver value and the msg pointer (bump parity) and
    the FALSE flag compare for real.  The game-pointer hop is planted
    per side (exe [chitin+0x1C54], ours [chitin+our offset]).
5.  Status byte constants (SUCCESS/SHARED/DENIED/THREAD_ASYNCH) are planted
    at both images' data addresses (exe 0x85186C/70/71/73, ours map
    statics) -- the exe reloads them around the retry loop.  IMAGE-INITIALIZED
    data is left real on both sides (exe SOUND_SELECT_ACTION byte 0x85BB6E,
    USER_OVERRIDE_COUNT word 0x85BB9C, INVALID_INDEX dword 0x851878, LEADER
    word 0x847824; ours' corresponding constants) -- the PlaySoundA id arg
    and the sprite/state write values therefore compare as emitted.

Not compared (documented): the exe materializes the 4-arg CAIAction in a
stack temp (out-of-line ctor 0x403a40 / dtor 0x403b40 around [esp+0x3c])
before the inlined heap copy, and keeps the local CTypedPtrList in its
stack frame -- all stack-region traffic is dropped from every snapshot on
both sides, so the action blob's observable payload is carried entirely by
the compared heap cells plus the AddTail element argument; ours constructs
the CAIAction straight into the bump block with no temp (modern codegen for
the same source expression).  The dead drain loops' RemoveTail-vs-RemoveHead
difference (exe's non-additive arm drains via RemoveHead 0x7fbe77, ours uses
RemoveTail in both arms -- equivalent for the 1-element lists only a dead
0-count loop and a 1-element list can expose) is not exercised.

Undriven: nothing reachable is left out -- the empty-list early-out, the
count-set/head-NULL guard pair (exe exits at the second guard, ours already
at IsEmpty -- same observable), both additive arms (actionID 0x10 -> writes
m_interrupt, 0x17 = 23 -> skips it, non-additive -> unconditional), the
GetDeny retry SHARED(4)->DENIED(5)->SUCCESS path and the non-SUCCESS code-2
bail (no PlaySound / no sprite writes / no ReleaseDeny / no messages) are
all driven.

Notes: the exe's first guard tests the list COUNT ([this+0x12]) while ours'
MFC IsEmpty() tests the list HEAD -- a semantic difference only for a
corrupt (head/count inconsistent) list, which no MFC operation can produce,
so the fixtures keep the list consistent and the guard forms are documented
here rather than forced apart ('no-head' drives the divergent guard exits
symmetrically: both sides leave with zero core stub events).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (fl409400.asm / ctor40a130.asm)
EXE_HEAD = 0xA          # CAIGroup m_memberList.m_pNodeHead
EXE_COUNT = 0x12        # CAIGroup m_memberList.m_nCount
EXE_CHITIN_GAME = 0x1C54
EXE_CHITIN_HANDLER = 0x4980
EXE_ARRAY_OFF = 0x372C
EXE_SPR_AID = 0x476     # CGameSprite m_curAction.m_actionID (word, read)

CASE = {
    'name': 'CAIGroup::FollowLeader(CPoint, BOOL)',
    'short': 'FollowLeader denys the member sprite and drives select state',
    'exe': 0x409400,
    'ours': ('map', '?FollowLeader@CAIGroup@@QAEXVCPoint@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIGroup',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ps_orig': 0x7011E0,
        'ps_ours': ('map', '?PlaySoundA@CGameSprite@@QAEXEHHH@Z'),
        'am_orig': 0x4F7500,
        'am_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'objctor_orig': 0x40AE80,   # exe CAIObjectType 11-param member ctor
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'assign_orig': 0x7FCD57,    # exe CString::operator=(const char*)
        'assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'tactor_ours': ('map', '??0CAIAction@@QAE@XZ'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, HEAP_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x10)
    sprvt = blk_alloc(0x20)
    count = inp['count']
    nodes = [blk_alloc(0x10) for _ in range(count)]
    b1 = blk_alloc(4)           # target.x (val)
    b2 = blk_alloc(4)           # target.y (val)
    b3 = blk_alloc(4)           # additive (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('x', b1, 4, 'val'), ('y', b2, 4, 'val'),
                 ('additive', b3, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head_rel = layout.nested_offset(
            pdb, 'CAIGroup', ('m_memberList', 'm_pNodeHead'))
        count_rel = layout.nested_offset(
            pdb, 'CAIGroup', ('m_memberList', 'm_nCount'))
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        ch_game = ch['m_pObjectGame'][0]
        ch_mh = ch['m_cMessageHandler'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        spr_aid = layout.nested_offset(
            pdb, 'CGameSprite', ('m_curAction', 'm_actionID'))
    else:
        head_rel, count_rel = EXE_HEAD, EXE_COUNT
        ch_game, game_pad = EXE_CHITIN_GAME, 0
        ch_mh, spr_aid = EXE_CHITIN_HANDLER, EXE_SPR_AID

    # one heap block hosts BOTH chitin images: the AddMessage RECEIVER must
    # compare equal, and each image computes it as base + its own handler
    # offset (exe: chitin_e + 0x4980 via lea at 0x4097b5/0x40991d; ours:
    # chitin_o + m_cMessageHandler = 0x49a8, the compiled getter lea at
    # 0x48d9e0).  Anchor chitin_e at chbig and slide ours' image by
    # EXE_CHITIN_HANDLER - ch_mh (negative: ours' handler sits 0x28 higher
    # in its object) so both sides land on chbig + 0x4980.  A per-side
    # pivot max(EXE_CHITIN_HANDLER, ch_mh) instead cancels each side's own
    # offset and puts both images ON chbig -- receivers then diverge by
    # ch_mh - 0x4980 (+0x28).
    chbig = m.preseed_heap(0x5000, bytes(0x5000), 1)
    chitin_e = chbig
    chitin_o = chbig + EXE_CHITIN_HANDLER - ch_mh
    assert chitin_o >= HEAP_LO
    assert chitin_e + EXE_CHITIN_GAME + 4 <= chbig + 0x5000
    assert chitin_o + ch_mh + 4 <= chbig + 0x5000

    # sprite: heap-pool block so the sprite writes land in the compared
    # heap snapshot; the actionID word is per-side read fuel (exe @+0x476,
    # ours at its live m_curAction.m_actionID offset -- resolved equal)
    spr_size = 0x5700
    assert spr_aid + 2 <= spr_size
    content = bytearray(spr_size)
    content[spr_aid:spr_aid + 2] = pack('<H', inp['aid'])
    spr = m.preseed_heap(spr_size, bytes(content), 1)

    # member list: node chain whose payload cells ARE the memberIds
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < count else 0
        prv = nodes[i - 1] if i else 0
        m.uc.mem_write(node, pack('<III', nxt, prv,
                                  inp['m1'] if i == 0 else inp['m2']))
    head = nodes[0] if count and not inp['head0'] else 0
    m.uc.mem_write(this + head_rel, pack('<I', head))
    m.uc.mem_write(this + count_rel, pack('<I', count))

    # chitin -> game chain; ours' CInfGame pointer carries the pad so its
    # real GetObjectArray lands on the exe's inlined game+0x372C
    m.uc.mem_write(addrs['chitinb_' + side],
                   pack('<I', chitin_e if side == 'orig' else chitin_o))
    m.uc.mem_write(chitin_e + EXE_CHITIN_GAME, pack('<I', game))
    m.uc.mem_write(chitin_o + ch_game, pack('<I', game + game_pad))

    # sprite vtable: never dispatched on any driven path (PlaySoundA is a
    # direct call in both images; AddAction/InsertAction are behind the dead
    # drain loops) -- plant a zero vptr so a stray dispatch fails loudly
    # instead of silently
    m.uc.mem_write(sprvt, bytes(0x20))
    m.uc.mem_write(spr, pack('<I', sprvt))

    # status byte constants the retry loop reloads every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    m.uc.mem_write(b1, pack('<i', inp['tx']))
    m.uc.mem_write(b2, pack('<i', inp['ty']))
    m.uc.mem_write(b3, pack('<I', inp['additive']))

    # operator new: cdecl on both sides (exe caller pops via add esp, 4;
    # ??2@YAPAXI@Z is cdecl) -- same-order same-size bump pool allocations
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'action': 'bump_new', 'default': {'ret': 0}})

    # the CAIAction blob's three embedded CAIObjectType members: exe
    # inlines the member-ctor calls into 0x409400 (0x4094a7/0x4094cd/
    # 0x4094f3, receivers new+2/+0x3e/+0x7a, 11 identical literal pushes);
    # ours calls them from its out-of-line 4-arg ctor.  Compared in full
    # (c403a40 contract)
    m.add_stub({'name': 'CAIObjectType::ctor', 'kind': 'code',
                'addr': addrs['objctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44,
                'default': {'ret': 0}})

    # empty-CString assigns inside the ctor path: the pushed value IS the
    # char*; both sides store an own-image pointer through ECX (vptr_norm
    # zeroes it) and the recorded arg compares the honest string content
    # (c403a40 contract)
    m.add_stub({'name': 'CString::op=char', 'kind': 'code',
                'addr': addrs['assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'deref': False,
                'arg_cstr': [None, True], 'default': {'ret': 0}})

    if side == 'ours':
        # our /GS cookie check (absent in VC6).  The real helper takes the
        # cookie in ECX and preserves ALL registers, EAX included -- and the
        # caller (FollowLeader 0x46d036 `push %eax`) reuses ctor4's returned
        # `this` as the AddTail element AFTER the check (ctor4 0x46ab65
        # `mov %esi,%eax`; check at 0x46abaf).  A ret-value stub would
        # clobber that EAX: use keep_eax to hand it straight through.
        m.add_stub({'name': '@__security_check_cookie@4', 'kind': 'code',
                    'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'keep_eax': True, 'default': {'ret': 0}})
        # our temp-CAIAction dance runs the REAL CString dtor (map
        # ??1CString, a jmp alias): Release() -> IsShared false ->
        # `call [slot]` into an unbound free pointer (int3).  Exe side
        # mirrors this with CString_Destruct 0x7fcc1a; intercept ours'
        # dtor action-less the same way (void ret, caller cleans).
        m.add_stub({'name': 'CString::dtor', 'kind': 'code',
                    'addr': addrs['dtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': this}})
        # ours' 4-arg CAIAction ctor carries the NOTE'd `if (1)
        # { CAIAction action; }` temp (src/CAIAction.cpp): its default
        # ctor runs real (3x CAIObjectType::ctor + 2x CString::op= on a
        # STACK temp the exe-side flow never records -- exe's temp dance
        # is the CAIAction_DefaultCtor_Temp/CAIAction_Dtor_Temp pair).
        # Intercept ours' temp default ctor action-less under a distinct
        # name so it stays one-sided/ignored and ours' recorded call
        # sequence matches exe's (new, objctor x3, AddTail, ...).
        m.add_stub({'name': 'CAIAction_DefaultCtor_Temp_Ours', 'kind': 'code',
                    'addr': addrs['tactor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': this}})

    # local CTypedPtrList AddTail: receiver is each side's own frame (mask
    # 0), the bump-pool element pointer compares for real; action-less so
    # both lists stay count 0 and both drain loops stay dead
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: ours loads the constant over a dirty ECX; &pSprite is
          # a caller-stack slot -- sprite delivered via writes; timeout is
          # INFINITE on both sides
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['gd'] is not None:
        gd['rets'] = list(inp['gd'])
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    # direct call in both images (no vtable dispatch): id byte masked 0xFF
    # (exe reloads SOUND_SELECT_ACTION from 0x85BB6E over a dirty register)
    m.add_stub({'name': 'CGameSprite::PlaySoundA', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, 0xFF, None, None, None],
                'default': {'ret': 0}})

    # receiver: handler address made to coincide across images (seam 4);
    # msg pointer is bump-parity, flag FALSE compared
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['am_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})

    if side == 'orig':
        # exe-only temp CAIAction at [esp+0x3c]: default-ctor'd at 0x40951b
        # (0x403A40) then immediately dtor'd at 0x409524 (0x403B40) -- a
        # construct/destruct pair ours never forms (ours inlines the 5-param
        # ctor straight into the new'd block). Stack temp only, no compared
        # writes; stubbed action-less inline_ok so neither body runs.
        m.add_stub({'name': 'CAIAction_DefaultCtor_Temp', 'kind': 'code',
                    'addr': 0x403A40, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CAIAction_Dtor_Temp', 'kind': 'code',
                    'addr': 0x403B40, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # exe-only MFC frame shims: events dropped (inline_ok), action-less
        m.add_stub({'name': 'CPtrList_Construct', 'kind': 'code',
                    'addr': 0x7FB239, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CObList_RemoveAll', 'kind': 'code',
                    'addr': 0x7FB278, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CObList_Destruct', 'kind': 'code',
                    'addr': 0x7FB298, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                    'addr': 0x7FCC1A, 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        # exe-only kernel32 IAT kit for the temp CAIAction's real CString
        # assigns/releases (lstrlenA via __imp_lstrlenA 0x84713C, COW
        # interlocked pair -- c4088c0 kit verbatim)
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': 0x847138, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'inline_ok': True,
                    'action': 'interlocked_inc'})
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': 0x847140, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'inline_ok': True,
                    'action': 'interlocked_dec'})
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': 0x84713C, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'inline_ok': True, 'action': 'strlen'})
    return m


W = dict(count=2, m1=0x1001, m2=0x1002, additive=1, tx=0x30, ty=0x40,
         aid=0x10, gd=None, head0=False)

SETS = {
    # empty list: guard early-out on both sides, zero core stub events
    'empty': dict(W, count=0, m1=0, m2=0),
    # count set but head NULL: exe exits at the second guard, ours already
    # at IsEmpty -- both leave with no core events beyond the ctor tail
    'no-head': dict(W, head0=True),
    # additive, actionID 0x10 (none of 23/84/83/88): m_interrupt written
    'additive': dict(W),
    # additive, actionID 0x17 = 23: m_interrupt NOT written
    'additive-skip': dict(W, aid=0x17),
    # non-additive: m_interrupt written unconditionally
    'nonadditive': dict(W, additive=0),
    # GetDeny retries SHARED(4) -> DENIED(5), exhausts to SUCCESS(0):
    # full SUCCESS path, two CMessageStopFollow messages
    'deny-retry': dict(W, gd=[4, 5]),
    # retry loop exits with non-SUCCESS code 2: no PlaySound, no sprite
    # writes, no ReleaseDeny, no messages
    'deny-fail': dict(W, gd=[2]),
}

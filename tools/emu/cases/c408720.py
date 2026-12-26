"""Differential case for CAIGroup::ClearActions.

exe 0x408720 (annotate: /tmp/task135/x408720.txt) vs ours
CAIGroup::ClearActions (src/CAIGroup.cpp 0x408720 comment).

The function walks the member list (head at exe this+0xa; nodes
{+0 next, +4 prev, +8 id}) and for every member -- SKIPPING ids that
equal INVALID_INDEX (exe 0x408757 cmp edi,[0x851878]; the cell holds
0xFFFFFFFF; 0x40875f je 0x408879 = continue; ours guards
CGameObjectArray::INVALID_INDEX after GetNext, the fix this case
pins) -- runs the GetDeny retry loop against the game object array,
then on SUCCESS calls pSprite->DropPath() (exe 0x4087bd 0x6ff2f0,
unguarded, before the news -- ours line-for-line), news a 0xc-byte
CMessageStopActions whose ctor the exe INLINES (0x4087de-0x408837:
caller/target = member id at +4/+8, vptr 0x847b9c stored
unconditionally at 0x4087ef, then the ctor's own pSprite != NULL
guard 0x4087e8/0x4087f6 -- DropPath 0x6ff2f0, DropSearchRequest
0x6ff320, ClearActions(FALSE) vtable +0x6c push 0, SetCurrAction
vtable +0x90 push 0x8c6118 (the static NULL_ACTION CAIAction),
SetIdleSequence 0x707170, m_targetPoint +0x5694/+0x5698 = -1/-1),
hands the message to AddMessage 0x4f7500 on chitin+0x4980 (FALSE),
and releases with ReleaseDeny 0x59a010 (memberId, THREAD_ASYNCH,
INFINITE).  ours expresses the same sequence through the real ctor
(src/CMessage.cpp 0x4F6480 comment) -- same guard, same calls; a
non-inlined ours ctor frame is kept out of the compared call list by
an inline_ok stub while its inner stubbed calls still compare.

Stubs:
  CGameObjectArray::GetDeny 0x599c70 / ours map symbol: thiscall,
    this = array (same absolute address: ours' game pointer is planted
    at game+pad so game+array_off lands on exe game+0x372c), args
    (id, mode, &pSprite, -1), pop 16, arg_masks
    [None,None,0xff,0,None] (&pSprite is a stack local -- frames
    differ).  Per-call outcomes via 'rets' + 'rets_writes' (c42f750
    contract, slot 2 = &pSprite): 'ok' = SUCCESS 0 + out sprite,
    'oknull' = SUCCESS + out NULL (drives the inlined ctor's NULL
    guard arm on both sides), 'shr'/'den' = one SHARED 4 / DENIED 5
    retry of the SAME member, 'miss' = ret 2 + no out-write (the
    member is abandoned -- exe 0x4087xx cmp [0x85186c] jne loop
    advance; ours leaves the if-SUCCESS arm).  rets are consumed in
    call order.
  CGameObjectArray::ReleaseDeny 0x59a010 / ours: thiscall, 3 stack
    args (id, mode, -1), pop 12, arg_masks [None,None,0xff,None],
    default {'ret': 0}.  Its CALL/NO-CALL is part of the diff: an
    abandoned member must not release.
  CGameSprite::DropPath 0x6ff2f0 / DropSearchRequest 0x6ff320 /
    SetIdleSequence 0x707170 / ours map symbols: thiscall this-only,
    pop 0, arg_masks [0] (ours' sprite sits at +tp_pad, see below).
    DropPath's DOUBLE call is part of the diff: once by ClearActions
    (exe 0x4087bd, ours before the ctor) and once by the inlined ctor
    (exe 0x4087fa, ours inside CMessageStopActions' ctor body) -- the
    NULL-sprite set must drop exactly once.
  sprite vtable slots +0x6c (ClearActions(FALSE)) and +0x90
    (SetCurrAction(NULL_ACTION)) are called THROUGH the planted vptr
    on both sides (exe 0x40880c/0x408818 call [reg+slot]; ours'
    ClearActions is ?ClearActions@CGameAIBase@@UAEXH@Z, also
    virtual): the fixture fills the first 64 slots of each sprite
    blob with ONE mapped never-executed .text address registered as
    the stub 'sprite_vcall' per side (exe 0x599a50 = GetShare's slot;
    ours the GetShare map symbol), so any slot the images read lands
    on the same stub name; thiscall pop 4, arg_masks [0,0] (the
    NULL_ACTION static address differs per image).
  CMessageHandler::AddMessage(msg, FALSE) 0x4f7500 / ours: thiscall,
    pop 8, arg_masks [0, 0xffffffff, 0xffffffff] -- handler this
    masked (known CBaldurChitin layout delta: exe leas +0x4980 inline,
    ours' getter leas +0x49A4; LEA only, no deref); the msg pointer
    and the FALSE bool compare raw.
  operator new 0x7fc95b / ours ??2@YAPAXI@Z: cdecl pop 0, one ret per
    SUCCESS member (the 0xc message block; both images write the same
    object address).
  ours-only inline_ok stubs: CMessageStopActions ctor
    ??0CMessageStopActions@@QAE@HHPAVCGameSprite@@@Z and CMessage
    base ctor ??0CMessage@@QAE@HH@Z (no-op if ours inlines them);
    @__security_check_cookie@4.

Message blocks sit on the scratch HEAP: region 'heap' writes replay
in final_state, so the constructed message is compared field-by-field
(caller/target at +4/+8 = member id on both sides; vptr stores are
zapped by 'vptr_norm': True).  The inlined ctor's m_targetPoint
stores (exe +0x5694/+0x5698) land INSIDE the preseeded sprite blobs:
ours' sprite pointer is padded (pobj = sprite + 0x5694 - our
m_targetPoint offset) so the stores hit the identical absolute heap
addresses (c4091b0 m_id-pad precedent; src/CGameSprite.h pins the
0x5694 layout, so a drift would surface as a DIFF, which is the
point).

Layout reconciliation (setup only, c408660/c4091b0 precedent): exe
side frozen listing literals (list head this+0xa, m_targetPoint
+0x5694/+0x5698, array chitin+0x1c54+0x372c, constants
0x85186c/70/71/73); ours resolves the list head (m_memberList+4),
CGameSprite m_targetPoint, CBaldurChitin::m_pObjectGame,
CInfGame::m_cObjectArray and the four constants live from the build
PDB / named map symbols.  The CGameObjectArray constants are real
out-of-class statics on both sides (non-foldable: ours loads its own
cells), so both images' cells are planted with the same values
(SUCCESS 0 / SHARED 4 / DENIED 5 / THREAD_ASYNCH 4).

Undriven arms, by design: the deny-forever loop (infinite SHARED/
DENIED retries -- would not terminate an emu run), the exe's
operator-new-returns-NULL arm (0x4087dc je 0x408839 -> AddMessage
(NULL, FALSE); ours' operator new cannot return NULL, so the arm is
not expressible without UB), the CInfGame NULL-deref when no game is
loaded, and the GetDeny/ReleaseDeny internals (stubbed above).

Precedents: c4091b0 (the CAIGroup+share loop + AddMessage shape this
case clones, incl. the locked-lane/IAT kit omission -- no CString
code runs here), c408660 (the sibling walk WITHOUT the INVALID_INDEX
skip -- its 0xc0-byte body has no 851878 reference), c42f750
(rets_writes out-slot).

Expected verdict: EQUAL per set ('returns' is 'void' so EAX is not
compared); order-only ctor drift degrades to EQUAL(state) with equal
replayed message bytes.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CAIGroup::ClearActions',
    'short': 'CAIGroup::ClearActions',
    'exe': 0x408720,
    'ours': 'CAIGroup::ClearActions',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gdn_orig': 0x599C70,      # CGameObjectArray::GetDeny
        'gdn_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rdn_orig': 0x59A010,      # CGameObjectArray::ReleaseDeny
        'rdn_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'addmsg_orig': 0x4F7500,   # CMessageHandler::AddMessage(msg, BOOL)
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'dp_orig': 0x6FF2F0,       # CGameSprite::DropPath
        'dp_ours': ('map', '?DropPath@CGameSprite@@QAEXXZ'),
        'dsr_orig': 0x6FF320,      # CGameSprite::DropSearchRequest
        'dsr_ours': ('map', '?DropSearchRequest@CGameSprite@@QAEXXZ'),
        'sis_orig': 0x707170,      # CGameSprite::SetIdleSequence
        'sis_ours': ('map', '?SetIdleSequence@CGameSprite@@QAEXXZ'),
        'vcall_orig': 0x599A50,    # never-executed .text slot for the
        'vcall_ours': ('map',      # planted vtable fill
                       '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'newobj_orig': 0x7FC95B,   # operator new
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

SETS = {
    'empty': {'ids': [], 'behs': []},
    'single': {'ids': [5], 'behs': [['ok']]},
    'multi': {'ids': [5, 9, 13, 1], 'behs': [['ok']] * 4},
    'retry': {'ids': [7], 'behs': [['shr', 'shr', 'ok']]},
    'denied': {'ids': [7], 'behs': [['shr', 'den', 'ok']]},
    'miss': {'ids': [7], 'behs': [['miss']]},
    'mixed': {'ids': [7, 11], 'behs': [['miss'], ['ok']]},
    'nullsprite': {'ids': [7], 'behs': [['oknull']]},
    'skip': {'ids': [0xFFFFFFFF], 'behs': [[]]},
    'skipmix': {'ids': [0xFFFFFFFF, 5], 'behs': [[], ['ok']]},
    'extreme': {'ids': [0x80000000], 'behs': [['ok']]},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    ids = inp['ids']
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    this = blk_alloc(CASE['this_size'])
    nodes = [blk_alloc(12) for _ in ids]
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image layout seams: the exe side is frozen (listing); ours
    # resolves live from the build PDB (c408660/c4091b0 precedent).
    EXE_HEAD = 0xA                 # CAIGroup m_memberList.m_pNodeHead
    EXE_TP = 0x5694                # CGameSprite m_targetPoint.x
    EXE_ARRAY_OFF = 0x372C         # CInfGame m_cObjectArray
    EXE_GAME_IN_CHITIN = 0x1C54    # CBaldurChitin m_pObjectGame

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        tp_off = layout.our_offsets(pdb, 'CGameSprite')['m_targetPoint'][0]
        head = (layout.our_offsets(pdb, 'CAIGroup')
                ['m_memberList'][0] + 4)
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
        tp_pad = EXE_TP - tp_off
    else:
        head = EXE_HEAD
        tp_pad = 0
        game_in_chitin, game_pad = EXE_GAME_IN_CHITIN, 0

    # One sprite blob per member, big enough for the inlined ctor's
    # m_targetPoint stores; ours' pobj is padded so those stores hit
    # the identical absolute heap addresses on both images.
    sprites = [m.preseed_heap(0x5700, b'\x00' * 0x56FF, 0) for _ in ids]
    pobjs = [sp + tp_pad for sp in sprites]

    # Per-call GetDeny outcome plan, member by member: 'ok' = SUCCESS +
    # out the member's sprite, 'oknull' = SUCCESS + out NULL (drives
    # the ctor's NULL-guard arm: DropPath once, no inner calls),
    # 'shr'/'den' = one SHARED/DENIED retry of the SAME member, 'miss'
    # = ret 2, no out-write, member abandoned.  INVALID_INDEX members
    # carry an empty beh list on purpose: the skip guard fires BEFORE
    # the deny handshake, so no GetDeny call is consumed for them.
    plan = []                          # (ret, member-index, out-value)
    for mi, beh in enumerate(inp['behs']):
        for step in beh:
            if step == 'ok':
                plan.append((0, mi, pobjs[mi]))
            elif step == 'oknull':
                plan.append((0, mi, 0))
            elif step == 'shr':
                plan.append((4, mi, pobjs[mi]))
            elif step == 'den':
                plan.append((5, mi, pobjs[mi]))
            else:
                plan.append((2, mi, 0))
    n_msgs = sum(1 for r, _, _ in plan if r == 0)
    msgs = [m.preseed_heap(0xC, b'\x00' * 0xB, 0) for _ in range(n_msgs)]

    # -- fixture planting ----------------------------------------------
    # CAIGroup list nodes; head NULL for the empty set.
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0,
                                         ids[i] & 0xFFFFFFFF))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))
    # CList m_nCount (list_off+0xc = head+8): the IsEmpty() guard reads
    # it FIRST (exe 0x408735 cmp [ecx+0x12],0) -- without it both
    # images exit before the walk.
    m.uc.mem_write(this + head + 8, struct.pack('<I', len(ids)))

    # Globals.  ours plants game+pad into the chitin so the
    # GetObjectGame/GetObjectArray accessor leaves land on the same
    # array address as the exe's inline lea chain (the stub compares
    # GetDeny/ReleaseDeny's `this`).
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
    else:
        suc = addrs['suc_ours']
        shr = addrs['shr_ours']
        den = addrs['den_ours']
        ta = addrs['ta_ours']
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))        # SUCCESS
    m.uc.mem_write(shr, bytes([4]))        # retry state 1
    m.uc.mem_write(den, bytes([5]))        # retry state 2
    m.uc.mem_write(ta, bytes([4]))         # THREAD_ASYNCH (both load
    # their own out-of-class static cell -- non-foldable on both).

    # Planted sprite vtables: the vptr is SELF-REFERENTIAL -- [po] = po
    # (the table base is the object base) and every slot +4..+0x100
    # holds the side's own never-executed .text address registered as
    # 'sprite_vcall', so exe [+edx+0x6c]/[+eax+0x90] and ours' slots
    # all resolve to the same stub name.  Slot 0 doubles as the vptr
    # and is never called through.
    for po in sorted(set(pobjs)):
        m.uc.mem_write(
            po, struct.pack('<64I', *([po] + [a('vcall')] * 63)))

    # -- stubs ----------------------------------------------------------
    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    stub('AddMessage', a('addmsg'), 'thiscall', 2, 8,
         arg_masks=[0, 0xFFFFFFFF, 0xFFFFFFFF], default={'ret': 0})
    stub('CGameSprite::DropPath', a('dp'), 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0})
    stub('CGameSprite::DropSearchRequest', a('dsr'), 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0})
    stub('CGameSprite::SetIdleSequence', a('sis'), 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0})
    stub('sprite_vcall', a('vcall'), 'thiscall', 1, 4,
         arg_masks=[0, 0], default={'ret': 0})
    if n_msgs:
        stub('??2', a('newobj'), 'cdecl', 1, 0, rets=msgs)
    if side == 'ours':
        # NO stub on the CMessageStopActions ctor: the exe runs the
        # whole ctor INLINED inside ClearActions (0x4087de-0x408831;
        # standalone body at 0x4F6480 -- identical op sequence), so
        # intercepting ours' out-of-line frame would suppress exactly
        # the writes and calls the exe side performs (msg vtable +
        # caller/target stores, then the pSprite reset).  Let ours'
        # real ctor (and its CMessage base ctor) execute; only the
        # /GS cookie check is neutralized.
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': a('gdn'), 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None], 'default': {'ret': 0}}
    if plan:
        gd['rets'] = [r for r, _, _ in plan]
        gd['rets_writes'] = [[] if r == 2 else [(2, [v])]
                             for r, _, v in plan]
    m.add_stub(gd)

    stub('CGameObjectArray::ReleaseDeny', a('rdn'), 'thiscall', 3, 12,
         default={'ret': 0}, arg_masks=[None, None, 0xFF, None])
    return m

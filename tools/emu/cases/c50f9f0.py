"""0x50F9F0 CMessageStopActions::Run(), emulated against our port of the
same method (src/CMessage.cpp CMessageStopActions::Run).

Shape (exe 0x50F9F0.., docs/evidence/50F9F0.md decompile; ours
?Run@CMessageStopActions@@UAEXXZ): the stop-actions message.  Resolve
m_targetId ([this+4], in_ECX[1]) through CGameObjectArray::GetDeny
(m_targetId, THREAD_ASYNCH, &pObj, INFINITE -- retry while
SHARED [0x851870] / DENIED [0x851871]); a non-SUCCESS status returns
bare (no type check, no ReleaseDeny).  On SUCCESS [0x85186C]:
pObj->GetObjectType() (vtable slot 1); TYPE_SPRITE (byte 0x31) runs
the full sprite arm -- DropPath (0x6FF2F0), DropSearchRequest
(0x6FF320), ClearActions(FALSE) (vtable slot 0x6C), SetCurrAction
(&CAIAction::NULL_ACTION) (vtable slot 0x90), SetIdleSequence
(0x707170), m_targetPoint.x/y = -1 ([pObj+0x5694]/+0x5698 dwords);
otherwise any type with bit 0 set (TYPE_AIBASE) runs just
ClearActions(FALSE) + SetCurrAction.  ReleaseDeny in every SUCCESS
arm.  Returns void.  Fixture = c50f7b0's deny seam with a
sprite-shaped target (c50d6f0 lineage).

Waivers, listing-verified (docs/evidence/50F9F0.md; fixture = c50f7b0
deny seam + preseed_heap target block):
1.  Game/array accessors: the exe inlines [g_pBaldurChitin]+0x1C54 and
    the +0x372C array arithmetic; ours calls CBaldurChitin::
    GetObjectGame + CInfGame::GetObjectArray -- ours-only inline_ok
    stubs; ours' game pointer carries game_pad = 0x372C minus the live
    m_cObjectArray offset so the stubbed array return lands on the
    exe's inlined receiver (c405a10 class).  GetDeny/ReleaseDeny
    receivers compare for real.
2.  vtable dispatch: both sides call GetObjectType (slot 1),
    ClearActions (slot 0x6C) and SetCurrAction (slot 0x90) through the
    planted vtable.  The exe's slot 1 points at the dead-code pocket
    0x431231 inside 0x431140 (the never-taken operator-new arm,
    c431140 waiver 6 -- nothing executes there, only the hook fires),
    ours' slot at the real function; slot 0x6C is planted with exe
    CGameAIBase::ClearActions 0x44D640 (one of two sibling copies,
    0x463740 the other -- the fixture plant, not the exe's literal
    slot value, is what runs) and slot 0x90 with exe
    CGameSprite::SetCurrAction 0x7338E0 for every set even where a
    non-sprite type would really dispatch to the base override.  The
    stubs are name-matched so the calls compare.
3.  This-field offsets: field_mapped (exe m_targetId at +4 per the
    header comments; ours the live PDB offset).
4.  Status/type byte constants: the retry loop reloads the
    CGameObjectArray status statics every pass (exe 0x85186C/70/71/73,
    ours the named statics) -- seeded identically 0/4/5/0; the type
    tests compare the immediates 0x31 / & 1 in the exe and reload
    ?TYPE_SPRITE@CGameObject@@2EB / ?TYPE_AIBASE@CGameObject@@2EB in
    ours -- seeded 0x31 / 0x01.
5.  GetDeny seam: the THREAD_ASYNCH byte slot is masked 0xFF (ours
    loads cl from THREAD_ASYNCH over a dirty ECX, the exe zeroes the
    register first); the &ppObj slots are masked 0 -- the exe reuses a
    stack slot for the out pointer, ours a local -- and the stub
    delivers the target pointer INTO that slot via 'writes'.  The id
    arg ([this+4]) and the receiver compare for real.
6.  SetCurrAction's &CAIAction::NULL_ACTION arg is masked 0: the sides
    pass their own DAT_008c6118-class statics at different addresses.
    ClearActions' BOOL arg (0) compares for real.
7.  m_targetPoint: the runtime -1/-1 stores are compared through the
    preseed_heap block at each side's own CGameSprite::m_targetPoint
    offset (exe 0x5694/0x5698; ours live PDB; the CPoint x/y sub-offset
    0/4 is common to both -- CPoint is a shared struct).

Undriven: non-retry non-DELETED GetDeny statuses (3/1 -- same bare
return exit as the driven DELETED set); GetDeny SUCCESS with the
target pointer NULL would fault identically on both sides and is not
driven.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (docs/evidence/50F9F0.md)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame, read inline
EXE_ARRAY = 0x372C         # CInfGame m_cObjectArray (receiver arithmetic)
EXE_TARGET_POINT = 0x5694  # CGameSprite::m_targetPoint (x; y at +4)
EXE_SUC = 0x85186C
EXE_SHR = 0x851870
EXE_DEN = 0x851871
EXE_TA = 0x851873
TYPE_SPRITE_EXE = 0x31

CASE = {
    'name': 'CMessageStopActions::Run',
    'short': 'stop-actions message: GetDeny the target (retry while '
             'SHARED/DENIED, bare return when not SUCCESS), TYPE_SPRITE '
             'runs the full sprite arm (DropPath/DropSearchRequest/'
             'ClearActions/SetCurrAction/SetIdleSequence, m_targetPoint '
             '-1), TYPE_AIBASE types just ClearActions+SetCurrAction, '
             'then ReleaseDeny',
    'exe': 0x50F9F0,
    'ours': ('map', '?Run@CMessageStopActions@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageStopActions',
    'this_size': 0x10,
    'members': ('m_targetId',),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        # vtable-dispatched: exe slot 1 pocket / slot 0x6C / slot 0x90
        # (waiver 2)
        'got_orig': 0x431231,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'ca_orig': 0x44D640,
        'ca_ours': ('map', '?ClearActions@CGameAIBase@@UAEXH@Z'),
        'sca_orig': 0x7338E0,
        'sca_ours': ('map', '?SetCurrAction@CGameSprite@@UAEXABVCAIAction@@@Z'),
        # direct sprite-method calls
        'dp_orig': 0x6FF2F0,
        'dp_ours': ('map', '?DropPath@CGameSprite@@QAEXXZ'),
        'dsr_orig': 0x6FF320,
        'dsr_ours': ('map', '?DropSearchRequest@CGameSprite@@QAEXXZ'),
        'sis_orig': 0x707170,
        'sis_ours': ('map', '?SetIdleSequence@CGameSprite@@QAEXXZ'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': EXE_SUC,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': EXE_SHR,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': EXE_DEN,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': EXE_TA,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # ours reloads the type byte statics; the exe compares the
        # immediates (waiver 4)
        'ts_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'tab_ours': ('map', '?TYPE_AIBASE@CGameObject@@2EB'),
        # ours-only inline_ok seams (exe inlines the derefs, waiver 1)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'oa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x400)     # never dereferenced: receiver arithmetic only
    vtbl = blk_alloc(0xA0)      # slots 1 / 0x6C / 0x90
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    spr = m.preseed_heap(0x56A0, b'', 0)  # sprite-shaped target: tracked
    # so the runtime m_targetPoint -1/-1 stores land in final state

    off = ctx['off'][side]
    t_rel = off['m_targetId']

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        tp_rel = layout.our_offsets(pdb, 'CGameSprite')['m_targetPoint'][0]
        array_rel = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = EXE_ARRAY - array_rel
    else:
        tp_rel = EXE_TARGET_POINT
        game_pad = 0

    # ours' game pointer carries the pad so the stubbed GetObjectArray
    # return lands on the exe's inlined game+0x372C receiver (waiver 1)
    game_ptr = game + game_pad
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_CHITIN_GAME, pack('<I', game_ptr))

    # this fields at both sides' own offsets (waiver 3)
    m.uc.mem_write(this + t_rel, pack('<I', inp['target']))

    # vtable: slots 1 / 0x6C / 0x90 (waiver 2); the sprite's vtable
    # pointer itself is a build-time input, the runtime m_targetPoint
    # store is what the final-state compare sees (waiver 7)
    m.uc.mem_write(spr, pack('<I', vtbl))
    m.uc.mem_write(vtbl + 0x04, pack('<I', addrs['got_' + side]))
    m.uc.mem_write(vtbl + 0x6C, pack('<I', addrs['ca_' + side]))
    m.uc.mem_write(vtbl + 0x90, pack('<I', addrs['sca_' + side]))

    # status byte constants the retry loop reloads every pass + the
    # type bytes ours reloads (exe compares the immediates, waiver 4)
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))
    if side == 'ours':
        m.uc.mem_write(addrs['ts_ours'], bytes([TYPE_SPRITE_EXE]))
        m.uc.mem_write(addrs['tab_ours'], bytes([1]))

    gdd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
           'addr': addrs['gd_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16,
           # ta byte: ours full ECX after a byte mov; &ppObj: caller slot
           # differs, target delivered via writes (waiver 5)
           'arg_masks': [None, None, 0xFF, 0, None],
           'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gdd['rets'] = list(inp['gd'])
    m.add_stub(gdd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': inp['got']}})

    # vtable slot 0x6C ClearActions(FALSE): BOOL arg compares
    m.add_stub({'name': 'CGameAIBase::ClearActions', 'kind': 'code',
                'addr': addrs['ca_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})

    # vtable slot 0x90 SetCurrAction(&NULL_ACTION): the pointer arg is
    # each side's own static (waiver 6)
    m.add_stub({'name': 'CGameSprite::SetCurrAction', 'kind': 'code',
                'addr': addrs['sca_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})

    for nm, label in (('dp', 'CGameSprite::DropPath'),
                      ('dsr', 'CGameSprite::DropSearchRequest'),
                      ('sis', 'CGameSprite::SetIdleSequence')):
        m.add_stub({'name': label, 'kind': 'code',
                    'addr': addrs[nm + '_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}})

    if side == 'ours':
        # exe inlines both (waiver 1)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['oa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr + array_rel},
                    'inline_ok': True})

    return m


BASE = dict(gd='ok', got=TYPE_SPRITE_EXE, target=0x33)

SETS = {
    # non-SUCCESS status -> bare return: no type check, no sprite arm,
    # no ReleaseDeny
    'deny-deleted': dict(BASE, gd=[2]),
    # SHARED -> DENIED -> SUCCESS retries, then the full sprite arm
    'deny-retry-sprite': dict(BASE, gd=[4, 5, 0]),
    # plain SUCCESS sprite arm (same body off the default GetDeny ret)
    'sprite': dict(BASE),
    # non-sprite type with bit 0 set (TYPE_AIBASE): ClearActions +
    # SetCurrAction only, m_targetPoint untouched, ReleaseDeny fires
    'aibit': dict(BASE, got=0x21),
    # type with bit 0 clear (e.g. TYPE_STATIC 0x30): neither branch,
    # ReleaseDeny only
    'noncombatant': dict(BASE, got=0x30),
}

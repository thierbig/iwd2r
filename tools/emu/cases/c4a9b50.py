"""0x4A9B50 CGameEffectDamage::OnAddSpecific(pSprite).

The damage effect's OnAddSpecific tells the target who attacked it.  The
exe (0x4A9B50..0x4A9E23, ret 4) checks m_sourceID (this+0x10C) against
CGameObjectArray::INVALID_INDEX, takes a shared source object through
CGameObjectArray::GetShare (ability to retry on SHARED/DENIED), and when the
share succeeds:

  - a party-side source (GetAIType()->m_nEnemyAlly +4 <= EA_GOODCUTOFF,
    0x847C3B) whose target's +0x58C bit 0x200000 is clear sets that bit and
    calls CGameSprite::sub_6F50A0 on the target;
  - sends HitBy (CAITrigger 0x20 = 0x847DD8) with the source AI type and the
    damage type (m_dwFlags this+0x1C upper word) as a CMessageSetTrigger;
  - sends AttackedBy (CAITrigger 0x02 = 0x847D9C) with specific 0;
  - releases the source share.

Ours (map ?OnAddSpecific@CGameEffectDamage@@UAEXPAVCGameSprite@@@Z) matches
the same shape with the packed CGameEffect offsets (m_dwFlags +0x1C,
m_sourceID +0x10C).

Waivers / fixture notes:

 1. Object-array seam: the exe inlines CBaldurChitin::GetObjectGame
    ([g_pBaldurChitin+0x1C54]) and CInfGame::GetObjectArray
    (game+0x372C); ours calls both real out-of-line leaves.
    CBaldurChitin.m_pObjectGame is +0x1C54 on both; CInfGame.m_cObjectArray
    is +0x36F8 in our build PDB against the exe's +0x372C, so the planted
    CInfGame pointer carries game_pad = 0x372C - m_cObjectArray offset on
    the ours side only.  Both sides therefore pass the same receiver
    (game+0x372C) to GetShare/ReleaseShare, which are stubbed and recorded.
 2. GetShare is stub-seam only: out-param is a caller-stack slot (masked 0
    and filled through 'writes'), thread byte is masked 0xFF because ours
    loads the global THREAD_ASYNCH through a dirty ECX (exe zero-extends),
    and the source pointer is a fixed fixture blob.  rets drive the
    SHARED/DENIED retry loop and the non-SUCCESS early return.
 3. Message constructor seam: the exe builds CMessageSetTrigger inline
    (base vtable 0x847B40, m_targetId +4, m_sourceId +8, derived vtable
    0x847BB8, embedded CAITrigger at +0xC via 0x420DC0 then 0x466480);
    ours calls its real out-of-line CMessageSetTrigger ctor (0x66F3E0),
    whose inner CAITrigger pieces resolve through the same stubbed
    names.  vptr_norm zeroes the per-image vtable stores into the bump
    heap.  The inner pieces are stubbed plain (ctrs) and assign_ecx
    (operator=), matching c4cd650; the residual store order (exe inlines
    the base CMessage stores, ours calls CMessage::CMessage) is compiler
    order only, so the message bytes compare by final state.
 4. CAITrigger local 3-arg ctor (HitBy/AttackedBy), the embedded 2-arg
    ctor, operator= and the two side-specific cleanup destructors are
    stubbed.  The destructors are inline_ok (exe calls CString_Destruct
    0x7FCC1A six times, ours calls CAITrigger::~CAITrigger twice; neither
    writes).  The constructors/operator= are NOT inline_ok: their
    arguments are the HitBy/AttackedBy payload witness.
 5. Source object: pSource is a fixture block whose vtable +0x10 points to
    one shared code stub returning the CAIObjectType fixture.  Both sides
    make the same virtual GetAIType calls (receiver compared).
 6. Target sprite: one fixture block, with the per-side pSprite pointer
    shifted so the written +0x58C (exe) / +0x598 (ours) target bit lands
    on the same absolute fixture address; m_id is planted at the exe +0x5C
    and ours live PDB offset.  sub_6F50A0 is stubbed with its receiver
    masked (the pointer shift), recorded by name and count.
 7. Chitin trick (c4cd650): chitin bases differ by side so
    GetMessageHandler's pointer equals the exe's inlined
    g_pBaldurChitin+0x4980; AddMessage receives the same handler `this`
    on both sides and is recorded (2 args: message, 0).
 8. operator new is the shared bump_new stub on both sides, so the two
    0x62 CMessageSetTrigger allocations land at identical heap addresses
    and the zeroing writes compare; returns 'void' ignores EAX.
"""

import struct
from pathlib import Path

FIX = 0x13000000
FIX_SZ = 0x10000
EXE_SPR_FIELD = 0x58C
EXE_SPR_ID = 0x5C
EXE_CHITIN_GAME = 0x1C54
EXE_HANDLER = 0x4980
EXE_ARRAY_OFF = 0x372C
FIELD_ABS = FIX + 0x1000
HANDLER_ABS = FIX + 0x6000
P_SOURCE = FIX + 0x2000
VT_SOURCE = FIX + 0x2100
AIOBJ = FIX + 0x2200
GAME = FIX + 0x7000
STUB_PAGE = 0x61000000
AIV = STUB_PAGE + 0x200          # GetAIType vstub

CASE = {
    'name': 'CGameEffectDamage::OnAddSpecific',
    'short': 'DamageOnAddSpecific',
    'exe': 0x4A9B50,
    'ours': ('map', '?OnAddSpecific@CGameEffectDamage@@UAEXPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameEffectDamage',
    'this_size': 0x18C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map',
                    '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'trigctor_orig': 0x420D10,
        'trigctor_ours': ('map',
                          '??0CAITrigger@@QAE@FABVCAIObjectType@@H@Z'),
        'triginner_orig': 0x420DC0,
        'triginner_ours': ('map', '??0CAITrigger@@QAE@FH@Z'),
        'trigassign_orig': 0x466480,
        'trigassign_ours': ('map', '??4CAITrigger@@QAEAAV0@ABV0@@Z'),
        'cstrd_orig': 0x7FCC1A,
        'trigdtor_ours': ('map', '??1CAITrigger@@QAE@XZ'),
        'sub6f_orig': 0x6F50A0,
        'sub6f_ours': ('map', '?sub_6F50A0@CGameSprite@@QAEXXZ'),
        'inval_orig': 0x851878,
        'inval_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
    },
    'returns': 'void',
}


def _geo(side, pe, pdb):
    if side == 'orig':
        return {'spr_field': EXE_SPR_FIELD, 'spr_id': EXE_SPR_ID,
                'chitin_game': EXE_CHITIN_GAME, 'handler': EXE_HANDLER,
                'array_off': EXE_ARRAY_OFF, 'game_pad': 0,
                'flags': 0x1C, 'source': 0x10C}
    import layout
    spr_field = layout.our_offsets(pdb, 'CGameSprite')['field_58C'][0]
    spr_id = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    chitin_game = ch['m_pObjectGame'][0]
    handler = ch['m_cMessageHandler'][0]
    array_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    ge = layout.our_offsets(pdb, 'CGameEffect')
    assert ge['m_dwFlags'] == (0x1C, 4), ge['m_dwFlags']
    assert ge['m_sourceID'] == (0x10C, 4), ge['m_sourceID']
    return {'spr_field': spr_field, 'spr_id': spr_id,
            'chitin_game': chitin_game, 'handler': handler,
            'array_off': array_off,
            'game_pad': EXE_ARRAY_OFF - array_off,
            'flags': ge['m_dwFlags'][0], 'source': ge['m_sourceID'][0]}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    tgt_slot = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('tgt', tgt_slot, 4, 'val')])
    m.uc.mem_map(FIX, FIX_SZ)
    geo = _geo(side, pe, Path(pe.path).with_suffix('.pdb'))

    # the effect: source id and flags (identical offsets both sides;
    # note the header's CGameEffectBase comment is base-relative, the
    # live exe/PDB member sits at +0x1C after the CGameEffect vptr)
    m.uc.mem_write(this + geo['source'], pack('<i', inp['source_id']))
    m.uc.mem_write(this + geo['flags'], pack('<I', inp['flags']))

    # target sprite: shift the pointer per side so the target bit write
    # (+0x58C exe / live PDB ours) is the same absolute fixture address
    sprite = FIELD_ABS - geo['spr_field']
    m.set_arg('tgt', 0, pack('<I', sprite))
    m.uc.mem_write(FIELD_ABS,
                   pack('<I', inp.get('field58c', 0)))
    m.uc.mem_write(sprite + geo['spr_id'], pack('<I', inp['target_id']))

    # source object + CAIObjectType fixture (enemy-ally byte at +4)
    m.uc.mem_write(P_SOURCE, pack('<I', VT_SOURCE))
    m.uc.mem_write(VT_SOURCE + 0x10, pack('<I', AIV))
    m.uc.mem_write(AIOBJ + 4, bytes([inp['ea'] & 0xFF]))

    # chitin / game chain: handler address is identical on both sides;
    # the ours-side CInfGame pointer carries the array-offset pad so both
    # sides compute the same CGameObjectArray receiver (game+0x372C)
    chitin = HANDLER_ABS - geo['handler']
    assert FIX <= chitin < FIX + FIX_SZ, hex(chitin)
    assert FIX <= chitin + geo['chitin_game'] < FIX + FIX_SZ, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + geo['chitin_game'],
                   pack('<I', GAME + geo['game_pad']))

    # immutable status constants (0 SUCCESS / 4 SHARED / 5 DENIED / 0
    # THREAD_ASYNCH, -1 INVALID_INDEX) are image data on both sides;
    # assert them live instead of planting.
    inv_key = 'inval_orig' if side == 'orig' else 'inval_ours'
    assert bytes(m.uc.mem_read(addrs[inv_key], 4)) == pack('<i', -1)

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    rets = inp.get('share_rets')
    if rets is not None:
        gs['default'] = {'writes': [(2, [P_SOURCE])], 'ret': 0}
        gs['rets'] = list(rets)
    elif inp.get('share_ret', 0):
        gs['default'] = {'ret': inp['share_ret']}
    else:
        gs['default'] = {'writes': [(2, [P_SOURCE])], 'ret': 0}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new', 'ret': 0,
                'inline_ok': True})

    # local trigger / embedded trigger / operator= calls (payload witness)
    for nm, key, nargs, pop, action in (
            ('CAITrigger::CAITrigger', 'trigctor', 3, 12, 'plain'),
            ('CAITrigger::CAITrigger(embedded)', 'triginner', 2, 8,
             'plain'),
            ('CAITrigger::operator=', 'trigassign', 1, 4,
             'assign_ecx')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': nargs, 'pop': pop, 'action': action,
                    'ret': 'ecx'})

    # cleanup destructors: side-specific count/name, inline_ok
    m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                'addr': addrs['cstrd_orig'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                'inline_ok': True} if side == 'orig' else
               {'name': 'CAITrigger::~CAITrigger', 'kind': 'code',
                'addr': addrs['trigdtor_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                'inline_ok': True})

    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})

    m.add_stub({'name': 'CGameSprite::sub_6F50A0', 'kind': 'code',
                'addr': addrs['sub6f_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': AIV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': AIOBJ}})
    return m


_BASE = dict(source_id=0x00071234, target_id=0x00005678, flags=0,
             field58c=0x5, ea=0x05)

SETS = {
    # INVALID_INDEX source: immediate return, no calls, no writes
    'invalid-source': dict(_BASE, source_id=-1),
    # GetShare fails (DELETED=2): one GetShare call, then plain return
    'share-fail': dict(_BASE, share_ret=2),
    # enemy-side source (EA 0x30 > GOODCUTOFF): two triggers, no target bit
    'enemy-source': dict(_BASE, ea=0x30, flags=0x00200000),
    # party-side source (EA 0x05 <= cutoff), bit clear, SHARED->DENIED->
    # SUCCESS retry, damage type 0x10: target bit + sub_6F50A0 + triggers
    'party-source': dict(_BASE, ea=0x05, field58c=0x5, flags=0x00100000,
                         share_rets=[4, 5, 0]),
    # target already hostile (bit set): skip the EA check/sub_6F50A0,
    # still send both triggers (specific 0x80 from flags>>16)
    'already-hostile': dict(_BASE, ea=0x05, field58c=0x00200005,
                            flags=0x00800000),
}

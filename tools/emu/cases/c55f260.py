"""0x55F260 IcewindCGameEffectVampiricTouch::ApplyEffect(this,
CGameSprite*) -- opcode 241, vampiric touch

Evidence docs/evidence/55F260.md, listing read from the vanilla exe
(0x55F260-0x55F510).  Shape: nAmount = m_effectAmount (+0x18), then one
draw per m_numDice (+0x34): rand() % m_diceSize (+0x38) (a dice size of 0
contributes 0, not a draw) plus 1; capped at the sprite's base hit points
((short) [sprite+0x5C0], 0x55F3?? `cmpw`).  GetDeny 0x599C70
(m_sourceID +0x10C, THREAD_ASYNCH, &pSource, INFINITE); a non-SUCCESS
return skips the body and still sets done.  m_dwFlags (+0x1C):
  0: sub_585380(pSprite, 0, 0, nAmount, m_spellLevel, 0), caster level
     (m_casterLevel +0xC4), sprite AddEffect vcall [sprvt+0x78]
     (effect, byte [0x8485E8], 0, 1), feedback sub_584880(pSprite, 4392,
     0), then new (0x10) CMessageAddEffect(CreateEffectHitPoints(pSource,
     nAmount, 350, m_spellLevel, 1), sprite id (+0x5C), m_sourceID)
     queued with CMessageHandler::AddMessage 0x4F7500, and
     sub_584880(pSource, 4391, nAmount);
  1: the two sides swapped (4391 for the sprite, 4392 for the source).
  Other values assert (line 1580).  ReleaseDeny 0x59A010; done; TRUE.

Ours (src/IcewindCGameEffects.cpp:765) is the same arm for arm.  The
exe reads the base hit points inline at +0x5C0; ours calls GetBaseStats()
(non-virtual) -> m_baseStats.m_hitPoints, which lives at a different
sprite offset (0x5FC + 0x1C), so the cap value is planted per side.

Fixture: the effect `this` with the synthetic AddEffect vtable on the
sprite (+0x78) and GetPos unused; the sprite's m_pArea/m_id from the
per-side CGameObject offsets; the base hit points at [sprite+0x5C0] (exe)
and m_baseStats+m_hitPoints (ours, live from the PDB); the object array
through the g_pBaldurChitin -> m_pObjectGame seam (chitin parked inside
the game block, c572960 precedent).  GetDeny/ReleaseDeny,
sub_585380/sub_584880 and CreateEffectHitPoints are stubs; rand is the
same deterministic rets sequence on both sides.  The message goes through
operator_new 'bump_new' (size 0x10 both sides) so its three data fields
are compared in the heap lane with the two sides' vtable stores
normalized (vptr_norm).

MEASURED (oracle emu, 2026-12-13, build 3c71396e): all 6 sets EQUAL --
set6-deny-miss plain EQUAL, set1..set5 EQUAL(state) (the message block's
ctor stores replay in a different order; its three data fields, the
call log and the return agree).
"""

import struct

EF = {'m_spellLevel': 0x14, 'm_effectAmount': 0x18, 'm_dwFlags': 0x1C,
      'm_numDice': 0x34, 'm_diceSize': 0x38, 'm_casterLevel': 0xC4,
      'm_sourceID': 0x10C, 'm_done': 0x110}
EXE_HITPOINTS = 0x5C0          # (short) [sprite+0x5C0] in the listing

CASE = {
    'name': 'IcewindCGameEffectVampiricTouch::ApplyEffect',
    'short': 'VampiricTouch::ApplyEffect',
    'exe': 0x55F260,
    'ours': ('map', '?ApplyEffect@IcewindCGameEffectVampiricTouch@@'
             'UAEHPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': None,          # identical layout both sides (0x48C310)
    'this_size': 0x190,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u32',
    'extra': {
        'dmg_orig': 0x585380,
        'dmg_ours': ('map', '?sub_585380@IcewindMisc@@SAPAVCGameEffect@@'
                     'PAVCGameObject@@IIHEI@Z'),
        'hp_orig': 0x5858D0,
        'hp_ours': ('map', '?CreateEffectHitPoints@IcewindMisc@@'
                    'SAPAVCGameEffect@@PAVCGameObject@@HIEE@Z'),
        'fb_orig': 0x584880,
        'fb_ours': ('map', '?sub_584880@IcewindMisc@@SAXPAVCGameSprite@@IH@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@'
                        'QAEFPAVCMessage@@H@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@'
                    'QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    AEV = STUB_PAGE + 0x700

    this = blk_alloc(0x190)
    spr = blk_alloc(0x2000)       # spans the exe's +0x5C0 and ours' 0x618
    sprvt = blk_alloc(0x100)
    src = blk_alloc(0x100)
    effs = [blk_alloc(0x190) for _ in range(2)]
    game = blk_alloc(0x3740)
    area = blk_alloc(0x10)

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        gap = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        arr = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        go = layout.our_offsets(pdb, 'CGameObject')
        area_rel, id_rel = go['m_pArea'][0], go['m_id'][0]
        hp_rel = (layout.our_offsets(pdb, 'CGameSprite')['m_baseStats'][0]
                  + layout.our_offsets(pdb, 'CCreatureFileHeader')
                  ['m_hitPoints'][0])
    else:
        gap, arr = 0x1C54, 0x372C
        area_rel, id_rel = 0x12, 0x5C
        hp_rel = EXE_HITPOINTS
    chitin = game + 8 - gap

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x190,
                [('sprite', spr, 0, 'ref')])

    m.set_this(EF['m_dwFlags'], pack('<I', inp['flags']))
    m.set_this(EF['m_spellLevel'], pack('<I', inp['spellLevel']))
    m.set_this(EF['m_effectAmount'], pack('<I', inp['amount']))
    m.set_this(EF['m_numDice'], pack('<I', inp['numDice']))
    m.set_this(EF['m_diceSize'], pack('<I', inp['diceSize']))
    m.set_this(EF['m_casterLevel'], pack('<I', inp['casterLevel']))
    m.set_this(EF['m_sourceID'], pack('<i', inp['sourceID']))
    m.set_this(EF['m_done'], pack('<I', inp['done']))

    m.uc.mem_write(spr, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x78, pack('<I', AEV))
    m.uc.mem_write(spr + area_rel, pack('<I', area))
    m.uc.mem_write(spr + id_rel, pack('<i', inp['spriteId']))
    m.uc.mem_write(spr + hp_rel, pack('<h', inp['hitPoints']))

    m.uc.mem_write(game + 8, pack('<I', game))
    m.uc.mem_write(game + arr, pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))

    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'rets': list(inp.get('rands') or ()),
                'default': {'ret': 7}})

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, None, None]}
    if inp.get('deny') == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [src])], 'ret': 0}
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameAIBase::AddEffect', 'kind': 'code',
                'addr': AEV, 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'IcewindMisc::sub_585380', 'kind': 'code',
                'addr': addrs['dmg_' + side], 'conv': 'cdecl',
                'nargs': 6, 'pop': 0, 'default': {'ret': effs[0]}})
    m.add_stub({'name': 'IcewindMisc::CreateEffectHitPoints', 'kind': 'code',
                'addr': addrs['hp_' + side], 'conv': 'cdecl',
                'nargs': 5, 'pop': 0, 'default': {'ret': effs[1]}})
    m.add_stub({'name': 'IcewindMisc::sub_584880', 'kind': 'code',
                'addr': addrs['fb_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'default': {'ret': 0}})

    # the message block lands in the scratch heap (bump_new): its data
    # fields compare in the final state, the vtable stores normalize
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})

    # CMessageHandler::AddMessage(this=&chitin.m_cMessageHandler, msg, 0);
    # the handler address is a per-side literal, so mask `this`
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, 0xFF],
                'default': {'ret': 0}})
    return m


SETS = {
    # dead-free body, type 0, three dice: 3 rand draws
    'set1-type0':     dict(flags=0, spellLevel=3, amount=2, numDice=3,
                           diceSize=6, casterLevel=7, sourceID=0x21,
                           done=0, spriteId=0x77, hitPoints=1000,
                           rands=(3, 5, 1)),
    # type 1: the same draws with the two feedback sides swapped
    'set2-type1':     dict(flags=1, spellLevel=5, amount=0, numDice=2,
                           diceSize=8, casterLevel=11, sourceID=0x22,
                           done=1, spriteId=0x78, hitPoints=1000,
                           rands=(7, 0)),
    # the cap: amount + dice exceed the sprite's hit points
    'set3-capped':    dict(flags=0, spellLevel=1, amount=50, numDice=2,
                           diceSize=10, casterLevel=1, sourceID=0x23,
                           done=0, spriteId=0x79, hitPoints=9,
                           rands=(9, 9)),
    # dice size 0 draws nothing (both sides skip rand)
    'set4-nodice':    dict(flags=1, spellLevel=0, amount=7, numDice=4,
                           diceSize=0, casterLevel=0, sourceID=-1,
                           done=0, spriteId=-1, hitPoints=1),
    # negative base hit points: the cap clamps to a negative amount
    'set5-negative':  dict(flags=0, spellLevel=2, amount=1, numDice=1,
                           diceSize=4, casterLevel=2, sourceID=0x24,
                           done=0, spriteId=0x7A, hitPoints=-5,
                           rands=(0,)),
    # the deny miss: done, no effects, no release
    'set6-deny-miss': dict(flags=0, spellLevel=2, amount=1, numDice=1,
                           diceSize=4, casterLevel=2, sourceID=0x25,
                           done=0, spriteId=0x7B, hitPoints=1000,
                           rands=(2,), deny='miss'),
}

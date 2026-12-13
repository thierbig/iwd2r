"""0x563F70 IcewindCGameEffectUmberHulkGaze::ApplyEffect(this,
CGameSprite*) -- opcode 256, the umber hulk gaze's projectile-area burst

Evidence docs/evidence/563F70.md, listing read from the vanilla exe
(0x563F70-0x5641D4).  Shape: IsDead 0x5851D0 (cdecl) -> done and TRUE;
else Copy vcall [vt+4] with m_duration = 7 (+0x24) and m_durationType =
word [0x8491B0] (4, +0x20), sprite AddEffect vcall [sprvt+0x78]
(copy, byte [0x8485E8], 1, 1); operator_new 0x7FC95B + CProjectileArea
ctor 0x56EDD0 (type 275 = 0x113), then the direct
CProjectileArea::TargetEnemy 0x5704E0 (pSprite).  Six effects, each with
the source resref SpIn994 (the literal at 0x8AF154) assigned through
CResRef::CResRef 0x78A990 + CResRef::operator= 0x78AC30: four
CreateEffectImmunitySpell 0x585990 with types 17, 27, 29 and 23
(duration 10, spell level 0, target type 2), a CreateEffectConfusion
0x585AE0 (m_effectAmount as the duration, m_spellLevel, save 16), and an
immunity with type 0 that takes m_effectAmount as its duration.  Each
goes into the projectile with the direct CProjectile::AddEffect
0x51EA90, then Fire [projvt+0x6C] (sprite->GetArea(), id, id, pos.x,
pos.y, 0, 0), m_done (+0x110) = TRUE, return TRUE.

Ours (src/IcewindCGameEffects.cpp:1390) is the same arm for arm; its
CGameEffect layout is byte-identical to the exe's (0x48C310 measured), so
every this-offset below is the same literal on both sides.

Fixture: as c563d30 -- the effect `this` with a synthetic vtable (Copy at
+4), the sprite with the synthetic vtable (GetPos +0x1C, AddEffect +0x78)
and its m_pArea/m_id at the per-side CGameObject offsets (exe
+0x12/+0x5C, ours live from the build PDB), the projectile block with a
synthetic vtable (Fire +0x6C), operator_new masked (ours' sizeof vs the
exe's 0x65E) returning that block, and the CProjectileArea ctor and
TargetEnemy stubs.  CreateEffectImmunitySpell/CreateEffectConfusion are
stubs returning six distinct planted effect blocks; the SpIn994 argument
is compared by CONTENT (arg_cstr) because both sides pass their own
image's string literal.  CResRef's ctor/operator= run real on both sides
(8 bytes both ways).

MEASURED (oracle emu, 2026-12-13, build 3c71396e): all 4 sets EQUAL --
set1-dead plain EQUAL, set2-live/set3-zero/set4-extremes EQUAL(state)
(the six effect blocks' field stores replay in a different order).
"""

import struct

EF = {'m_spellLevel': 0x14, 'm_effectAmount': 0x18, 'm_dwFlags': 0x1C,
      'm_durationType': 0x20, 'm_duration': 0x24, 'm_numDice': 0x34,
      'm_diceSize': 0x38, 'm_flags': 0x58, 'm_sourceRes': 0x90,
      'm_casterLevel': 0xC4, 'm_done': 0x110}

CASE = {
    'name': 'IcewindCGameEffectUmberHulkGaze::ApplyEffect',
    'short': 'UmberHulkGaze::ApplyEffect',
    'exe': 0x563F70,
    'ours': ('map', '?ApplyEffect@IcewindCGameEffectUmberHulkGaze@@'
             'UAEHPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': None,          # identical layout both sides (0x48C310)
    'this_size': 0x190,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'dead_orig': 0x5851D0,
        'dead_ours': ('map', '?IsDead@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
        'imm_orig': 0x585990,
        'imm_ours': ('map', '?CreateEffectImmunitySpell@IcewindMisc@@'
                     'SAPAVCGameEffect@@PAVCGameObject@@PBEIIEE@Z'),
        'conf_orig': 0x585AE0,
        'conf_ours': ('map', '?CreateEffectConfusion@IcewindMisc@@'
                      'SAPAVCGameEffect@@PAVCGameObject@@IEI@Z'),
        'ae_orig': 0x51EA90,
        'ae_ours': ('map', '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
        'te_orig': 0x5704E0,
        'te_ours': ('map', '?TargetEnemy@CProjectileArea@@'
                    'QAEXPAVCGameAIBase@@@Z'),
        'ctor_orig': 0x56EDD0,
        'ctor_ours': ('map', '??0CProjectileArea@@QAE@G@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    COPYV = STUB_PAGE + 0x700
    POSV = STUB_PAGE + 0x720
    AEV = STUB_PAGE + 0x740
    FIREV = STUB_PAGE + 0x760

    this = blk_alloc(0x190)
    spr = blk_alloc(0x100)
    sprvt = blk_alloc(0x100)
    effvt = blk_alloc(0x20)
    posblk = blk_alloc(0x10)
    copies = [blk_alloc(0x190) for _ in range(3)]
    proj = blk_alloc(0x700)
    projvt = blk_alloc(0x100)
    effs = [blk_alloc(0x190) for _ in range(6)]
    area = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x190,
                [('sprite', spr, 0, 'ref')])

    m.set_this(0, pack('<I', effvt))
    m.uc.mem_write(effvt + 0x04, pack('<I', COPYV))
    m.set_this(EF['m_spellLevel'], pack('<I', inp['spellLevel']))
    m.set_this(EF['m_effectAmount'], pack('<I', inp['amount']))
    m.set_this(EF['m_numDice'], pack('<I', inp['numDice']))
    m.set_this(EF['m_diceSize'], pack('<I', inp['diceSize']))
    m.set_this(EF['m_casterLevel'], pack('<I', inp['casterLevel']))
    m.set_this(EF['m_done'], pack('<I', inp['done']))
    m.set_this(EF['m_sourceRes'], inp['resref'].ljust(8, b'\0')[:8])

    if side == 'ours':
        import layout
        from pathlib import Path
        go = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                'CGameObject')
        area_rel, id_rel = go['m_pArea'][0], go['m_id'][0]
    else:
        area_rel, id_rel = 0x12, 0x5C
    m.uc.mem_write(spr, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x1C, pack('<I', POSV))
    m.uc.mem_write(sprvt + 0x78, pack('<I', AEV))
    m.uc.mem_write(spr + area_rel, pack('<I', area))
    m.uc.mem_write(spr + id_rel, pack('<i', inp['spriteId']))
    m.uc.mem_write(posblk, pack('<ii', inp['x'], inp['y']))

    m.uc.mem_write(proj, pack('<I', projvt))
    m.uc.mem_write(projvt + 0x6C, pack('<I', FIREV))

    m.add_stub({'name': 'IcewindMisc::IsDead', 'kind': 'code',
                'addr': addrs['dead_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': 1 if inp['dead'] else 0}})

    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': COPYV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': copies, 'default': {'ret': copies[0]}})

    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': posblk}})

    m.add_stub({'name': 'CGameAIBase::AddEffect', 'kind': 'code',
                'addr': AEV, 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': proj}})
    m.add_stub({'name': 'CProjectileArea::CProjectileArea', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': proj}})
    m.add_stub({'name': 'CProjectileArea::TargetEnemy', 'kind': 'code',
                'addr': addrs['te_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})

    # the resref argument is each side's own image literal: compare content
    m.add_stub({'name': 'IcewindMisc::CreateEffectImmunitySpell',
                'kind': 'code', 'addr': addrs['imm_' + side],
                'conv': 'cdecl', 'nargs': 6, 'pop': 0,
                'arg_cstr': [False, True, False, False, False, False],
                'rets': effs[:5], 'default': {'ret': effs[0]}})
    m.add_stub({'name': 'IcewindMisc::CreateEffectConfusion',
                'kind': 'code', 'addr': addrs['conf_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'default': {'ret': effs[5]}})

    m.add_stub({'name': 'CProjectile::AddEffect', 'kind': 'code',
                'addr': addrs['ae_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})

    m.add_stub({'name': 'CProjectile::Fire', 'kind': 'code',
                'addr': FIREV, 'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'default': {'ret': 0}})
    return m


SETS = {
    'set1-dead':    dict(dead=1, spellLevel=3, amount=2, numDice=1,
                         diceSize=6, casterLevel=7, resref=b'UMBHULK',
                         done=0, spriteId=0x1234, x=100, y=200),
    'set2-live':    dict(dead=0, spellLevel=3, amount=2, numDice=1,
                         diceSize=6, casterLevel=7, resref=b'UMBHULK',
                         done=0, spriteId=0x1234, x=100, y=200),
    'set3-zero':    dict(dead=0, spellLevel=0, amount=0, numDice=0,
                         diceSize=0, casterLevel=0, resref=b'', done=1,
                         spriteId=0, x=0, y=0),
    'set4-extremes': dict(dead=0, spellLevel=9, amount=0x7FFFFFFF,
                          numDice=3, diceSize=4, casterLevel=20,
                          resref=b'ABCDEFGH', done=0, spriteId=-1,
                          x=32767, y=-32768),
}

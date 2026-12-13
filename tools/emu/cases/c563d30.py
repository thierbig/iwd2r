"""0x563D30 IcewindCGameEffectSalamanderAura::ApplyEffect(this, CGameSprite*)
-- opcode 255, the salamander aura's projectile-area burst

Evidence docs/evidence/563D30.md, listing read from the vanilla exe
(0x563D30-0x563F50).  Shape: IsDead 0x5851D0 (cdecl, one arg) -> done and
return TRUE; else Copy vcall [vt+4] -> a fresh effect, m_duration = 7 at
+0x24, m_durationType = word [0x8491B0] (4) at +0x20, sprite AddEffect
vcall [sprvt+0x78] (copy, byte [0x8485E8], 1, 1).  operator_new 0x7FC95B
(0x65E) then the CProjectileArea ctor 0x56EDD0 (thiscall, one arg: the
area type 100).  m_dwFlags (+0x1C) selects the two effects:
  type 0: CreateEffectImmunitySpell(pSprite, this->m_sourceRes (+0x90),
          3, 10, 0, 2) and IcewindMisc::sub_5853B0(pSprite, m_numDice,
          m_diceSize, m_effectAmount, m_spellLevel, 0);
  type 1: the same with 25 and sub_5853E0, each also given
          this->m_casterLevel (+0xC4).
Each effect's m_sourceRes is assigned from this->m_sourceRes with the
exe's CResRef::operator= 0x78AC30 (the resref arg is this+0x90) and goes
into the projectile with the direct CProjectile::AddEffect 0x51EA90.
Then Fire [projvt+0x6C] (sprite->GetArea(), id, id, pos.x, pos.y, 0, 0)
and m_done (+0x110) = TRUE; returns TRUE.

Ours (src/IcewindCGameEffects.cpp:1315) is the same arm for arm; its
CGameEffect layout is byte-identical to the exe's (0x48C310 measured:
m_effectAmount +0x18, m_dwFlags +0x1C, m_spellLevel +0x14, m_numDice
+0x34, m_diceSize +0x38, m_sourceRes +0x90, m_casterLevel +0xC4, m_done
+0x110, sizeof 0x18C), so every this-offset below is the same literal on
both sides and no field_map is needed.

Fixture: the effect is a 0x190 `this` block with a pointer to a synthetic
vtable whose +4 slot is the Copy stub (it hands back one of three planted
0x190 effect blocks); the sprite is a 0x100 block with the synthetic
vtable at +0x1C (GetPos -> a planted CPoint) and +0x78 (AddEffect, name
and argument list compared); its m_pArea / m_id live at the per-side
CGameObject offsets (exe +0x12/+0x5C, ours resolved live from the build
PDB -- the pack(2) exe layout and ours' 0x14/0x64 differ).  The
projectile block gets a synthetic vtable with +0x6C = the Fire stub;
operator_new returns it (size arg masked: exe 0x65E vs ours' sizeof),
the CProjectileArea ctor is a no-op returning `this`, and its AddEffect
is stubbed by map name.  The CreateEffect*/sub_5853B* helpers are stubs
returning planted effect blocks, so the compared surface is the whole
body: the branch taken, the copy's two field stores, the AddEffect and
Fire argument lists, and the effects' assigned source resrefs.

The type-2 arm asserts (UTIL_ASSERT line 3123) and is not driven here:
its operands are image strings and a line number, not state.

MEASURED (oracle emu, 2026-12-13, build 3c71396e): all 5 sets EQUAL --
set1-dead plain EQUAL, set2-type0/set3-type1/set4-empty/set5-full-resref
EQUAL(state) (the copy/projectile field stores replay in a different
order than the exe's inline stores; values and calls agree).
"""

import struct

# exe-side CGameEffect offsets (identical to ours', see the docstring)
EF = {'m_spellLevel': 0x14, 'm_effectAmount': 0x18, 'm_dwFlags': 0x1C,
      'm_durationType': 0x20, 'm_duration': 0x24, 'm_numDice': 0x34,
      'm_diceSize': 0x38, 'm_flags': 0x58, 'm_sourceRes': 0x90,
      'm_casterLevel': 0xC4, 'm_done': 0x110}

CASE = {
    'name': 'IcewindCGameEffectSalamanderAura::ApplyEffect',
    'short': 'SalamanderAura::ApplyEffect',
    'exe': 0x563D30,
    'ours': ('map', '?ApplyEffect@IcewindCGameEffectSalamanderAura@@'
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
        'dmg_orig': 0x5853B0,
        'dmg_ours': ('map', '?sub_5853B0@IcewindMisc@@SAPAVCGameEffect@@'
                     'PAVCGameObject@@IIHEI@Z'),
        'dmg2_orig': 0x5853E0,
        'dmg2_ours': ('map', '?sub_5853E0@IcewindMisc@@SAPAVCGameEffect@@'
                      'PAVCGameObject@@IIHEI@Z'),
        'ae_orig': 0x51EA90,
        'ae_ours': ('map', '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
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

    # fixed sentinel addresses (never dereferenced by stubs)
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
    e1 = blk_alloc(0x190)
    e2 = blk_alloc(0x190)
    area = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x190,
                [('sprite', spr, 0, 'ref')])

    # effect: synthetic vtable (slot +4 = Copy) and the branch fields
    m.set_this(0, pack('<I', effvt))
    m.uc.mem_write(effvt + 0x04, pack('<I', COPYV))
    m.set_this(EF['m_dwFlags'], pack('<I', inp['type']))
    m.set_this(EF['m_spellLevel'], pack('<I', inp['spellLevel']))
    m.set_this(EF['m_effectAmount'], pack('<I', inp['amount']))
    m.set_this(EF['m_numDice'], pack('<I', inp['numDice']))
    m.set_this(EF['m_diceSize'], pack('<I', inp['diceSize']))
    m.set_this(EF['m_casterLevel'], pack('<I', inp['casterLevel']))
    m.set_this(EF['m_done'], pack('<I', inp['done']))
    m.set_this(EF['m_sourceRes'],
               inp['resref'].ljust(8, b'\0')[:8])

    # sprite: synthetic vtable + per-side CGameObject field offsets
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

    # projectile: synthetic vtable (slot +0x6C = Fire)
    m.uc.mem_write(proj, pack('<I', projvt))
    m.uc.mem_write(projvt + 0x6C, pack('<I', FIREV))

    # stubs ------------------------------------------------------------
    m.add_stub({'name': 'IcewindMisc::IsDead', 'kind': 'code',
                'addr': addrs['dead_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': 1 if inp['dead'] else 0}})

    copy = {'name': 'CGameEffect::Copy', 'kind': 'code',
            'addr': COPYV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'rets': copies, 'default': {'ret': copies[0]}}
    m.add_stub(copy)

    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': posblk}})

    m.add_stub({'name': 'CGameAIBase::AddEffect', 'kind': 'code',
                'addr': AEV, 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'default': {'ret': 0}})

    # operator new: the returned block IS the projectile (size differs per
    # side -- ours' sizeof(CProjectileArea) vs 0x65E -- so mask it)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': proj}})
    m.add_stub({'name': 'CProjectileArea::CProjectileArea', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': proj}})

    m.add_stub({'name': 'IcewindMisc::CreateEffectImmunitySpell',
                'kind': 'code', 'addr': addrs['imm_' + side],
                'conv': 'cdecl', 'nargs': 6, 'pop': 0,
                'default': {'ret': e1}})
    m.add_stub({'name': 'IcewindMisc::sub_5853B0', 'kind': 'code',
                'addr': addrs['dmg_' + side], 'conv': 'cdecl',
                'nargs': 6, 'pop': 0, 'default': {'ret': e2}})
    m.add_stub({'name': 'IcewindMisc::sub_5853E0', 'kind': 'code',
                'addr': addrs['dmg2_' + side], 'conv': 'cdecl',
                'nargs': 6, 'pop': 0, 'default': {'ret': e2}})

    m.add_stub({'name': 'CProjectile::AddEffect', 'kind': 'code',
                'addr': addrs['ae_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})

    m.add_stub({'name': 'CProjectile::Fire', 'kind': 'code',
                'addr': FIREV, 'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'default': {'ret': 0}})
    return m


SETS = {
    # the dead arm: done, no copy, no projectile
    'set1-dead':        dict(dead=1, type=0, spellLevel=3, amount=2,
                             numDice=1, diceSize=6, casterLevel=7,
                             resref=b'SALAURA', done=0, spriteId=0x1234,
                             x=100, y=200),
    # type 0, live: copy re-queued, immunity 3 + sub_5853B0
    'set2-type0':       dict(dead=0, type=0, spellLevel=3, amount=2,
                             numDice=1, diceSize=6, casterLevel=7,
                             resref=b'SALAURA', done=0, spriteId=0x1234,
                             x=100, y=200),
    # type 1: immunity 25 + sub_5853E0, both carry the caster level
    'set3-type1':       dict(dead=0, type=1, spellLevel=5, amount=4,
                             numDice=2, diceSize=8, casterLevel=11,
                             resref=b'AURA', done=0, spriteId=0x42,
                             x=-5, y=17),
    # empty resref and zero fields: the same arms with neutral data
    'set4-empty':       dict(dead=0, type=1, spellLevel=0, amount=0,
                             numDice=0, diceSize=0, casterLevel=0,
                             resref=b'', done=1, spriteId=0, x=0, y=0),
    # 8-byte resref exactly: no NUL terminator is stored by the body
    'set5-full-resref': dict(dead=0, type=0, spellLevel=9, amount=1,
                             numDice=3, diceSize=4, casterLevel=20,
                             resref=b'ABCDEFGH', done=0, spriteId=-1,
                             x=32767, y=-32768),
}

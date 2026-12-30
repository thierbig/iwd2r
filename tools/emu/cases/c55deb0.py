"""0x55DEB0 IcewindCGameEffectBeltynsBurningBlood::ApplyEffect(this,
CGameSprite*) -- opcode 247, Beltyn's burning blood

Evidence docs/evidence/55DEB0.md, listing read from the vanilla exe
(0x55DEB0-0x55E040).  Shape: IsDead 0x5851D0 (cdecl) -> done, TRUE; else
if m_effectAmount (+0x18) > 0, one copy per further round
(nRound 1..amount-1): Copy vcall [vt+4], m_duration = 7*nRound (+0x24),
m_effectAmount = 0, m_flags |= 2 (+0x58), m_durationType = 4 (+0x20),
m_casterLevel (+0xC4), sprite AddEffect vcall [sprvt+0x78] (copy,
byte [0x8485E8], 1, 1).  Then
g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_sourceID
+0x10C, THREAD_ASYNCH, &pSource, INFINITE) -- a miss sets done and
returns TRUE without a release.  On success four effects, each with
flag 2, the effect's m_sourceRes (+0x90) and m_casterLevel:
  IcewindMisc::sub_5853B0(pSource, m_numDice, m_diceSize, 0,
                          m_spellLevel, 4)  (save 4)
  IcewindMisc::CreateEffectBerserk(pSource, 7, m_spellLevel, 4)
      (m_dwFlags = 1 at 0x55E01C; the creator itself leaves
      m_durationType 0)
  IcewindMisc::CreateEffectPortraitIcon(pSource, 4, 7, m_spellLevel, 4)
  IcewindMisc::CreateEffectDisplayString(pSource, 14036, m_spellLevel, 4)
each added with sprite AddEffect (TIMED, FALSE, TRUE); ReleaseShare
0x599E70; m_done (+0x110) = TRUE; return TRUE.

Ours (src/IcewindCGameEffects.cpp:126) is the same arm for arm; its
CGameEffect layout is byte-identical to the exe's (0x48C310 measured), so
every this-offset below is the same literal on both sides.

Fixture: the effect `this` with a synthetic vtable (Copy at +4, one
planted copy block per round), the sprite with the synthetic vtable
AddEffect at +0x78, the object array reached through g_pBaldurChitin ->
m_pObjectGame -> m_cObjectArray (a chitin pointer parked just before the
game block so the only dereference, [chitin + m_pObjectGame], lands
inside it -- the c572960 seam).  GetShare/ReleaseShare are stubs: the
share's arg 2 receives a planted source block, a miss arm returns
non-SUCCESS without a release.  The four CreateEffect*/sub_5853B*
helpers return four distinct planted effect blocks.  The compared
surface is the whole body: the copy loop (count, per-round field
stores, AddEffect argument order), the share's arguments and the
release, and each effect's source resref/caster level stores.

MEASURED (oracle emu, 2026-12-13, build 3c71396e): all 6 sets EQUAL --
set1-dead plain EQUAL, set2-amount0..set6-miss EQUAL(state) (the copy
loop's and the four effects' field stores replay in a different order
than the exe's inline stores; values and calls agree).

FIND (task 262, 2026-12-30): the EQUAL(state) sets were masking a real
divergence. The four CreateEffect* blocks come from blk_alloc, region
'other', which final_state never replays -- so the exe's berserk-effect
store m_dwFlags = 1 (0x55E01C, [eff+0x1C]) vs ours' m_durationType = 1
([eff+0x20], src IcewindCGameEffects.cpp:171) never reached the compare.
Write-seq (verbose, set2-amount0) showed it: orig 1 @ effs[1]+0x1C, ours
1 @ effs[1]+0x20. set7-bersheap plants the berserk block in the
preseeded HEAP region instead; pre-fix it read DIFF (heap bytes 0x101d =
1 orig-only, 0x1021 = 1 ours-only). Fixed by commit 7b1c67021
(m_dwFlags = 1); all 7 sets now EQUAL/EQUAL(state).
"""

import struct

EF = {'m_spellLevel': 0x14, 'm_effectAmount': 0x18, 'm_dwFlags': 0x1C,
      'm_durationType': 0x20, 'm_duration': 0x24, 'm_numDice': 0x34,
      'm_diceSize': 0x38, 'm_flags': 0x58, 'm_casterLevel': 0xC4,
      'm_sourceID': 0x10C, 'm_sourceRes': 0x90, 'm_done': 0x110}

CASE = {
    'name': 'IcewindCGameEffectBeltynsBurningBlood::ApplyEffect',
    'short': 'BeltynsBurningBlood::ApplyEffect',
    'exe': 0x55DEB0,
    'ours': ('map', '?ApplyEffect@IcewindCGameEffectBeltynsBurningBlood@@'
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
        'dmg_orig': 0x5853B0,
        'dmg_ours': ('map', '?sub_5853B0@IcewindMisc@@SAPAVCGameEffect@@'
                     'PAVCGameObject@@IIHEI@Z'),
        'bers_orig': 0x585650,
        'bers_ours': ('map', '?CreateEffectBerserk@IcewindMisc@@'
                      'SAPAVCGameEffect@@PAVCGameObject@@IEI@Z'),
        'port_orig': 0x5856F0,
        'port_ours': ('map', '?CreateEffectPortraitIcon@IcewindMisc@@'
                      'SAPAVCGameEffect@@PAVCGameObject@@IIEI@Z'),
        'disp_orig': 0x585790,
        'disp_ours': ('map', '?CreateEffectDisplayString@IcewindMisc@@'
                      'SAPAVCGameEffect@@PAVCGameObject@@HEI@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@'
                    'QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    COPYV = STUB_PAGE + 0x700
    AEV = STUB_PAGE + 0x720

    this = blk_alloc(0x190)
    spr = blk_alloc(0x100)
    sprvt = blk_alloc(0x100)
    effvt = blk_alloc(0x20)
    copies = [blk_alloc(0x190) for _ in range(6)]
    src = blk_alloc(0x100)
    effs = [blk_alloc(0x190) for _ in range(4)]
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
    else:
        gap, arr = 0x1C54, 0x372C
        area_rel, id_rel = 0x12, 0x5C
    # chitin pointer parked so that [chitin + m_pObjectGame] is game+8
    chitin = game + 8 - gap

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x190,
                [('sprite', spr, 0, 'ref')])

    m.set_this(0, pack('<I', effvt))
    m.uc.mem_write(effvt + 0x04, pack('<I', COPYV))
    m.set_this(EF['m_effectAmount'], pack('<I', inp['amount']))
    m.set_this(EF['m_spellLevel'], pack('<I', inp['spellLevel']))
    m.set_this(EF['m_numDice'], pack('<I', inp['numDice']))
    m.set_this(EF['m_diceSize'], pack('<I', inp['diceSize']))
    m.set_this(EF['m_flags'], pack('<I', inp['flags']))
    m.set_this(EF['m_casterLevel'], pack('<I', inp['casterLevel']))
    m.set_this(EF['m_sourceID'], pack('<i', inp['sourceID']))
    m.set_this(EF['m_done'], pack('<I', inp['done']))
    m.set_this(EF['m_sourceRes'], inp['resref'].ljust(8, b'\0')[:8])

    m.uc.mem_write(spr, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x78, pack('<I', AEV))
    m.uc.mem_write(spr + area_rel, pack('<I', area))
    m.uc.mem_write(spr + id_rel, pack('<i', inp['spriteId']))

    # game/chitin seam (c572960): the chitin "object" is game+8-gap, so the
    # only dereference the body makes lands inside the game block
    m.uc.mem_write(game + 8, pack('<I', game))
    m.uc.mem_write(game + arr, pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))

    m.add_stub({'name': 'IcewindMisc::IsDead', 'kind': 'code',
                'addr': addrs['dead_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': 1 if inp['dead'] else 0}})

    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': COPYV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': copies, 'default': {'ret': copies[0]}})

    m.add_stub({'name': 'CGameAIBase::AddEffect', 'kind': 'code',
                'addr': AEV, 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'default': {'ret': 0}})

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, None, None]}
    if inp.get('share') == 'miss':
        gs['default'] = {'ret': 2}       # non-SUCCESS: done, no release
    else:
        gs['default'] = {'writes': [(2, [src])], 'ret': 0}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'IcewindMisc::sub_5853B0', 'kind': 'code',
                'addr': addrs['dmg_' + side], 'conv': 'cdecl',
                'nargs': 6, 'pop': 0, 'default': {'ret': effs[0]}})
    # set7: the berserk effect block lives in the preseeded HEAP region so
    # the body's field stores to it are inside the compared state (blk_alloc
    # blocks are 'other' and final_state never replays them -- the mask that
    # let the +0x1C/+0x20 divergence read EQUAL(state) in sets 1-6).
    bers = m.preseed_heap(0x190, b'', 0) if inp.get('bers_heap') else effs[1]
    m.add_stub({'name': 'IcewindMisc::CreateEffectBerserk', 'kind': 'code',
                'addr': addrs['bers_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'default': {'ret': bers}})
    m.add_stub({'name': 'IcewindMisc::CreateEffectPortraitIcon',
                'kind': 'code', 'addr': addrs['port_' + side],
                'conv': 'cdecl', 'nargs': 5, 'pop': 0,
                'default': {'ret': effs[2]}})
    m.add_stub({'name': 'IcewindMisc::CreateEffectDisplayString',
                'kind': 'code', 'addr': addrs['disp_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'default': {'ret': effs[3]}})
    return m


SETS = {
    # dead: done, no copy, no share
    'set1-dead':     dict(dead=1, amount=3, spellLevel=2, numDice=1,
                          diceSize=6, flags=0, casterLevel=5, sourceID=0x11,
                          resref=b'BELTYN', done=0, spriteId=0x77,
                          share='ok'),
    # amount 0: no copy loop at all, then the four effects
    'set2-amount0':  dict(dead=0, amount=0, spellLevel=2, numDice=1,
                          diceSize=6, flags=0, casterLevel=5, sourceID=0x11,
                          resref=b'BELTYN', done=0, spriteId=0x77,
                          share='ok'),
    # amount 1: one share, still no copies
    'set3-amount1':  dict(dead=0, amount=1, spellLevel=4, numDice=2,
                          diceSize=8, flags=0x10, casterLevel=9,
                          sourceID=0x22, resref=b'BB', done=0,
                          spriteId=0x78, share='ok'),
    # amount 3: two delayed copies (7 and 14 ticks)
    'set4-amount3':  dict(dead=0, amount=3, spellLevel=4, numDice=2,
                          diceSize=8, flags=0x2, casterLevel=9,
                          sourceID=0x22, resref=b'BB', done=1,
                          spriteId=0x78, share='ok'),
    # six rounds: five copies
    'set5-amount6':  dict(dead=0, amount=6, spellLevel=1, numDice=3,
                          diceSize=4, flags=0, casterLevel=1, sourceID=-1,
                          resref=b'ABCDEFGH', done=0, spriteId=-1,
                          share='ok'),
    # share miss: done, TRUE, no effects and no release
    'set6-miss':     dict(dead=0, amount=3, spellLevel=2, numDice=1,
                          diceSize=6, flags=0, casterLevel=5, sourceID=0x33,
                          resref=b'BELTYN', done=0, spriteId=0x79,
                          share='miss'),
    # berserk effect block in the HEAP region: the exe stores
    # m_dwFlags = 1 (0x55E01C, [bers+0x1C]); ours stored
    # m_durationType = 1 (src IcewindCGameEffects.cpp:171) -- a real
    # field divergence the blk_alloc sets above cannot see
    'set7-bersheap': dict(dead=0, amount=0, spellLevel=2, numDice=1,
                          diceSize=6, flags=0, casterLevel=5, sourceID=0x11,
                          resref=b'BELTYN', done=0, spriteId=0x77,
                          share='ok', bers_heap=1),
}

"""0x54A510 CSpell::GetAbilityEffect differential case.

Shape (exe 0x54A510, thiscall, ret 0x18 -- six stack arg lanes):
  CGameEffect* CSpell::GetAbilityEffect(INT nAbility, INT nEffect,
      CGameObject* pObject, INT nClass, INT nSpecialization, INT nCasterLevel)
  - empty-ResRef gate: GetResRef() == "" (exe operator==(char const*)
    0x78ABB0 against the empty literal; ours lowers to temp CResRef ctor +
    CResRef operator== -- same stub label both sides, literal lane masked)
    -> NULL
  - pRes NULL gate -> NULL; pRes->Demand(); assert if still NULL (never
    driven: Demand stub rets a nonzero data pointer)
  - nEffect >= pRes->GetAbilityEffectNo(nAbility) -> Release + NULL
  - hit: DecodeEffect(pRes->GetAbilityEffect(nAbility, nEffect, nLvl),
      CPoint(-1,-1), -1, CPoint(-1,-1)) -- static cdecl, CPoint temp lanes
    masked; on non-NULL copies header fields into the effect: m_school /
    field_48 = secondaryType / m_sourceType = 1 / m_sourceRes = GetResRef()
    (CResRef assign; src lane masked -- ours goes through a returned temp) /
    m_sourceFlags = itemFlags.  Exe==ours offsets for every CGameEffect and
    CResSpell member were verified from exe disasm + src headers, so one
    shared fixture blob set works for both sides.
  - nCasterLevel == 0 block (all sets pass lvl=0): sprite (GetObjectType
    vcall == TYPE_SPRITE byte 49) reads GetCasterLevel(this, nClass, nSpec),
    school-focus walk (GetObjectGame -> ruleTables receiver MASKED: exe and
    ours keep CRuleTables at different CInfGame offsets), SPIN resref
    compares (stub rets 0 -> short-circuited out), m_spellPenetrationBonus
    = GetFeatValue(FEAT_SPELL_PENETRATION) << 1; non-sprite: 1.
    m_casterLevel |= nClass << 8.

Fixture blobs are blk_alloc'd in one fixed order on both sides (spell
this, pRes 0x70, header 0x30, item_effect 0x20, CGameEffect 0x200, sprite
0x900, sprite vtable, lane blocks) so shared-pointer arguments compare by
identical absolute address; the only masked lanes are structurally
different temps (CResRef literals/temp, CPoint temps, chitin/ruleTables
receivers).  m_baseStats.m_specialization (src/FileFormat.h 0x268 within
m_baseStats at 0x5A4) lands at sprite+0x80C on BOTH sides -- exe reads the
same byte range, no field_map needed.

Sets: empty resref -> NULL; NULL pRes -> NULL; effect out of range ->
Release + NULL; non-sprite hit (casterLevel 1|nClass<<8); sprite hit
school 0 (GetCasterLevel path, no focus); sprite hit school 4 (focus:
MapCharacterSpecializationToSchool == m_school -> +2*GetFeatValue +2 on
m_saveMod, preseeded 100 -> 108).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CSpell::GetAbilityEffect',
    'short': 'CSpell::GetAbilityEffect',
    'exe': 0x54A510,
    'ours': 'CSpell::GetAbilityEffect',
    'convention': 'thiscall',
    'this_class': 'CSpell',
    'this_size': 0x10,
    'members': (),  # CSpell's template base defeats the header parser; c42aba0 precedent
    'field_mapped': True,
    'extra': {
        'dmnd_orig': 0x401A30,
        'dmnd_ours': ('map', '?Demand@CResSpell@@QAEPAXXZ'),
        'rlse_orig': 0x401BA0,
        'rlse_ours': ('map', '?Release@CResSpell@@QAEHXZ'),
        'aeno_orig': 0x401B20,
        'aeno_ours': ('map', '?GetAbilityEffectNo@CResSpell@@QAEHH@Z'),
        'aeff_orig': 0x401AA0,
        'aeff_ours': ('map', '?GetAbilityEffect@CResSpell@@QAEPAUItem_effect_st@@HHH@Z'),
        'dcd_orig': 0x48C800,
        'dcd_ours': ('map', '?DecodeEffect@CGameEffect@@SAPAV1@PAUItem_effect_st@@ABVCPoint@@H1@Z'),
        'gcl_orig': 0x75E940,
        'gcl_ours': ('map', '?GetCasterLevel@CGameSprite@@QAEFPAVCSpell@@EI@Z'),
        'map_orig': 0x545A10,
        'map_ours': ('map', '?MapCharacterSpecializationToSchool@CRuleTables@@QBEEG@Z'),
        'hf_orig': 0x763150,
        'hf_ours': ('map', '?sub_763150@CGameSprite@@QAEHI@Z'),
        'gfv_orig': 0x762E20,
        'gfv_ours': ('map', '?GetFeatValue@CGameSprite@@QAEHI@Z'),
        'og_orig': 0x40CB10,
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'opeq_orig': 0x78ABB0,
        'opeq1_ours': ('map', '??8CResRef@@QBEHPBD@Z'),
        'opeq2_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'rcpy_orig': 0x78AC30,
        'rcpy_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'rct1_ours': ('map', '??0CResRef@@QAE@PAE@Z'),
        'rct2_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'grr_ours': ('map', '?GetResRef@CResRef@@QBEXPAE@Z'),
        'util_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'ts_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
    },
    'returns': 'ptr',
}

# exe==ours offsets, verified exe disasm vs src headers (CGameEffect /
# CResSpell / CSpell / CCreatureFileHeader all match)
PEF = {'school': 0x48, 'saveMod': 0x40, 'field48': 0x4C, 'sourceType': 0x8C,
       'sourceRes': 0x90, 'sourceFlags': 0x98, 'casterLevel': 0xC4,
       'spellPen': 0xC8}
THIS_ALLOC = 0x400

GOTP = None  # set inside build (STUB_PAGE pocket)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    gotp = STUB_PAGE + 0x140

    this = blk_alloc(THIS_ALLOC)
    spres = blk_alloc(0x70)
    hdr = blk_alloc(0x30)
    ieff = blk_alloc(0x20)
    pef = blk_alloc(0x200)
    sprite = blk_alloc(0x900)
    svt = blk_alloc(0x80)
    game = blk_alloc(0x10)
    bald = blk_alloc(0x1D00)  # spans +0x1C54 (m_pObjectGame)
    la, le, lo, lc, ls, ll = (blk_alloc(4) for _ in range(6))

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_ALLOC,
                [('nAbility', la, 4, 'val'), ('nEffect', le, 4, 'val'),
                 ('pObject', lo, 4, 'val'), ('nClass', lc, 4, 'val'),
                 ('nSpecialization', ls, 4, 'val'),
                 ('nCasterLevel', ll, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        assert ctx.get('our_end', 0) <= THIS_ALLOC
        # chitin plant correctness on ours: +0x1C54 == m_pObjectGame
        assert layout.our_offsets(pdb, 'CBaldurChitin')[
            'm_pObjectGame'][0] == 0x1C54
        ts = addrs['ts_ours']
    else:
        ts = 0x84C507  # exe global byte compared against AL after the vcall

    # g_pBaldurChitin -> chitin blob; chitin+0x1C54 -> game (exe reads
    # [g_pBaldurChitin]+0x1C54 inline in the school-focus arm; ours goes
    # through the GetObjectGame stub, receiver == the planted blob)
    m.uc.mem_write(addrs['chitinb_' + side], struct.pack('<I', bald))
    m.uc.mem_write(bald + 0x1C54, struct.pack('<I', game))

    # spell this: pRes + cResRef (exe==ours: bLoading 0, pRes 4, cResRef 8)
    m.uc.mem_write(this + 4, struct.pack('<I', spres if inp.get('pres', 1) else 0))
    resref = b'\x00' * 8 if inp.get('eqEmpty', 0) else b'SPWI999\x00'
    m.uc.mem_write(this + 8, resref)
    # pRes -> header chain
    m.uc.mem_write(spres + 0x58, struct.pack('<I', hdr))
    m.uc.mem_write(hdr + 0x25, bytes([inp.get('school', 0)]))
    m.uc.mem_write(hdr + 0x27, bytes([inp.get('sec', 3)]))
    m.uc.mem_write(hdr + 0x18, struct.pack('<I', 0x11223344))
    # CGameEffect preseeds (sentinels overwritten only where the body stores)
    for key, val in (('saveMod', 100), ('school', 0x5A5A),
                     ('field48', 0x1111), ('sourceType', 0x2222),
                     ('sourceRes', 0x4444), ('sourceFlags', 0x3333),
                     ('casterLevel', 0xDEAD), ('spellPen', 0xBEEF)):
        m.uc.mem_write(pef + PEF[key], struct.pack('<I', val))
    # sprite: vtable with GetObjectType pocket at slot 1, spec @ +0x80C
    m.uc.mem_write(sprite, struct.pack('<I', svt))
    m.uc.mem_write(svt + 4, struct.pack('<I', gotp))
    m.uc.mem_write(sprite + 0x80C, struct.pack('<I', inp.get('spec', 2)))
    m.uc.mem_write(ts, bytes([49]))
    # lane contents
    m.uc.mem_write(la, struct.pack('<i', inp['ability']))
    m.uc.mem_write(le, struct.pack('<i', inp['effect']))
    m.uc.mem_write(lo, struct.pack('<I', sprite if inp.get('obj', 0) else 0))
    m.uc.mem_write(lc, struct.pack('<i', inp['cls']))
    m.uc.mem_write(ls, struct.pack('<i', inp['spec']))
    m.uc.mem_write(ll, struct.pack('<i', inp['lvl']))

    m.add_stub({'name': 'CRes::Demand', 'kind': 'code',
                'addr': addrs['dmnd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': spres + 0x60}})

    m.add_stub({'name': 'CRes::Release', 'kind': 'code',
                'addr': addrs['rlse_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    m.add_stub({'name': 'CResSpell::GetAbilityEffectNo', 'kind': 'code',
                'addr': addrs['aeno_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp.get('aeno', 2)}})

    m.add_stub({'name': 'CResSpell::GetAbilityEffect', 'kind': 'code',
                'addr': addrs['aeff_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': ieff}})

    m.add_stub({'name': 'CGameEffect::DecodeEffect', 'kind': 'code',
                'addr': addrs['dcd_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'default': {'ret': pef},
                'arg_masks': [None, 0, None, 0]})

    m.add_stub({'name': 'CGameSprite::GetCasterLevel', 'kind': 'code',
                'addr': addrs['gcl_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'ret': inp.get('gcl', 7)}})

    m.add_stub({'name': 'CRuleTables::MapCharacterSpecializationToSchool',
                'kind': 'code', 'addr': addrs['map_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': inp.get('mapret', 4)},
                'arg_masks': [0, None]})

    m.add_stub({'name': 'CGameSprite::sub_763150', 'kind': 'code',
                'addr': addrs['hf_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp.get('hf', 1)}})

    m.add_stub({'name': 'CGameSprite::GetFeatValue', 'kind': 'code',
                'addr': addrs['gfv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp.get('feat', 3)}})

    m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                'addr': addrs['og_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': game}})

    # exe uses one operator==(char const*) for the empty gate AND the SPIN
    # compares; ours lowers to ?8/?9 -- same label, literal lane masked,
    # ret 1 only for the empty set (SPIN never runs there: early return)
    opeq = {'name': 'CResRef::operator==(char const*)', 'kind': 'code',
            'conv': 'thiscall', 'nargs': 1, 'pop': 4,
            'default': {'ret': 1 if inp.get('eqEmpty', 0) else 0},
            'arg_masks': [None, 0]}
    for key in ('opeq_orig', 'opeq1_ours', 'opeq2_ours'):
        if key in addrs:
            m.add_stub(dict(opeq, addr=addrs[key]))

    # exe's copy helper 0x78AC30 takes TWO stack args (push eax; push ecx
    # before the call; callee reads [esp+8]) -> pop 8; both value lanes are
    # compiler temps, so mask them and rely on this (pef+0x90) for parity.
    # ours lowers to the 1-arg ?4CResRef@@QAE?AV0@ABV0@@Z -> pop 4.  Same
    # stub label, per-side arity (per-side stub dicts are legal).
    if side == 'ours':
        # ours really pushes ONE arg (?4CResRef@@QAE?AV0@ABV0@@Z) but exe
        # records two lanes for the same label; declare nargs 2 (c480480
        # FindKey precedent for decoupled nargs/pop) so the recorded lane
        # count matches -- lane 2 is masked on both sides, pop stays 4.
        m.add_stub({'name': 'CResRef::assign', 'kind': 'code',
                    'addr': addrs['rcpy_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 4,
                    'default': {'ret': pef + PEF['sourceRes']},
                    'arg_masks': [None, 0, 0]})
    else:
        m.add_stub({'name': 'CResRef::assign', 'kind': 'code',
                    'addr': addrs['rcpy_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8,
                    'default': {'ret': pef + PEF['sourceRes']},
                    'arg_masks': [None, 0, 0]})

    if side == 'ours':
        # one-sided lowerings + never-driven assert path: waive silently
        # (thiscall nargs excludes this: 1 pushed arg -> pop 4)
        for key, name, nargs in (('rct1_ours', 'CResRef::ctor(BYTE*)', 1),
                                 ('rct2_ours', 'CResRef::ctor(char const*)', 1),
                                 ('grr_ours', 'CResRef::GetResRef', 1)):
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': nargs, 'pop': nargs * 4,
                        'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['util_ours'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': gotp, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 49}})

    return m


W = dict(ability=0, effect=0, obj=0, cls=1, spec=2, lvl=0,
         pres=1, eqEmpty=0, aeno=2, school=0, sec=3, gcl=7,
         mapret=4, hf=1, feat=3)

SETS = {
    # GetResRef() == "" -> NULL before Demand
    'empty': dict(W, eqEmpty=1),
    # pRes NULL gate -> NULL
    'noRes': dict(W, pres=0),
    # nEffect(5) >= GetAbilityEffectNo(2) -> Release + NULL
    'range': dict(W, effect=5),
    # non-sprite hit: casterLevel 1|1<<8, no focus/pen stores
    'hit': dict(W),
    # sprite hit school 0: GetCasterLevel path, pen store, no focus
    'hit-sprite': dict(W, obj=1),
    # sprite hit school 4 + spec maps to 4: saveMod 100+2*3+2 = 108
    'hit-sprite-focus': dict(W, obj=1, school=4, mapret=4),
}

"""0x71E9F0 CGameSprite::AddKnownDivineSpells.

A cleric, druid, paladin or ranger knows every spell of the class list up to
the level the class can cast.  For each spell not known yet the exe loads the
SPL and looks at who may not use it:

  0x71ED70  no such file: the spell is ADDED;
  0x71ED7E  the class bit (cleric, paladin 0x40000000; druid, ranger
            0x80000000) is set: the spell is ADDED, and no alignment is asked;
  else      excluded alignments leave it out (good 4, evil 2, neither 8,
            lawful 0x10, chaotic 1, neither 0x20).

The class list, the spell table and the rules are planted; the lookups in them,
the SPL's answer and the alignments come from the set.  The file is asked for
and given back through CDimm, which is part of the comparison.
"""
import struct

import sprite_model
from sprite_model import byte, ident

LISTS = 0x4C18                      # game: class lists, 0x4C bytes each, 8 per level

CASE, build = sprite_model.case(
    0x71E9F0, 'CGameSprite::AddKnownDivineSpells', '?AddKnownDivineSpells@CGameSprite@@QAEXABE@Z',
    world=True,
    objects={'level0': None, 'level1': None, 'names': None, 'spl': None},
    size={'level0': 0x20, 'level1': 0x20, 'names': 0x40},
    fields={
        'start type': (0x3E36, 'm_startTypeAI', 0),
        'stats': (0x920, 'm_derivedStats', 0),
        'known0': (0x4384, 'm_spells.m_spellsByClass+0x100', 0),
        'known1': (0x43A0, 'm_spells.m_spellsByClass+0x11C', 0),
        'known5': (0x4784, 'm_spells.m_spellsByClass+0x500', 0),
        'list0': ('game', LISTS + 0x4C, 'm_spellsByClass+0x4C', 4),
        'count0': ('game', LISTS + 0x50, 'm_spellsByClass+0x50', 4),
        'list1': ('game', LISTS + 0x54, 'm_spellsByClass+0x54', 4),
        'count1': ('game', LISTS + 0x58, 'm_spellsByClass+0x58', 4),
        'list5': ('game', LISTS + 5 * 0x4C, 'm_spellsByClass+0x17C', 4),
        'count5': ('game', LISTS + 5 * 0x4C + 4, 'm_spellsByClass+0x180', 4),
        'spells': ('game', 0x4BF8, 'm_spells', 4),
        'dimm': ('chitin', 0x542, 'cDimm', 0),
        'spell count': ('game', 0x4BFC, 'm_spells+4', 4),
    },
    callees={
        **sprite_model.RESOURCE,
        'IsClassValid': (0x40D7E0, '?IsClassValid@CAIObjectType@@QBEHE@Z', 'thiscall', ['u8']),
        'GetSpellcasterIndex': (0x5CA5D0, '?GetSpellcasterIndex@CInfGame@@QAEIABE@Z', 'thiscall', [byte]),
        'GetClassLevel': (0x447990, '?GetClassLevel@CDerivedStats@@QAEIH@Z', 'thiscall', ['u32']),
        'GetMaxSpellLevel': (0x547130, '?GetMaxSpellLevel@CRuleTables@@QBEIABEABI@Z', 'thiscall',
                             [byte, ident]),
        'Find': (0x725E70, '?Find@CGameSpriteSpellList@@QAEEABIAAI@Z', 'thiscall', [ident, 'gone']),
        'FindName': (0x5CA160, '?Find@CSpellResRefList@@QAE_NABVCResRef@@AAI@Z', 'thiscall',
                     ['resref', 'out']),
        'GetNotUsableBy': (0x54A9E0, '?GetNotUsableBy@CSpell@@QBEIXZ', 'thiscall', []),
        'IsGood': (0x584E30, '?IsGood@IcewindMisc@@SAEPAVCGameSprite@@@Z', 'cdecl', ['addr']),
        'IsEvil': (0x584EB0, '?IsEvil@IcewindMisc@@SAEPAVCGameSprite@@@Z', 'cdecl', ['addr']),
        'IsLawful': (0x585190, '?IsLawful@IcewindMisc@@SAEPAVCGameSprite@@@Z', 'cdecl', ['addr']),
        'IsChaotic': (0x5851B0, '?IsChaotic@IcewindMisc@@SAEPAVCGameSprite@@@Z', 'cdecl', ['addr']),
        'Add': (0x725F20, '?Add@CGameSpriteGroupedSpellList@@QAEEABI0000@Z', 'thiscall',
                [ident, ident, ident, ident, ident]),
    },
    args=[('nClass', 'dword')])


NAMES = [b'SPPR%d01' % i for i in range(8)]


def _ids(*ids):
    return b''.join(struct.pack('<II', i, 0x77) for i in ids).ljust(0x20, b'\0')


def _set(cls, unusable=0, valid=1, levels=2, known=(), missing=(), **align):
    """`unusable` answers every question about every spell; align: IsGood etc."""
    index = {3: 1, 4: 5, 7: 1, 8: 5}.get(cls, 1)
    ret = {'IsClassValid': valid, 'GetSpellcasterIndex': index, 'GetClassLevel': 9,
           'GetMaxSpellLevel': levels, 'GetNotUsableBy': unusable, 'Add': 1, 'FindName': 1,
           'GetResObject': lambda seen: '&spl' if seen[1] not in missing else 0,
           'Find': lambda seen: int(seen[1] in known), **align}
    lists = {'list0': '&level0', 'count0': 2, 'list1': '&level1', 'count1': 1,
             'list5': '&level1', 'count5': 1}
    return {'chitin.game': '&game', 'nClass': cls, 'level0': _ids(2, 5), 'level1': _ids(3),
            'names': b''.join(n.ljust(8, b'\0') for n in NAMES), 'spells': '&names', 'spell count': 8,
            'ret': ret, 'out': {'FindName': 6}, **lists}


CLERIC, DRUID, PALADIN, RANGER = 3, 4, 7, 8
SETS = {
    'cleric': _set(CLERIC),
    'druid': _set(DRUID, levels=1),
    'paladin': _set(PALADIN),
    'ranger': _set(RANGER, levels=1),
    'not-the-class': _set(CLERIC, valid=0),
    'no-levels': _set(CLERIC, levels=0),
    'one-known': _set(CLERIC, known=(5,)),
    'all-known': _set(CLERIC, known=(2, 3, 5)),
    'file-missing': _set(CLERIC, missing=(NAMES[5],)),
    'cleric-bit': _set(CLERIC, unusable=0x40000000),
    'cleric-other-bit': _set(CLERIC, unusable=0x80000000),
    'druid-bit': _set(DRUID, unusable=0x80000000, levels=1),
    'class-bit-and-good': _set(PALADIN, unusable=0x40000004, IsGood=1),
    'good-barred': _set(CLERIC, unusable=4, IsGood=1),
    'good-barred-not-good': _set(CLERIC, unusable=4),
    'evil-barred': _set(CLERIC, unusable=2, IsEvil=1),
    'evil-barred-not-evil': _set(CLERIC, unusable=2),
    'neutral-barred': _set(CLERIC, unusable=8),
    'neutral-barred-good': _set(CLERIC, unusable=8, IsGood=1),
    'neutral-barred-evil': _set(CLERIC, unusable=8, IsEvil=1),
    'lawful-barred': _set(CLERIC, unusable=0x10, IsLawful=1),
    'chaotic-barred': _set(CLERIC, unusable=1, IsChaotic=1),
    'lc-neutral-barred': _set(CLERIC, unusable=0x20),
    'lc-neutral-barred-lawful': _set(CLERIC, unusable=0x20, IsLawful=1),
    'lc-neutral-barred-chaotic': _set(CLERIC, unusable=0x20, IsChaotic=1),
    'all-barred-lawful-good': _set(CLERIC, unusable=0x3F, IsGood=1, IsLawful=1),
    'fighter': _set(5),
}

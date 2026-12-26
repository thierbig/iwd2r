"""The small functions of CGameSprite, one row each.

A getter, a setter or a forwarder needs its member, its arguments and a few
values; the case file is then three lines:

    import sprite_rows
    CASE, build, SETS = sprite_rows.row(0x453180)

Offsets are those of the listing.
"""
import sprite_model

WIDTHS = {'u8': 1, 'u16': 2, 'u32': 4}


def _getter(name, sym, off, path, ret):
    """`return m_x;` with every bit pattern that a wrong width would show."""
    bits = 8 * WIDTHS[ret]
    vals = (0, 1, 1 << (bits - 1), (1 << bits) - 1, 0x12345678 & (1 << bits) - 1)
    return dict(name=name, sym=sym, fields={'m': (off, path, WIDTHS[ret])}, ret=ret,
                sets={'%#x' % v: {'m': v} for v in vals})


def _address(name, sym, off, path):
    """`return &m_x;`"""
    return dict(name=name, sym=sym, fields={'m': (off, path, 0)}, ret='addr', sets={'address': {}})


def _setter(name, sym, off, path):
    """`m_x = value;`"""
    return dict(name=name, sym=sym, fields={'m': (off, path, 4)}, args=[('value', 'val')],
                sets={'%#x' % v: {'m': 0x55555555, 'value': v} for v in (0, 1, 0x80000000, 0xFFFFFFFF)})


ROWS = {
    # members by value
    0x453180: _getter('GetSequence', 'QAEFXZ', 0x5348, 'm_nSequence', 'u16'),
    0x45B750: _getter('GetHappiness', 'QAEFXZ', 0x5064, 'm_nHappiness', 'u16'),
    0x6F2C50: _getter('GetTargetId', 'UAEHXZ', 0x5690, 'm_targetId', 'u32'),
    0x728570: _getter('GetSpecialization', 'QAEIXZ', 0x80C, 'm_baseStats.m_specialization', 'u32'),
    0x5940D0: _getter('sub_5940D0', 'QAEIXZ', 0x80C, 'm_baseStats.m_specialization', 'u32'),
    0x453170: _getter('sub_453170', 'QAEHXZ', 0x7240, 'm_bHiding', 'u32'),
    0x594160: _getter('GetModalState', 'QAEEXZ', 0x4C53, 'm_nModalState', 'u8'),
    0x45B710: _getter('sub_45B710', 'QAEHXZ', 0x70F2, 'field_70F2', 'u32'),
    0x45B760: _getter('GetActive', 'QAEHXZ', 0x50A6, 'm_active', 'u32'),
    0x45B770: _getter('GetLocalVariables', 'QAEPAVCVariableHash@@XZ', 0x72B2, 'm_pLocalVariables', 'u32'),
    0x58FEE0: _getter('GetLastSong', 'QAEEXZ', 0x3D42, 'm_nLastSong', 'u8'),
    # members by address
    0x6F2B50: _address('GetVisibleTerrainTable', 'UAEPBEXZ', 0x50CB, 'm_visibleTerrainTable'),
    0x6F2C60: _address('GetTerrainTable', 'UAEPBEXZ', 0x50BB, 'm_terrainTable'),
    0x75E880: _address('GetLiveAIType', 'QAEABVCAIObjectType@@XZ', 0x3DFA, 'm_liveTypeAI'),
    0x4531C0: _address('GetEquipedEffectList', 'QAEPAVCGameEffectList@@XZ', 0x54FA, 'm_equipedEffectList'),
    0x4531D0: _address('GetTimedEffectList', 'QAEPAVCGameEffectList@@XZ', 0x5526, 'm_timedEffectList'),
    0x5F6810: _address('GetInnateSpells', 'QAEPAVCGameSpriteSpellList@@XZ', 0x4A84, 'm_innateSpells'),
    0x5F6820: _address('GetSongs', 'QAEPAVCGameSpriteSpellList@@XZ', 0x4AA0, 'm_songs'),
    0x58FED0: _address('GetShapeshifts', 'QAEPAVCGameSpriteSpellList@@XZ', 0x4ABC, 'm_shapeshifts'),
    # stores
    0x453160: _setter('sub_453160', 'QAEXH@Z', 0x7240, 'm_bHiding'),
    0x4531E0: _setter('SetStealthGreyOut', 'QAEXH@Z', 0x727A, 'm_nStealthGreyOut'),
    0x4531B0: dict(name='sub_4531B0', sym='QAEXXZ', fields={'m': (0x562C, 'field_562C', 4)},
                   sets={'was-0': {'m': 0}, 'was-7': {'m': 7}}),
    0x75E930: dict(name='sub_75E930', sym='QAEHH@Z', args=[('a1', 'val')], ret='u32',
                   sets={'0': {'a1': 0}, '5': {'a1': 5}}),
    # expressions
    0x728560: dict(name='Animate', sym='QAEHXZ', ret='u32',       # not STATE_DEAD (bit 11)
                   fields={'state': (0x920, 'm_derivedStats.m_generalState', 4)},
                   sets={'%#x' % v: {'state': v} for v in (0, 0x800, 0xFFFFF7FF, 0xFFFFFFFF, 0x400, 0x1000)}),
    0x726800: dict(name='sub_726800', sym='QAEHXZ', ret='u32',    # the shield slot of the weapon set
                   fields={'set': (0x4C68, 'm_nWeaponSet', 1)},
                   sets={str(v): {'set': v} for v in (0, 1, 2, 3, 0x80, 0xFF)}),
    0x6F2B60: dict(name='OnSearchMap', sym='UAEHXZ', ret='u32',
                   fields={'list': (0x1A, 'm_listType', 1), 'state': (0x920, 'm_derivedStats.m_generalState', 4),
                           'area': (0x12, 'm_pArea', 4), 'x': (0x6, 'm_pos.x', 4), 'y': (0xA, 'm_pos.y', 4)},
                   sets={n: {'list': 0, 'state': 0, 'area': 0x1234, 'x': 5, 'y': 6, **v} for n, v in {
                       'front': {}, 'back': {'list': 2}, 'back-asleep': {'list': 2, 'state': 1},
                       'back-other-state': {'list': 1, 'state': 0xFFFFFFFE}, 'flight': {'list': 1},
                       'no-area': {'area': 0}, 'x-0': {'x': 0, 'y': 0}, 'x-negative': {'x': -1},
                       'y-negative': {'y': -1}}.items()}),
    0x6F2C70: dict(name='GetCanSeeInvisible', sym='UAEHXZ', ret='u32',
                   fields={'action': (0x476, 'm_curAction.m_actionID', 2),
                           'see': (0x9EC, 'm_derivedStats.m_bSeeInvisible', 4),
                           'flags': (0x5AC, 'm_baseStats.m_flags', 4)},
                   sets={n: {'action': 0, 'see': 0, 'flags': 0, **v} for n, v in {
                       'no': {}, 'dialogue': {'action': 8}, 'start': {'action': 137}, 'noset': {'action': 139},
                       'interact': {'action': 198}, 'action-138': {'action': 138}, 'action-9': {'action': 9},
                       'see': {'see': 1}, 'flag': {'flags': 0x10000}, 'other-flags': {'flags': 0xFFFEFFFF}}.items()}),
    0x6F2BD0: dict(name='ResetAITypeLive', sym='UAEXXZ',
                   fields={'type': (0x25, 'm_typeAI.m_nGeneral', 1), 'live': (0x3DFF, 'm_liveTypeAI.m_nGeneral', 1),
                           'start': (0x3E3B, 'm_startTypeAI.m_nGeneral', 1)},
                   sets={'%d' % v: {'type': 9, 'live': v, 'start': 8} for v in (0, 1, 255)}),
    0x5940E0: dict(name='sub_5940E0', sym='QAEHE@Z', ret='u32', args=[('button', 'val')],
                   fields={'b%d' % i: (0x3D14 + 4 * i, 'field_3D14+%d' % (4 * i), 4) for i in range(9)},
                   sets={str(b): {'button': b, **{'b%d' % i: 0x1111 * (i + 1) for i in range(9)}}
                         for b in (0, 1, 8, 0x100, 0x107, 9, 255)}),
    0x594120: dict(name='sub_594120', sym='QAEXEH@Z', args=[('button', 'val'), ('value', 'val')],
                   fields={'b%d' % i: (0x3D14 + 4 * i, 'field_3D14+%d' % (4 * i), 4) for i in range(9)},
                   sets={str(b): {'button': b, 'value': 0x87654321, **{'b%d' % i: i for i in range(9)}}
                         for b in (0, 1, 8, 0x107, 9, 255)}),
    0x7642D0: dict(name='GetSkillValue', sym='QAEHI@Z', ret='u32', args=[('skill', 'val')],
                   fields={'s%d' % i: (0x7B4 + i, 'm_baseStats.m_skills+%d' % i, 1) for i in range(16)},
                   sets={**{'skill-%d' % b: {'skill': b, **{'s%d' % i: 3 * i + 1 for i in range(16)}}
                            for b in (0, 7, 15, 16, 0xFFFFFFFF)},
                         **{'value-%#x' % v: {'skill': 6, **{'s%d' % i: v for i in range(16)}}
                            for v in (0, 0x7F, 0x80, 0xFF)}}),
}


def row(addr):
    r = dict(ROWS[addr])
    name, sym, sets = r.pop('name'), r.pop('sym'), r.pop('sets')
    case, build = sprite_model.case(addr, 'CGameSprite::' + name, '?%s@CGameSprite@@%s' % (name, sym), **r)
    if r.get('world'):
        sets = sprite_model.with_game(sets)
    return case, build, sets

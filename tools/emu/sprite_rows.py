"""The small functions of CGameSprite, one row each.

A getter, a setter or a forwarder needs its member, its arguments and a few
values; the case file is then three lines:

    import sprite_rows
    CASE, build, SETS = sprite_rows.row(0x453180)

Offsets are those of the listing.  `note` says what the function does, for its
evidence file.
"""
import sprite_model
from sprite_model import T

WIDTHS = {'u8': 1, 'u16': 2, 'u32': 4}


def _getter(name, sym, off, path, ret):
    """`return m_x;` with every bit pattern that a wrong width would show."""
    bits = 8 * WIDTHS[ret]
    vals = (0, 1, 1 << (bits - 1), (1 << bits) - 1, 0x12345678 & (1 << bits) - 1)
    return dict(name=name, sym=sym, fields={'m': (off, path, WIDTHS[ret])}, ret=ret,
                note='Returns the %d-byte member %s at +%#x.' % (WIDTHS[ret], path, off),
                sets={'%#x' % v: {'m': v} for v in vals})


def _address(name, sym, off, path):
    """`return &m_x;`"""
    return dict(name=name, sym=sym, fields={'m': (off, path, 0)}, ret='addr',
                note='Returns the address of %s, +%#x.' % (path, off), sets={'address': {}})


def _setter(name, sym, off, path):
    """`m_x = value;`"""
    return dict(name=name, sym=sym, fields={'m': (off, path, 4)}, args=[('value', 'val')],
                note='Stores the argument in %s at +%#x.' % (path, off),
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
                   note='Sets field_562C at +0x562c to 1.',
                   sets={'was-0': {'m': 0}, 'was-7': {'m': 7}}),
    0x75E930: dict(name='sub_75E930', sym='QAEHH@Z', args=[('a1', 'val')], ret='u32', note='Answers 0 to every argument.',
                   sets={'0': {'a1': 0}, '5': {'a1': 5}}),
    # expressions
    0x728560: dict(name='Animate', sym='QAEHXZ', ret='u32',
                   note='TRUE unless bit 11 (dead) of the general state is set.',
                   fields={'state': (0x920, 'm_derivedStats.m_generalState', 4)},
                   sets={'%#x' % v: {'state': v} for v in (0, 0x800, 0xFFFFF7FF, 0xFFFFFFFF, 0x400, 0x1000)}),
    0x726800: dict(name='sub_726800', sym='QAEHXZ', ret='u32',
                   note='2 * weapon set + 44: the shield slot of that set. The set is an unsigned byte.',
                   fields={'set': (0x4C68, 'm_nWeaponSet', 1)},
                   sets={str(v): {'set': v} for v in (0, 1, 2, 3, 0x80, 0xFF)}),
    0x6F2B60: dict(name='OnSearchMap', sym='UAEHXZ', ret='u32',
                   note='On the front list or asleep, in an area, and at no negative coordinate.',
                   fields={'list': (0x1A, 'm_listType', 1), 'state': (0x920, 'm_derivedStats.m_generalState', 4),
                           'area': (0x12, 'm_pArea', 4), 'x': (0x6, 'm_pos.x', 4), 'y': (0xA, 'm_pos.y', 4)},
                   sets={n: {'list': 0, 'state': 0, 'area': 0x1234, 'x': 5, 'y': 6, **v} for n, v in {
                       'front': {}, 'back': {'list': 2}, 'back-asleep': {'list': 2, 'state': 1},
                       'back-other-state': {'list': 1, 'state': 0xFFFFFFFE}, 'flight': {'list': 1},
                       'no-area': {'area': 0}, 'x-0': {'x': 0, 'y': 0}, 'x-negative': {'x': -1},
                       'y-negative': {'y': -1}}.items()}),
    0x6F2C70: dict(name='GetCanSeeInvisible', sym='UAEHXZ', ret='u32',
                   note='TRUE while the current action is one of the four that start a dialogue (8, 137, 139, '
                        '198), when the derived stats see invisible, or with flag 0x10000 of the record.',
                   fields={'action': (0x476, 'm_curAction.m_actionID', 2),
                           'see': (0x9EC, 'm_derivedStats.m_bSeeInvisible', 4),
                           'flags': (0x5AC, 'm_baseStats.m_flags', 4)},
                   sets={n: {'action': 0, 'see': 0, 'flags': 0, **v} for n, v in {
                       'no': {}, 'dialogue': {'action': 8}, 'start': {'action': 137}, 'noset': {'action': 139},
                       'interact': {'action': 198}, 'action-138': {'action': 138}, 'action-9': {'action': 9},
                       'see': {'see': 1}, 'flag': {'flags': 0x10000}, 'other-flags': {'flags': 0xFFFEFFFF}}.items()}),
    0x6F2BD0: dict(name='ResetAITypeLive', sym='UAEXXZ',
                   note='Copies the general type byte of the live AI type to the current and the start type.',
                   fields={'type': (0x25, 'm_typeAI.m_nGeneral', 1), 'live': (0x3DFF, 'm_liveTypeAI.m_nGeneral', 1),
                           'start': (0x3E3B, 'm_startTypeAI.m_nGeneral', 1)},
                   sets={'%d' % v: {'type': 9, 'live': v, 'start': 8} for v in (0, 1, 255)}),
    0x5940E0: dict(name='sub_5940E0', sym='QAEHE@Z', ret='u32', args=[('button', 'val')],
                   note='Entry `button` (a byte, below 9 by the assertion) of the custom buttons at +0x3d14.',
                   fields={'b%d' % i: (0x3D14 + 4 * i, 'field_3D14+%d' % (4 * i), 4) for i in range(9)},
                   sets={str(b): {'button': b, **{'b%d' % i: 0x1111 * (i + 1) for i in range(9)}}
                         for b in (0, 1, 8, 0x100, 0x107, 9, 255)}),
    0x594120: dict(name='sub_594120', sym='QAEXEH@Z', args=[('button', 'val'), ('value', 'val')],
                   note='Stores entry `button` (a byte, below 9 by the assertion) of the custom buttons at +0x3d14.',
                   fields={'b%d' % i: (0x3D14 + 4 * i, 'field_3D14+%d' % (4 * i), 4) for i in range(9)},
                   sets={str(b): {'button': b, 'value': 0x87654321, **{'b%d' % i: i for i in range(9)}}
                         for b in (0, 1, 8, 0x107, 9, 255)}),
    0x7642D0: dict(name='GetSkillValue', sym='QAEHI@Z', ret='u32', args=[('skill', 'val')],
                   note='The base skill byte at +0x7b4 + skill, sign-extended (movsx at 0x7642F6); ours read it '
                        'unsigned. The skill is below 16 by the assertion, compared unsigned.',
                   fields={'s%d' % i: (0x7B4 + i, 'm_baseStats.m_skills+%d' % i, 1) for i in range(16)},
                   sets={**{'skill-%d' % b: {'skill': b, **{'s%d' % i: 3 * i + 1 for i in range(16)}}
                            for b in (0, 7, 15, 16, 0xFFFFFFFF)},
                         **{'value-%#x' % v: {'skill': 6, **{'s%d' % i: v for i in range(16)}}
                            for v in (0, 0x7F, 0x80, 0xFF)}}),
}


def row(addr):
    r = dict(ROWS[addr])
    name, sym, sets = r.pop('name'), r.pop('sym'), r.pop('sets')
    r_note = r.pop('note')
    case, build = sprite_model.case(addr, 'CGameSprite::' + name, '?%s@CGameSprite@@%s' % (name, sym), **r)
    build.note = r_note
    if r.get('world'):
        sets = sprite_model.with_game(sets)
    return case, build, sets


# --- forwarders and small rules ---
_LIVE, _START, _TYPE = (0x3DFA, 'm_liveTypeAI', 0), (0x3E36, 'm_startTypeAI', 0), (0x20, 'm_typeAI', 0)
_NET = {'provider': ('chitin', 0x96E, 'cNetwork.m_nServiceProvider', 4),
        'player': ('chitin', 0x104C, 'cNetwork.m_idLocalPlayer', 4)}
_STATS = 'm_derivedStats.m_spellStates'
_ORDER = {'provider': 0, 'player': 77, 'remote': 77, 'state': 0, 'unselectable': 0, 'EA': 2, 'morale': 0,
          'berserk': 0, 'rage': 0, 'confused': 0, 'timestop': 0, 'caster': 5, 'id': 9, 'ignore': 0}

ROWS.update({
    0x728460: dict(
        name='Orderable', sym='QAEHH@Z', ret='u32', world=True, args=[('ignore', 'val')],
        note='Can the player order this creature: his own in a session (unless the argument is set), not dead, no '
             'unselectable counter, EA up to 15, no morale failure, none of the states stone, frozen, helpless, '
             'stunned, panic, asleep, feebleminded and confused, berserk only while the frenzy is not active, no '
             'animal rage or state 179, charmed only with EA 5 or 7, and not stopped in time by another.',
        fields={**_NET, 'remote': (0x62, 'm_remotePlayerID', 4),
                'state': (0x920, 'm_derivedStats.m_generalState', 4),
                'unselectable': (0x724E, 'm_nUnselectableCounter', 4), 'EA': (0x24, 'm_typeAI.m_nEnemyAlly', 1),
                'morale': (0x7114, 'm_moraleFailure', 4), 'berserk': (0x722E, 'm_berserkActive', 4),
                'rage': (0xA10, _STATS + '+4', 1), 'confused': (0xA22, _STATS + '+22', 1),
                'timestop': ('game', 0x4B40, 'm_nTimeStop', 4),
                'caster': ('game', 0x4B44, 'm_nTimeStopCaster', 4), 'id': (0x5C, 'm_id', 4)},
        sets={n: {**_ORDER, **v} for n, v in {
            'yes': {}, 'session-mine': {'provider': 1}, 'session-other': {'provider': 1, 'remote': 5},
            'session-other-ignored': {'provider': 1, 'remote': 5, 'ignore': 1},
            **{'state-%d' % b: {'state': 1 << b} for b in range(32)},
            'berserk-active': {'state': 2, 'berserk': 1}, 'berserk-only-active': {'berserk': 1},
            'charmed-ea-5': {'state': 0x2000, 'EA': 5}, 'charmed-ea-6': {'state': 0x2000, 'EA': 6},
            'charmed-ea-7': {'state': 0x2000, 'EA': 7}, 'ea-15': {'EA': 15}, 'ea-16': {'EA': 16},
            'ea-255': {'EA': 255}, 'counter-1': {'unselectable': 1}, 'counter-negative': {'unselectable': -1},
            'morale': {'morale': 1}, 'rage': {'rage': 0x80}, 'rage-other-bits': {'rage': 0x7F},
            'state-179': {'confused': 8}, 'state-179-other-bits': {'confused': 0xF7},
            'timestop-other': {'timestop': 1}, 'timestop-own': {'timestop': 1, 'caster': 9},
        }.items()}),
    0x6F2BF0: dict(
        name='ResetAIType', sym='UAEXXZ', callees=['SetAI'],
        note='Sets the current type from the start type, then the live type, whose general byte (+0x3dff) is kept.',
        fields={'type': _TYPE, 'live': _LIVE, 'start': _START, 'general': (0x3DFF, 'm_liveTypeAI.m_nGeneral', 1)},
        sets={'general-%d' % v: {'general': v} for v in (0, 200)}),
    0x6F2B90: dict(
        name='SetAIType', sym='UAEXABVCAIObjectType@@HH@Z', callees=['SetAI'],
        note='Sets the current type, and on request the live and the start type.',
        fields={'type': _TYPE, 'live': _LIVE, 'start': _START},
        args=[('typeAI', 'val'), ('live?', 'val'), ('start?', 'val')],
        sets={'%d%d' % (a, b): {'typeAI': 0x13000100, 'live?': a, 'start?': b} for a in (0, 2) for b in (0, 1)}),
    0x71C0A0: dict(
        name='GetNumQuickWeaponSlots', sym='QAEHXZ', ret='u32', world=True,
        note='Asks the rules for the quick weapon slots of the class byte at +0x28.',
        fields={'class': (0x28, 'm_typeAI.m_nClass', 1)},
        callees={'GetNumQuickWeaponSlots': (0x545720, '?GetNumQuickWeaponSlots@CRuleTables@@QBEHE@Z', T, ['u8'])},
        sets={'class-%d' % c: {'class': c, 'ret': r} for c, r in ((1, 4), (5, 3), (255, 0))}),
    0x70F270: dict(
        name='GetChannel', sym='QAEEXZ', ret='u8', world=True, callees=['GetCharacterPortraitNum'], fields=['id'],
        note='The sound channel: 7 + portrait number for a party member, 13 for anybody else.',
        sets={str(r): {'id': 0x123, 'ret': r} for r in (0, 5, 0xFFFF, 0x1FFFF, -1)}),
    0x700BB0: dict(
        name='OnFormationButton', sym='UAEXABVCPoint@@@Z', args=[('pt', 'val')],
        note='A creature in sight makes sound 9; the point goes to the base class otherwise.',
        objects={'point': None}, size={'point': 0x10},
        fields={'seen': (0x60, 'm_canBeSeen', 2), 'x': ('point', 0, None, 4), 'y': ('point', 4, None, 4)},
        callees=['PlaySound', {'CGameObject::OnFormationButton': (
            0x4C7EE0, '?OnFormationButton@CGameObject@@UAEXABVCPoint@@@Z', T, ['point'])}],
        sets={str(v): {'seen': v, 'pt': '&point', 'x': 3, 'y': -4} for v in (0, 1, 0x7FFF, 0x8000)}),
    0x71F820: dict(
        name='GetNameRef', sym='QAEIXZ', ret='u32', world=True,
        note='The name\'s string reference; a creature without one is -2 - character slot (0 when it has none).',
        fields={'id': (0x5C, 'm_id', 4), 'name': (0x5A4, 'm_baseStats.m_name', 4)},
        callees={'GetCharacterSlotFromId': (0x5BD690, '?GetCharacterSlotFromId@CInfGame@@QAEHH@Z', T, ['u32'])},
        sets={'%#x-%d' % (n, r): {'id': 5, 'name': n, 'ret': r}
              for n, r in ((0, 3), (12345, 3), (0xFFFFFFFE, 1), (0xFFFFFFFF, 0), (0xFFFFFFFF, 5), (0xFFFFFFFF, -1))}),
    0x761990: dict(
        name='sub_761990', sym='QAEXXZ', fields={'timed': (0x5526, 'm_timedEffectList', 0)},
        note='Drops the timed effects that are not permanent, then takes all equipment off and on again.',
        callees={'RemoveAllEffects': (
            0x4C0990, '?RemoveAllEffectsIgnoreMoreThenPermanent@CGameEffectList@@QAEXPAU__POSITION@@HHEE@Z', T,
            ['u32', 'u32', 'u32', 'u8', 'u8']),
            'UnequipAll': (0x71B460, '?UnequipAll@CGameSprite@@QAEXH@Z', T, ['u32']),
            'EquipAll': (0x71B5E0, '?EquipAll@CGameSprite@@QAEXH@Z', T, ['u32'])},
        sets={'calls': {}}),
    0x727B40: dict(
        name='sub_727B40', sym='QAEHXZ', ret='u32', objects={'item': 'CItem', 'other': 'CItem'},
        note='FALSE when the weapon set\'s main hand holds a two-handed item (flag 2) or the off hand holds '
             'something too; an empty main hand answers TRUE.',
        fields={'set': (0x4C68, 'm_nWeaponSet', 1),
                **{'slot%d' % i: (0x4B84 + 4 * i, 'm_equipment.m_items+%d' % (0xAC + 4 * i), 4) for i in range(8)}},
        callees={'GetFlagsFile': (0x4E9BE0, '?GetFlagsFile@CItem@@QAEIXZ', T, [])},
        sets={n: {'set': s, **{'slot%d' % i: 0 for i in range(8)}, 'ret': r, **v} for n, s, r, v in (
            ('empty', 0, 0, {}), ('one-hand', 0, 0xFD, {'slot0': '&item'}), ('two-hand', 0, 2, {'slot0': '&item'}),
            ('both-hands', 0, 0, {'slot0': '&item', 'slot1': '&other'}), ('off-hand-only', 0, 2, {'slot1': '&other'}),
            ('set-3', 3, 2, {'slot6': '&item'}), ('set-3-other-slots', 3, 2, {'slot4': '&item', 'slot5': '&item'}))}),
    0x6FF2F0: dict(
        name='DropPath', sym='QAEXXZ', objects={'path': None}, fields={'path*': (0x5382, 'm_pPath', 4)},
        note='Frees the path and clears its pointer.',
        sets={'none': {'path*': 0}, 'path': {'path*': '&path'}}),
    0x71B3B0: dict(
        name='CheckToolTipItem', sym='QAEXE@Z', args=[('button', 'val')], objects={'item': 'CItem'},
        note='A quick item button (0x3c bytes each at +0x3828) takes the generic name of the item in its slot, '
             'twice: as its name and as the name in its ability. No slot or an empty one changes nothing.',
        fields={**{'%s%d' % (n, i): (0x3828 + 0x3C * i + o, 'm_quickItems+%d' % (0x3C * i + o), w)
                   for i in range(3) for n, o, w in (('slot', 0x1C, 2), ('name', 8, 4), ('ability name', 0x2A, 4))},
                **{'item%d' % i: (0x4AD8 + 4 * i, 'm_equipment.m_items+%d' % (4 * i), 4) for i in (0, 15, 17, 50)}},
        callees={'GetGenericName': (0x4E9B10, '?GetGenericName@CItem@@QAEIXZ', T, [])},
        sets={n: {'button': b, 'slot0': 15, 'slot1': 17, 'slot2': 0xFFFF, 'item0': 0, 'item15': '&item', 'item17': 0,
                  'item50': '&item', 'ret': [101, 202], **v} for n, b, v in (
            ('first', 0, {}), ('empty-slot', 1, {}), ('no-slot', 2, {}), ('third', 2, {'slot2': 50}),
            ('byte', 0x100, {}))}),
    0x726330: dict(
        name='sub_726330', sym='QAEXIH@Z', args=[('feat', 'val'), ('value', 'val')],
        note='Switches a feat that is used at a level, if the creature may use it (0x763150): expertise and power '
             'attack (0..5) exclude each other, as do arterial strike and hamstring (0..1); rapid shot (0..1) '
             'stands alone. A value out of range is an assertion.',
        fields={n: (0x4C54 + 4 * i, 'field_4C54+%d' % (4 * i), 4)
                for i, n in enumerate(('expertise', 'power attack', 'arterial', 'hamstring', 'rapid shot'))},
        callees={'sub_763150': (0x763150, '?sub_763150@CGameSprite@@QAEHI@Z', T, ['u32'])},
        sets={**{'feat-%d' % f: {'feat': f, 'value': 1, 'ret': 1, 'expertise': 11, 'power attack': 12,
                                 'arterial': 13, 'hamstring': 14, 'rapid shot': 15} for f in range(75)},
              **{'range-%d-%d' % (f, v): {'feat': f, 'value': v, 'ret': 1, 'expertise': 1, 'power attack': 2,
                                          'arterial': 3, 'hamstring': 4, 'rapid shot': 5}
                 for f in (5, 20, 26, 39, 42, 43, 44) for v in (-1, 0, 2, 5, 6)},
              'may-not': {'feat': 5, 'value': 1, 'ret': 0}}),
    0x7332D0: dict(
        name='ClearDialogActions', sym='QAEXXZ', world=True, messages=['CMessageDropPath'],
        note='An action that starts a dialogue (8, 137, 139, 198) becomes no action, through the virtual '
             'SetCurrAction, and the walk is dropped with a CMessageDropPath to itself.',
        fields=['id', {'action': (0x476, 'm_curAction.m_actionID', 2)}], callees=['AddMessage'],
        virtuals={('this', 0x90): ('SetCurrAction', [sprite_model.action])},
        sets={'action-%d' % a: {'action': a, 'id': 0x321} for a in (0, 7, 8, 9, 137, 138, 139, 140, 198, 0x8008)}),
    0x6FBA50: dict(
        name='GetNextWaypoint', sym='UAEXPAVCPoint@@@Z', args=[('pt', 'val')],
        note='The middle of the search square the walk goes to next, m_pPath[m_currPath - 1]; without a path the '
             'creature\'s own place.',
        objects={'path': None, 'point': None}, size={'path': 0x40, 'point': 0x10},
        fields={'path*': (0x5382, 'm_pPath', 4), 'step': (0x53C0, 'm_currPath', 2), 'x': (6, 'm_pos.x', 4),
                'y': (0xA, 'm_pos.y', 4), 'pt.x': ('point', 0, None, 4), 'pt.y': ('point', 4, None, 4),
                **{'p%d' % i: ('path', 4 * i, None, 4) for i in range(4)}},
        sets={n: {'pt': '&point', 'path*': '&path', 'step': s, 'x': 100, 'y': -3, 'p0': 0, 'p1': 0x1234,
                  'p2': 319, 'p3': 102399, **v} for n, s, v in (
            ('first', 1, {}), ('second', 2, {}), ('row-end', 3, {}), ('last', 4, {}), ('none', 1, {'path*': 0}))}),
})

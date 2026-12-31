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
    0x45B720: _getter('GetDirection', 'QAEFXZ', 0x5380, 'm_nDirection', 'u16'),
    # members by address
    0x6F2B50: _address('GetVisibleTerrainTable', 'UAEPBEXZ', 0x50CB, 'm_visibleTerrainTable'),
    0x453190: _address('GetBaseStats', 'QAEPAVCCreatureFileHeader@@XZ', 0x5A4, 'm_baseStats'),
    0x4531A0: _address('GetDerivedStats', 'QAEPAVCDerivedStats@@XZ', 0x920, 'm_derivedStats'),
    0x45B730: _address('GetAnimation', 'QAEPAVCGameAnimation@@XZ', 0x50EC, 'm_animation'),
    0x45B740: _address('GetEquipment', 'QAEPAVCGameSpriteEquipment@@XZ', 0x4AD8, 'm_equipment'),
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


# --- rules: classes, feats, skills, armour ---------------------------------
ITEM_TYPE = {'GetItemType': (0x4E97E0, '?GetItemType@CItem@@QAEGXZ', T, [])}
FEAT_VALUE = {'GetFeatValue': (0x762E20, '?GetFeatValue@CGameSprite@@QAEHI@Z', T, ['u32'])}
CLASS_LEVEL = {'GetClassLevel': (0x447990, '?GetClassLevel@CDerivedStats@@QAEIH@Z', T, ['u32'])}
FEEDBACK = {'FeedBack': (0x7349A0, '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z', T, ['u16'] + ['u32'] * 6)}
ATOL = {'atol': (0x7E7B03, ('import', 'api-ms-win-crt-convert-l1-1-0.dll!atol'), 'crt', ['cstr'])}
STATS = {'stats': (0x920, 'm_derivedStats', 0)}
RULES = {'rules': ('game', 0, 'm_ruleTables', 0)}
WORN = {'worn': (0x4ADC, 'm_equipment.m_items+4', 4)}


def _table(label, off, member, cells=4):
    """A 2DA of the rules: its cells (texts), its size and its default."""
    path = 'm_ruleTables.' + member
    return {label + '*': ('game', off + 0x18, path + '.m_pArray', 4), label + ' default': ('game', off + 0x1C, path + '.m_default', 4),
            label + ' width': ('game', off + 0x20, path + '.m_nSizeX', 2),
            label + ' height': ('game', off + 0x22, path + '.m_nSizeY', 2),
            **{'%s%d' % (label, i): (label + ' cells', 4 * i, None, 4) for i in range(cells)}}


def _cells(label, width, height, *texts, default=b'0'):
    return {label + '*': '&%s cells' % label, label + ' width': width, label + ' height': height,
            label + ' default': default, **{'%s%d' % (label, i): t for i, t in enumerate(texts)}}


def _number(text):
    return int(text or 0)


def _bits(*on):
    """Eight dwords of spell states with these bits set, by label."""
    return {'state%d' % i: sum(1 << (b & 31) for b in on if b >> 5 == i) for i in range(8)}


STATES = {'state%d' % i: (0xA0C + 4 * i, 'm_derivedStats.m_spellStates+%d' % (4 * i), 4) for i in range(8)}

ROWS.update({
    0x73D440: dict(
        name='sub_73D440', sym='QAEFPAVCItem@@@Z', ret='u16', args=[('weapon', 'val')],
        note='The feat value for the weapon in hand: every item type has its weapon feat, a fist or type 0 '
             'counts 1, a type without a feat 0. Tenser\'s Transformation lifts 0 to 1.',
        objects={'item': 'CItem'}, fields=STATES, callees={**ITEM_TYPE, **FEAT_VALUE},
        sets={**{'type-%d' % t: {'weapon': '&item', **_bits(), 'ret': {'GetItemType': t, 'GetFeatValue': 3}}
                 for t in range(80)},
              **{'type-%d-feat-%d-%s' % (t, f, 'tenser' if b else 'plain'): {
                  'weapon': '&item', **_bits(*b), 'ret': {'GetItemType': t, 'GetFeatValue': f}}
                 for t in (12, 15) for f in (0, 1, -1, 0x18000) for b in ((), (90,), (89, 91))}}),
    0x763DA0: dict(
        name='GetExtraSkillPoints', sym='QAEHE@Z', ret='u32', world=True, args=[('class', 'val')],
        note='Skill points of a level: the class column of SKILLPTS plus the base intelligence modifier, at least '
             '1; four times that at level 1; a human of the pure race gets 1 more, 2 at level 1.',
        objects={'skill cells': None},
        fields={**RULES, **_table('skill', 0xD9C, 'm_tSkillPoints'), 'int': (0x803, 'm_baseStats.m_INTBase', 1),
                'level': (0x966, 'm_derivedStats.m_nLevel', 1), 'race': (0x26, 'm_typeAI.m_nRace', 1),
                'subrace': (0x27, 'm_typeAI.m_nSubRace', 1)},
        callees={**ATOL, 'GetAbilityScoreModifier': (
            0x542510, '?GetAbilityScoreModifier@CRuleTables@@QBEHH@Z', T, ['u32'])},
        sets={n: {**_cells('skill', 3, 1, b'4', b'2', b'8'), 'class': c, 'int': 200, 'level': lv, 'race': r,
                  'subrace': sub, 'ret': {'atol': lambda seen: _number(seen[0]), 'GetAbilityScoreModifier': mod}}
              for n, c, lv, r, sub, mod in (
                  ('first', 1, 5, 2, 0, 1), ('third', 3, 5, 2, 0, -2), ('past-the-table', 4, 5, 2, 0, 3),
                  ('class-0', 0, 5, 2, 0, 3), ('at-least-1', 2, 7, 2, 0, -5), ('level-1', 2, 1, 2, 0, 1),
                  ('level-1-at-least', 2, 1, 2, 0, -9), ('human', 1, 2, 1, 0, 0), ('human-1', 1, 1, 1, 0, 0),
                  ('human-other', 1, 1, 1, 1, 0))}),
    0x71B9A0: dict(
        name='GetLayOnHandsAmount', sym='QAEFXZ', ret='u16', world=True,
        note='Hands the creature\'s type and derived stats to the rules.',
        fields={**RULES, **STATS, 'type': (0x20, 'm_typeAI', 0)},
        callees={'GetLayOnHandsAmount': (
            0x544930, '?GetLayOnHandsAmount@CRuleTables@@QBEFABVCAIObjectType@@AAVCDerivedStats@@@Z', T,
            ['addr', 'addr'])},
        sets={'%d' % v: {'ret': v} for v in (0, 25, -1)}),
    0x724690: dict(
        name='sub_724690', sym='QAEHF@Z', ret='u32', args=[('weight', 'val')], objects={'item': 'CItem'},
        note='Is the armour worn of this weight: 0 robe (67), 1 light (60, 61), 2 medium (62, 66, 68), 3 heavy '
             '(63..65)?',
        fields=WORN, callees=ITEM_TYPE,
        sets={'none': {'worn': 0, 'weight': 0},
              **{'%d-type-%d' % (w, t): {'worn': '&item', 'weight': w, 'ret': t}
                 for w in range(5) for t in range(58, 71)},
              'negative': {'worn': '&item', 'weight': 0xFFFF, 'ret': 67},
              'high-word': {'worn': '&item', 'weight': 0x10000, 'ret': 67}}),
    0x7243F0: dict(
        name='CheckAranceFailure', sym='QAEHH@Z', ret='u32', args=[('roll', 'val')], libs=(),
        note='Compare the signed low words of roll and chance, but pass both full values to FeedBack.',
        callees={**FEEDBACK, 'sub_724430': (0x724430, '?sub_724430@CGameSprite@@QAEHXZ', T, [])},
        sets={name: {'roll': roll, 'ret': {'sub_724430': chance}} for name, roll, chance in (
            ('below', 49, 50), ('equal', 50, 50), ('above', 51, 50),
            ('signed-roll', 0x8000, 0), ('signed-chance', 0, 0x8000),
            ('high-roll', 0x10001, 2), ('high-chance', 2, 0x10001),
            ('feedback', 0x10001, 0x20002))}),
    0x724540: dict(
        name='CheckDivineFailure', sym='QAEHH@Z', ret='u32', args=[('roll', 'val')],
        note='A divine spell fails when the roll is below the failure chance: the stat, +100 for mental '
             'domination, +20 each for blink and deafness, held to 0..100. A failure is reported.',
        fields={**STATES, 'chance': (0x9AA, 'm_derivedStats.m_nSpellFailureDivine', 2)}, callees=FEEDBACK,
        sets={**{'chance-%d-roll-%d' % (c & 0xFFFF, r): {'chance': c, 'roll': r, **_bits()}
                 for c in (0, 1, 50, 100, 200, -5) for r in (1, 49, 50, 99, 100)},
              **{'state-%d' % b: {'chance': 0, 'roll': 1, **_bits(b)} for b in range(72)},
              **{'states-%s' % '-'.join(map(str, b)): {'chance': c, 'roll': r, **_bits(*b)}
                 for b, c, r in (((38, 59), 0, 39), ((38, 59), 0, 40), ((38, 59, 72), -30, 99), ((72,), -30, 70),
                                 ((38,), -20, 1), ((59,), -15, 5))}}),
    0x7646E0: dict(
        name='GetMulticlassingPenalty', sym='QAEHXZ', ret='u32',
        note='20% for every class two or more levels behind the best one, up to 100. The race\'s favoured class '
             'does not count (when it is the best one, the next best takes its place), nor does a best class of '
             'level 2 or less.',
        fields={**STATS, 'level': (0x966, 'm_derivedStats.m_nLevel', 1),
                'kit': (0x80C, 'm_baseStats.m_specialization', 4)},
        callees={**CLASS_LEVEL,
                 'GetRacialFavoredClass': (0x764590, '?GetRacialFavoredClass@CGameSprite@@QAEHAAI@Z', T, ['out']),
                 'GetBestClass': (0x447AD0, '?GetBestClass@CDerivedStats@@QAEHXZ', T, [])},
        sets={n: {'level': sum(lv.values()), 'kit': kit, 'out': {'GetRacialFavoredClass': need},
                  'ret': {'GetRacialFavoredClass': fav, 'GetBestClass': best,
                          'GetClassLevel': lambda seen, lv=lv: lv.get(seen[1], 0)}}
              for n, fav, best, lv, need, kit in (
                  ('no-level', 5, 5, {}, 0, 0), ('one-class', 5, 5, {5: 9}, 0, 0), ('one-other', 5, 9, {9: 9}, 0, 0),
                  ('two-even', 1, 5, {5: 4, 9: 3}, 0, 0), ('two-behind', 1, 5, {5: 5, 9: 3}, 0, 0),
                  ('favoured-behind', 9, 5, {5: 5, 9: 1}, 0, 0), ('favoured-best', 5, 5, {5: 9, 9: 1}, 0, 0),
                  ('favoured-best-three', 5, 5, {5: 9, 9: 1, 3: 4}, 0, 0),
                  ('favoured-best-tie', 5, 5, {5: 9, 9: 4, 3: 4, 11: 2}, 0, 0),
                  ('favoured-kit-no', 11, 11, {11: 9, 9: 1}, 0x40, 0x80), ('favoured-kit', 11, 11, {11: 9, 9: 1}, 0x40, 0xC0),
                  ('best-is-2', 1, 5, {5: 2, 9: 0}, 0, 0), ('best-is-3', 1, 5, {5: 3, 9: 1}, 0, 0),
                  ('five', 1, 5, {5: 9, 2: 1, 3: 1, 4: 1, 6: 1, 7: 1}, 0, 0),
                  ('seven', 1, 5, {5: 9, 2: 1, 3: 1, 4: 1, 6: 1, 7: 1, 8: 1, 9: 1}, 0, 0),
                  ('class-11', 1, 5, {5: 9, 11: 1}, 0, 0), ('class-12', 1, 5, {5: 9, 12: 1}, 0, 0))}),
    0x763CB0: dict(
        name='GetExtraFeats', sym='QAEHE@Z', ret='u32', world=True, args=[('class', 'val')],
        note='Feats of a level: FEATLVL at the character level plus FEATCLAS at class and class level; at level 1 '
             'one more for a human of the pure race and for a strongheart halfling.',
        objects={'feat cells': None, 'class cells': None},
        fields={**RULES, **STATS, **_table('feat', 0xD54, 'm_tFeatLevel'),
                **_table('class', 0xD30, 'm_tFeatClass', 6), 'level': (0x966, 'm_derivedStats.m_nLevel', 1),
                'race': (0x26, 'm_typeAI.m_nRace', 1), 'subrace': (0x27, 'm_typeAI.m_nSubRace', 1)},
        callees={**ATOL, **CLASS_LEVEL},
        sets={n: {**_cells('feat', 1, 3, b'1', b'20', b'300'), **_cells('class', 2, 3, *(b'%d000' % i for i in range(1, 7))),
                  'level': lv, 'class': c, 'race': r, 'subrace': sub,
                  'ret': {'GetClassLevel': cl, 'atol': lambda seen: _number(seen[0])}}
              for n, lv, c, cl, r, sub in (
                  ('human-1', 1, 1, 1, 1, 0), ('human-other', 1, 1, 1, 1, 1), ('human-2', 2, 1, 2, 1, 0),
                  ('strongheart', 1, 2, 1, 5, 1), ('halfling', 1, 2, 1, 5, 0), ('elf', 1, 2, 1, 2, 0),
                  ('second-class', 3, 2, 3, 2, 0), ('past-the-table', 4, 3, 4, 2, 0), ('no-class-level', 3, 2, 0, 2, 0),
                  ('no-level', 0, 0, 0, 1, 0))}),
    0x7630A0: dict(
        name='GetMaxFeatValue', sym='QAEHI@Z', ret='u32', args=[('feat', 'val')],
        note='How often a feat can be taken: 1, or 2, 3 or 5 by the table at 0x76310C. No such feat is an assertion.',
        sets={'feat-%d' % f: {'feat': f} for f in (*range(76), 0x80000000, 0xFFFFFFFF)}),
    0x762830: dict(
        name='HasClassLevel', sym='QAEHH@Z', ret='u32', args=[('class', 'val')],
        note='Has the creature a level in this class (1..11, else an assertion)?',
        fields={'level%d' % i: (0x627 + i, 'm_baseStats.m_classLevels+%d' % i, 1) for i in range(11)},
        sets={'%s-%d' % (n, c): {'class': c, **{'level%d' % i: (i % 2 ^ odd) * 200 for i in range(11)}}
              for n, odd in (('odd', 1), ('even', 0)) for c in (-1, *range(13))}),
    0x764270: dict(
        name='SetSkillValue', sym='QAEXIH@Z', args=[('skill', 'val'), ('value', 'val')],
        note='Stores the low byte of a base skill; a negative value or no such skill is an assertion.',
        fields={'skill%d' % i: (0x7B4 + i, 'm_baseStats.m_skills+%d' % i, 1) for i in range(16)},
        sets={**{'skill-%d' % i: {'skill': i, 'value': 40 + i} for i in range(17)},
              **{'value-%d' % v: {'skill': 3, 'value': v} for v in (-1, 0, 255, 0x1FF, 0x7FFFFFFF)},
              'neither': {'skill': 16, 'value': -1}}),
    0x762760: dict(
        name='GetClassLevel', sym='QAEHH@Z', ret='u32', args=[('class', 'val')],
        note='The base level in this class (1..11, else an assertion).',
        fields={'level%d' % i: (0x627 + i, 'm_baseStats.m_classLevels+%d' % i, 1) for i in range(11)},
        sets={'%d' % c: {'class': c, **{'level%d' % i: 0xF0 + i for i in range(11)}} for c in (-1, *range(13))}),
    0x71FBA0: dict(
        name='GetNumInventoryPersonalSlots', sym='QAEXAAH0@Z', args=[('used', 'val'), ('total', 'val')],
        note='The 24 slots of the backpack (18..41), and how many hold an item.',
        objects={'numbers': None, 'item': 'CItem'},
        fields={'used': ('numbers', 0, None, 4), 'total': ('numbers', 4, None, 4),
                **{'slot%d' % i: (0x4AD8 + 4 * i, 'm_equipment.m_items+%d' % (4 * i), 4) for i in range(51)}},
        sets={n: {'used': '@used', 'total': '@total', **{'slot%d' % i: '&item' if i in full else 0 for i in range(51)}}
              for n, full in (('empty', ()), ('full', range(51)), ('first', (18,)), ('last', (41,)),
                              ('around', (17, 42)), ('some', (3, 18, 20, 33, 41, 50)))}),
    0x71F6E0: dict(
        name='sub_71F6E0', sym='QAEHXZ', ret='u32',
        note='A base chance to notice: 15 for bard, monk and rogue, 5 for the casters, 10 for the rest; elf +20, '
             'dwarf +10, halfling +5; 100 while searching (modal state 2).',
        fields={'class': (0x28, 'm_typeAI.m_nClass', 1), 'race': (0x26, 'm_typeAI.m_nRace', 1),
                'modal': (0x4C53, 'm_nModalState', 1)},
        sets={**{'class-%d' % c: {'class': c, 'race': 1, 'modal': 0} for c in (*range(13), 255)},
              **{'race-%d' % r: {'class': 9, 'race': r, 'modal': 1} for r in (*range(9), 255)},
              **{'modal-%d' % v: {'class': 3, 'race': 2, 'modal': v} for v in range(6)}}),
    0x71B910: dict(
        name='GetBackstabDamageMultiplier', sym='QAEFXZ', ret='u16', world=True,
        note='A rogue\'s sneak attack dice: BACKSTAB at the bard, monk and rogue level of the active stats, 0 for '
             'anybody else.',
        objects={'stab cells': None},
        fields={**RULES, **STATS, 'temp': (0x1778, 'm_tempStats', 0), 'type': (0x20, 'm_typeAI', 0),
                'active': (0x72A4, 'm_bAllowEffectListCall', 4), **_table('stab', 0x5E0, 'm_tBackstabMultiplier')},
        callees={**ATOL, 'IsClassValid': (0x40D7E0, '?IsClassValid@CAIObjectType@@QBEHE@Z', T, ['u8']),
                 'GetBardMonkRogueLevel': (
                     0x4473F0, '?GetBardMonkRogueLevel@CDerivedStats@@QAEIXZ', T, [])},
        sets={n: {**_cells('stab', 3, 1, b'1', b'2', b'70000', default=b'5'), 'active': a,
                  'ret': {'IsClassValid': v, 'GetBardMonkRogueLevel': lv, 'atol': lambda seen: _number(seen[0])}}
              for n, v, a, lv in (('not', 0, 1, 1), ('level-1', 1, 1, 1), ('level-1-temp', 1, 0, 1), ('level-0', 1, 1, 0),
                                  ('level-2', 1, 1, 2), ('past-the-table', 1, 1, 3))}),
    0x724360: dict(
        name='sub_724360', sym='QAEHXZ', ret='u32', objects={'item': 'CItem'}, fields=WORN, callees=ITEM_TYPE,
        note='The arcane failure of the armour worn, by its item type (60..68).',
        sets={'none': {'worn': 0}, **{'type-%d' % t: {'worn': '&item', 'ret': t} for t in (0, *range(58, 71), 0xFFFF)}}),
    0x724270: dict(
        name='sub_724270', sym='QAEHXZ', ret='u32', objects={'item': 'CItem'},
        note='The arcane failure of the shield in hand, by its item type; the bucklers 00BARD04 and 00HFBD04 have none.',
        fields={'set': (0x4C68, 'm_nWeaponSet', 1), 'resref': ('item', 0xC, 'cResRef', 4),
                'resref2': ('item', 0x10, 'cResRef+4', 4),
                **{'slot%d' % i: (0x4B84 + 4 * i, 'm_equipment.m_items+%d' % (0xAC + 4 * i), 4) for i in range(8)}},
        callees=ITEM_TYPE,
        sets={n: {'set': w, **{'slot%d' % i: '&item' if i == 2 * w + 1 and full else 0 for i in range(8)}, 'ret': t,
                  'resref': int.from_bytes(r[:4], 'little'), 'resref2': int.from_bytes(r[4:], 'little')}
              for n, w, full, t, r in (
                  ('none', 0, 0, 47, b'00SHLD01'), *(('type-%d' % t, 0, 1, t, b'00SHLD01') for t in range(39, 56)),
                  *(('set-%d' % w, w, 1, 47, b'00SHLD01') for w in range(4)),
                  ('bard', 1, 1, 41, b'00BARD04'), ('halfling', 1, 1, 41, b'00HFBD04'), ('bard-5', 1, 1, 41, b'00BARD05'),
                  ('bard-large', 1, 1, 47, b'00BARD04'))}),
    0x7240A0: dict(
        name='sub_7240A0', sym='QAEHXZ', ret='u32', objects={'item': 'CItem'},
        note='The penalty of armour worn without enough armour proficiency, one less for flag 8 (masterwork).',
        fields={**WORN, 'flags': ('item', 0x20, 'm_flags', 4)}, callees={**ITEM_TYPE, **FEAT_VALUE},
        sets={'none': {'worn': 0, 'flags': 0},
              **{'type-%d-feat-%d-%x' % (t, f, fl): {'worn': '&item', 'flags': fl,
                                                     'ret': {'GetItemType': t, 'GetFeatValue': f}}
                 for t in range(59, 70) for f in range(-1, 4) for fl in (0xFFFFFFF7, 8)}}),
    0x724170: dict(
        name='sub_724170', sym='QAEHXZ', ret='u32', objects={'item': 'CItem'},
        note='The penalty of a shield held without shield proficiency, one less for flag 8; none for the bucklers '
             '00BARD04 and 00HFBD04.',
        fields={'set': (0x4C68, 'm_nWeaponSet', 1), 'resref': ('item', 0xC, 'cResRef', 4),
                'resref2': ('item', 0x10, 'cResRef+4', 4), 'flags': ('item', 0x20, 'm_flags', 4),
                **{'slot%d' % i: (0x4B84 + 4 * i, 'm_equipment.m_items+%d' % (0xAC + 4 * i), 4) for i in range(8)}},
        callees={**ITEM_TYPE, **FEAT_VALUE},
        sets={n: {'set': w, 'flags': fl, **{'slot%d' % i: '&item' if i == 2 * w + 1 and full else 0 for i in range(8)},
                  'ret': {'GetItemType': t, 'GetFeatValue': f},
                  'resref': int.from_bytes(r[:4], 'little'), 'resref2': int.from_bytes(r[4:], 'little')}
              for n, w, full, t, r, f, fl in (
                  ('none', 0, 0, 47, b'00SHLD01', 0, 0),
                  *(('type-%d-%x' % (t, fl), 0, 1, t, b'00SHLD01', 0, fl) for t in range(39, 56) for fl in (0xF7, 8)),
                  *(('feat-%d' % f, 2, 1, 47, b'00SHLD01', f, 0) for f in (-1, 1, 2)),
                  ('bard', 1, 1, 41, b'00BARD04', 0, 0), ('halfling', 1, 1, 41, b'00HFBD04', 0, 0),
                  ('bard-5', 1, 1, 41, b'00BARD05', 0, 0), ('bard-large', 3, 1, 47, b'00BARD04', 0, 0))}),
    0x71B8D0: dict(
        name='GetTurnUndeadLevel', sym='QAEFXZ', ret='u16', fields=STATS, callees=CLASS_LEVEL,
        note='Cleric levels plus the paladin levels above 2.',
        sets={'cleric-%d-paladin-%d' % (c, p): {'ret': {'GetClassLevel': lambda seen, c=c, p=p: {3: c, 7: p}[seen[1]]}}
              for c, p in ((0, 0), (5, 0), (5, 2), (5, 3), (0, 9), (0x10001, 1))}),
    0x762E20: dict(
        name='GetFeatValue', sym='QAEHI@Z', ret='u32', args=[('feat', 'val')],
        note='The level of a feat: 0 when its bit is clear, else its own counter byte (26 feats have one) or 1.',
        fields={**{'feats%d' % i: (0x75C + 4 * i, 'm_baseStats.m_feats+%d' % (4 * i), 4) for i in range(3)},
                **{'value%d' % i: (0x774 + i, 'm_baseStats.m_featBow+%d' % (i - 0), 1) for i in range(26)}},
        sets={**{'feat-%d' % f: {'feat': f, **{'feats%d' % i: 1 << (f & 31) if i == f >> 5 else 0 for i in range(3)},
                                 **{'value%d' % i: 0xC0 + i for i in range(26)}} for f in range(76)},
              **{'feat-%d-clear' % f: {'feat': f, **{'feats%d' % i: 0xFFFFFFFF ^ (1 << (f & 31) if i == f >> 5 else 0)
                                                     for i in range(3)},
                                       **{'value%d' % i: 0xC0 + i for i in range(26)}} for f in range(75)}}),
    0x762740: dict(
        name='HasClassMask', sym='QAEHI@Z', ret='u32', args=[('mask', 'val')], objects={'type': 'CAIObjectType'},
        size={'type': 0x40}, note='Has the creature\'s type one of these classes?',
        fields={'classes': ('type', 0x18, 'm_nClassMask', 4)}, virtuals={('this', 0x10): ('GetAIType', [])},
        sets={'%#x-%#x' % (a, b): {'classes': a, 'mask': b, 'ret': '&type'}
              for a, b in ((0, 0xFFFFFFFF), (0x10, 0x30), (0x10, 0x20), (0x80000000, 0x80000000))}),
    0x7238A0: dict(
        name='GetLevel', sym='QAEHXZ', ret='u32', fields=STATS,
        note='The derived stat of the level sum.',
        callees={'GetAtOffset': (0x446DD0, '?GetAtOffset@CDerivedStats@@QAEHF@Z', T, ['u16'])},
        sets={'%d' % v: {'ret': v} for v in (1, -1)}),
    0x7166D0: dict(
        name='CanCast', sym='QAEEEIPAVCSpell@@@Z', ret='u8', world=True, objects={'spell': 'CSpell'},
        note='A caster needs 11 + spell level in charisma (bard, sorcerer), wisdom (cleric, druid, paladin, ranger) '
             'or intelligence (wizard); the other classes never can, nor can anybody a spell of level 9 or more.',
        args=[('class', 'val'), ('kit', 'val'), ('which', 'val')],
        fields={'int': (0x976, 'm_derivedStats.m_nINT', 2), 'wis': (0x978, 'm_derivedStats.m_nWIS', 2),
                'cha': (0x97E, 'm_derivedStats.m_nCHR', 2), 'name': ('spell', 8, 'cResRef', 0)},
        callees={'GetSpellLevel': (0x5CAC30, '?GetSpellLevel@CInfGame@@QAEHABVCResRef@@EI@Z', T, ['addr', 'u8', 'u32'])},
        sets={**{'class-%d-%s' % (c, k): {'class': c, 'kit': 0x40, 'which': '&spell', 'ret': 2,
                                          **{q: 13 if q == k else 12 for q in ('int', 'wis', 'cha')}}
                 for c in range(13) for k in ('int', 'wis', 'cha')},
              **{'level-%d-%d' % (lv, v): {'class': 11, 'kit': 0, 'which': '&spell', 'ret': lv, 'int': v, 'wis': 99,
                                           'cha': 99}
                 for lv, v in ((8, 19), (8, 18), (9, 99), (0, 11), (0, -1), (-1, 10), (-12, -1))},
              'no-class-low': {'class': 0, 'kit': 0, 'which': '&spell', 'ret': -11, 'int': 1, 'wis': 1, 'cha': 1}}),
    0x71B400: dict(
        name='GetQuickItem', sym='QAEPAVCItem@@E@Z', ret='addr', args=[('button', 'val')], objects={'item': 'CItem'},
        note='The item behind a quick item button; none for slot -1. No such button is an assertion.',
        fields={**{'slot%d' % i: (0x3844 + 0x3C * i, 'm_quickItems+%d' % (0x3C * i + 0x1C), 2) for i in range(3)},
                **{'item%d' % i: (0x4AD8 + 4 * i, 'm_equipment.m_items+%d' % (4 * i), 4) for i in (0, 15, 17, 50)}},
        sets={n: {'button': b, 'slot0': 15, 'slot1': 0xFFFF, 'slot2': 50, 'item0': 0, 'item15': '&item', 'item17': 0,
                  'item50': 0} for n, b in (('first', 0), ('no-slot', 1), ('empty', 2), ('no-button', 3), ('byte', 0x100))}),
    0x7245D0: dict(
        name='sub_7245D0', sym='QAEEXZ', ret='u8', fields=STATES,
        note='Is the creature unable to act: hopelessness, held or in Otiluke\'s sphere?',
        sets={'none': _bits(), **{'state-%d' % b: _bits(b) for b in range(64)}}),
    0x7245F0: dict(
        name='GetNextHatedRacesSlot', sym='QAEHXZ', ret='u32',
        note='The first of the eight favoured enemy slots that holds no race (255); 8 when all are taken.',
        fields={'enemy%d' % i: (0x7F7 + i, 'm_baseStats.m_favoredEnemies+%d' % i, 1) for i in range(8)},
        sets={n: {'enemy%d' % i: 255 if i in free else i for i in range(8)}
              for n, free in (('first', range(8)), ('third', (2, 5)), ('last', (7,)), ('none', ()))}),
})


# --- joining and leaving the party -----------------------------------------
_SETTINGS = '@CMultiplayerSettings@@QAEX'
PARTY = {
    'AddMessage': (0x4F7500, '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z', T,
                   [sprite_model.trigger_message, 'u32']),
    'CharacterPartyOrderRequest': (0x432050, '?CharacterPartyOrderRequest@CBaldurMessage@@QAEEXZ', T, []),
    'GetCharacterSlot': (0x5BD650, '?GetCharacterSlot@CInfGame@@QAEHH@Z', T, ['u32']),
    'SetCharacterControlledByPlayer': (0x518710, '?SetCharacterControlledByPlayer' + _SETTINGS + 'HHEE@Z', T,
                                       ['u32', 'u32', 'u8', 'u8']),
    'SignalCharacterStatus': (0x518BA0, '?SignalCharacterStatus' + _SETTINGS + 'HEEE@Z', T,
                              ['u32', 'u8', 'u8', 'u8']),
    'SetCharacterReady': (0x518A70, '?SetCharacterReady' + _SETTINGS + 'HEE@Z', T, ['u32', 'u8', 'u8']),
}
JOINED = {'RecordJoinParty': (0x4CB000, '?RecordJoinParty@CGameStatsSprite@@QAEXXZ', T, [])}
PARTY_FIELDS = {
    'id': (0x5C, 'm_id', 4), 'area*': (0x12, 'm_pArea', 4), 'gamestats': (0x4BB6, 'm_cGameStats', 0),
    'in area': ('area', 0x1ED, 'm_nCharacters', 1), 'host': ('chitin', 0x1033, 'cNetwork.m_bIsHost', 1),
    'connected': ('chitin', 0x1032, 'cNetwork.m_bConnectionEstablished', 1),
    'net': ('chitin', 0x4888, 'm_cBaldurMessage', 0), 'settings': ('game', 0x1BB2, 'm_multiplayerSettings', 0)}
SCRIPTS = {'CAIScript': (0x45FE00, '??0CAIScript@@QAE@VCResRef@@@Z', T, ['u32', 'u32']),
           'Read': (0x40F160, '?Read@CAIScript@@QAEXVCResRef@@H@Z', T, ['u32', 'u32', 'u32'])}
_SCRIPT = {('this', 0x94): ('SetScript', ['u16', 'addr'])}
_SIX = {'id': 9, 'area*': '&area', 'in area': 2, 'host': 0, 'connected': 0}


def _slots(*ids):
    return lambda seen: ids[seen[1]]


ROWS.update({
    0x751BD0: dict(
        name='sub_751BD0', sym='QAEXXZ', world=True, objects={'area': 'CGameArea'}, fields=PARTY_FIELDS,
        messages=['CMessageVisibilityMapMove', 'CMessageChangeDirection'], callees={**PARTY, **JOINED},
        note='Somebody from the overflow takes a free place in the party: he starts to clear the fog of war '
             '(CMessageVisibilityMapMove, vtable 0x84C3C4, at 0x751BE9), counts in his area, and a host hands his '
             'slot to the local player.',
        sets={n: {**_SIX, 'in area': c, 'host': h, 'connected': on, 'ret': {'GetCharacterSlot': _slots(*ids)}}
              for n, c, h, on, ids in (
                  ('single', 2, 1, 0, (1, 9, 3, 0, 0, 0)), ('host', 0, 1, 1, (9, 2, 3, 4, 5, 6)),
                  ('host-last', 254, 1, 1, (1, 2, 3, 4, 5, 9)), ('guest', 255, 0, 1, (9, 2, 3, 4, 5, 6)),
                  ('host-2', 1, 2, 2, (9, 2, 3, 4, 5, 6)), ('twice', 1, 1, 1, (9, 2, 9, 4, 5, 6)))}),
    0x750F10: dict(
        name='JoinParty', sym='QAEFXZ', ret='u16', world=True, objects={'area': 'CGameArea'}, fresh=True,
        note='A creature joins: into the party, or the overflow when that is full. In the party he starts to clear the '
             'fog of war (CMessageVisibilityMapMove, vtable 0x84C3C4, at 0x751022) and his gold goes to the party. '
             'Contents of a new script are not compared, only the name it was made or read with.',
        messages=['CMessageVisibilityMapMove', 'CMessageChangeDirection', 'CMessagePartyGold', 'CMessageSetTrigger',
                  'CMessageSetDialogResRef'],
        extra={'join file': 0x8DF098, 'join file_ours': ('map', '?JOIN_DIALOG_FILE@CRuleTables@@2VCString@@B')},
        fields={**PARTY_FIELDS, 'flags': (0x5AC, 'm_baseStats.m_flags', 4), 'gold': (0x5B8, 'm_baseStats.m_gold', 4),
                'gold now': (0x988, 'm_derivedStats.m_nGold', 4), 'fatigue': (0x601, 'm_baseStats.m_fatigue', 1),
                'reputation': (0x5E0, 'm_baseStats.m_reputation', 1), 'joined at': (0x722A, 'field_722A', 4),
                'strongest': (0x4BB6, 'm_cGameStats.m_strStrongestKillName', 4), 'EA': (0x24, 'm_typeAI.m_nEnemyAlly', 1),
                'EA live': (0x3DFE, 'm_liveTypeAI.m_nEnemyAlly', 1), 'EA start': (0x3E3A, 'm_startTypeAI.m_nEnemyAlly', 1),
                'name': (0x20, 'm_typeAI', 4), 'dialog': (0x56DC, 'm_dialog', 8),
                'script name': (0x554, 'm_scriptName', 4), 'time': ('game', 0x1B78, 'm_worldTime.m_gameTime', 4),
                'members': ('game', 0x3846, 'm_nCharacters', 2), 'dialogs': ('game', 0x8B0, 'm_ruleTables.m_tPostDialog', 0),
                'no dialog': ('game', 0x8CC, 'm_ruleTables.m_tPostDialog.m_default', 4),
                'found': ('game', 0x5380, None, 4),
                **{'member%d' % i: ('game', 0x382E + 4 * i, 'm_characterPortraits+%d' % (4 * i), 4) for i in range(6)}},
        size={'game': 0x5400},
        callees={**PARTY, **JOINED, **SCRIPTS, 'GetCharacterPortraitNum': sprite_model.FUNCS['GetCharacterPortraitNum'],
                 'AddCharacterToParty': (0x5BD070, '?AddCharacterToParty@CInfGame@@QAEHHF@Z', T, ['u32', 'u16']),
                 'AddCharacterToOverflow': (0x5C2250, '?AddCharacterToOverflow@CInfGame@@QAEHH@Z', T, ['u32']),
                 'DropPath': (0x6FF2F0, '?DropPath@CGameSprite@@QAEXXZ', T, []),
                 'GetAt': (0x403340, '?GetAt@C2DArray@@QBEABVCString@@ABV2@0@Z', T,
                           [lambda m, at, v: v == at('join file'), 'string'])},
        virtuals={('this', 0x6C): ('ClearActions', ['u32']), **_SCRIPT},
        sets={n: {**_SIX, 'in area': c, 'host': h, 'connected': on, 'flags': fl, 'gold': 321, 'strongest': k,
                  'name': b'Hero', 'script name': b'HERO', 'no dialog': b'NONE', 'found': dlg, 'time': 12345,
                  'members': k and 2, 'member0': 9, 'member1': 77,
                  'ret': {'GetCharacterPortraitNum': num, 'AddCharacterToParty': p, 'AddCharacterToOverflow': o,
                          'GetAt': '@found', 'GetCharacterSlot': _slots(5, 9, 0, 0, 0, 0)}}
              for n, num, p, o, c, h, on, fl, k, dlg in (
                  ('already', 0, 1, 1, 2, 1, 0, 0, 1, b'HEROD'), ('nowhere', 0xFFFF, 0, 0, 2, 1, 0, 0, 1, b'HEROD'),
                  ('single', 0xFFFF, 1, 0, 2, 1, 0, 0, 1, b'HEROD'), ('no-kill', 0xFFFF, 1, 0, 255, 1, 0, 0x800, 0, b'NONE'),
                  ('host', 0xFFFF, 1, 0, 0, 1, 1, 0x800, 1, b'HEROD'), ('guest', 0xFFFF, 1, 0, 254, 0, 1, 0, 1, b'none'),
                  ('overflow', 0xFFFF, 0, 1, 2, 1, 0, 0, 1, b'HEROD'),
                  ('overflow-host', 0xFFFF, 0, 1, 2, 1, 1, 0x800, 1, b'NONE'))}),
    0x751CD0: dict(
        name='LeaveParty', sym='QAEFXZ', ret='u16', world=True, objects={'area': 'CGameArea', 'screen': None}, fresh=True,
        note='A member leaves: he no longer clears the fog of war (CMessageVisibilityMapMove, vtable 0x84C3C4, at '
             '0x751FBC), becomes neutral, his place goes back to the host. The SelectCharacter/SelectToolbar tail '
             '(0x752610) runs in stranger: an area with 0 characters returns to the protagonist. Read-verified '
             'without a set: the GetDeny loop constants (exe 0x851870=SHARED/0x851871=DENIED/0x85186C=SUCCESS/'
             '0x851878=INVALID_INDEX, byte-read from the exe = our CGameObjectArray enum) and the active-engine '
             'inner arm 0x752661-0x7526A9 (GetSelectedCharacter vs GetCharacterPortraitNum(m_id), OnPortraitLClick '
             'after) - driving it needs a real CBaldurEngine-class object and the fixture id=9==member0 tie would '
             'fire the real OnPortraitLClick UI. Not run: the member who died on his feet (0x751D45-0x751F3E, all '
             'sets hp=5>0), those who wait in the overflow, and items to hand back.',
        messages=['CMessageVisibilityMapMove', 'CMessageChangeDirection', 'CMessageSetTrigger'],
        fields={**PARTY_FIELDS, 'hp': (0x5C0, 'm_baseStats.m_hitPoints', 2), 'flags': (0x5AC, 'm_baseStats.m_flags', 4),
                'state': (0x920, 'm_derivedStats.m_generalState', 4), 'expires': (0x3E74, 'm_expirationTime', 4),
                'EA': (0x24, 'm_typeAI.m_nEnemyAlly', 1), 'EA live': (0x3DFE, 'm_liveTypeAI.m_nEnemyAlly', 1),
                'EA start': (0x3E3A, 'm_startTypeAI.m_nEnemyAlly', 1), 'name': (0x20, 'm_typeAI', 4),
                'time': ('game', 0x1B78, 'm_worldTime.m_gameTime', 4), 'members': ('game', 0x3846, 'm_nCharacters', 2),
                'globals': ('game', 0x384C, 'm_lstGlobalCreatures+4', 4), 'waiting': ('game', 0x386C, 'm_characterOverflow+8', 4),
                'active': ('chitin', 0x3C4, 'pActiveEngine', 4), 'world': ('chitin', 0x1C88, 'm_pEngineWorld', 4),
                **{'member%d' % i: ('game', 0x382E + 4 * i, 'm_characterPortraits+%d' % (4 * i), 4) for i in range(6)},
                **{'slot%d' % i: (0x4AD8 + 4 * i, 'm_equipment.m_items+%d' % (4 * i), 4) for i in range(51)}},
        callees={**PARTY, **SCRIPTS,
                 'RemoveCharacterFromParty': (0x5BD270, '?RemoveCharacterFromParty@CInfGame@@QAEHHAAH@Z', T,
                                              ['u32', 'out']),
                 'RemoveCharacterFromAllies': (0x5BDA50, '?RemoveCharacterFromAllies@CInfGame@@QAEHH@Z', T, ['u32']),
                 'RemoveCharacterFromFamiliars': (0x5BDB20, '?RemoveCharacterFromFamiliars@CInfGame@@QAEHH@Z', T,
                                                  ['u32']),
                 'GetProtagonist': (0x5BFC40, '?GetProtagonist@CInfGame@@QAEHXZ', T, []),
                 'SelectCharacter': (0x5AD8A0, '?SelectCharacter@CInfGame@@QAEHHE@Z', T, ['u32', 'u8']),
                 'SelectToolbar': (0x5ADAE0, '?SelectToolbar@CInfGame@@QAEXXZ', T, [])},
        virtuals=_SCRIPT,
        sets={n: {**_SIX, 'area*': '&area' if c is not None else 0, 'in area': c or 0, 'host': h, 'connected': on,
                  'flags': fl, 'state': st, 'hp': 5, 'expires': 77, 'name': b'Hero', 'time': 12345, 'members': 2,
                  'member0': 9, 'member1': 77, 'globals': 0, 'waiting': 0, 'active': '&screen', 'world': '&screen',
                  **{'slot%d' % i: 0 for i in range(51)}, 'out': {'RemoveCharacterFromParty': o},
                  'ret': {'RemoveCharacterFromParty': p, 'RemoveCharacterFromAllies': al, 'RemoveCharacterFromFamiliars': fam,
                          'GetProtagonist': 42, 'GetCharacterSlot': _slots(5, 9, 0, 0, 0, 0)}}
              for n, p, o, al, fam, c, h, on, fl, st in (
                  ('single', 1, 0, 0, 0, 2, 1, 0, 0, 0), ('last-in-area', 1, 0, 0, 0, 1, 1, 0, 0, 0),
                  ('host', 1, 0, 0, 0, 255, 1, 1, 2, 0x800), ('guest', 1, 0, 0, 0, 3, 0, 1, 0, 0x800),
                  ('host-no-slot', 1, 0, 0, 0, 3, 1, 1, 2, 0), ('from-overflow', 1, 1, 0, 0, 2, 1, 1, 0, 0),
                  ('no-area', 1, 0, 0, 0, None, 1, 0, 0, 0), ('ally', 0, 0, 1, 0, 2, 1, 0, 0, 0),
                  ('familiar', 0, 0, 0, 1, 2, 1, 0, 0, 0), ('stranger', 0, 0, 0, 0, 0, 1, 0, 0, 0))}),
})


# --- traps -----------------------------------------------------------------
_DOOR, _CONTAINER, _TRIGGER = 0x21, 0x11, 0x41      # GetObjectType: 0x84C503, 0x84C502, 0x84C509
RAND = {'rand': (0x7E8160, '?iwd2r_rand@@YAHXZ', 'cdecl', [])}
_TRAPS = {'door': ('CGameDoor', _DOOR, 0x5C4, 0x64A, 'm_trapDisarmingDifficulty', 4),
          'chest': ('CGameContainer', _CONTAINER, 0x88E, 0x894, 'm_trapRemovalDifficulty', 8),
          'trap': ('CGameTrigger', _TRIGGER, 0x5D6, 0x610, 'm_trapDisarmingDifficulty', 2)}


def _trap(kind, difficulty, die, active=1, flags=0, skill=10, bonus=3, spot=(100, 100), path=0, net=(0, 0), move=0):
    """One attempt: the other two targets keep their pattern bytes."""
    _cls, number, *_rest, stays = _TRAPS[kind]
    return {'target': '&' + kind, kind + ' flags': stays if flags == 'stays' else flags,
            kind + ' difficulty': difficulty, kind + ' active': active,
            'skill': skill, 'x': 90, 'y': 110, 'path': path, 'connected': net[0], 'host': net[1], 'spot': spot[0],
            'spot y': spot[1], 'id': 9, kind + ' id': 77, 'name': b'Hero',
            'ret': {'GetObjectType': number, 'GetPos': '@spot', 'rand': die - 1, 'sub_763E40': bonus,
                    'MoveToPoint': move}}


ROWS.update({
    0x759240: dict(
        name='RemoveTraps', sym='QAEFPAVCGameAIBase@@@Z', ret='u16', world=True, args=[('target', 'val')],
        note='Disarm a trap: d20 + skill against 10 + difficulty / 7 (100 never). Difficulty more than 25 above '
             'roll + skill (0x75965B, 0x759BA7, 0x75A05C) sets the trap off, and a trap that works once is spent. '
             'The state of a door or container goes out after a disarm and also after a spent trap (0x7597A7, 0x75A1A7), that of a floor trap only after a disarm.',
        objects={'door': 'CGameDoor', 'chest': 'CGameContainer', 'trap': 'CGameTrigger', 'point': None},
        messages=['CMessageSetForceActionPick', 'CMessageDropPath', 'CMessageSetTrigger', 'CMessageDoorStatus',
                  'CMessageContainerStatus', 'CMessageTriggerStatus'],
        fields={'id': (0x5C, 'm_id', 4), 'x': (6, 'm_pos', 4), 'y': (0xA, 'm_pos+4', 4), 'name': (0x20, 'm_typeAI', 4),
                'dest': (0x540, 'm_curAction.m_dest', 4), 'dest y': (0x544, 'm_curAction.m_dest+4', 4),
                'path': (0x5382, 'm_pPath', 4), 'skill': (0xA69, 'm_derivedStats.m_nSkills+5', 1),
                'host': PARTY_FIELDS['host'], 'connected': PARTY_FIELDS['connected'],
                'spot': ('point', 0, None, 4), 'spot y': ('point', 4, None, 4),
                **{k: v for n, (_cls, _t, fl, dif, member, _s) in _TRAPS.items() for k, v in {
                    n + ' id': (n, 0x5C, 'm_id', 4), n + ' flags': (n, fl, 'm_dwFlags', 4),
                    n + ' difficulty': (n, dif, member, 2), n + ' active': (n, dif + 2, 'm_trapActivated', 2),
                    n + ' detected': (n, dif + 4, 'm_trapDetected', 2)}.items()}},
        callees={'AddMessage': PARTY['AddMessage'], **FEEDBACK, **RAND,
                 'sub_763E40': (0x763E40, '?sub_763E40@CGameSprite@@QAEHI@Z', T, ['u32']),
                 'MoveToPoint': (0x73FEC0, '?MoveToPoint@CGameSprite@@QAEFABVCPoint@@H@Z', T, ['point', 'u32']),
                 'door SetDrawPoly': (0x48B350, '?SetDrawPoly@CGameDoor@@QAEXF@Z', T, ['u16']),
                 'chest SetDrawPoly': (0x481780, '?SetDrawPoly@CGameContainer@@QAEXF@Z', T, ['u16']),
                 'trap SetDrawPoly': (0x4D0230, '?SetDrawPoly@CGameTrigger@@QAEXF@Z', T, ['u16'])},
        virtuals={(n, slot): (f, []) for n in _TRAPS for slot, f in ((4, 'GetObjectType'), (0x1C, 'GetPos'))},
        sets={'no-target': _trap('door', 0, 1) | {'target': 0},
              **{'%s-%s' % (k, n): _trap(k, *a, **kw) for k in _TRAPS for n, a, kw in (
                  ('easy', (14, 10), {}), ('just', (56, 9), {}), ('just-not', (56, 8), {}), ('never', (100, 20), {}),
                  ('never-90', (100, 20), {'skill': 90}), ('miss-25', (26, 1), {'skill': 0}),
                  ('miss-26', (27, 1), {'skill': 0}), ('miss-skilled', (60, 5), {'skill': 12}),
                  ('miss-stays', (90, 1), {'flags': 'stays'}),
                  ('miss-word', (0xFFFF, 1), {}), ('negative-skill', (20, 19), {'skill': 0xF6}),
                  ('no-trap', (14, 10), {'active': 0}), ('has-path', (14, 10), {'path': '&point'}),
                  ('flag-0x100', (14, 10), {'flags': 0x100}))},
              **{'far-%s-%d' % (n, m): _trap('chest', 14, 10, spot=(200, 100), net=net, move=m)
                 for n, net in (('single', (0, 0)), ('host', (1, 1)), ('guest', (1, 0))) for m in (0xFFFF, 1)},
              'guest-5': _trap('door', 14, 10, spot=(170, 110), net=(1, 0), move=1),
              'host-5': _trap('door', 14, 10, spot=(170, 110), net=(1, 1), move=1)}),
})

"""The cases of tools/iwd2ee_rules.py: one or more for each of IWD2EE's
opcode 500 and 502 functions that were checked in the engine.

A case is a dict:
  fn, what    the function, and what it does in a few words
  on, source  the party member the effect is put on (1) and comes from (0)
  effect      IEex_ApplyEffectToActor's arguments, over the tool's own
              (opcode 500, target 2, timing 0, 1 second, source `source`);
              parent_resource is IWD2RTST. "=EXPR" is a Lua expression
  before      Lua run some frames before the first dump (what has to be so)
  call        Lua to run instead of putting the effect on
  after       Lua run after the second dump (to put things back)
  now         True: compare the state right after the effect was put on
  settle/wait/rest  frames before the first dump, between the dumps, and
              before the next case (4, 12, 70)
  expect      {exe offset into CGameSprite, or the dump's name:
              n (added), '=n', '|n', '&n' or a function of (before, after,
              the whole state after)}; a key (member, offset) names another
              party member; 'word 0x722' a word inside a wider member
  effects     effects that must have come: {EFF field: value}, `on` names
              another party member
  gone        effects that must have left
  absent      effects that must not be on it at the end

The offsets are IEex's own (creatureData + ...): 0x920 is the start of
CGameSprite::m_derivedStats, 0x5A4 of its creature header.

The effect parameters are those of IWD2EE's own items and spells where the
function is used there. The rules are by the IWD2EE team (Bubb and others).
"""

# A level 2 party (paladin, monk, fighter, druid, cleric, wizard) in a quiet
# room, unpaused.
SAVE = '000000000-Autosave - Visiting Shawford at the Palisade'
TAG = 'IWD2RTST'


def who(n):
    return 'IEex_GetActorIDPortrait(%d)' % n


def cre(n):
    return 'IEex_GetActorShare(%s)' % who(n)


def feat(n, name, ranks):
    """One of IWD2EE's feats, which it keeps behind the engine's own."""
    return 'IEex_WriteByte(%s + 0x744 + ex_feat_name_id["%s"], %d)' % (
        cre(n), name, ranks)


def give(n, **e):
    """An effect of the engine's own, put on party member n first."""
    e = dict({'target': 2, 'timing': 0, 'duration': 2,
              'parent_resource': TAG}, **e)
    body = ', '.join('["%s"] = %s' % (k, '"%s"' % v if isinstance(v, str)
                                      else v) for k, v in e.items())
    return 'IEex_ApplyEffectToActor(%s, {%s, ["source_id"] = %s})' % (
        who(n), body, who(n))


def word(text):
    """Two dwords of a resource name, as p1 and p2 carry it."""
    b = text.encode().ljust(8, b'\0')
    return {'parameter1': int.from_bytes(b[:4], 'little'),
            'parameter2': int.from_bytes(b[4:], 'little')}


def plus(n, low=None, high=None):
    def rule(before, after, _):
        want = before + n
        if low is not None:
            want = max(low, want)
        if high is not None:
            want = min(high, want)
        return after == want
    return rule


# The creature's skills that can be used: with points in them, or usable
# untrained (SKILLS.2DA).
SKILLS = {0xA64 + i: (lambda b, a, _: a - b in (0, 2)) for i in range(16)}

CASES = [
    # --- the ones MEAPRBON runs each time the effects are gone through ---
    dict(fn='MEOP16', what='haste: one attack, AC, reflex',
         effect={}, rest=75, expect={0x93A: plus(1, high=5), 0x92C: 4, 0x93E: 2,
                            0x920: '|0x8000'}),
    dict(fn='MEOP40', what='slow: attacks, AC, reflex',
         rest=75, effect={}, expect={0x93A: plus(-1, low=1), 0x92C: -4, 0x93E: -2,
                            0x920: '|0x10000'}),
    dict(fn='MEOP130', what='bless: attack and saves',
         effect={'parameter1': 2},
         expect={0x938: 2, 0x93C: 2, 0x93E: 2, 0x940: 2,
                 0x920: '|0x800000'}),
    dict(fn='MEOP408', what='melee damage bonus',
         effect={}, expect={0x9A6: 4}),
    dict(fn='MEOP415', what='AC by caster level',
         effect={'casterlvl': 10}, expect={0x92C: 4}),
    dict(fn='MEOP427', what='critical range and attack bonus',
         effect={}, expect={0x936: 4, 0x938: 4}),
    dict(fn='MESTATSC', what='a statistic scaled by another',
         # 36 = Strength 18, table 83: 16 gives 3; 50 = missile damage
         effect={'parameter1': 0x24, 'parameter2': 0x53, 'special': 0x32},
         expect={'m_derivedStats.m_nDamageBonus': 3}),
    dict(fn='MEHALFTH', what='no thrown damage for other races',
         effect={'parameter1': 0x24, 'parameter2': 0x3050016,
                 'savingthrow': 0x200000, 'special': 0x32},
         expect={'m_derivedStats.m_nDamageBonus': 0}),
    dict(fn='MEHALFTH', what='thrown damage by race and Strength', on=2,
         # the fighter's race, any subrace; Strength 18
         effect={'parameter1': 0x24, 'parameter2': 0x0070016,
                 'savingthrow': 0x200000, 'special': 0x32},
         expect={'m_derivedStats.m_nDamageBonus': 2}),
    dict(fn='MEAPRBON', what='attacks and resistance put together', on=2,
         effect={'resource': 'MESETAPR', 'parameter1': 4},
         expect={0x93A: '=4'}),
    dict(fn='MESETAPR', what='sets the attacks per round', on=2,
         effect={'parameter1': 3}, expect={0x93A: '=3'}),
    dict(fn='MEAPRBON', what='spell resistance from effects', on=2,
         effect={'opcode': 166, 'resource': '', 'parameter1': 20,
                 'parameter2': 1}, expect={0x94A: '=20'}),
    # --- creature numbers ---
    dict(fn='MECRIT', what='critical threat range',
         effect={'parameter1': 1}, expect={0x936: 1}),
    dict(fn='MECRIT', what='critical range, ranged weapon only', on=1,
         effect={'parameter1': 1, 'savingthrow': 0x20000},
         expect={0x936: 0}),
    dict(fn='MECRIT', what='critical range, melee weapon only', on=1,
         effect={'parameter1': 1, 'savingthrow': 0x10000},
         expect={0x936: 1}),
    dict(fn='MEMODSTA', what='adds to any statistic',
         effect={'parameter1': 5, 'parameter2': 0, 'special': 40},
         expect={0x97A: 5}),
    dict(fn='MEMODSTA', what='sets any statistic',
         effect={'parameter1': 9, 'parameter2': 1, 'special': 36},
         expect={0x974: '=9'}),
    dict(fn='MEMODSKL', what='adds to the usable skills', on=3,
         effect={'parameter1': 2, 'special': -1},
         expect=dict(SKILLS, **{'m_derivedStats.m_nSkills[1]': 2})),
    dict(fn='MEAMBIDE', what='two-weapon attack penalties', on=2,
         effect={}, expect={0x9F8: 2, 0x9FC: 6}),
    dict(fn='MESHLDF2', what='shield focus armour class', on=0,
         before=[feat(0, 'ME_SHIELD_FOCUS', 1)],
         effect={'parameter1': 2}, expect={0x92A: '=6'},
         after=[feat(0, 'ME_SHIELD_FOCUS', 0)]),
    dict(fn='MECRITIM', what='immunity to critical hits',
         effect={'timing': 9}, expect={0x89F: '|2'}),
    dict(fn='MEKEEPHP', what='keeps hit points over the maximum', on=2,
         before=[give(2, opcode=500, resource='MEKEEPHP', duration=3)],
         call='IEex_WriteWord(%s + 0x5C0, 40)' % cre(2),
         expect={0x5C0: '=40'}),
    dict(fn='MEMODOFF', what='changes a creature field for good',
         effect={'parameter1': 5, 'special': 0x5F1},
         expect={0x5F1: 5}),
    dict(fn='MEMODOFF', what='sets bits of a creature field',
         effect={'parameter1': 0x40, 'parameter2': 3, 'special': 0x75C},
         expect={0x75C: '|0x40'}),
    dict(fn='MEMODFEA', what='adds a feat', on=5,
         effect={'parameter1': 1, 'special': 9},
         expect={'m_derivedStats.m_nLevel': 0}),
    dict(fn='MESANCTI', what='sanctuary seen as one', on=3,
         before=[give(3, opcode=20)],
         effect={}, expect={0xA2C: '=1'}),
    dict(fn='MESANCTI', what='ends with its invisibility', on=3,
         effect={}, absent=[{'m_effectID': 500, 'm_res': 'MESANCTI'}]),
    dict(fn='MECLSNAM', what='class name; ends without the class',
         effect={'timing': 9, 'parameter1': 1},
         expect={'m_derivedStats.m_nLevel': 0}),
    # --- spells and effects by a condition ---
    dict(fn='MESPLSTS', what='a spell by spell state',
         before=[give(1, opcode=288, parameter1=1, parameter2=0x12)],
         effect=dict(word('SPPR101'), special=0x12),
         effects=[{'m_sourceRes': 'SPPR101'}]),
    dict(fn='MESPLSTS', what='no spell without the state', on=4,
         effect=dict(word('SPPR101'), special=0x51),
         expect={0x938: 0}),
    dict(fn='MESTATEI', what='a spell when invisible', on=4,
         before=[give(4, opcode=20)],
         effect=word('USBRAC4A'), expect={}),
    dict(fn='MESTATEI', what='a spell when not invisible', on=4,
         effect=dict(word('SPPR101'), savingthrow=0x100000),
         effects=[{'m_sourceRes': 'SPPR101'}]),
    dict(fn='MESTATSP', what='a spell by a statistic', on=2,
         effect={'parameter1': 0x24, 'parameter2': 21},
         effects=[{'m_sourceRes': 'USDAMA04'}]),
    dict(fn='MEUNSTUC', what='jumps to its own place', on=2,
         effect={}, expect={'m_pos.x': 0, 'm_pos.y': 0}),
    dict(fn='MEHFMDHP', what='maximum hit points for good', on=2,
         effect={'parameter1': 10, 'parameter2': 0, 'timing': 1},
         expect={0x5C2: 10},
         after=['IEex_WriteWord(%s + 0x5C2, 26)' % cre(2),
                'IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)]),
    dict(fn='MEREND', what='marks the first hit', on=1, source=2,
         rest=4, effect=dict(word('USDAMA01'), duration=6, special=1),
         effects=[{'on': 2, 'm_effectID': 0, 'm_savingThrow': 0x400000}]),
    dict(fn='MEREND', what='casts on the second hit', on=1, source=2,
         effect=dict(word('USDAMA01'), duration=6),
         effects=[{'m_sourceRes': 'USDAMA09'}]),
    dict(fn='MEREMOPC', what='ends effects by opcode', on=2,
         before=[give(2, opcode=0, parameter1=3, duration=100)],
         effect={'parameter1': 0xFFFF0000, 'parameter2': 0xFFFFFFFF,
                 'special': -1},
         gone=[{'m_effectID': 0, 'm_sourceRes': TAG}]),
    dict(fn='MEPSTACK', what='ends the same spell of its source', on=2,
         source=2,
         before=[give(2, opcode=0, parameter1=3, duration=100)],
         effect={}, gone=[{'m_effectID': 0, 'm_sourceRes': TAG}]),
    dict(fn='MEOFFANI', what='animation without the shield', on=0,
         effect={}, gone=[{'m_sourceRes': '00SHLD14'}]),
    # --- hits, casts and conditions ---
    dict(fn='MEONHIT', what='casts what the hitter carries', on=1, source=2,
         before=[give(2, opcode=288, parameter1=77, parameter2=225,
                      resource='USDAMA01', special=2)],
         effect={'parameter2': 77, 'special': 1},
         effects=[{'m_sourceRes': 'USDAMA01'}]),
    dict(fn='MEONHIT', what='counts the uses down', on=1, source=2,
         before=[give(2, opcode=288, parameter1=78, parameter2=225,
                      resource='USDAMA02', special=0x10001,
                      parent_resource='IWD2RTS2')],
         effect={'parameter2': 78, 'special': 1},
         effects=[{'m_sourceRes': 'USDAMA02'}],
         gone=[{'on': 2, 'm_sourceRes': 'IWD2RTS2'}]),
    dict(fn='MEEXHIT', what='casts what the hitter carries', on=1, source=2,
         before=[give(2, opcode=288, parameter1=79, parameter2=225,
                      resource='USDAMA03', special=1)],
         effect={'parameter2': 79, 'special': 1},
         effects=[{'m_sourceRes': 'USDAMA03'}]),
    dict(fn='MEONCAST', what='what follows a cast spell', on=5, source=5,
         before=[give(5, opcode=288, parameter2=227, resource='USDAMA04'),
                 give(5, opcode=0, parameter1=1,
                      parent_resource='USFREESP')],
         effect=word('SPWI101'),
         effects=[{'m_effectID': 73, 'm_effectAmount': 4}],
         gone=[{'m_effectID': 0, 'm_sourceRes': 'USFREESP'}]),
    dict(fn='MEONCAST', what='the next spell quickened', on=5, source=5,
         before=[give(5, opcode=288, parameter1=9, parameter2=234)],
         effect=word('SPWI101'),
         effects=[{'m_effectID': 188, 'm_sourceRes': 'USFREESP'},
                  {'m_effectID': 206, 'm_res': 'USFREESP'}]),
    dict(fn='MEONSONG', what='casts what the bard carries', on=1, source=2,
         before=[give(2, opcode=288, parameter2=229, resource='USDAMA05',
                      special=-1, savingthrow=0x20000000)],
         effect={'special': 2, 'savingthrow': 0x20000000},
         effects=[{'m_effectID': 73, 'm_effectAmount': 5}]),
    dict(fn='MESPLPRT', what='immune to the spell by immunity', on=1,
         before=[give(1, opcode=101, parameter2=24)],
         effect={'parameter2': 24},
         effects=[{'m_effectID': 290, 'm_res': TAG}], now=True),
    dict(fn='MESPLPRT', what='immune by spell state, inverted', on=1,
         effect={'parameter2': 33, 'special': 3, 'savingthrow': 0x110000},
         effects=[{'m_effectID': 206, 'm_res': TAG}], now=True),
    dict(fn='MESPLPR2', what='immune by race', on=4,
         # an elf; 15 is "is an elf"
         effect={'parameter2': 15, 'savingthrow': 0x10000},
         effects=[{'m_effectID': 206, 'm_res': TAG}], now=True),
    dict(fn='MESPLPR2', what='not immune: another race', on=1,
         before=[give(1, opcode=206, resource='IWD2RTS3')],
         effect={'parameter2': 15, 'savingthrow': 0x10000,
                 'parent_resource': 'IWD2RTS4'},
         expect={'m_derivedStats.m_nLevel': 0}, now=True),
    dict(fn='MESPLAP2', what='a spell by race', on=4,
         effect=dict(word('USDAMA01'), special=15),
         effects=[{'m_sourceRes': 'USDAMA01'}]),
    dict(fn='MESPLSAV', what='a spell with a saving throw', on=1,
         effect=dict(word('USDAMA06'), savingthrow=0x10000000),
         effects=[{'m_sourceRes': 'USDAMA06'}]),
    dict(fn='MESAFESP', what='the caster can spare a target', on=1, source=5,
         before=[give(5, opcode=288, parameter1=9, parameter2=235,
                      resource='SPWI304')],
         effect=dict(word('SPWI304'), casterlvl=0xB05, savingthrow=0x10000,
                     parent_resource='SPWI304'),
         effects=[{'m_effectID': 206, 'm_res': 'SPWI304'}]),
    dict(fn='MECLSCAS', what='a spell at a class level', on=1, source=2,
         effect=dict(word('USDAMA07'), special=100),
         effects=[{'m_sourceRes': 'USDAMA07', 'm_casterLevel': 2}]),
    dict(fn='MESPELL', what='a spell', on=1,
         effect=word('USDAMA08'), effects=[{'m_sourceRes': 'USDAMA08'}]),
    dict(fn='MEKITSPL', what='a spell by kit', on=1, source=1,
         effect={'parameter2': 2}, effects=[]),
    dict(fn='MEHEALIN', what='heals', on=2,
         before=['IEex_WriteWord(%s + 0x5C0, 5)' % cre(2)],
         effect={'parameter1': 7}, expect={0x5C0: 7}),
    dict(fn='MEHEALIN', what='heals twice the bard level', on=2, source=3,
         effect={'parameter1': 7, 'parameter2': 5}, expect={0x5C0: 0}),
    dict(fn='EXDAMAGE', what='damage', on=2,
         before=['IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)],
         effect={'parameter1': 6, 'parameter2': 0x1000000,
                 'savingthrow': 0x10000},
         expect={0x5C0: lambda b, a, s: b - a == 6 - s.get(
             'm_derivedStats.m_nResistSlashing', 0)}),
    dict(fn='EXDAMAGE', what='damage with dice', on=2,
         before=['IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)],
         effect={'parameter1': 0x010402, 'parameter2': 0x1000000,
                 'savingthrow': 0x10000},
         expect={0x5C0: lambda b, a, s: 3 <= b - a + s.get(
             'm_derivedStats.m_nResistSlashing', 0) <= 6},
         after=['IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)]),
    dict(fn='MEBLEED', what='starts bleeding', on=2,
         effect={'parameter1': 1, 'parameter2': 1},
         effects=[{'m_effectID': 500, 'm_res': 'MEBLEEDW'},
                  {'m_effectID': 500, 'm_res': 'MECURERM'},
                  {'m_effectID': 142}]),
    dict(fn='MEBLEEDW', what='damage each interval', on=2,
         before=[give(2, opcode=500, resource='MEBLEEDW', duration=8,
                      parameter1=1, parameter2=5)],
         call='nil', wait=60, expect={0x5C0: lambda b, a, _: 3 <= b - a <= 9},
         after=['IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)]),
    dict(fn='EXMODMEM', what='takes a memorized spell', on=3,
         effect={'parameter1': -1, 'parameter2': 1, 'special': 1,
                 'casterlvl': 0x401},
         expect={'m_spells.m_spellsByClass[2].m_lists[0].field_10': -1}),
    dict(fn='EXMODMEM', what='gives it back', on=3,
         effect={'parameter1': 1, 'parameter2': 1, 'special': 1,
                 'casterlvl': 0x401},
         expect={'m_spells.m_spellsByClass[2].m_lists[0].field_10': 1}),
    dict(fn='MEBUFFRC', what='notes a cast buff', on=1, source=5,
         before=['IEex_SetGlobal("EX_Recording_Buffs", 1)'],
         effect={'parent_resource': 'SPWI101'},
         effects=[{'on': 5, 'm_effectID': 0, 'm_res': 'SPWI101',
                   'm_sourceRes': 'EXBUFFRC', 'm_effectAmount2': 1}],
         after=['IEex_SetGlobal("EX_Recording_Buffs", 0)']),
    # --- weapons and shapes ---
    dict(fn='MECRWEAP', what='a weapon in a slot', on=1,
         effect=dict(word('00SWDS88'), special=45),
         expect={'item[45]': '=00SWDS88'}),
    dict(fn='MEERASEW', what='and gone when its time is over', on=1,
         call='nil', expect={'item[45]': '=0'}),
    dict(fn='MEPOLYBA', what='back to the own shape', on=1,
         before=[give(1, opcode=288, parameter1=0x6300, parameter2=188),
                 give(1, opcode=0, parameter1=1,
                      parent_resource='USPOLYMO')],
         effect={}, expect={0x5C4: '=0x6300'},
         gone=[{'m_effectID': 0, 'm_sourceRes': 'USPOLYMO'}]),
    dict(fn='MEHGTMOD', what='nothing by itself',
         effect={}, expect={0x720: 0}),
    dict(fn='MEHGTST', what='flying height, speed, limits',
         effect={'parameter1': 300, 'parameter2': 1, 'special': 4},
         expect={'word 0x728': '=300'}),
    dict(fn='MECIRCLE', what='size of the foot circle',
         effect={'parameter1': 5, 'parameter2': 0, 'savingthrow': 0x10000},
         expect={'animation.m_personalSpace': 5}),
    dict(fn='MENOTEL', what='no teleport in this area', on=2,
         before=['IEex_WriteWord(IEex_ReadDword(%s + 0x12) + 0x40, bit.bor('
                 'IEex_ReadWord(IEex_ReadDword(%s + 0x12) + 0x40, 0), 0x800))'
                 % (cre(2), cre(2))],
         effect={}, effects=[{'m_effectID': 206, 'm_res': TAG}], now=True,
         after=['IEex_WriteWord(IEex_ReadDword(%s + 0x12) + 0x40, bit.band('
                'IEex_ReadWord(IEex_ReadDword(%s + 0x12) + 0x40, 0), 0xF7FF))'
                % (cre(2), cre(2))]),
    dict(fn='MEAOESP2', what='a spell on those around', on=2,
         effect=dict(word('USDAMA09'), special=0x200, savingthrow=0x10000),
         effects=[{'on': 1, 'm_sourceRes': 'USDAMA09'}]),
]

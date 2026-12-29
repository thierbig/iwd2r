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
              party member, or any creature by its id; 'word 0x722' a word inside a wider member
  effects     effects that must have come: {EFF field: value}, `on` names
              another party member (6: the area's hidden creature)
  shots       projectiles that must have been made, by their C++ values,
              'return' (the exe's return address of who made it), 'asked' (the
              type asked for) and 'effect' (one of its effects); 'n': how many
  creatures   creatures that must be new; 'effect' and 'n' as above
  objects_are ({values}, {values}): an object that was there with the first
              values has the second ones
  lua         (expression, text): what a rule of the Lua's own remembers
  save, run   another save than SAVE; a name: its own run of the engine
  clicks      lines of a scenario played between the call and the second dump
  pauses      True: the game may stand still afterwards
  same        True: nothing about the creature may change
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
    body = ', '.join(
        '["%s"] = %s' % (k, v[1:] if str(v).startswith('=') else
                         '"%s"' % v if isinstance(v, str) else v)
        for k, v in e.items())
    return 'IEex_ApplyEffectToActor(%s, {%s, ["source_id"] = %s})' % (
        who(n), body, who(n))


def from_other(n, source, **e):
    """The same, coming from another party member."""
    return give(n, **e).replace('["source_id"] = ' + who(n),
                                '["source_id"] = ' + str(source))


def later(n, source, **e):
    """An effect from another party member that waits in the list for a while:
    what opcode 502's functions let through can be read there."""
    return from_other(n, who(source), **dict({'timing': 4, 'duration': 40},
                                             **e))


def both(*calls):
    return '(function() %s end)()' % '; '.join(calls)


def screen(n, name, **e):
    """An opcode 502 effect; parent IWD2RSCR, so that it is gone at the end."""
    return give(n, **dict({'opcode': 502, 'resource': name, 'duration': 9,
                           'special': 0, 'parent_resource': 'IWD2RSCR'}, **e))


def clear(n, *parents):
    return [give(n, opcode=254, timing=1, resource=r, internal_flags=0x4000000,
                 parent_resource='') for r in parents + ('IWD2RSCR',)]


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
         expect={'m_baseStats.m_feats[0]': '|0x200'}),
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
         effect={}, expect={0x6: 0, 'm_pos.y': 0}),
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
         effects=[{'m_sourceRes': 'USDAMA01'}]),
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
                      resource='USDAMA01', special=1)],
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
         effect={'parameter2': 2}, expect={'m_innateSpells.field_10': 1}),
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
         effect=dict(word('USDAMA01'), special=0x200, savingthrow=0x10000),
         effects=[{'on': 1, 'm_sourceRes': 'USDAMA01'}]),
    dict(fn='MESKLPTC', what='nothing: an old version', effect={}, same=True),
    dict(fn='MEARMMA2', what='nothing: an old version', effect={}, same=True),
    dict(fn='MEWEPENC', what='nothing: an old version', effect={}, same=True),
    dict(fn='MEWEPFLG', what='nothing: an old version', effect={}, same=True),
    dict(fn='MEFISTWP', what='nothing: an old version', effect={}, same=True),
    dict(fn='MEBARBMV', what='nothing: an old version', effect={}, same=True),
    dict(fn='MECLSNAM', what='ends without the class',
         effect={'timing': 9, 'parameter2': 11},
         absent=[{'m_effectID': 500, 'm_res': 'MECLSNAM', 'm_dwFlags': 11}]),
    # --- more of the same kinds ---
    dict(fn='MEKILLSP', what='a spell when the target lives', on=1, source=2,
         effect=dict(word('USDAMA06'), savingthrow=0x100000),
         effects=[{'on': 2, 'm_sourceRes': 'USDAMA06'}]),
    dict(fn='MEMIRRIM', what='mirror images', on=5,
         effect={'parameter1': 4, 'special': 2},
         effects=[{'m_effectID': 119, 'm_effectAmount': 4}]),
    dict(fn='METOUGHN', what='hit points for each level', on=1,
         effect={}, expect={0x5C2: 2, 0x5C0: 2}),
    dict(fn='MEACTSPL', what='a spell while doing an action', on=1,
         effect=dict(word('USDAMA07'), special=0),
         effects=[{'m_sourceRes': 'USDAMA07'}]),
    dict(fn='MERNWEAP', what='a conjured weapon in the hand', on=4,
         effect=word('00SWDS88'), expect={'item[42]': '=00SWDS88'}),
    dict(fn='MEPALSPL', what='a spell at the paladin level', on=1, source=0,
         effect=dict(word('USDAMA08'), casterlvl=0x709),
         effects=[{'m_sourceRes': 'USDAMA08',
                   'm_casterLevel': lambda v: v & 0xFF == 2}]),
    dict(fn='MEKENSE2', what='kensai attack, damage, AC', on=1,
         effect={}, expect={0x938: 1, 0x9A6: 1}),
    dict(fn='MEMOVSPL', what='a spell when standing still', on=2,
         effect=dict(word('USDAMA04'), savingthrow=0x100000),
         effects=[{'m_effectID': 73, 'm_effectAmount': 4}]),
    dict(fn='MERACESP', what='a spell by race', on=1,
         effect=dict(word('USDAMA05'), special=3),
         effects=[{'m_effectID': 73, 'm_effectAmount': 5}]),
    dict(fn='MEKNOCKD', what='knocks down', on=1, source=2,
         effect={}, effects=[{'m_effectID': 288, 'm_dwFlags': 236}]),
    dict(fn='MEROTATE', what='turns one step', on=2, now=True,
         effect={'source_id': -1}, expect={
             0x5380: lambda b, a, _: a == (b - 1) % 16}),
    dict(fn='MECLEARA', what='clears the action', on=2, now=True,
         call='(function() IEex_WriteWord(%s + 0x476, 99) %s end)()' % (
             cre(2), give(2, opcode=500, resource='MECLEARA')),
         expect={0x476: '=0'}),
    dict(fn='METWDEF2', what='armour class for two weapons', on=1,
         before=[feat(1, 'ME_TWO_WEAPON_DEFENSE', 2),
                 give(1, opcode=288, parameter1=16, parameter2=241,
                      special=5),
                 give(1, opcode=288, parameter1=16, parameter2=241,
                      special=5)],
         effect={'parameter1': 1}, expect={0x92A: 2},
         after=[feat(1, 'ME_TWO_WEAPON_DEFENSE', 0)]),
    dict(fn='MEQUIVPA', what='a spell with a scaled save', on=1, source=2,
         effect=dict(word('USDAMA06'), special=0x126527),
         effects=[{'m_effectID': 73, 'm_effectAmount': 6}]),
    dict(fn='MEPERFEC', what='damage by all statistics', on=1,
         effect={}, expect={0x9A6: 14}),
    dict(fn='MEFOOLSM', what='damage by difference in Intelligence', on=2,
         source=5, effect={'special': 38},
         expect={0x5C0: lambda b, a, s: b - a == 5 - s.get(
             'm_derivedStats.m_nResistCrushing', 0)},
         after=['IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)]),
    dict(fn='MEMONKAN', what='the monk\'s own fighting animation', on=1,
         effect={}, expect={0x5C4: lambda b, a, _: a in (0x6500, 0x6510)}),
    dict(fn='MEMONKAN', what='and back with a weapon', on=1,
         effect={'special': 1}, expect={0x5C4: '=0x6300'}),
    dict(fn='MEBASEAN', what='the shape another function asks for', on=4,
         effect={'parameter1': 0x6300}, wait=20, expect={0x5C4: '=0x6300'}),
    dict(fn='MEENLARG', what='a larger body', on=3, wait=20,
         effect={}, expect={'animation.m_personalSpace': 1}),
    dict(fn='MEPSTAIR', what='pushes down the stairs', on=5, now=True,
         effect={'parameter1': 10, 'parameter2': 0x3C0, 'special': -1},
         effects=[{'m_effectID': 500, 'm_res': 'MEWINGBU'},
                  {'m_effectID': 419}]),
    dict(fn='MESTATRO', what='a spell by a roll, or the other one', on=2,
         call='(function() %s; %s end)()' % (
             give(2, opcode=500, resource='MESTATRO', special=0x140024,
                  **word('USDAMA04')),
             give(2, opcode=500, resource='MESTATRO', special=0x7F000024,
                  savingthrow=0x100000, **word('USDAMA05'))),
         # Strength 18 against 20 needs a 2; against 32512 only a 20 will do
         expect={'m_derivedStats.m_nDamageBonus':
                 lambda b, a, _: a - b in (4, 5, 9)}),
    dict(fn='MEREMSSE', what='ends every spell with an effect', on=2,
         before=[give(2, opcode=54, parameter1=3, duration=9,
                      parent_resource='IWD2RSPL'),
                 give(2, opcode=288, parameter2=138, duration=9,
                      parent_resource='IWD2RSPL')],
         effect={'parameter1': 288, 'parameter2': 138, 'special': -1},
         gone=[{'m_effectID': 54, 'm_sourceRes': 'IWD2RSPL'},
               {'m_effectID': 288, 'm_sourceRes': 'IWD2RSPL'}]),
    dict(fn='MEACTIVA', what='sets whether it takes part', on=2, now=True,
         effect={'parameter1': 1}, expect={0x838: '=1'}),
    dict(fn='MEHIDECR', what='the same, from the special field', on=2,
         now=True, effect={'special': 0}, expect={0x838: '=0'}),
    dict(fn='MESTATES', what='a spell when not in a state', on=2,
         effect=dict(word('USDAMA04'), special=0x80, savingthrow=0x100000),
         effects=[{'m_effectID': 73, 'm_effectAmount': 4}]),
    dict(fn='MEMARKCR', what='notes the target for later', on=1, source=2,
         effect={'timing': 0, 'duration': 3},
         effects=[{'on': 2, 'm_effectID': 0, 'm_savingThrow': 0x200000}]),
    dict(fn='MEEAFIEN', what='ends the fiend without its summoner', on=2,
         before=[give(2, opcode=54, parameter1=3, duration=9,
                      parent_resource='USPCFIEN')], effect={},
         gone=[{'m_effectID': 54, 'm_sourceRes': 'USPCFIEN'}]),
    dict(fn='MECOPYEQ', what='nothing: an old version', effect={}, same=True),
    dict(fn='MEIMPTWF', what='nothing: an old version', effect={}, same=True),
    dict(fn='MEMENDIN', what='mends a broken item', on=2,
         before=[give(2, opcode=143, timing=1, parameter1=33,
                      resource='00MISC19')],
         effect={'parameter1': -1}, expect={'item[33]': lambda b, a, _:
             b == '00MISC19' and a.startswith('00SHLD')}),
    dict(fn='EXITMFLG', what='marks an item', on=2, now=True,
         effect={'parameter1': 0x40, 'parameter2': 1, 'special': 33},
         expect={'item[33].m_flags': '|0x40'}),
    dict(fn='MEARMARC', what='less spell failure by the feat', on=1,
         before=['IEex_WriteByte(%s + 0x781, 1)' % cre(1),
                 give(1, opcode=288, parameter1=60, parameter2=241,
                      special=1)],
         effect={}, effects=[{'m_effectID': 60,
                              'm_effectAmount': lambda v: v < 0}],
         after=['IEex_WriteByte(%s + 0x781, 0)' % cre(1)]),
    dict(fn='MESHLDFO', what='armour class by the shield feat', on=1,
         before=[feat(1, 'ME_SHIELD_FOCUS', 2),
                 give(1, opcode=288, parameter1=41, parameter2=241,
                      special=3)],
         effect={'parameter1': 2},
         effects=[{'m_effectID': 0, 'm_effectAmount': 4,
                   'm_sourceRes': 'USSHLDFD'}],
         after=[feat(1, 'ME_SHIELD_FOCUS', 0)]),
    dict(fn='MEKENSEI', what='attack, damage, AC without armour', on=1,
         effect={}, effects=[
             {'m_effectID': 54, 'm_effectAmount': 1, 'm_sourceRes': 'USKENBON'},
             {'m_effectID': 73, 'm_effectAmount': 1, 'm_sourceRes': 'USKENBON'},
             {'m_effectID': 0, 'm_effectAmount': 2, 'm_sourceRes': 'USKENBON'}]),
    # A creature that blinks takes no other effect while it is away.
    dict(fn='MEBLINK', what='turns the blinking on', on=2,
         call='(function() %s; %s end)()' % (
             give(2, opcode=288, parameter2=2, duration=3),
             give(2, opcode=500, resource='MEBLINK', special=100)),
         effects=[{'m_effectID': 288, 'm_dwFlags': 182}],
         absent=[{'m_effectID': 288, 'm_dwFlags': 2}]),
    dict(fn='MEBLINK', what='and off', on=2,
         call='(function() %s; %s end)()' % (
             give(2, opcode=288, parameter2=182, duration=3),
             give(2, opcode=500, resource='MEBLINK', special=0)),
         effects=[{'m_effectID': 288, 'm_dwFlags': 2}],
         absent=[{'m_effectID': 288, 'm_dwFlags': 182}]),
    dict(fn='MEFACE', what='turns to a direction', on=2, now=True,
         effect={'parameter1': 5}, expect={0x5380: '=5'}),
    dict(fn='METIRELE', what='refuses the tiredness after a rage', on=2,
         before=[give(2, opcode=502, resource='METIRELE', duration=9,
                      parent_resource='IWD2RRAG')],
         call='(function() %s; %s end)()' % (
             give(2, opcode=44, parameter1=-2, duration=5,
                  parent_resource='IWD2RRAG'),
             give(2, opcode=44, parameter1=-3, duration=5,
                  parent_resource='IWD2RRAG')),
         effects=[{'m_effectID': 44, 'm_effectAmount': -3}],
         absent=[{'m_effectID': 44, 'm_effectAmount': -2}]),
    dict(fn='MESPLATK', what='a spell when the touch hits', on=2, source=1,
         before=[give(2, opcode=45, duration=3)],
         effect=word('USDAMA06'),
         effects=[{'m_effectID': 73, 'm_effectAmount': 6}]),
    # (A round of its own: a spell waits for the end of the one before.)
    dict(fn='MESPLSE2', what='the spells of a sequencer', on=2, source=2,
         run='sequencer',
         before=[give(2, opcode=0, savingthrow=0x4000000, duration=9,
                      vvcresource='USDAMA04', casterlvl=5,
                      parent_resource='IWD2RSEQ')],
         effect={'parent_resource': 'IWD2RSEQ', 'special': 1}, wait=40,
         effects=[{'m_effectID': 73, 'm_effectAmount': 4}],
         gone=[{'m_effectID': 0, 'm_sourceRes': 'IWD2RSEQ'}]),
    # Barkskin: these two have it cast the usual way.
    dict(fn='MEIMBUS2', what='the spell kept in a weapon', on=2, source=3,
         before=[give(3, opcode=0, savingthrow=0x20000000, duration=9,
                      vvcresource='SPPR202', casterlvl=5,
                      parent_resource='IWD2RIMB')],
         effect={'parent_resource': 'IWD2RIMB', 'special': 1}, wait=220,
         effects=[{'m_sourceRes': 'SPPR202'}],
         gone=[{'on': 3, 'm_effectID': 0, 'm_sourceRes': 'IWD2RIMB'}]),
    dict(fn='MECOPYS2', what='the spell that was copied', on=4, source=1,
         before=[give(1, opcode=0, savingthrow=0x8000000, duration=9,
                      vvcresource='SPPR202', casterlvl=5,
                      parent_resource='IWD2RCOP')],
         effect={'parent_resource': 'IWD2RCOP', 'special': 1}, wait=220,
         effects=[{'m_sourceRes': 'SPPR202'}],
         gone=[{'on': 1, 'm_effectID': 0, 'm_sourceRes': 'IWD2RCOP'}]),
    dict(fn='MESUMCAS', what='a spell in the summoner\'s name', on=2,
         source=1, effect=word('USDAMA08'),
         before=['IEex_WriteDword(%s + 0x72C, IEex_ReadDword(%s + 0x700))'
                 % (cre(1), cre(0))],
         effects=[{'m_effectID': 73, 'm_effectAmount': 8}],
         after=['IEex_WriteDword(%s + 0x72C, -1)' % cre(1)]),
    dict(fn='MEGLOBEF', what='stops time for a while', on=2,
         effect={'special': 0x80, 'duration': 3},
         expect={'global:EX_GLOBEF7': lambda b, a, _: a > b}),
    dict(fn='MESETGLB', what='sets a global variable', on=2,
         effect=dict(word('IWD2RGLB'), special=7),
         expect={'global:IWD2RGLB': '=7'}),
    dict(fn='MEMODDUR', what='shortens the effects', on=2,
         before=[give(2, opcode=54, parameter1=3, duration=9)],
         effect={'parameter1': -150},
         gone=[{'m_effectID': 54, 'm_effectAmount': 3}]),
    dict(fn='MERECALL', what='brings it to the caster', on=5, source=0,
         effect={}, expect={'m_pos.x': lambda b, a, _: a != b}),
    dict(fn='MESMITEH', what='hit bonus against evil', on=0,
         effect={'special': 5},
         effects=[{'m_effectID': 178, 'm_effectAmount': 3, 'm_dwFlags': 8,
                   'm_effectAmount2': lambda v: v > 0}]),
    dict(fn='MESMITE', what='dice by level and Charisma', on=2, source=0,
         effect={'special': 2},
         expect={0x5C0: lambda b, a, _: 1 <= b - a <= 40},
         after=['IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)]),
    # Darkness blinds who has no darkvision with opcode 74, which IWD2EE
    # itself refuses for every creature (EXEFFMOD), like opcode 40.
    dict(fn='EXEFFMOD', what='refuses opcodes 40 and 74', on=5,
         call='(function() %s; %s end)()' % (
             give(5, opcode=74, duration=5), give(5, opcode=40, duration=5)),
         expect={0x920: '|0'},
         absent=[{'m_effectID': 74}, {'m_effectID': 40}]),
    dict(fn='MEDARKNE', what='an aasimar aims worse', on=0,
         effect={}, effects=[{'m_effectID': 54, 'm_effectAmount': -4}],
         absent=[{'m_effectID': 74}]),
    dict(fn='MEDARKNE', what='a drow a little', on=4,
         effect={}, effects=[{'m_effectID': 54, 'm_effectAmount': -2}],
         absent=[{'m_effectID': 74}]),
    dict(fn='MEIMPALA', what='casting time not lengthened', on=5,
         before=['IEex_WriteWord(%s + 0x9E4, 5)' % cre(5)],
         effect={}, expect={0x9E4: '=0'}),
    dict(fn='MERESTOR', what='ends drained statistics', on=2,
         before=[give(2, opcode=44, parameter1=-4, duration=9)],
         effect={}, gone=[{'m_effectID': 44, 'm_effectAmount': -4}],
         expect={'m_derivedStats.m_nSTR': 4}),
    dict(fn='MERAGEST', what='Strength while it rages', on=2,
         before=[give(2, opcode=288, parameter2=159, duration=9)],
         effect={'parameter1': 4, 'parameter2': 3},
         effects=[{'m_effectID': 44, 'm_effectAmount': 4,
                   'm_sourceRes': 'MERAGEST'},
                  {'m_effectID': 10, 'm_effectAmount': 4,
                   'm_sourceRes': 'MERAGEST'}]),
    dict(fn='MERAGE', what='a rage: Strength, Constitution, Will', on=2,
         effect={'duration': 3},
         effects=[{'m_res': 'MEMODSTA', 'm_special': 36, 'm_effectAmount': 4},
                  {'m_res': 'MEMODSTA', 'm_special': 41, 'm_effectAmount': 4},
                  {'m_effectID': 35, 'm_effectAmount': 2}]),
    dict(fn='MESTEALE', what='takes the target\'s spells over', on=2,
         source=1, before=[give(2, opcode=54, parameter1=3, duration=9,
                                resist_dispel=3,
                                parent_resource='SPPR101')],
         effect={}, effects=[{'on': 1, 'm_effectID': 54,
                              'm_effectAmount': 3}]),
    dict(fn='MENPCXP', what='the party\'s mean experience', on=2, source=2,
         before=['IEex_WriteDword(%s + 0x5B4, 1)' % cre(2)],
         effect={}, expect={0x5B4: lambda b, a, _: b == 1 and a > 500}),
    dict(fn='MEFEINT', what='a feint: AC and attack down', on=2, source=1,
         effect={}, effects=[
             {'m_effectID': 288, 'm_dwFlags': 183, 'm_sourceRes': 'USFEINTA'},
             {'m_effectID': 288, 'm_dwFlags': 236, 'm_effectAmount': -4}]),
    dict(fn='MELINKST', what='links two creatures', on=1, source=2,
         effect=dict(word('MELINKSH'), special=50, duration=3),
         effects=[{'m_effectID': 502, 'm_res': 'MELINKSH'},
                  {'on': 2, 'm_effectID': 288, 'm_dwFlags': 209}]),
    dict(fn='METURNUN', what='turns the undead', on=2, source=0,
         before=[give(2, opcode=288, parameter1=30, parameter2=194,
                      savingthrow=0x10000, duration=9)],
         call='(function() IEex_WriteByte(%s + 0x25, 4); %s end)()' % (
             cre(2), from_other(2, who(0), opcode=500, resource='METURNUN',
                                parameter1=36, special=3)),
         effects=[{'m_effectID': 236}, {'m_effectID': 288, 'm_dwFlags': 67}],
         after=['IEex_WriteByte(%s + 0x25, 1)' % cre(2)]),
    dict(fn='MEWINGBU', what='pushes away from a place', on=5,
         effect={'parameter1': 6, 'parameter2': 1, 'target_x': 1,
                 'target_y': 1, 'special': -1},
         expect={'m_pos.x': lambda b, a, _: a != b}),
    dict(fn='IEex_HeightMod', what='what is in the air comes down', on=2,
         before=['IEex_WriteWord(%s + 0x720, 60)' % cre(2)],
         call='IEex_IsGamePaused()', wait=30, settle=1,
         expect={'word 0x720': lambda b, a, _: a < b}),
    dict(fn='MEPOLYMO', what='another creature\'s body', on=1,
         effect=word('SCHISTAC'), wait=40,
         expect={0x5C4: lambda b, a, _: a != b},
         effects=[{'m_effectID': 288, 'm_dwFlags': 188},
                  {'m_effectID': 44, 'm_sourceRes': 'USPOLYMO'}]),
    # --- the rules every new effect goes through ---
    dict(fn='EXEFFMOD', what='critical multiplier of the attacker', on=2,
         source=1, before=[give(1, opcode=288, parameter1=2, parameter2=195,
                                special=-1, duration=3)],
         call=from_other(2, who(1), opcode=12, parameter1=5,
                         parameter3=0x10000, parent_resource='IEEX_DAM'),
         expect={0x5C0: lambda b, a, s: b - a == 10 - s.get(
             'm_derivedStats.m_nResistCrushing', 0)},
         after=['IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)]),
    dict(fn='MERESTRE', what='rest heals by level', on=2,
         before=['IEex_WriteWord(%s + 0x5C0, 10)' % cre(2)],
         call=from_other(2, -1, opcode=17, parameter1=1, timing=1,
                         parent_resource=''),
         expect={0x5C0: 2},
         after=['IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)]),
    dict(fn='MEETHERE', what='nothing reaches the incorporeal', on=2,
         source=1, before=[give(2, opcode=288, parameter2=182, duration=3)],
         call=from_other(2, who(1), opcode=54, parameter1=3),
         absent=[{'m_effectID': 54, 'm_effectAmount': 3}]),
    dict(fn='MEXPBALA', what='the odd experience point for everybody', on=2,
         call='(function() %s; %s end)()' % (
             give(0, opcode=104, parameter1=100, timing=1),
             give(2, opcode=104, parameter1=99, timing=1)),
         expect={0x5B4: 100, (0, 0x5B4): 100}),
    dict(fn='MEREPLIT', what='an item into a free slot, not over another',
         on=2, call=give(2, opcode=143, timing=1, parameter1=33,
                         savingthrow=0x40000, resource='00MISC18'),
         expect={'item[33]': lambda b, a, s: a == b and '00MISC18' in
                 [v for k, v in s.items() if k.startswith('item[')]}),
    # --- metamagic: every spell of the mod carries this one ---
    dict(fn='EXMETALV', what='ends the quickening after a spell', on=3,
         before=[give(3, opcode=54, parameter1=3, duration=9,
                      parent_resource='USMM007E')], effect={},
         gone=[{'m_effectID': 54, 'm_sourceRes': 'USMM007E'}]),
    dict(fn='EXMETALV', what='takes the higher slot, not the spell', on=3,
         before=[give(3, opcode=500, resource='EXMODMEM', parameter1=-1,
                      parameter2=1, special=1, casterlvl=0x401),
                 '(function() local id = %s '
                 'for _, v in ipairs(IEex_FetchSpellInfo(id, {3})[3][1][3]) do '
                 'if v.memorizedCount > v.castableCount then '
                 'ex_can_use_metamagic[id] = {v.resref, 1, 2, 4, 0, false} '
                 'end end ex_metamagic_in_use[id] = {} end)()' % who(3)],
         settle=10,
         effect={},
         expect={'m_spells.m_spellsByClass[2].m_lists[0].field_10': 1},
         after=['(function() ex_can_use_metamagic[%s] = nil end)()' % who(3)]),
    # --- one or two uses each ---
    dict(fn='METRANST', what='two creatures change places', on=2, source=5,
         effect={}, expect={'m_pos.y': lambda b, a, _: a != b,
                            (5, 'm_pos.y'): lambda b, a, _: a != b}),
    dict(fn='MEJUMPST', what='speed for a jump', on=2, now=True,
         effect={'parameter1': 10, 'parameter2': 1, 'special': 3,
                 'target_x': 380, 'target_y': 380},
         expect={'word 0x722': lambda b, a, _: 2 < a < 20},
         after=['IEex_WriteDword(%s + 0x720, 0)' % cre(2)]),
    dict(fn='B3FEAT', what='takes itself off: an old version', on=2,
         effect={'timing': 9, 'duration': 0},
         expect={'m_baseStats.m_hitPoints': 0},
         absent=[{'m_effectID': 500, 'm_res': 'B3FEAT'}]),
    dict(fn='MEBARBDR', what='nothing: an old version', effect={}, same=True),
    dict(fn='MEREPERM', what='nothing: an old version', effect={}, same=True),
    dict(fn='METWDEFE', what='armour class for two weapons', on=1,
         before=[feat(1, 'ME_TWO_WEAPON_DEFENSE', 2),
                 give(1, opcode=288, parameter1=16, parameter2=241,
                      special=5),
                 give(1, opcode=288, parameter1=16, parameter2=241,
                      special=5)],
         effect={'parameter1': 1},
         effects=[{'m_effectID': 0, 'm_effectAmount': 2,
                   'm_sourceRes': 'USTWDEFD'}],
         after=[feat(1, 'ME_TWO_WEAPON_DEFENSE', 0)]),
    dict(fn='MEARMMAS', what='skills up by the armour penalty', on=1,
         before=[give(1, opcode=288, parameter1=61, parameter2=241,
                      special=1)], effect={},
         effects=[{'m_effectID': n, 'm_effectAmount': 1,
                   'm_sourceRes': 'USARMMAS'} for n in (59, 92, 297)]),
    dict(fn='MEGARGOY', what='stone skin when it stands still', on=2,
         effect={}, effects=[{'m_effectID': 402, 'm_res': 'USGARGO1'}],
         after=[give(2, opcode=254, timing=1, resource='USGARGO1')]),
    dict(fn='MEGARGOS', what='more stone skins', on=2,
         before=[give(2, opcode=218, parameter1=3, parameter2=1,
                      duration=9)],
         effect={'parameter1': 2, 'special': 1},
         effects=[{'m_effectID': 218, 'm_effectAmount': 5}]),
    dict(fn='MEBLARV', what='a spell on slavers', on=4, source=1,
         effect=word('USDAMA05'),
         effects=[{'m_effectID': 73, 'm_effectAmount': 5}]),
    dict(fn='MEBLARV', what='but on no other', on=2, source=1,
         effect=word('USDAMA05'),
         absent=[{'m_effectID': 73, 'm_effectAmount': 5}]),
    dict(fn='MERAPREL', what='one attack with a crossbow', on=2,
         before=[give(2, opcode=1, parameter1=1, parameter2=1, timing=2,
                      parent_resource='IWD2RXBW'),
                 give(2, opcode=288, parameter1=27, parameter2=241, timing=2,
                      parent_resource='IWD2RXBW')], effect={},
         effects=[{'m_effectID': 1, 'm_effectAmount': 1,
                   'm_sourceRes': 'USRAPREX'}],
         after=[give(2, opcode=254, timing=1, resource='IWD2RXBW')]),
    dict(fn='MEMOONBL', what='a conjured blade when none is held', on=3,
         effect=word('00SWDS88'), expect={'item[42]': '=00SWDS88'}),
    dict(fn='MEDARKSP', what='a spell on those darkness hinders', on=5,
         before=[give(5, opcode=54, parameter1=-2, savingthrow=0x10000)],
         effect=word('USDAMA06'),
         effects=[{'m_effectID': 73, 'm_effectAmount': 6}]),
    dict(fn='METELEFI', what='teleports it near a place', on=5,
         effect={'parameter1': 40, 'target_x': 320, 'target_y': 340},
         expect={'m_pos.x': lambda b, a, _: 260 < a < 380 or a != b}),
    dict(fn='EXCHARGE', what='sets the uses of an item', on=2,
         effect={'parameter1': 7, 'parameter2': 1, 'special': 13},
         expect={'item[13].m_useCount1': '=7'}),
    dict(fn='EXCHARGE', what='not more than the item can hold', on=2,
         effect={'parameter1': 500, 'special': 13},
         expect={'item[13].m_useCount1': lambda b, a, _: b < a <= 100}),
    dict(fn='MERECTSP', what='a spell on all in a rectangle', on=4,
         source=0, effect=dict(word('USDAMA07'), special=0xC80190),
         effects=[{'m_effectID': 73, 'm_effectAmount': 7}]),
    dict(fn='MESTATPR', what='writes the statistics', on=4, effect={},
         same=True),
    dict(fn='EXPRINTO', what='writes a field', on=2, same=True,
         effect={'parameter2': 0x5380, 'savebonus': 1}),
    dict(fn='EXSEARCH', what='writes where a number is', on=2, same=True,
         effect={'parameter1': 0x31, 'parameter2': 4, 'special': 4}),
    dict(fn='MESUCREA', what='the summoner\'s gift to the summoned', on=1,
         before=[give(0, opcode=288, parameter2=228, duration=9,
                      savingthrow=0x100000, resource='USDAMA07'),
                 'IEex_WriteDword(%s + 0x72C, IEex_ReadDword(%s + 0x700))'
                 % (cre(1), cre(0))], settle=10,
         call=from_other(1, -1, opcode=500, resource='MESUCREA',
                         savingthrow=0x20000),
         effects=[{'m_effectID': 73, 'm_effectAmount': 7}],
         after=['IEex_WriteDword(%s + 0x72C, -1)' % cre(1)]),
    dict(fn='METELMOV', what='is at once where it goes', on=5, wait=8,
         before=['IEex_Eval("MoveToPoint([500.280])", %s)' % who(5)],
         settle=2, effect={'duration': 3},
         expect={'m_pos.x': lambda b, a, _: abs(a - 500) < 60}),
    dict(fn='MESPIN', what='turns round and round', on=2, wait=4,
         effect={'parameter1': 1, 'parameter2': 1, 'duration': 3},
         expect={0x5380: lambda b, a, _: a != b}),
    dict(fn='EXBUTTON', what='sets a button', on=2, now=True,
         effect={'parameter1': 5, 'parameter2': 26},
         expect={0x3D28: '=26'}),
    dict(fn='MEPICKP2', what='takes an item out of a pocket', on=4,
         source=1, effect={'parameter1': 60},
         expect={'item[18]': lambda b, a, s: None in (
             s.get('item[18]'), s.get('item[19]'))}),
    dict(fn='MEWHIRLA', what='an attack with the main weapon', on=4,
         source=1, before=[give(4, opcode=45, duration=3)],
         # (the engine puts the allegiance back by itself)
         call='(function() IEex_WriteByte(%s + 0x24, 255) %s end)()' % (
             cre(4), from_other(4, who(1), opcode=500, resource='MEWHIRLA',
                                savingthrow=0x10000)),
         expect={0x5C0: lambda b, a, _: a < b}),
    dict(fn='EXLNGAOE', what='a lasting area effect', on=2,
         effect=dict(word('SPIN190D'), special=0x1870, savebonus=3,
                     target_x=300, target_y=360, duration=2),
         effects=[{'on': 6, 'm_effectID': 288, 'm_dwFlags': 230,
                   'm_effectAmount': 0x1870, 'm_res': 'SPIN190D'}]),
    dict(fn='EXVISEFF', what='a lasting picture on the ground', on=2,
         effect=dict(word('USES023D'), target_x=300, target_y=360,
                     duration=2),
         effects=[{'on': 6, 'm_effectID': 288, 'm_dwFlags': 230,
                   'm_res': 'USES023D'}]),
    dict(fn='MEGHOSTW', what='flies straight to its goal', on=5, wait=20,
         source=5,
         before=[give(5, opcode=288, parameter2=182, duration=3),
                 'IEex_Eval("MoveToPoint([590.170])", %s)' % who(5)],
         settle=2, effect={'parameter1': 50, 'parameter2': 1, 'duration': 3},
         expect={'m_pos.x': lambda b, a, _: abs(a - b) > 60}),
    dict(fn='MEGRAPPL', what='a grapple with free hands', on=2, source=5,
         effect={}, effects=[
             {'m_effectID': 288, 'm_dwFlags': 236, 'm_effectAmount': -4,
              'm_res': 'USGRAPPD'}],
         expect={'m_derivedStats.m_spellStates[236]': '=1'}),
    # (the hidden creature of each area wears the item that runs it)
    dict(fn='MEAREAGL', what='the lasting area effects of an area', on=2,
         effect=dict(word('USDAMA08'), resource='EXLNGAOE', special=0x1870,
                     target_x='=IEex_ReadDword(%s + 0x6)' % cre(2),
                     target_y='=IEex_ReadDword(%s + 0xA)' % cre(2),
                     duration=3), wait=30,
         effects=[{'m_effectID': 73, 'm_effectAmount': 8}]),
    dict(fn='MEQUIPLE', what='notes the quiver it will refill', on=2,
         effect={'special': 60},
         effects=[{'m_effectID': 288, 'm_dwFlags': 187,
                   'm_sourceRes': 'MEQUIPLE', 'm_res': '00AROW01'}]),
    dict(fn='MEQUIVNO', what='puts the noted number of arrows back', on=2,
         effect={}, expect={'item[11].m_useCount1': 0},
         gone=[{'m_effectID': 288, 'm_dwFlags': 187}]),
    dict(fn='MEQUIVNO', what='as noted in the effect', on=2,
         before=[give(2, opcode=288, parameter1=33, parameter2=187,
                      duration=9, resource='00AROW01',
                      parent_resource='MEQUIPLE')],
         effect={}, expect={'item[11].m_useCount1': '=33'},
         after=['IEex_ApplyEffectToActor(%s, {["opcode"] = 500, ["target"] = '
                '2, ["parameter1"] = 80, ["parameter2"] = 1, ["special"] = '
                '11, ["resource"] = "EXCHARGE"})' % who(2)]),
    dict(fn='MEERUPT', what='a spell where the summoner stands', on=1,
         before=['IEex_WriteDword(%s + 0x72C, IEex_ReadDword(%s + 0x700))'
                 % (cre(1), cre(0))], settle=10, effect=word('USDAMA09'),
         effects=[{'m_effectID': 73, 'm_effectAmount': 9}],
         after=['IEex_WriteDword(%s + 0x72C, -1)' % cre(1)]),
    dict(fn='MEBASEAM', what='another body for the summoner', on=1,
         before=['IEex_WriteDword(%s + 0x72C, IEex_ReadDword(%s + 0x700))'
                 % (cre(1), cre(0)),
                 give(0, opcode=500, resource='MEBASEAN', duration=3,
                      parameter1='=IEex_ReadDword(%s + 0x5C4)' % cre(0))],
         settle=10, effect={'parameter1': 0x6300},
         effects=[{'on': 0, 'm_effectID': 500, 'm_res': 'MEBASEAN',
                   'm_effectAmount': 0x6300}],
         after=['IEex_WriteDword(%s + 0x72C, -1)' % cre(1)]),
    dict(fn='MEAILCO2', what='a stored spell when it is hurt', on=2,
         before=[give(2, opcode=0, savingthrow=0x2000000, duration=5,
                      vvcresource='USDAMA10',
                      parent_resource='USAILCON'),
                 '(function() ex_ailment_contingency_conditions["USDAMA10"] '
                 '= 1 ex_hp = IEex_ReadSignedWord(%s + 0x5C0, 0) '
                 'IEex_WriteWord(%s + 0x5C0, 3) end)()' % (cre(2), cre(2))],
         effect={}, gone=[{'m_sourceRes': 'USAILCON'}],
         effects=[{'m_effectID': 73, 'm_effectAmount': 10}],
         after=['IEex_WriteWord(%s + 0x5C0, ex_hp)' % cre(2)]),
    dict(fn='MEGRVGLB', what='turns gravity round inside a globe', on=3,
         effect={'target_x': '=IEex_ReadDword(%s + 0x6)' % cre(3),
                 'target_y': '=IEex_ReadDword(%s + 0xA)' % cre(3)},
         effects=[{'m_effectID': 288, 'm_dwFlags': 190, 'm_special': 3,
                   'm_sourceRes': 'MEGRVGLA'},
                  {'m_effectID': 500, 'm_res': 'MEHGTMOD',
                   'm_sourceRes': 'MEGRVGLC'}],
         expect={'word 0x720': lambda b, a, _: a > b}, rest=120),
    dict(fn='MERAISED', what='brings the dead back', on=2, settle=60,
         before=[give(2, opcode=13, parameter1=1, parameter2=4, timing=1)],
         effect={'timing': 9}, wait=40,
         expect={0x5BC: lambda b, a, _: b & 0x800 and not a & 0x800,
                 0x5C0: lambda b, a, _: a > 0,
                 'item[43]': '=00BOWC02'}),
    # --- opcode 502: a function that sees every effect that is about to come ---
    dict(fn='MEDEFLEC', what='no damage of one type', on=2,
         before=[screen(2, 'MEDEFLEC', parameter1=-1, parameter2=0x10)],
         call=both(*[later(2, 1, opcode=12, parameter1=n, parameter2=t,
                           parent_resource='IEEX_DAM')
                     for n, t in ((5, 0x100000), (6, 0x1000000))]),
         effects=[{'m_effectID': 12, 'm_effectAmount': 6}],
         absent=[{'m_effectID': 12, 'm_effectAmount': 5}],
         after=clear(2, 'IEEX_DAM')),
    dict(fn='MEDEFLEC', what='a number of blows', on=2,
         before=[screen(2, 'MEDEFLEC', parameter1=-1, parameter2=0x10,
                        savingthrow=0x30000, special=1)],
         call=both(*[later(2, 1, opcode=12, parameter1=n, parameter2=0x100000,
                           parent_resource='IEEX_DAM') for n in (5, 6)]),
         effects=[{'m_effectID': 12, 'm_effectAmount': 6}],
         absent=[{'m_effectID': 12, 'm_effectAmount': 5}],
         gone=[{'m_effectID': 502, 'm_res': 'MEDEFLEC'}],
         after=clear(2, 'IEEX_DAM')),
    dict(fn='MEDAMSLV', what='less damage from a weapon without magic', on=2,
         before=[screen(2, 'MEDAMSLV', parameter1=3, parameter2=2)],
         call=later(2, 1, opcode=12, parameter1=5, parameter2=0x100000,
                    vvcresource='00SWDL01', parent_resource='IEEX_DAM'),
         effects=[{'m_effectID': 12, 'm_effectAmount': 2}],
         after=clear(2, 'IEEX_DAM')),
    dict(fn='MEDAMSLV', what='not from a magical one', on=2,
         before=[screen(2, 'MEDAMSLV', parameter1=3, parameter2=1)],
         call=later(2, 1, opcode=12, parameter1=5, parameter2=0x100000,
                    vvcresource='00SWDL01', parent_resource='IEEX_DAM'),
         effects=[{'m_effectID': 12, 'm_effectAmount': 5}],
         after=clear(2, 'IEEX_DAM')),
    dict(fn='MEDAMPRC', what='half the damage of one type', on=2,
         before=[screen(2, 'MEDAMPRC', parameter1=50, parameter2=0x10)],
         call=both(*[later(2, 1, opcode=12, parameter1=n, parameter2=t)
                     for n, t in ((10, 0x100000), (8, 0x1000000))]),
         effects=[{'m_effectID': 12, 'm_effectAmount': 5},
                  {'m_effectID': 12, 'm_effectAmount': 8}],
         after=clear(2, TAG)),
    dict(fn='MEDEATYP', what='another kind of death', on=2,
         before=[screen(2, 'MEDEATYP', parameter1=0, parameter2=8,
                        savingthrow=0x10000, special=-1)],
         call=later(2, 1, opcode=13, parameter1=0, parameter2=4),
         effects=[{'m_effectID': 13, 'm_effectAmount': 1, 'm_dwFlags': 8}],
         after=clear(2, TAG)),
    dict(fn='EXSPLDEF', what='turns one spell, then ends', on=2,
         before=[screen(2, 'EXSPLDEF', parameter1=1, parameter2=9,
                        savingthrow=0x80000, special=1)],
         call=later(2, 1, opcode=54, parameter1=-7,
                    parent_resource='SPWI112'),
         absent=[{'m_effectID': 54, 'm_effectAmount': -7}],
         gone=[{'m_effectID': 502, 'm_res': 'EXSPLDEF'}],
         after=clear(2, 'SPWI112')),
    dict(fn='EXSPLDEF', what='not one above its level', on=2,
         before=[screen(2, 'EXSPLDEF', parameter1=3, parameter2=9,
                        savingthrow=0x80000, special=1)],
         call=later(2, 1, opcode=54, parameter1=-7,
                    parent_resource='SPWI112'),
         effects=[{'m_effectID': 54, 'm_effectAmount': -7}],
         after=clear(2, 'SPWI112')),
    dict(fn='MEOPCSPL', what='one opcode of one spell', on=2,
         before=[screen(2, 'MEOPCSPL', special=54, **word('IWD2RSPL'))],
         call=both(later(2, 1, opcode=54, parameter1=-7,
                         parent_resource='IWD2RSPL'),
                   later(2, 1, opcode=54, parameter1=-6)),
         effects=[{'m_effectID': 54, 'm_effectAmount': -6}],
         absent=[{'m_effectID': 54, 'm_effectAmount': -7}],
         after=clear(2, TAG)),
    dict(fn='MEPOLYBL', what='no weapon is made', on=2,
         before=[screen(2, 'MEPOLYBL')],
         call=both(later(2, 1, opcode=111, parameter1=1,
                         resource='00SWDL01'),
                   later(2, 1, opcode=111, parameter1=2, savingthrow=0x10000,
                         resource='00SWDL01')),
         effects=[{'m_effectID': 111, 'm_effectAmount': 2}],
         absent=[{'m_effectID': 111, 'm_effectAmount': 1}],
         after=clear(2, TAG)),
    dict(fn='METELEBL', what='no teleport', on=2,
         before=[screen(2, 'METELEBL')],
         call=both(later(2, 1, opcode=124, parameter1=1),
                   later(2, 1, opcode=124, parameter1=2,
                         savingthrow=0x10000)),
         effects=[{'m_effectID': 124, 'm_effectAmount': 2}],
         absent=[{'m_effectID': 124, 'm_effectAmount': 1}],
         after=clear(2, TAG)),
    dict(fn='MEACVTYP', what='lets everything through', on=2,
         before=[screen(2, 'MEACVTYP', parameter1=3, parameter2=8,
                        special=2)],
         call=later(2, 1, opcode=54, parameter1=-7), same=True,
         effects=[{'m_effectID': 54, 'm_effectAmount': -7}],
         after=clear(2, TAG)),
    dict(fn='MESVVTYP', what='lets everything through', on=2,
         before=[screen(2, 'MESVVTYP', parameter1=3, parameter2=8,
                        special=2)],
         call=later(2, 1, opcode=54, parameter1=-7), same=True,
         effects=[{'m_effectID': 54, 'm_effectAmount': -7}],
         after=clear(2, TAG)),
    dict(fn='MERESCON', what='death is refused once', on=2,
         before=['IEex_WriteWord(%s + 0x5C0, 10)' % cre(2),
                 screen(2, 'MERESCON', parameter1=1)],
         call=later(2, 1, opcode=13, parameter1=1, parameter2=4),
         expect={0x5C0: lambda b, a, s: a == s[
             'm_derivedStats.m_nMaxHitPoints'] and a > b},
         absent=[{'m_effectID': 13}],
         gone=[{'m_effectID': 502, 'm_res': 'MERESCON'}],
         after=clear(2, TAG)),
    dict(fn='MECURERM', what='one cure, then ends', on=2,
         before=[screen(2, 'MECURERM', parameter1=54)],
         call=later(2, 1, opcode=54, parameter1=-7),
         absent=[{'m_effectID': 54, 'm_effectAmount': -7}],
         gone=[{'m_effectID': 502, 'm_res': 'MECURERM'}],
         after=clear(2, TAG)),
    dict(fn='MESOULBI', what='the soul goes into the gem', on=2,
         before=[give(1, opcode=122, timing=1, parameter1=1,
                      resource='00GEM28', parent_resource=''),
                 screen(2, 'MESOULBI', special=-1).replace(
                     '["source_id"] = ' + who(2), '["source_id"] = ' + who(1))],
         call=later(2, 1, opcode=13, parameter1=1, parameter2=4),
         expect={0x740: '|0x30000000'},
         effects=[{'m_effectID': 13}],
         after=clear(2, TAG) + [
             'IEex_WriteDword(%s + 0x740, bit.band(IEex_ReadDword(%s + 0x740),'
             ' 0xCFFFFFFF))' % (cre(2), cre(2))]),
    dict(fn='MEARCAEV', what='an evocation gets a saving throw', on=2,
         # An effect has its school from its spell; a function of our own,
         # run before opcode 502's, writes it here: evocation and another.
         before=[screen(2, 'MEARCAEV'),
                 'rawset(IEex_ScreenEffectsGlobalFunctions, "IWD2RSCH",'
                 ' function(e, s) if IEex_ReadLString(e + 0x90, 8) =='
                 ' "IWD2RTST" then IEex_WriteDword(e + 0x48,'
                 ' ({6, 3})[IEex_ReadDword(e + 0x18)] or 0) end'
                 ' return false end)'],
         call=both(*[later(2, 1, opcode=500, resource='EXDAMAGE',
                           parameter1=n) for n in (1, 2)]),
         effects=[{'m_effectID': 500, 'm_effectAmount': 1,
                   'm_savingThrow': 0x800},
                  {'m_effectID': 500, 'm_effectAmount': 2,
                   'm_savingThrow': 0}],
         after=clear(2, TAG) + [
             'rawset(IEex_ScreenEffectsGlobalFunctions, "IWD2RSCH", nil)']),
    dict(fn='MESUMMOD', what='more creatures are summoned', on=2,
         before=[screen(2, 'MESUMMOD', special=2)],
         call=later(2, 2, opcode=67, parameter1=1),
         effects=[{'m_effectID': 67, 'm_effectAmount': 3}],
         after=clear(2, TAG)),
    dict(fn='MESANCTU', what='nothing from outside the sanctuary', on=2,
         before=[give(2, opcode=288, parameter2=189, duration=9,
                      parent_resource='IWD2RSCR'), screen(2, 'MESANCTU')],
         call=both(later(2, 1, opcode=54, parameter1=-7),
                   later(2, 1, opcode=54, parameter1=-6, power=10)),
         effects=[{'m_effectID': 54, 'm_effectAmount': -6}],
         absent=[{'m_effectID': 54, 'm_effectAmount': -7}],
         after=clear(2, TAG)),
    dict(fn='MEKAERVA', what='three times the damage of its own kind', on=2,
         before=[screen(2, 'MEKAERVA')],
         call=later(2, 1, opcode=12, parameter1=5, parameter2=0x100000,
                    internal_flags=0x4000000),
         effects=[{'m_effectID': 12, 'm_effectAmount': 15, 'm_dwFlags': 0}],
         after=clear(2, TAG)),
    # --- time gone back ---
    dict(fn='METIMETR', what='the hit points of a second ago', on=2,
         before=['IEex_WriteWord(%s + 0x5C0, 20)' % cre(2),
                 give(2, opcode=500, resource='METIMELG')],
         call=both('IEex_WriteWord(%s + 0x5C0, 9)' % cre(2),
                   give(2, opcode=500, resource='METIMETR', parameter1=1)),
         expect={0x5C0: 0}, wait=20,
         after=['IEex_WriteWord(%s + 0x5C0, 26)' % cre(2)]
         + clear(2, 'USTIMELS')),
    # --- the choices of IWD2EE's installer (IEex_INI.lua), as in the install ---
    # IWD2EE counts nine tenths of an aasimar's experience (USRCAB11).
    dict(fn='EX_LVADJ', what='an aasimar reaches level 3 like a human', on=0,
         before=['IEex_WriteDword(%s + 0x5B4, 3400)' % cre(0)],
         call=give(0, opcode=0), settle=1,
         expect={'m_bLevelUp': '=1'}),
    dict(fn='EX_XPCAP', what='more experience than 528000', on=0,
         before=['IEex_WriteDword(%s + 0x5B4, 600000)' % cre(0)],
         call=give(0, opcode=0), settle=1,
         expect={'m_derivedStats.m_nXP': '=540000'}),
]


# --- actions and projectiles ---


def cast(n, spell, target):
    """The script action a click on the target with the spell gives."""
    return """IEex_Eval('SpellRES("%s",Player%d)', %d)""" % (spell, target + 1, n)


def again(n, spell, book, level=1):
    """The spell is memorized once more (book: IWD2EE's class number)."""
    return give(n, opcode=500, resource='EXMODMEM', parameter1=1,
                parameter2=level, special=level, savingthrow=0x2000000,
                vvcresource=spell, casterlvl=0x100 * book + 1)


def meta(n, name, level=1, **e):
    """The effects of IWD2EE's metamagic abilities (USMM001-9): the spell
    is cast `level` levels higher, and another effect takes them off again,
    as this party has no higher spells."""
    return [give(n, **dict({'opcode': 288, 'parameter1': level, 'duration': 60,
                            'parameter2': 251, 'resource': name, 'special': 1,
                            'parent_resource': 'IWD2RSCR'}, **e)),
            give(n, opcode=288, parameter1=1, parameter2=250, duration=60,
                 resource='EXMETAMA', parent_resource='IWD2RSCR'),
            give(n, opcode=288, parameter1=level, parameter2=240, duration=60,
                 parent_resource='IWD2RSCR')]


SPELL, BARRAGE = 0x7424B8, 0x530AC8


def flag(bit):
    return lambda v: v & bit == bit


# Time stands still for everyone, or is slow.
SLOWED = 'IEex_SetGlobalEffectFlags(2, IEex_GetGameTick() + 400)'


def do(n, action):
    return "IEex_Eval('%s', %d)" % (action, n)


def hook(n, name, **e):
    """An action hook that asks for an effect on the creature."""
    return give(n, **dict({'opcode': 288, 'parameter2': 250, 'duration': 60,
                           'resource': name, 'parent_resource': 'IWD2RSCR'},
                          **e))


def near(n, x, y):
    return do(n, 'JumpToPoint([%d.%d])' % (x, y))


# The same party at level 17, outside a ruined town with a locked and trapped
# container in it.
HIGH = '000000001-Quick-Save-Backup'
STASH = {'class': 'CGameContainer', 'm_lockDifficulty': 120}

ACTIONS = [
    dict(fn='EXEXTSPL', what='a blessing that lasts twice as long', on=1,
         source=4, before=meta(4, 'EXEXTSPL'), call=cast(4, 'SPPR101', 1),
         wait=70, rest=160, shots=[{'return': SPELL, 'effect': {
             'm_effectID': 142, 'm_pad[1]': flag(0x20000)}}],
         effects=[{'m_effectID': 142, 'm_sourceRes': 'SPPR101'}],
         after=clear(4) + [again(4, 'SPPR101', 3)] + clear(1, 'SPPR101')),
    dict(fn='EXEMPSPL', what='magic missiles half as strong again', on=1,
         source=5, before=meta(5, 'EXEMPSPL'), call=cast(5, 'SPWI112', 1),
         wait=70, rest=160, shots=[{'return': BARRAGE, 'effect': {
             'm_pad[1]': flag(0x100000)}}],
         expect={0x5C0: lambda b, a, _: b - a in (3, 4, 6, 7)},
         after=clear(5) + [again(5, 'SPWI112', 11)]),
    dict(fn='EXMAXSPL', what='magic missiles at full strength', on=1,
         source=5, before=meta(5, 'EXMAXSPL'), call=cast(5, 'SPWI112', 1),
         wait=70, rest=160, shots=[{'return': BARRAGE, 'effect': {
             'm_pad[1]': flag(0x200000)}}], expect={0x5C0: -5},
         after=clear(5) + [again(5, 'SPWI112', 11)]),
    dict(fn='EXPERSPL', what='a blessing for the whole day', on=1,
         source=4, before=meta(4, 'EXPERSPL'), call=cast(4, 'SPPR101', 1),
         wait=70, rest=160, shots=[{'return': SPELL, 'effect': {
             'm_effectID': 142, 'm_pad[1]': flag(0x10000)}}],
         after=clear(4) + [again(4, 'SPPR101', 3)] + clear(1, 'SPPR101')),
    dict(fn='EXSAFSPL', what='a fireball that is safe for the own party',
         on=1, source=5, save=HIGH, before=meta(5, 'EXSAFSPL'),
         call=cast(5, 'SPWI304', 1), wait=70, rest=160,
         shots=[{'return': SPELL, 'effect': {'m_pad[1]': flag(0x80000)}},
                {'return': 0x5702EB, 'effect': {'m_pad[1]': flag(0x80000)}}],
         expect={0x5C0: 0}, after=clear(5) + [again(5, 'SPWI304', 11, 3)]),
    dict(fn='EXWIDSPL', what='a wider blessing', on=1,
         source=4, before=meta(4, 'EXWIDSPL'), call=cast(4, 'SPPR101', 1),
         wait=70, rest=160, shots=[{'return': SPELL, 'm_nRadius': 375}],
         after=clear(4) + [again(4, 'SPPR101', 3)] + clear(1, 'SPPR101')),
    dict(fn='EXMASSPL', what='a spell on everyone', on=1,
         source=5, before=meta(5, 'EXMASSPL'), call=cast(5, 'SPWI112', 1),
         wait=70, rest=160, shots=[{'return': SPELL, 'asked': 68,
                                    'm_projectileType': 93}],
         after=clear(5) + [again(5, 'SPWI112', 11)]),
    dict(fn='EXQUISPL', what='a spell without casting time', on=5,
         source=5, before=meta(5, 'EXQUISPL'), call=cast(5, 'SPWI112', 1),
         wait=12, rest=200, shots=[{'return': SPELL}],
         effects=[{'m_effectID': 188, 'm_sourceRes': 'USMM007E'}],
         after=clear(5) + [again(5, 'SPWI112', 11)]),
    # --- action hooks ---
    dict(fn='MEBARCAS', what='no spell can be cast', on=5, source=5,
         before=[hook(5, 'MEBARCAS')], call=cast(5, 'SPWI112', 1),
         wait=60, shots=[{'n': 0}], after=clear(5)),
    dict(fn='MEBARCAS', what='but those of another school can', on=5,
         source=5, before=[hook(5, 'MEBARCAS', special=1)],
         call=cast(5, 'SPWI112', 1), wait=70, rest=160,
         shots=[{'return': SPELL}],
         after=clear(5) + [again(5, 'SPWI112', 11)]),
    dict(fn='MEBUFFCA', what='casts a recorded spell', on=0, source=0,
         # Its Lua takes the place in the party for the portrait: right for a
         # party that was never reordered.
         effect={'vvcresource': 'USWI151', 'parameter3': 0}, wait=70,
         rest=160, shots=[{'return': SPELL}],
         after=[again(0, 'USWI151', 7)]),
    dict(fn='MESPLSEQ', what='a spell goes into the sequencer', on=5,
         source=5, before=[hook(5, 'MESPLSEQ', parameter1=0x90003,
                                parent_resource='IWD2RSQ')],
         call=cast(5, 'SPWI112', 1), wait=60, shots=[{'n': 0}],
         effects=[{'m_effectID': 0, 'm_res2': 'SPWI112',
                   'm_res3': 'IWD2RSQ'},
                  {'m_effectID': 288, 'm_effectAmount': 0x90002}],
         gone=[{'m_effectID': 288, 'm_effectAmount': 0x90003}],
         after=clear(5, 'IWD2RSQ', 'IWD2RSQD', 'IWD2RSQT')
         + [again(5, 'SPWI112', 11)]),
    dict(fn='MEHIDEPS', what='hides in plain sight', on=1,
         before=[hook(1, 'MEHIDEPS')], call=do(1, 'Hide()'),
         effects=[{'m_effectID': 20, 'm_sourceRes': 'USHIDEPS'}],
         after=clear(1, 'USHIDEPS')),
    dict(fn='MENOTHIN', what='does nothing at all', on=1, source=1,
         before=[hook(1, 'MENOTHIN')], call=do(1, 'MoveToObject(Player4)'),
         expect={'m_pos.x': 0, 'm_pos.y': 0}, after=clear(1)),
    dict(fn='MECOPYSP', what='learns the spell being cast', on=5, source=4,
         before=[cast(5, 'SPWI112', 1)], settle=6,
         effect={'special': 9, 'timing': 1}, wait=40, rest=160,
         effects=[{'on': 4, 'm_effectID': 0, 'm_res2': 'SPWI112',
                   'm_savingThrow': 0x8000000}],
         after=[again(5, 'SPWI112', 11)]),
    dict(fn='MECOUNTE', what='counters with the same spell', on=5, source=5,
         before=[cast(5, 'SPWI112', 1)], settle=6,
         effect={}, wait=60, rest=160, shots=[{'n': 0}],
         after=[again(5, 'SPWI112', 11)]),
    dict(fn='MECOUNTE', what='does not have the spell', on=5, source=1,
         before=[cast(5, 'SPWI112', 1)], settle=6,
         effect={}, wait=60, rest=160, shots=[{'return': SPELL}],
         after=[again(5, 'SPWI112', 11)]),
    dict(fn='MEKNOCKF', what='a locked chest springs open', on=0, source=5,
         save=HIGH, before=[near(5, 2300, 1830)], settle=30,
         call="""IEex_Eval('SpellNoDecRES("SPWI207","Stash")', 5)""",
         wait=100, objects_are=[(STASH, {'m_dwFlags': flag(0x1000000)})]),
    dict(fn='MESTOV1', what='the storm comes from the north', on=5, source=5,
         save=HIGH, before=[hook(5, 'MESTOV1')], settle=30, wait=8,
         call=do(5, 'ForceSpellPointRES("USSTOV1",[2700.1800])'),
         shots=[{'return': 0x462111}],
         expect={'m_pos.y': lambda b, a, c: any(
             x.get('m_targetPos.y') == a - 200 for x in c['made']['objects'])},
         after=clear(5)),
    dict(fn='METELMOA', what='boots that teleport', on=1,
         before=[hook(1, 'METELMOA')], call=do(1, 'MoveToPoint([300.400])'),
         # To the middle of a search square, or a free one beside it.
         wait=3, expect={'m_pos.x': lambda b, a, _: abs(a - 300) < 20,
                         'm_pos.y': lambda b, a, _: abs(a - 400) < 20},
         after=clear(1, 'USTELMOV')),
    dict(fn='MEHARPYW', what='walks to the harpy', on=1, source=5,
         before=[give(1, opcode=288, parameter2=123, duration=60,
                      parent_resource='IWD2RSCR'),
                 hook(1, 'MEHARPYW').replace(
                     '["source_id"] = ' + who(1), '["source_id"] = ' + who(5))],
         call=do(1, 'MoveToPoint([300.400])'), wait=5,
         expect={'m_curAction.m_actionID': '=22'}, after=clear(1)),
    dict(fn='MENOINID', what='a talk is refused', on=1, source=1,
         before=[hook(1, 'MENOINID', savingthrow=0x10000)],
         call=do(1, 'Dialogue(Player1)'), wait=30,
         expect={'m_curAction.m_actionID': '=0'}, after=clear(1)),
    dict(fn='MEHIDDEN', what='a hidden creature does nothing', on=1,
         # The mark is set with the order: without a duel IEex takes it off again
         # when it next goes through the creature's effects (IEex_DuelHide).
         call='(function() IEex_WriteDword(%s + 0x740, 0x2000) return %s end)()' % (
             cre(1), do(1, 'MoveToPoint([300.400])')), wait=20,
         expect={'m_pos.x': 0, 'm_pos.y': 0},
         after=['IEex_WriteDword(%s + 0x740, 0)' % cre(1)]),
    dict(fn='METELATO', what='a jump gives nobody an opening', on=1,
         before=['IEex_IterateActorEffects(%s, function(e) '
                 'if IEex_ReadLString(e + 0x30, 8) == "MEAPRBON" then '
                 'IEex_WriteDword(e + 0x60, 0) end end)' % who(1)],
         call=do(1, 'JumpToPoint([310.410])'), wait=6,
         effects=[{'m_effectID': 500, 'm_res': 'MEAPRBON',
                   'm_effectAmount2': lambda v: v > 0}]),
    dict(fn='EXAPPLSP', what='a spell that is not memorized', on=5, source=5,
         call=cast(5, 'SPWI101', 1), wait=60, shots=[{'n': 0}]),
    dict(fn='EXAPPLSP', what='a choice of metamagic takes no time', on=5,
         source=5, call=do(5, 'SpellNoDecRES("USMM001",Myself)'), wait=4,
         effects=[{'m_effectID': 288, 'm_sourceRes': 'USMM001'}],
         after=clear(5, 'USMM001')),
    dict(fn='EXFORCDI', what='a forced spell has a caster level', on=5,
         source=5, call=do(5, 'ForceSpellRES("SPWI112",Player2)'), wait=70,
         rest=160, shots=[{'return': 0x461472, 'effect': {
             'm_casterLevel': 2}}]),
    dict(fn='MEBOULDR', what='the boulder rolls due south', on=5, source=5,
         save=HIGH, call=do(5, 'SpellNoDecRES("USWI653",Player1)'), wait=4,
         rest=160, expect={'m_curAction.m_actionID': '=192',
                           'm_curAction.m_dest.x': lambda b, a, c:
                           a == c['m_pos.x']}),
    dict(fn='METSTOPA', what='nobody else acts while time stands still',
         on=1, source=5,
         before=[SLOWED], settle=4, call=do(1, 'MoveToPoint([300.400])'),
         wait=8, expect={'m_pos.x': 0, 'm_pos.y': 0,
                         'm_curAction.m_actionID': '=0'},
         # (Who talks may act: the world screen's window 7. Its buttons are 1.)
         lua=[('tostring(IEex_IsDialogWindowOpen())', 'false'),
              ('tostring(IEex_IsPanelActive(IEex_GetPanelFromEngine('
               'IEex_GetEngineWorld(), 1)))', 'true')],
         after=['IEex_SetGlobalEffectFlags(2, 0)'], rest=160),
    dict(fn='MESPLOPP', what='casting leaves an opening', on=5, source=5,
         call=cast(5, 'SPWI112', 1), wait=30, rest=190,
         lua=[('ex_attopp_casting[%s] ~= nil' % who(5), 'true')],
         after=[again(5, 'SPWI112', 11)]),
]

# --- projectiles, summons and clones ---

# The level 17 party in a temple, nobody near.
TEMPLE = '000000000-Auto-Save'
EFFECT = 0x56A7B1


def summoned(n, body):
    """Lua run with `id` and `s`, for every creature party member n made."""
    return ("(function() for k, id in ipairs(IEex_GetIDArea(%s, 0x31)) do "
            "local s = IEex_GetActorShare(id) "
            "if IEex_GetActorSummonerID(id) == %s then %s end end end)()"
            % (who(n), who(n), body))


def on_id(actor, source, **e):
    """An effect on any creature: `actor` and `source` are Lua."""
    return give(0, **e).replace(who(0), '#').replace('#', actor, 1).replace(
        '#', source)


def place(what, x, y):
    return ({'class': 'CGameStatic', 'm_vidCell.cResRef': what},
            {'m_pos.x': x, 'm_pos.y': y,
             'm_header.m_dwFlags': lambda v: v & 1 == 1})


def follows(kind, **find):
    """The projectile of that type is where the creature is."""
    return lambda b, a, c: any(
        x.get('m_projectileType') == kind and x['m_pos.x'] == c['m_pos.x']
        and x['m_pos.y'] == c['m_pos.y'] for x in c['made']['objects'])


# Leaves nothing of what party member n made.
def gone(n):
    return summoned(n, 'IEex_WriteDword(s + 0x740, 0) ' + on_id(
        'id', 'id', opcode=168, timing=1))


IMAGE = [do(5, 'SpellNoDecRES("USWI358",Player6)')]
MADE = [
    dict(fn='MEBARRA2', what='one spike after the other', on=5, source=5,
         call=do(5, 'SpellNoDecRES("USWI755",Player2)'), wait=200,
         shots=[{'return': EFFECT, 'asked': 380, 'n': 17}]),
    dict(fn='MEBARRAG', what='a storm of missiles', on=5, source=5,
         call=do(5, 'SpellNoDecRES("USES021",Player2)'), wait=200,
         shots=[{'return': EFFECT, 'asked': 40, 'n': 60}]),
    dict(fn='MELIGROD', what='the storm goes on to another', on=2, source=5,
         before=['rawset(ex_projectile_redirect, %s, {%s, 2, 7})' % (
             who(5), who(1))],
         effect={'special': 5},
         lua=[('ex_projectile_redirect[%s][1] == %s and '
               'ex_projectile_redirect[%s][2] == 5 and '
               'ex_projectile_redirect[%s][3] == 7' % (
                   who(5), who(2), who(5), who(5)), 'true')],
         after=['rawset(ex_projectile_redirect, %s, nil)' % who(5)]),
    dict(fn='MECHAIN2', what='the lightning goes on to the next', on=5,
         source=5, save=HIGH,
         call=do(5, 'SpellNoDecRES("SPWI603",Player2)'), wait=110,
         shots=[{'return': EFFECT, 'asked': 109}]),
    dict(fn='MELINESP', what='a line to the edge of its range', on=5,
         source=5, call=do(5, 'SpellNoDecRES("USWI864",Player2)'), wait=150,
         shots=[{'return': 0x462111, 'asked': 109}]),
    dict(fn='MEDRAGPR', what='the aura goes where the cleric goes', on=4,
         source=4, before=[do(4, 'SpellNoDecRES("SPPR319",Myself)')],
         settle=110, call=do(4, 'MoveToPoint([2850.1500])'), wait=25,
         expect={'m_pos.x': lambda b, a, c: a != b and follows(307)(b, a, c)}),
    dict(fn='MEDRAGPA', what='and so do its animations', on=4, source=4,
         before=[do(4, 'SpellNoDecRES("SPPR319",Myself)')],
         settle=110, call=do(4, 'MoveToPoint([2950.1420])'), wait=25,
         expect={'m_pos.x': lambda b, a, c: a != b and any(
             x['class'] == 'CProjectileSpellHit'
             and x['m_pos.x'] == a for x in c['made']['objects'])}),
    dict(fn='MECSCORC', what='what a ray does to its target', on=1, source=5,
         call=do(5, 'SpellNoDecRES("SPWI217",Player2)'), wait=110,
         shots=[{'asked': 109}]),
    dict(fn='MEPROJIM', what='the body stays, the wizard goes', on=5,
         source=5, call=do(5, 'ForceSpellPointRES("USWI358",[2800.1500])'),
         wait=130, creatures=[{'m_pos.x': lambda v: abs(v - 3016) < 80}],
         expect={'m_pos.x': lambda b, a, _: abs(a - 2800) < 40},
         after=[gone(5)] + clear(5, 'USWI358'), rest=200),
    dict(fn='MEPROJI2', what='the body is the wizard', on=5, source=5,
         call=IMAGE[0], wait=130, creatures=[{
             'm_baseStats.m_characterLevel': 17,
             'm_baseStats.m_animationType': 25105,
             'm_baseStats.m_hitPoints': 136}],
         after=[gone(5)] + clear(5, 'USWI358'), rest=200),
    dict(fn='MEPROJIE', what='without the body, back to its place', on=5,
         source=5, before=IMAGE, settle=130,
         call=summoned(5, on_id('id', 'id', opcode=168, timing=1)), wait=20,
         absent=[{'m_effectID': 502, 'm_res': 'MEPROJIS'}],
         after=clear(5, 'USWI358'), rest=200),
    dict(fn='MEPROJIS', what='the image is hit, the wizard is not', on=5,
         source=1, before=IMAGE, settle=130,
         call=later(5, 1, opcode=13, timing=1, parameter1=1, parameter2=4),
         wait=20, expect={'m_baseStats.m_generalState': lambda b, a, _:
                          a & 0x800 == 0, 'm_baseStats.m_hitPoints':
                          lambda b, a, _: a > 0},
         absent=[{'m_effectID': 502, 'm_res': 'MEPROJIS'}],
         after=[gone(5)] + clear(5, 'USWI358'), rest=200),
    dict(fn='MEPROJCS', what='the body is killed, so is the wizard', on=5,
         source=1, before=IMAGE, settle=130,
         call=summoned(5, on_id('id', who(1), opcode=13, timing=1,
                                parameter1=1, parameter2=4)),
         wait=20, expect={'m_baseStats.m_generalState': '|0x800'}),
]
CLONE = [do(5, 'SpellNoDecRES("USWI866",Player2)')]
SUMMONS = [
    dict(fn='MESIMULA', what='a copy with half the levels', on=5, source=5,
         call=do(5, 'ForceSpellPointRES("USWI862",[2700.1500])'), wait=260,
         creatures=[{'m_resRef': 'USSIMULA',
                     'm_baseStats.m_characterLevel': 9,
                     'm_baseStats.m_animationType': 25105,
                     # Half of 136, and the constitution of nine levels.
                     'm_baseStats.m_hitPoints': 68 + 9 * 3}],
         after=[gone(5)]),
    dict(fn='MESIMUL2', what='half the spells too', on=5, source=5, run='copy',
         call=do(5, 'ForceSpellPointRES("USWI862",[2700.1500])'), wait=260,
         rest=260, creatures=[{
             'm_resRef': 'USSIMULA',
             # Of 9; a wizard of level 9 has the first five.
             'm_spells.m_spellsByClass[6].m_nHighestLevel': 5}],
         after=[gone(5)]),
    dict(fn='MECLONE', what='made of another', on=5, source=5,
         call=CLONE[0], wait=640, creatures=[{'m_resRef': 'USCLONE'}],
         after=[gone(2), gone(5)]),
    dict(fn='MECLONE2', what='with the levels and looks of the other', on=5,
         source=5, call=CLONE[0], wait=640,
         creatures=[{'m_resRef': 'USCLONE',
                     'm_baseStats.m_characterLevel': 17,
                     'm_baseStats.m_animationType': 24833}]),
    dict(fn='MECLONE3', what='takes the place of the dead one', on=2,
         source=1, before=['rawset(_G, "ex_clone_delay", 1)'], call=give(
             2, opcode=13, timing=1, parameter1=1, parameter2=4), wait=300,
         expect={'m_baseStats.m_generalState': lambda b, a, _: a & 0x800 == 0,
                 'm_pos.x': lambda b, a, _: a != b}),
]
CAGE = do(5, 'ForceSpellPointRES("USWI761",[2800.1500])')
WALL = do(5, 'ForceSpellPointRES("USWI554",[2850.1600])')
WALLS = [
    dict(fn='MECOFORC', what='four walls around the point', on=5, source=5,
         call=CAGE, wait=130, objects_are=[
             place('USCOFORL', 2735, 1500), place('USCOFORR', 2865, 1500),
             place('USCOFORB', 2800, 1545), place('USCOFORT', 2800, 1435)]),
    dict(fn='MECOFOR2', what='and something in the way on each side', on=5,
         run='cage', source=5, call=CAGE, wait=130, creatures=[
             {'m_resRef': 'USCOFORC', 'n': 16},
             {'m_pos.x': 2735, 'm_pos.y': 1507},
             {'m_pos.x': 2865, 'm_pos.y': 1507},
             {'m_pos.x': 2800, 'm_pos.y': 1552}]),
    dict(fn='MEWOFORC', what='five in a line block the way', on=5, source=5,
         run='wall', call=WALL, wait=150, creatures=[
             {'m_resRef': 'USWOFORC', 'n': 5}]),
    dict(fn='MEWOFOR2', what='each at its place', on=5, source=5, run='wall2',
         call=WALL, wait=150, creatures=[
             {'m_resRef': 'USWOFORC', 'm_pos.x': 2850, 'm_pos.y': 1607}]),
    dict(fn='MEWOFOST', what='the wall stops who is in its line', on=5,
         source=5, run='wall3', call=WALL, wait=150, creatures=[
             {'m_resRef': 'USWOFORC'}]),
    dict(fn='MEREANIM', what='the dead fight for the wizard', on=4, source=4,
         save=HIGH, before=[on_id('458759', '458759', opcode=13, timing=1,
                                  parameter1=1, parameter2=4)], settle=30,
         call=do(4, 'ForceSpellPointRES("USWI756",[2422.1602])'), wait=200,
         expect={(458759, 'm_typeAI.m_nEnemyAlly'): '=5',
                 (458759, 'm_baseStats.m_generalState'): lambda b, a, _:
                 b & 0x800 and not a & 0x800}),
]
# The feats: IWD2EE's own (75 to 113) and the ranks it adds to the engine's.
def add_feat(n, feat, before=(), **c):
    """AddFeat, action 316: the engine asks the Lua whether the creature may
    have the feat, and sets it."""
    return dict(dict(fn='MEFEATSC', on=n, source=n, before=list(before),
                     call="IEex_Eval('AddFeat(Myself,%d)', %s)" % (feat, who(n)),
                     wait=30), **c)


def ranks(n, feat, count):
    return 'IEex_SetActorFeatCount(%s, %d, %d)' % (who(n), feat, count)


def clicks(*at):
    return ''.join('click %d %d\nwait %d\n' % x if len(x) == 3
                   else 'key %s\nwait %d\n' % x for x in at)


# Where IWD2EE keeps the ranks of its feats, from 75 on (creature + 0x78F).
OWN_RANK = 'm_baseStats.field_1EA'
FEATS = [
    add_feat(0, 77, what='a feat of IWD2EE and its spell',
             expect={'m_baseStats.m_feats[2]': '|8192', OWN_RANK + '[3]': '=1'},
             effects=[{'m_effectID': 288, 'm_sourceRes': 'FE_77_1'}]),
    add_feat(0, 108, what='a feat behind the third dword',
             expect={'m_baseStats.field_1C4[1]': '|16',
                     OWN_RANK + '[34]': '=1'}),
    add_feat(0, 94, what='but not one for barbarians',
             expect={'m_baseStats.m_feats[2]': 0}),
    add_feat(3, 43, what='the fourth rank of a weapon', before=[ranks(3, 43, 3)],
             expect={0x77E: '=4'}),
    add_feat(3, 43, what='the fifth, which is the last',
             before=[ranks(3, 43, 5)], expect={0x77E: '=5'}),
    # IWD2EE's own: MEFEATSC writes the rank before the engine asks, and
    # Dodge's rule then sees one rank and asks for what the second needs.
    add_feat(4, 16, what='but Dodge is refused, its rank set too soon',
             expect={'m_baseStats.m_feats[0]': 0,
                     'm_baseStats.m_speech[49]': lambda b, a, _:
                     a >> 16 & 255 == 1}),
    # The record screen, Level Up, three levels of fighter (one click each,
    # src/Iwd2eeUi.h), the skill points
    # on Concentration, down the list of feats, one from each of three pages.
    dict(fn='IEex_Extern_FeatHook', what='feats taken on the level-up screen',
         on=0, source=0, run='levelup', call='nil', settle=30,
         before=['IEex_WriteDword(%s + 0x5B4, 200000)' % cre(0),
                 give(0, opcode=0)],
         clicks=clicks(('R', 40), (713, 373, 60), *[(368, 211, 20)] * 3,
                       (713, 392, 40), *[(476, 207, 8)] * 3
                       + [(713, 392, 40), (516, 230, 10)]
                       + [(516, 390, 10)] * 7 + [(476, 358, 10)]
                       + [(516, 390, 10)] * 2 + [(476, 321, 10)] * 2
                       + [(516, 390, 10)] * 2 + [(476, 321, 10),
                                                 (713, 392, 60), ('R', 60)]),
         expect={OWN_RANK + '[3]': '=1', OWN_RANK + '[18]': '=1',
                 OWN_RANK + '[34]': '=1',
                 'm_derivedStats.m_nLevel': 3},
         effects=[{'m_effectID': 288, 'm_sourceRes': 'FE_77_1'},
                  {'m_effectID': 500, 'm_sourceRes': 'FE_92_1'}]),
]

# Spells that are held, and what the Lua does with other orders.
CONSTANT = 'IEex_ReadDword(%s + 0x700)'
def object_of(kind, at, name):
    """The area's object of a type whose script name (at `at`) is `name`."""
    return ('(function() local f IEex_IterateIDs(IEex_ReadDword(%s + 0x12), '
            '%d, function(i) local s = IEex_GetActorShare(i) if '
            'IEex_ReadLString(s + %d, 32) == "%s" or IEex_ReadLString(s + %d, '
            '32) == "USCUSTOMTRAP1" then f = s end end) return f end)()' % (
                cre(0), kind, at, name, at))


def lasting(fn, spell, picture, what, **c):
    """A spell that wakes one of the pictures IWD2EE puts into every area."""
    find = object_of(0x30, 0x6E, 'AR6103' + picture)
    return dict(dict(
        fn=fn, what=what, on=5, source=5, save=TEMPLE, run=fn, wait=240,
        settle=20, call=do(5, 'ForceSpellPointRES("%s",[2850.1500])' % spell),
        lua=[('(function() local s = %s return bit.band(IEex_ReadWord(s + '
              '0xA2, 0), 1) .. " " .. IEex_ReadDword(s + 6) .. " " .. '
              'IEex_ReadDword(s + 10) end)()' % find, '1 2850 1500')]), **c)


SIDES = 'IEex_WriteByte(%s + 0x24, %d)'
RESTED = ('IEex_IterateActorEffects(' + who(0) + ', function(e) if '
          'IEex_ReadLString(e + 0x94, 8) == "IWD2RRST" then %s end end)')
PILE = object_of(0x11, 0x86C, 'TreasurePile3')
TRIGGER = object_of(0x41, 0x5EE, 'DeadEnd')
ORDERS = [
    dict(fn='MEAILCON', what='a cure waits for the ailment', on=1, source=4,
         before=[hook(4, 'MEAILCON', parameter1=4, special=60,
                      casterlvl=0x302, parent_resource='IWD2RAC')],
         call=cast(4, 'SPPR103', 1), wait=60,
         shots=[{'return': SPELL, 'n': 0}],
         effects=[{'m_effectID': 0, 'm_res2': 'SPPR103', 'm_res3': 'IWD2RAC'},
                  {'m_effectID': 288, 'm_res': 'USAILCON'}],
         after=clear(1, 'IWD2RACS') + clear(4, 'IWD2RAC')),
    dict(fn='MEBRDSEQ', what='a spell for the bard to sing', on=5, source=5,
         before=[hook(5, 'MEBRDSEQ', parameter1=0x10001, casterlvl=0x202,
                      parent_resource='IWD2RBS')],
         call=do(5, 'SpellNoDecRES("SPWI104",Player2)'), wait=60,
         shots=[{'return': SPELL, 'n': 0}],
         effects=[{'m_effectID': 0, 'm_res2': 'SPWI104',
                   'm_savingThrow': 0x10000000},
                  {'m_effectID': 288, 'm_res': 'IWD2RBSS',
                   'm_sourceRes': 'MEBRDSER'}],
         after=[]),
    dict(fn='MEBRDSE2', what='and now it is due', on=1, source=5,
         before=['(function() ex_songcasting_base_chance = 100 end)()'],
         effects=[{'on': 5, 'm_effectID': 288, 'm_dwFlags': 229,
                   'm_res': 'SPWI104'}],
         after=clear(5, 'IWD2RBS', 'MEBRDSER')),
    dict(fn='MEIMBUAR', what='a spell becomes an arrow', on=5, source=5,
         # A click in the spell book gives the caster's class with the order,
         # and one of the wizard's three quivers must be empty.
         before=[hook(5, 'MEIMBUAR', parameter1=1, special=60,
                      casterlvl=0xB02, parent_resource='IWD2RIA'),
                 '(function() local old = MEIMBUAR MEIMBUAR = function(e, a, c)'
                 ' IEex_WriteByte(c + 0x530, 11) return old(e, a, c) end '
                 'end)()', 'IEex_WriteDword(%s + 0x4B08, 0)' % cre(5)],
         call=cast(5, 'SPWI112', 1), wait=60,
         shots=[{'return': SPELL, 'n': 0}],
         expect={'item[12]': lambda b, a, _: a == 'USAA1121'},
         after=clear(5, 'IWD2RIA')),
    dict(fn='MESPLSTF', what='a spell becomes a staff', on=5, source=5,
         before=[hook(5, 'MESPLSTF', parameter1=0x10001, special=7,
                      casterlvl=0xB02, parent_resource='IWD2RSF')],
         call=cast(5, 'SPWI112', 1), wait=60,
         shots=[{'return': SPELL, 'n': 0}],
         expect={'item[42]': lambda b, a, _: a == 'SPWI112S',
                 'item[42].m_useCount1': '=7'},
         after=clear(5, 'IWD2RSF')),
    dict(fn='MEIMBUSP', what='a spell for another one to cast', on=1, source=5,
         before=[hook(5, 'MEIMBUSP', parameter1=1, casterlvl=0xB02,
                      parent_resource='IWD2RIS'),
                 give(5, opcode=0, duration=60, savingthrow=0x200000,
                      parameter4='=' + CONSTANT % cre(1),
                      parent_resource='IWD2RIS')],
         call=do(5, 'SpellNoDecRES("SPWI101",Player1)'), wait=60,
         shots=[{'return': SPELL, 'n': 0}],
         effects=[{'m_effectID': 0, 'm_res2': 'SPWI101',
                   'm_savingThrow': 0x20000000}],
         after=clear(5, 'IWD2RIS')),
    dict(fn='MESYMPAT', what='follows nobody of another kind', on=1, source=1,
         before=[hook(1, 'MESYMPAT'),
                 give(1, opcode=288, parameter2=123, duration=60,
                      parent_resource='IWD2RSCR')],
         call=do(1, 'MoveToObject(Player4)'), wait=30,
         expect={'m_pos.x': 0, 'm_pos.y': 0}, after=clear(1)),
    dict(fn='MESUMDLG', what='does not talk to itself', on=1, source=1,
         call=do(1, 'Dialogue(Myself)'), wait=20,
         expect={'m_curAction.m_actionID': '=0'}),
    dict(fn='MEDUELCT', what='a duel ends in talk', on=1, source=1,
         before=['IEex_WriteDword(%s + 0x740, bit.bor(0x2000, '
                 'IEex_ReadDword(%s + 0x740)))' % (cre(1), cre(1))],
         call=do(1, 'Dialogue(Myself)'), wait=20,
         lua=[('bit.band(IEex_ReadDword(%s + 0x740), 0x2000)' % cre(1), '0')]),
    dict(fn='MEITMUSE', what='which item is used', on=0, source=0,
         save=TEMPLE, call=do(0, 'UseItem("USNONE",Myself)'), wait=20,
         lua=[('tostring(ex_item_use_resource[%s])' % who(0), '00AMULSL')]),
    dict(fn='MEEXPERT', what='expertise counts at once', on=2, source=2,
         before=['IEex_WriteDword(%s + 0x4C54, 3)' % cre(2)],
         call=do(2, 'MoveToPoint([330.330])'), wait=20,
         after=['IEex_WriteDword(%s + 0x4C54, 0)' % cre(2)]),
    dict(fn='MELRNALL', what='every spell of a school', on=5, source=5,
         before=['IEex_WriteDword(%s + 0x80C, 0x40)' % cre(5)],
         effect={'parameter1': 9, 'savingthrow': 0x50000, 'special': -1},
         wait=30,
         expect={'m_spells.m_spellsByClass[6].m_nHighestLevel': '=9'}),
    dict(fn='MECHAOCA', what='a random spell', on=1, source=1,
         before=['(function() for i = 1, 9 do ex_chaos_cast_self[i] = '
                 '{"SPPR101"} end end)()'],
         effect={'parameter1': 5, 'parameter2': 8, 'casterlvl': 0xB09},
         wait=60, effects=[{'m_effectID': 142, 'm_sourceRes': 'SPPR101'}]),
    dict(fn='MEBATSNG', what='the last song for all', on=1, source=1,
         # With a level of bard, which nobody has.
         before=['IEex_WriteByte(%s + 0x3D42, 1)' % cre(1),
                 'IEex_WriteByte(%s + 0x628, 5)' % cre(1),
                 give(1, opcode=0)],
         wait=20, effects=[{'on': n, 'm_effectID': 22, 'm_sourceRes': 'SPIN145'}
                           for n in (0, 1, 5)]),
    dict(fn='MEFINDTR', what='finds what is near', on=1, source=1,
         save=TEMPLE, run='find', effect={'special': 3000}, wait=30,
         pauses=True, # the game's own auto-pause for a trap
         objects_are=[({'class': 'CGameTrigger', 'm_trapDetected': 0},
                       {'m_trapDetected': 1})]),
    # Five attacks a round are the most the engine knows. A monk of level 15
    # has three more, each with 3 less to hit than the one before.
    dict(fn='IEex_ExtraAttacks', what='the eight blows of a monk', on=1,
         source=2, save=TEMPLE, run='blows',
         before=['(function() MOST, BEST, WORST = 0, -99, 99 local old = '
                 'IEex_ExtraAttacks IEex_ExtraAttacks = function(c) local r = '
                 'old(c) local m = ex_record_attacks_made[%s] if c == %s and m '
                 'then MOST = math.max(MOST, m[1]) if m[1] > 0 then '
                 'BEST = math.max(BEST, IEex_ReadSignedWord(c + 0x938, 0)) WORST = '
                 'math.min(WORST, IEex_ReadSignedWord(c + 0x938, 0)) end end '
                 'return r end end)()' % (who(2), cre(2))],
         call=do(2, 'AttackReevaluate(Player6,300)'), wait=260,
         lua=[('MOST', '8'),
              ('BEST - WORST', '9')]),
    dict(fn='MEPANIC', what='a frightened one runs from the enemy', on=3,
         source=3, save=TEMPLE, run='quarrel',
         before=[SIDES % (cre(5), 255)],
         # The party is safe from fear, so the state is written.
         call='(function() IEex_WriteDword(%s + 0x920, 4) %s end)()'
         % (cre(3), do(3, 'RandomWalk()')), wait=6,
         expect={'m_curAction.m_actionID': '=184'}),
    # The attack that works out its own target: Veira hit her own party.
    dict(fn='MEGHOSTW', what='attacks the enemy, not who is nearest', on=3,
         source=3, save=TEMPLE, run='quarrel',
         before=[give(3, opcode=288, parameter2=182, duration=9),
                 give(3, opcode=500, resource='MEGHOSTW', parameter1=50,
                      parameter2=1, duration=9),
                 SIDES % (cre(5), 255)],
         call=do(3, 'AttackReevaluate(NearestEnemyOf(Myself),300)'),
         wait=8,
         lua=[('tostring(IEex_ReadDword(%s + 0x4BE) == %s)' % (cre(3), who(5)),
               'true')],
         after=[SIDES % (cre(5), 2)] + clear(3)),
    dict(fn='MESWTARG', what='turns to a more pressing enemy', on=5, source=5,
         save=TEMPLE, run='quarrel',
         # (Not once the one attacked has turned to him already.)
         before=[give(0, opcode=288, parameter2=219, duration=60,
                      parent_resource='IWD2RSCR')],
         settle=10, call='(function() %s %s end)()' % (
             SIDES % (cre(5), 255), do(5, 'Attack(Player1)')), wait=3,
         lua=[('IEex_ReadDword(%s + 0x4BE)' % cre(5), '7340144')],
         after=[SIDES % (cre(5), 2)] + clear(0)),
    dict(fn='MEINTERI', what='picks a lock on the way', on=4, source=4,
         save=TEMPLE, run='lock',
         before=['IEex_WriteDword(%s + 0x88E, 1)' % PILE,
                 'IEex_WriteWord(%s + 0x88C, 5)' % PILE,
                 do(4, 'JumpToPoint([2813.2120])')], settle=20,
         call=do(4, 'PickLock("TreasurePile3")'), wait=200,
         lua=[('IEex_ReadDword(%s + 0x88E)' % PILE, '16777216')]),
    dict(fn='MESOULB2', what='the gem in use is known', on=1, source=1,
         save=TEMPLE, run='gem',
         # A click on the first quick item, which is a gem here.
         before=['IEex_WriteLString(IEex_ReadDword(%s + 0x4B14) + 0xC, '
                 '"USGEM28S", 8)' % cre(1),
                 'IEex_WriteDword(IEex_ReadDword(%s + 0x4B14) + 0x1A, 77)'
                 % cre(1),
                 '(function() local old = MESOULB2 MESOULB2 = function(a, c) '
                 'IEex_SetActionInt1(a, 15) return old(a, c) end end)()'],
         call=do(1, 'UseItem("USNONE",Myself)'), wait=20,
         effects=[{'m_effectID': 0, 'm_effectAmount2': 77,
                   'm_sourceRes': 'USSOULID'}]),
    # (Its later lines, the race, ask for a variable that is not there.)
    dict(fn='MEDLGTOK', what='he is spoken to as a boy', on=1, source=1,
         run='talk',
         before=['(function() TOLD = {} local old = IEex_SetToken '
                 'IEex_SetToken = function(k, v) TOLD[k] = v return old(k, v) '
                 'end end)()'],
         call=do(1, 'Dialogue(Player1)'), wait=20,
         lua=[('tostring(TOLD["PRO_BOYGIRL"] == IEex_FetchString(IEex_ReadByte('
               '%s + 0x34, 0) == 1 and ex_token_male["PRO_BOYGIRL"] or '
               'ex_token_female["PRO_BOYGIRL"]))' % cre(0), 'true')]),
    dict(fn='MEMAGOCR', what='a courteous buyer has more charm', on=5,
         source=5, save=TEMPLE, run='shop', pauses=True,
         call=do(5, 'StartStore("00BASHS1",Player1)'), wait=20, lua=[('bit.band(IEex_ReadWord(%s + 0x9FA, 0), 4)' % cre(0),
                        '4')]),
    dict(fn='MESETTRP', what='a trap is laid', on=0, source=0, save=TEMPLE,
         run='trap', before=['(function() local t = %s IEex_WriteLString(t + '
                             '0x5EE, "USCUSTOMTRAP1", 32) end)()' % TRIGGER],
         effect={'parameter1': int.from_bytes(b'USIN', 'little'),
                 'parameter2': int.from_bytes(b'192D', 'little'),
                 'special': 0x960028, 'savingthrow': 0x10000,
                 'casterlvl': 0x909, 'target_x': 3016, 'target_y': 1400},
         wait=20, lua=[('bit.band(IEex_ReadDword(%s + 0x5D6), 0x100)'
                        % TRIGGER, '0'),
                       ('IEex_ReadLString(%s + 0x5C6, 8)' % TRIGGER,
                        'USIN192D'),
                       # Its first two corners, across the way to it.
                       ('(function() local v = IEex_ReadDword(%s + 0x5DE) '
                        'return IEex_ReadDword(v) .. " " .. IEex_ReadDword('
                        'v + 4) .. " " .. IEex_ReadDword(v + 8) .. " " .. '
                        'IEex_ReadDword(v + 12) end)()' % TRIGGER,
                        '2866 1400 3166 1400')]),
    dict(fn='METRPCAS', what='and catches somebody', on=1, source=0,
         save=TEMPLE, run='trap', effect={
             'parameter1': int.from_bytes(b'SPPR', 'little'),
             'parameter2': int.from_bytes(b'101\0', 'little'),
             'source_id': '=IEex_GetActorIDShare(%s)' % TRIGGER}, wait=20,
         effects=[{'m_effectID': 142, 'm_sourceRes': 'SPPR101',
                   'm_casterLevel': 0x909}]),
    lasting('MEREVGRV', 'USWI863', 'GRVGLB', 'a globe turns gravity over'),
    dict(fn='METORNAT', what='and it draws somebody in', on=5, source=0,
         save=TEMPLE, run='drawn', wait=6,
         effect=dict(resource='METORNAT', parameter1=0, parameter2=0,
                     duration=0, timing=0, target_x=2900, target_y=1500),
         lua=[('(function() local x, y = IEex_GetActorLocation(%s) return '
               'IEex_GetDistance(x, y, 2900, 1500) < 60 end)()' % who(5),
               'true')]),
    # It wanders, so near is enough.
    lasting('METORNAD', 'USPR956', 'TORNAD', 'a tornado', lua=[(
        '(function() local s = %s return IEex_GetDistance(2850, 1500, '
        'IEex_ReadDword(s + 6), IEex_ReadDword(s + 10)) < 150 end)()'
        % object_of(0x30, 0x6E, 'AR6103TORNAD'), 'true')]),
    lasting('MEPRISWL', 'USWI867', 'PRISW7', 'the seven walls of a prism',
            wait=340,
            # The save comes from an older release, which had none of these.
            before=['(function() local a = IEex_ReadDword(%s + 0x12) for i = 1'
                    ', 7 do local v = ex_global_statics["PRISW" .. i] '
                    'IEex_CreateStatic(a, {["name"] = "AR6103PRISW" .. i, '
                    '["locX"] = 0, ["locY"] = 0, ["locZ"] = v["locZ"], '
                    '["animationResRef"] = v["animationResRef"], '
                    '["appearanceFlags"] = v["appearanceFlags"]}) end end)()'
                    % cre(0)]),
    dict(fn='MEONREST', what='takes the rest marks off', on=0, source=0,
         run='rest', before=[give(0, opcode=288, parameter2=197, timing=1,
                                  parent_resource='IWD2RRST')],
         call='(function() %s %s end)()' % (RESTED % 'IEex_WriteDword(e + '
                                            '0x60, 5)', do(0, 'Rest()')),
         wait=60, lua=[('(function() local v %s return v end)()'
                        % (RESTED % 'v = IEex_ReadDword(e + 0x60)'), '0')]),
    dict(fn='MEIMBUEL', what='more arrows for a better archer', on=3,
         source=3, save=TEMPLE, run='archer', wait=30,
         call=give(3, opcode=402, resource='FE_113_1', timing=1),
         lua=[('(function() for i, s in ipairs(IEex_FetchSpellInfo(%s, {9})'
               '[9][1]) do if s["resref"] == "USIMBUE" then return '
               's["castableCount"] end end end)()' % who(3), '10')]),
]

# --- the Lua in scripts and dialogs ---


def holds(actor, condition):
    """Whether a condition, in a dialog's words, holds for an object."""
    return '@holds %s ;; %s' % (actor, condition)


def does(actor, actions):
    """An object does what a dialog's reply makes it do."""
    return '@does %s ;; %s' % (actor, actions)


def asks(actor, line):
    return holds(actor, 'IEex_LuaTrigger("return %s")' % line)


def asks_not(actor, line):
    return holds(actor, '!IEex_LuaTrigger("return %s")' % line)


def told(token):
    return 'tostring(TOLD["%s"])' % token


KNOWN = 'IEex_WriteDword(%s + 0x72C, IEex_ReadDword(%s + 0x700))'
TOKENS = ('(function() TOLD = {} local old = IEex_SetToken IEex_SetToken = '
          'function(k, v) TOLD[k] = v return old(k, v) end end)()')
ITEM = 'IEex_ReadDword(%s + 0x4B14)'  # the first quick item
WAND = '(function() local w = %s IEex_WriteLString(w + 0xC, "00WAND02", 8) ' \
    'IEex_WriteWord(w + 0x18, 3) end)()'
SPELLS = ('(function() local n = 0 for l, v in ipairs(IEex_FetchSpellInfo(%s, '
          '{%d})[%d]) do for i, s in ipairs(v[3]) do if s["resref"] == "%s" '
          'then n = n + s["castableCount"] end end end return n end)()')
ID = 'IEex_GetActorIDShare(%s)'
AREA = "IEex_MatchAOE(3,200,{%s['spell'] = '%s'})"
LINES = [
    # What the parts of a reply do, in their order.
    dict(fn='IEex_Lua', what='comes in its turn, the speaker is the actor',
         on=0, source=0, before=['(function() SAID = "" end)()'], wait=40,
         call=does(who(0), 'IEex_Lua("SAID = SAID .. IEex_ReadByte('
                   'IEex_GetActorShare(IEex_Lua_ActorID) + 0x33, 0)") '
                   'ChangeSpecifics(Myself,5) IEex_Lua("SAID = SAID .. '
                   "','"' .. IEex_ReadByte(IEex_GetActorShare(IEex_Lua_ActorID)'
                   ' + 0x33, 0)") ChangeSpecifics(Myself,0)'),
         lua=[('SAID', '0,5')]),
    dict(fn='IEex_Lua', what='a line that fails does not stop the others',
         on=0, source=0, before=['(function() SAID = 0 end)()'], wait=40,
         call=does(who(0), 'IEex_Lua("NoSuchFunction()") IEex_Lua("SAID = = 1")'
                   ' IEex_Lua("NoSuchFunction()") IEex_Lua("SAID = SAID + 1")'),
         lua=[('SAID', '1')],
         fails=['script line: NoSuchFunction()', 'script line: SAID = = 1']),
    dict(fn='IEex_LuaTrigger', what='a question that fails is answered no',
         on=0, source=0, call='nil', lua=[
             (holds(who(0), 'IEex_LuaTrigger("return NoSuchQuestion()")'),
              'false'),
             (holds(who(0), '!IEex_LuaTrigger("return NoSuchQuestion()")'),
              'true'),
             (asks(who(0), "IEex_MatchAOE(2,100,{['stat'] = {{14,20,2}}, "
                   "['opcode'] = 12, ['spell'] = 'SPPR503'}})"), 'false')],
         fails=['script line: return NoSuchQuestion()',
                "script line: return IEex_MatchAOE(2,100,{['stat'] = "
                "{{14,20,2}}, ['opcode'] = 12, ['spell'] = 'SPPR503'}})"]),
    # The questions.
    dict(fn='IEex_IsPartyAIOn', what='follows the button', on=0, source=0,
         call='nil', lua=[
             ('IEex_WriteDword(IEex_GetGameData() + 0x4A8E, 1)', 'nil'),
             (asks(who(0), 'IEex_IsPartyAIOn()'), 'true'),
             ('IEex_WriteDword(IEex_GetGameData() + 0x4A8E, 0)', 'nil'),
             (asks_not(who(0), 'IEex_IsPartyAIOn()'), 'true')],
         after=['IEex_WriteDword(IEex_GetGameData() + 0x4A8E, 1)']),
    dict(fn='IEex_HasMeleeWeaponEquipped', what='a sword or a dart', on=0,
         source=0, save=TEMPLE, call='nil', lua=[
             (asks(who(0), 'IEex_HasMeleeWeaponEquipped(Myself)'), 'true'),
             (asks(who(5), 'IEex_HasMeleeWeaponEquipped(Myself)'), 'false')]),
    dict(fn='IEex_AllPartyMembersCanBanter', what='all here and awake', on=0,
         source=0, call='nil', lua=[
             (asks(who(0), 'IEex_AllPartyMembersCanBanter()'), 'true'),
             ('IEex_WriteDword(%s + 0x5BC, 1)' % cre(2), 'nil'),
             (asks_not(who(0), 'IEex_AllPartyMembersCanBanter()'), 'true')],
         after=['IEex_WriteDword(%s + 0x5BC, 0)' % cre(2)]),
    dict(fn='IEex_IfValidForPartyDialogue', what='a companion by name', on=0,
         source=0, before=['IEex_WriteLString(%s + 0x554, "USSERS", 32)'
                           % cre(3)],
         call='nil', lua=[
             (asks(who(0), 'IEex_IfValidForPartyDialogue(USSERS)'), 'true'),
             (asks(who(3), 'IEex_IfValidForPartyDialogue()'), 'true'),
             (asks(who(0), "IEex_IfValidForPartyDialogue('USPAIR')"),
              'false')]),
    dict(fn='IEex_CheckIsPartyMember', what='the marked one is ours', on=0,
         source=0, call='nil', lua=[
             ('IEex_WriteDword(%s + 0x34C, %s)' % (cre(0), who(2)), 'nil'),
             (asks(who(0), 'IEex_CheckIsPartyMember(LastMarkedObject)'),
              'true'),
             ('IEex_WriteDword(%s + 0x34C, -1)' % cre(0), 'nil'),
             (asks_not(who(0), 'IEex_CheckIsPartyMember(LastMarkedObject)'),
              'true')]),
    dict(fn='IEex_CheckHeightBelow', what='how high he flies', on=0, source=0,
         call='nil', lua=[
             (asks(who(0), 'IEex_CheckHeightBelow(1)'), 'true'),
             (asks(who(0), 'IEex_CheckHeightBelow(-20)'), 'false')]),
    dict(fn='IEex_StealthTimerExpired', what='he may hide again', on=0,
         source=0, call='nil', lua=[
             ('IEex_WriteByte(%s + 0x727A, 5)' % cre(0), 'nil'),
             (asks(who(0), 'IEex_StealthTimerExpired()'), 'false'),
             ('IEex_WriteByte(%s + 0x727A, 0)' % cre(0), 'nil'),
             (asks_not(who(0), 'IEex_StealthTimerExpired()'), 'false')]),
    dict(fn='IEex_MatchAOE', what='three enemies in the circle', on=5,
         source=5, save=TEMPLE, call='nil',
         lua=[(SIDES % (cre(5), 255), 'nil')] + [(asks(who(5), AREA % (keys, spell)), 'true') for keys, spell in (
             ('', 'SPPR714'),
             ("['pconly'] = true, ", 'USIW868'),
             ("['pconly'] = true, ['opcode'] = 109, ", 'SPWI508'),
             ("['pconly'] = false, ['stat'] = {{14,120,2}}, ['opcode'] = 12, ",
              'SPWI304'))] + [
                  (asks(who(5), AREA % ("['stat'] = {{14,0,2}}, ", 'SPWI304')),
                   'false'),
                  (asks(who(5), "IEex_MatchAOE(3,1,{['spell'] = 'SPWI304'})"),
                   'false')],
         after=[SIDES % (cre(5), 2)]),
    dict(fn='IEex_WasJustDisarmed', what='a chest, once', on=4, source=4,
         save=TEMPLE, settle=20,
         before=['IEex_WriteDword(%s + 0x88E, 0)' % PILE,
                 'IEex_WriteWord(%s + 0x894, 5)' % PILE,
                 'IEex_WriteByte(%s + 0x896, 1)' % PILE,
                 do(4, 'JumpToPoint([2813.2120])')],
         call=do(4, 'RemoveTraps("TreasurePile3")'), wait=200,
         lua=[(asks(ID % PILE, 'IEex_IsDisarmed()'), 'true'),
              (asks(ID % PILE, 'IEex_WasJustDisarmed()'), 'true'),
              (asks_not(ID % PILE, 'IEex_WasJustDisarmed()'), 'true')]),
    dict(fn='IEex_WasJustDisarmed', what='a trap on the floor, once', on=4,
         source=4, save=TEMPLE, call='nil', lua=[
             ('IEex_WriteByte(%s + 0x612, 1)' % TRIGGER, 'nil'),
             (asks(ID % TRIGGER, 'IEex_IsDisarmed()'), 'false'),
             ('IEex_WriteByte(%s + 0x612, 0)' % TRIGGER, 'nil'),
             (asks_not(ID % TRIGGER, 'IEex_IsDisarmed()'), 'false'),
             ('(function() local t = %s IEex_WriteDword(t + 0x5D6, bit.bor('
              'IEex_ReadDword(t + 0x5D6), 0x2000000)) end)()' % TRIGGER, 'nil'),
             (asks(ID % TRIGGER, 'IEex_WasJustDisarmed()'), 'true'),
             (asks_not(ID % TRIGGER, 'IEex_WasJustDisarmed()'), 'true')]),
    dict(fn='IEex_WasJustUnlocked', what='a chest, once', on=4, source=4,
         save=TEMPLE, call='nil', lua=[
             ('IEex_WriteDword(%s + 0x88E, 0x1000000)' % PILE, 'nil'),
             (asks(ID % PILE, 'IEex_WasJustUnlocked()'), 'true'),
             (asks_not(ID % PILE, 'IEex_WasJustUnlocked()'), 'true')]),
    dict(fn='IEex_IsCustomTrapDurationExpired', what='a laid trap is over',
         on=0, source=0, save=TEMPLE, call='nil', lua=[
             (asks(ID % TRIGGER, 'IEex_IsCustomTrapDurationExpired()'),
              'false'),
             ('IEex_WriteDword(%s + 0x5B6, 0x40000)' % TRIGGER, 'nil'),
             ('IEex_WriteDword(%s + 0x5CE, 1)' % TRIGGER, 'nil'),
             (asks_not(ID % TRIGGER, 'IEex_IsCustomTrapDurationExpired()'),
              'false')]),
    dict(fn='IEex_HasDroppableItems', what='something to take', on=0, source=0,
         call='nil', lua=[
             ('IEex_WriteDword(%s + 0x298, %s)' % (cre(0), who(1)), 'nil'),
             (asks(who(0), 'IEex_HasDroppableItems(LastTalkedToBy)'), 'true'),
             ('IEex_WriteDword(%s + 0x298, -1)' % cre(0), 'nil'),
             (asks_not(who(0), 'IEex_HasDroppableItems(LastTalkedToBy)'),
              'true')]),
    dict(fn='IEex_KnowsSpell', what="the summoner's book", on=0, source=0,
         save=TEMPLE, before=[KNOWN % (cre(0), cre(5))], call='nil', lua=[
             (asks(who(0), 'IEex_KnowsSpell(LastSummonerOf(Myself), 6963)'),
              'false'),
             (asks(who(0), 'IEex_KnowsSpell(LastSummonerOf(Myself), 2112)'),
              'true')]),
    # The orders.
    dict(fn='IEex_InitializePartyMember', what='each member once, by the '
         "game's script", on=2, source=2, before=[
             'IEex_WriteDword(%s + 0x740, bit.band(IEex_ReadDword(%s + 0x740), '
             '-3))' % (cre(2), cre(2))] + clear(2, 'USRACEAB', 'USAPRBON'),
         call='nil', settle=0, wait=60, lua=[
             ('bit.band(IEex_ReadDword(%s + 0x740), 2)' % cre(2), '2'),
             ] + [(asks(who(0), 'IEex_IsPartyMemberInitialized(%d)' % i),
                   'true') for i in range(6)]),
    dict(fn='IEex_ReplaceItemInSlot', what='another weapon in the hand', on=1,
         source=1, save=TEMPLE, call=does(who(1), 'IEex_Lua("'
         "IEex_ReplaceItemInSlot(Myself,15,'00FLAL99',4,-1,-1,0x1,0x8)\")"),
         before=['IEex_WriteDword(%s + 0x20, 8)' % (ITEM % cre(1))],
         lua=[('IEex_ReadLString(%s + 0xC, 8) .. IEex_ReadWord(%s + 0x18, 0) ..'
               ' IEex_ReadDword(%s + 0x20)' % ((ITEM % cre(1),) * 3),
               '00FLAL9941')]),
    dict(fn='IEex_RemoveMemorizedSpellRES', what='a spell less', on=4,
         source=4, save=TEMPLE, before=['(function() HAD = %s end)()' % (
             SPELLS % (who(4), 2, 2, 'SPPR101'))],
         call=does(who(4), 'IEex_Lua("IEex_RemoveMemorizedSpellRES('
                   "'SPPR101',Myself,2)\")"),
         lua=[('HAD - %s' % (SPELLS % (who(4), 2, 2, 'SPPR101')), '1')]),
    dict(fn='IEex_SetBanter', what='two companions have something to say',
         on=0, source=0, before=[
             'IEex_WriteLString(%s + 0x56DC, "USPAIRJ", 8)' % cre(1),
             'IEex_WriteLString(%s + 0x56DC, "USVUNAJ", 8)' % cre(2),
             '(function() ex_timed_banter_list = {{["dlgs"] = {"USPAIRJ", '
             '"USVUNAJ"}, ["id"] = 12, ["globals"] = {{"CHAPTER", "<", 90}}}} '
             'end)()'],
         call=does(who(0), 'IEex_Lua("IEex_SetBanter()")'),
         lua=[('IEex_GetGlobal("BANTERUSPAIRJ")', '12')]),
    dict(fn='IEex_RemoveTrapOutline', what='the outline goes', on=0, source=0,
         save=TEMPLE, before=['IEex_WriteWord(%s + 0x626, 700)' % TRIGGER,
                              'IEex_WriteDword(%s + 0x5D6, 0)' % TRIGGER],
         call=does(ID % TRIGGER, 'IEex_Lua("IEex_RemoveTrapOutline()")'),
         lua=[('bit.band(IEex_ReadDword(%s + 0x5D6), 0x100) .. IEex_ReadWord('
               '%s + 0x626, 0)' % (TRIGGER, TRIGGER), '2560')]),
    dict(fn='IEex_CastStoredTrapSpell', what='a laid trap goes off', on=0,
         source=0, save=TEMPLE, before=[
             'IEex_WriteDword(%s + 0x5B6, 0)' % TRIGGER,
             'IEex_WriteLString(%s + 0x5C6, "SPWI112", 8)' % TRIGGER,
             'IEex_WriteDword(%s + 0x5D6, 0)' % TRIGGER,
             'IEex_WriteDword(%s + 0x220, %s)' % (TRIGGER, who(0))],
         call=does(ID % TRIGGER, 'IEex_Lua("IEex_CastStoredTrapSpell()")'),
         wait=60, shots=[{}],
         lua=[('bit.band(IEex_ReadDword(%s + 0x5D6), 0x100)' % TRIGGER,
               '256')]),
    dict(fn='IEex_CheckInventoryItems', what="the names of the summoner's "
         'things', on=1, source=1, save=TEMPLE,
         before=[TOKENS, KNOWN % (cre(0), cre(1))],
         call=does(who(0), 'IEex_Lua("IEex_CheckInventoryItems(LastSummonerOf('
                   'Myself))")'), lua=[
             ('tostring(#%s > 3)' % told('EXINVSLOT15'), 'true')]),
    dict(fn='IEex_SetKillCountToken', what='how many he killed', on=1,
         source=1, before=[TOKENS, 'IEex_WriteDword(%s + 0x4BD6, 47)' % cre(1)],
         call=does(who(1), 'IEex_Lua("IEex_SetKillCountToken(Myself)")'),
         lua=[(told('EXKILLCOUNT'), '47')]),
    dict(fn='IEex_RechargeItemInSlot', what='the wand of the summoner is full',
         on=1, source=1, save=TEMPLE,
         before=[KNOWN % (cre(0), cre(1)), WAND % (ITEM % cre(1))], lua=[
             ('IEex_ReadWord(%s + 0x18, 0)' % (ITEM % cre(1)), '50'),
             (asks(who(0), 'IEex_HasChargeItemInSlot(LastSummonerOf(Myself), '
                   '15)'), 'false'),
             (WAND % (ITEM % cre(1)), 'nil'),
             (asks_not(who(0), 'IEex_HasChargeItemInSlot(LastSummonerOf('
                       'Myself), 15)'), 'false')],
         call=does(who(0), 'IEex_Lua("IEex_RechargeItemInSlot(LastSummonerOf('
                   'Myself), 15, 100)")')),
    dict(fn='IEex_ReleaseSoulFromInventory', what='the soul in the gem is '
         'free', on=1, source=1, before=[
             KNOWN % (cre(0), cre(1)),
             'IEex_WriteDword(%s + 0x740, bit.bor(IEex_ReadDword(%s + 0x740), '
             '0x30000000))' % (cre(3), cre(3)),
             give(1, opcode=0, timing=1, parent_resource='USSOULID',
                  parameter3='=IEex_ReadDword(%s + 0x700)' % cre(3))],
         call=does(who(0), 'IEex_Lua("IEex_ReleaseSoulFromInventory('
                   'LastSummonerOf(Myself))")'),
         lua=[('bit.band(IEex_ReadDword(%s + 0x740), 0x30000000)' % cre(3),
               '0')]),
    dict(fn='IEex_HaveSummonerCast', what='a wish comes true: a spell', on=5,
         source=5, save=TEMPLE, run='wish',
         before=[KNOWN % (cre(0), cre(5))], wait=60,
         call=does(who(0), 'IEex_Lua("IEex_HaveSummonerCast(2112)")'),
         shots=[{}]),
    dict(fn='IEex_HaveSummonerCast', what='a wish comes true: strength', on=5,
         source=5, before=[KNOWN % (cre(0), cre(5))], wait=40,
         call=does(who(0), 'IEex_Lua("IEex_HaveSummonerCast(USWSHSTR,true)")'),
         expect={'m_baseStats.m_STRBase': 1}),
    dict(fn='IEex_TransferInventoryAR5202', what='gives everything away', on=1,
         source=1, run='robbed', wait=300, before=[
             do(0, 'CreateCreature("USMOROT1","USMOROT1",[2400.960],0)'),
             'IEex_WriteDword(%s + 0x298, %s)' % (cre(0), who(1))],
         call=does(who(0), 'IEex_Lua("IEex_TransferInventoryAR5202('
                   'LastTalkedToBy)") SetGlobal("IWD2R_GIVEN","GLOBAL",1)'),
         lua=[('IEex_GetGlobal("IWD2R_GIVEN")', '1'),
              ('IEex_WriteDword(%s + 0x298, %s)' % (cre(0), who(1)), 'nil'),
              (asks(who(0), 'IEex_HasDroppableItems(LastTalkedToBy)'),
               'false')]),
]

# --- the keys that record spells ---

NOTES = ('(function() local n = {} IEex_IterateActorEffects(%s, function(e) if '
         'IEex_ReadLString(e + 0x94, 8) == "EXBUFFRC" and '
         'IEex_ReadDword(e + 0x114) == 0 then n[#n + 1] = '
         'IEex_ReadLString(e + 0x30, 8) .. " " .. IEex_ReadDword(e + 0x60) '
         '.. " " .. IEex_ReadDword(e + 0x64) end end) return '
         'table.concat(n, ",") end)()')
LEARN = 'IEex_AlterSpellInfo(%s, 7, 2, "SPWI223", 3, 3)'
KEYS = [
    # The save is IWD2EE's and has a recording of its player's.
    dict(fn='IEex_EraseRecording', what='forgets what IWD2EE recorded', on=5,
         source=5, call='IEex_EraseRecording()', wait=40,
         before=['(function() HAD = %s end)()' % NOTES % who(5)],
         lua=[('HAD:sub(1, 12)', 'SPWI102 3 0,'), (NOTES % who(5), '')]),
    dict(fn='IEex_ToggleBuffRecording', what='records a spell and its target',
         on=5, source=5, wait=250,
         before=[LEARN % who(5), 'IEex_ToggleBuffRecording()'],
         call=does(who(5), 'SpellRES("SPWI223",Player1)'),
         lua=[('IEex_GetGlobal("EX_Recording_Buffs")', '1'),
              (NOTES % who(5), 'SPWI223 0 0')],
         after=['IEex_ToggleBuffRecording()']),
    dict(fn='IEex_CastRecordedBuffs', what='casts what was recorded', on=5,
         source=5, wait=250, before=[
             LEARN % who(5), '(function() HAD = %s end)()'
             % (SPELLS % (who(5), 7, 7, 'SPWI223'))],
         call='IEex_CastRecordedBuffs()',
         lua=[('HAD - %s' % (SPELLS % (who(5), 7, 7, 'SPWI223')), '1'),
              ('IEex_GetGlobal("EX_Recording_Buffs")', '0')]),
]

# --- the last rules of the list: single spells, arrows and stones, teleports ---


def set_quick(n, spell, count):
    """An ability in party member n's first quick slot for abilities, used up
    for the moment."""
    at = cre(n) + ' + 0x38DC'
    return both('IEex_WriteLString(%s + 0x20, "%s", 8)' % (at, spell),
                'IEex_WriteWord(%s + 0x18, %d)' % (at, count),
                'IEex_WriteByte(%s + 0x3A, 1)' % at)


def bytes_of(n):
    """A word written over the special cases of the kind of target."""
    return {'m_targetType.m_SpecialCase[2]': n & 0xFF,
            'm_targetType.m_SpecialCase[3]': n >> 8}


AT_POINT = 0x7443A4  # DecodeProjectile's return address there


def shoots(n, target):
    return do(n, 'AttackReevaluate(Player%d,300)' % target)


def mutates(n, name, **e):
    """An effect that names a rule for the projectiles of its creature."""
    return give(n, **dict({'opcode': 288, 'parameter2': 251, 'duration': 90,
                           'resource': name, 'parent_resource': 'IWD2RSCR'},
                          **e))


def sure(n):
    """Every shot of party member n hits, and none kills the leader."""
    return [give(n, opcode=54, parameter1=60, duration=60,
                 parent_resource='IWD2RSCR'),
            give(0, opcode=101, parameter2=12, duration=60,
                 parent_resource='IWD2RSCR')]


# The cleric's sling and its first bullets, not the staff.
SLING = ['IEex_WriteByte(%s + 0x4BA4, 11)' % cre(4),
         'IEex_WriteByte(%s + 0x4BA6, 0)' % cre(4)]


def forced_point(**e):
    """The epic spell of the wizard, which has a casting time of ten."""
    return from_other(1, who(5), **dict({
        'opcode': 148, 'resource': 'USES025', 'timing': 1, 'parameter1': 10,
        'target_x': 2800, 'target_y': 1500}, **e))


OPENING = ('IEex_IterateActorEffects(%s, function(e) if IEex_ReadLString(e + '
           '0x30, 8) == "MEAPRBON" then IEex_WriteDword(e + 0x60, 0) end end)'
           % who(1))
# IWD2EE has these two switched off in every install, and has no words for
# them: the lines of its own that switch them on are run again.
TWO_WORDS = (
    '(function() local f = io.open(debug.getinfo(MEGENTOK).source:sub(2)) '
    'local s = f:read("*a") f:close() ex_enable_dynamic_gender_tokens = true '
    'ex_dynamic_gender_tokens = {["XPPENALTY"] = {71, 72}} loadstring(s:match('
    '"\\nif ex_enable_dynamic_gender_tokens then.-\\nend\\n"))() end)()')
WORD = 'IEex_FetchString(39418)'  # "Multiclassing Penalty: <XPPENALTY>"
MAN, WOMAN = ('Multiclassing Penalty: ' + s for s in (
    'Beetle', 'Goblin Archer Marshal'))

LAST = [
    dict(fn='USWI252', what='a missile that looks before it strikes', on=5,
         source=5, call=do(5, 'SpellNoDecRES("USWI252",Player2)'), wait=110,
         # Its class has two halves of one flag there; one half is enough.
         shots=[{'return': SPELL, 'asked': 205, 'm_bPreScan': 314 << 16}]),
    dict(fn='USWI706', what='a cone twice as wide', on=5, source=5,
         call=do(5, 'SpellNoDecRES("SPWI706",Player2)'), wait=200,
         shots=[{'return': SPELL, 'asked': 272, 'm_nWidth': 350,
                 'm_nLength': 400}]),
    dict(fn='USWI706', what='but no other cone', on=5, source=5,
         call=do(5, 'SpellNoDecRES("SPWI103",Player2)'), wait=200,
         shots=[{'return': SPELL, 'asked': 22, 'm_nWidth': 200}]),
    dict(fn='USWI858', what='a fireball of fireballs', on=5, source=5,
         call=do(5, 'SpellNoDecRES("USWI858",Player2)'), wait=200,
         shots=[{'return': SPELL, 'asked': 38, 'm_nSecondaryType': 37},
                {'return': 0x5702EB, 'asked': 38, 'm_nSecondaryType': 78}]),
    dict(fn='USES025', what='its radius goes into the kind of target', on=5,
         source=5, call=do(5, 'SpellPointNoDecRES("USES025",[2800.1500])'),
         wait=300, shots=[dict({'return': AT_POINT, 'asked': 92,
                                'm_nRadius': 200}, **bytes_of(400))]),
    dict(fn='USDLVMOD', what='a spell that no level stops', on=5, source=5,
         call=do(5, 'SpellNoDecRES("SPWI302",Player2)'), wait=150,
         shots=[{'return': SPELL, 'effect': {'m_spellLevel': 0}}]),
    dict(fn='METIMESL', what='missiles fly slowly in slow time', on=5,
         source=5, before=[both('ex_time_slow_speed_divisor = 3'),
                           SLOWED],
         call=do(5, 'SpellNoDecRES("SPWI112",Player2)'), wait=200,
         shots=[{'return': SPELL, 'm_speed': 7}],
         after=['IEex_SetGlobalEffectFlags(2, 0)',
                both('ex_time_slow_speed_divisor = 0x7FFFFFFF')]),
    dict(fn='METIMESL', what='and as ever with time stopped for them', on=5,
         source=5, before=['IEex_SetGlobalEffectFlags(2, 0)'],
         call=do(5, 'SpellNoDecRES("SPWI112",Player2)'), wait=200,
         shots=[{'return': SPELL, 'm_speed': 20}]),
    dict(fn='MEBOULSH', what='a ring adds a magic missile', on=5, source=5,
         # The wizard wears it (00RING67). SPWI112 has five at her level.
         call=do(5, 'SpellNoDecRES("SPWI112",Player2)'), wait=200,
         shots=[{'return': SPELL, 'asked': 72,
                 'm_projectileType': 72}]),
    # --- arrows, bullets and darts; everyone hits everybody ---
    # MEBOULSH comes first: the bow holds the next arrow ready, and the rule
    # stumbles over one that was made before the rule was there.
    dict(fn='MEBOULSH', what='arrows burn', on=3, source=3, run='arrows',
         before=sure(3) + [mutates(3, 'MEBOULSH', special=13 + (10 << 16),
                                   savingthrow=0x180000)],
         call=shoots(3, 1), wait=150, shots=[
             {'asked': 2, 'm_projectileType': 3, 'effect': {
                 'm_effectID': 12, 'm_effectAmount': lambda v: v < 100}},
             {'asked': 2, 'm_projectileType': 1, 'n': 0}],
         after=[do(3, 'NoAction()')] + clear(3)),
    dict(fn='MEBOULSH', what='until the last of them', on=3, source=3,
         run='arrows', before=sure(3) + [
             mutates(3, 'MEBOULSH', special=13 + (2 << 16),
                     savingthrow=0x180000)],
         call=shoots(3, 1), wait=200,
         gone=[{'m_effectID': 288, 'm_res': 'MEBOULSH'}],
         shots=[{'asked': 2, 'm_projectileType': 3, 'n': 2}],
         after=[do(3, 'NoAction()')] + clear(3)),
    dict(fn='MEATKSAV', what='a save halves the damage of the arrows', on=3,
         source=3, run='arrows', before=sure(3) + [
             mutates(3, 'MEATKSAV', parameter1=-1, savebonus=5,
                     savingthrow=0x800)],
         call=shoots(3, 1), wait=150, shots=[{'effect': {
             'm_effectID': 12, 'm_sourceRes': 'IEEX_DAM', 'm_savingThrow': 8,
             'm_saveMod': 5, 'm_dwFlags': 0x100003}}],
         after=[do(3, 'NoAction()')] + clear(3)),
    dict(fn='MEATKSAV', what='with a bonus to the spell it comes from', on=3,
         source=3, run='arrows', before=sure(3) + [
             mutates(3, 'MEATKSAV', parameter1=1, savebonus=5),
             give(3, opcode=288, parameter1=2, parameter2=236, duration=90,
                  resource='IWD2RSCR', parent_resource='IWD2RSCR'),
             give(3, opcode=288, parameter1=4, parameter2=236, duration=90,
                  resource='OTHER', parent_resource='IWD2RSCR'),
             give(3, opcode=288, parameter1=8, parameter2=236, duration=90,
                  savingthrow=0x20000, special=-1,
                  parent_resource='IWD2RSCR')],
         call=shoots(3, 1), wait=150, shots=[{'effect': {
             'm_effectID': 12, 'm_savingThrow': 8, 'm_saveMod': 15}}],
         after=[do(3, 'NoAction()')] + clear(3)),
    dict(fn='MEATKSAV', what='but only for its own kind of missile', on=3,
         source=3, run='arrows', before=sure(3) + [
             mutates(3, 'MEATKSAV', parameter1=2, savebonus=5)],
         call=shoots(3, 1), wait=150, shots=[
             {'effect': {'m_effectID': 12, 'm_savingThrow': 0}},
             {'n': 0, 'effect': {'m_effectID': 12, 'm_savingThrow': 8}}],
         after=[do(3, 'NoAction()')] + clear(3)),
    dict(fn='MEBOULSH', what='bullets become boulders', on=4, source=4,
         run='arrows', before=sure(4) + SLING + [
             # One die of one side and 100 more; the spell has 7d4.
             mutates(4, 'MEBOULSH', special=11 + (3 << 16),
                     parameter1=0x10164, savingthrow=0x80000)],
         call=shoots(4, 1), wait=150, shots=[
             {'asked': 17, 'm_projectileType': 374, 'effect': {
                 'm_effectID': 12, 'm_dwFlags': 0, 'm_special': 2,
                 'm_effectAmount': lambda v: 101 < v < 140}}],
         after=[do(4, 'NoAction()')] + clear(4)),
    dict(fn='MEMODDTP', what='darts that burn', on=5, source=5, run='arrows',
         before=sure(5) + [mutates(5, 'MEMODDTP', parameter1=8,
                                   parent_resource='00DART84')],
         call=shoots(5, 1), wait=150, shots=[
             {'asked': 32, 'effect': {'m_effectID': 12,
                                      'm_dwFlags': 0x80000}},
             {'asked': 32, 'n': 0, 'effect': {
                 'm_effectID': 12, 'm_dwFlags': lambda v: v != 0x80000}}],
         after=[do(5, 'NoAction()')] + clear(5)),
    dict(fn='MEMODDTP', what='another item\'s darts do not', on=5, source=5,
         run='arrows', before=clear(5, '00DART84') + sure(5) + [
             mutates(5, 'MEMODDTP', parameter1=8)],
         call=shoots(5, 1), wait=150, shots=[
             {'asked': 32, 'n': 0, 'effect': {'m_effectID': 12,
                                              'm_dwFlags': 0x80000}},
             {'asked': 32, 'effect': {'m_effectID': 12}}],
         after=[do(5, 'NoAction()')] + clear(5)),
    # --- effects ---
    dict(fn='MEFORCND', what='a forced spell is cast as any other', on=1,
         source=5, run='forced', call=from_other(
             1, who(5), opcode=146, resource='SPWI112', timing=1,
             parameter1=10, savingthrow=0x10000), wait=60, rest=160,
         shots=[{'return': SPELL, 'asked': 72}]),
    dict(fn='MEFORCND', what='without the flag it is forced', on=1, source=5,
         run='forced', call=from_other(
             1, who(5), opcode=146, resource='SPWI112', timing=1,
             parameter1=10), wait=60, rest=160,
         shots=[{'return': 0x461472, 'asked': 72}]),
    dict(fn='MEFORCND', what='and one that takes no time', on=1, source=5,
         run='forced', call=forced_point(savingthrow=0x10000, parameter2=1),
         wait=10, rest=240, shots=[{'return': AT_POINT, 'asked': 92}]),
    dict(fn='MEFORCND', what='so is one with a point', on=1, source=5,
         run='forced', call=forced_point(savingthrow=0x10000), wait=10,
         expect={(5, 'm_curAction.m_actionID'): '=192'},
         shots=[{'return': AT_POINT, 'n': 0}],
         after=[do(5, 'NoAction()')], rest=60),
    dict(fn='MEQUABIL', what='an ability gained counts in its button', on=1,
         run='forced', before=[set_quick(1, 'SPIN122', 1)],
         effect={'opcode': 171, 'timing': 1, 'resource': 'SPIN122'},
         expect={'m_quickInnates[0].m_count': 1,
                 'm_quickInnates[0].m_bDisabled': '=0'}),
    dict(fn='MEQUABIL', what='not one that comes later', on=1, run='forced',
         before=[set_quick(1, 'SPIN122', 1)],
         effect={'opcode': 171, 'timing': 4, 'duration': 1,
                 'resource': 'SPIN122'}, now=True, expect={'m_quickInnates[0].m_count': 0,
                           'm_quickInnates[0].m_bDisabled': 0}),
    dict(fn='METELGWK', what='a jump beside the pit', on=1, save=HIGH,
         run='pit', now=True, before=[OPENING],
         effect={'opcode': 124, 'timing': 1, 'resource': '',
                 'target_x': 2240, 'target_y': 1788},
         expect={0x9DC: 0},
         effects=[{'m_effectID': 500, 'm_res': 'MEAPRBON',
                   'm_effectAmount2': lambda v: v > 0}]),
    dict(fn='METELGWK', what='and one into it', on=1, save=HIGH,
         run='pit', now=True, before=[OPENING],
         effect={'opcode': 124, 'timing': 1, 'resource': '',
                 'target_x': 2968, 'target_y': 2418},
         expect={0x9DC: '=1'},
         effects=[{'m_effectID': 184, 'm_dwFlags': 1},
                  {'m_effectID': 500, 'm_res': 'MEAPRBON',
                   'm_effectAmount2': lambda v: v > 0}]),
    dict(fn='MEGENTOE', what='an effect with a text for a woman', on=1,
         run='genders', now=True, before=[TWO_WORDS],
         effect={'opcode': 139, 'timing': 1, 'parameter1': 71,
                 'resource': ''}, lua=[(WORD, WOMAN)]),
    dict(fn='MEGENTOE', what='and for a man', on=0, run='genders', now=True,
         effect={'opcode': 139, 'timing': 1, 'parameter1': 71,
                 'resource': ''}, lua=[(WORD, MAN)]),
    dict(fn='MEGENTOK', what='a woman of the party speaks', on=1, run='genders',
         call=do(1, 'PlayerDialog(Player1)'), lua=[(WORD, WOMAN)]),
    dict(fn='MEGENTOK', what='and is one who speaks to a man', on=1, run='genders',
         call=do(1, 'Dialogue(Player1)'), lua=[(WORD, MAN)]),
]

# The spells of these cases hurt; a party of level 2 does not last through all.
HEAL = ('(function() FULL = FULL or {} for i = 0, 5 do local s = '
        'IEex_GetActorShare(IEex_GetActorIDPortrait(i)) FULL[i] = FULL[i] or '
        'IEex_ReadSignedWord(s + 0x5C0, 0) IEex_WriteWord(s + 0x5C0, FULL[i]) '
        'end end)()')

CASES += ([dict(c, run='actions', before=[HEAL] + c.get('before', []))
           for c in ACTIONS]
          + [dict({'save': TEMPLE, 'run': 'projectiles'}, **c) for c in MADE]
          + [dict({'save': TEMPLE, 'run': 'summons'}, **c) for c in SUMMONS]
          + [dict({'save': TEMPLE, 'run': 'walls'}, **c) for c in WALLS]
          + [dict({'save': TEMPLE, 'run': 'feats'}, **c) for c in FEATS]
          + [dict({'run': 'orders'}, **c) for c in ORDERS]
          + [dict({'run': 'lines'}, **c) for c in LINES]
          + [dict({'save': TEMPLE, 'run': 'keys'}, **c) for c in KEYS]
          + [dict({'save': TEMPLE, 'run': 'single'}, **c) for c in LAST])

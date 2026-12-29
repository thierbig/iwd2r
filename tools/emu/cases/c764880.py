"""0x764880 CGameSprite::CheckSpellUseful.

A script asks before it casts: would this spell do anything to that creature?
No target, no spell number, a silenced caster (without Vocalize, Subvocal
Casting or the spell that lifts it, 2219), a spell without a file, one only for
outdoors, a caster type switched off or sure to fail, a target immune to the
spell or its level: no.  Else every effect of the ability is asked whether the
target already has the state it brings, and the first yes ends it.

Each of the 64 effect numbers the two switches know (byte tables 0x765600 and
0x765774) runs with nine states of the target: state bit i (the 32 general ones,
then the 256 spell states) is set in run k when bit k of i is.  No two bits
agree in all nine, so another bit tested by ours shows.  Two more sets plant
effect flags: FIRESHIELD's blue arm (flags send it to spell state 6) and
SETSPELLSTATE, whose flags are the state number itself.

The spell's answers, the feat and the caster level come from the set.  The set
of names the target is immune to is one node that both containers read.  A
spell state of 256 or more (the exe throws) is not run.
"""
import struct

import sprite_model

EFFECTS = (
    0x03, 0x05, 0x10, 0x14, 0x18, 0x19, 0x26, 0x27, 0x28, 0x2D, 0x3F, 0x41, 0x45, 0x4A, 0x4C, 0x4E,
    0x50, 0x6D, 0x77, 0x80, 0x81, 0x82, 0x83, 0x84, 0x99, 0x9A, 0x9D, 0x9E, 0xCE, 0xDA, 0xF4, 0xF9,
    0x109, 0x116, 0x120, 0x122, 0x190, 0x191, 0x193, 0x194, 0x195, 0x196, 0x197, 0x198, 0x199,
    0x19C, 0x19E, 0x19F, 0x1A2, 0x1A3, 0x1A5, 0x1A6, 0x1A7, 0x1A8, 0x1A9, 0x1AA, 0x1AB, 0x1B0,
    0x1B1, 0x1BB, 0x1BC, 0x1C2, 0x1C3, 0x1C4)
T = 'thiscall'
NAME = b'SPWI101'

CASE, make = sprite_model.case(
    0x764880, 'CGameSprite::CheckSpellUseful', '?CheckSpellUseful@CGameSprite@@QAEHPAV1@HI@Z',
    ret='u32', world=True,
    objects={'target': 'CGameSprite', 'area': 'CGameArea', 'tree': None, 'node': None, 'text': None,
             'ability0': None, 'ability1': None, 'effect0': 'CGameEffect', 'effect1': 'CGameEffect',
             'spl': None},
    size={'target': 0x7600, 'tree': 0x40, 'node': 0x40, 'text': 0x10, 'ability0': 0x40,
          'ability1': 0x40, 'effect0': 0x200, 'effect1': 0x200, 'spl': 0x20},
    fields={
        'area of this': (0x12, 'm_pArea', 4),
        'area type': ('area', 0x40, 'm_header.m_areaType', 2),
        'own state': (0x920, 'm_derivedStats.m_generalState', 4),
        'own spell states 128': (0xA1C, 'm_derivedStats.m_spellStates+16', 4),
        'arcane failure': (0x9A8, 'm_derivedStats.m_nSpellFailureArcane', 2),
        'divine failure': (0x9AA, 'm_derivedStats.m_nSpellFailureDivine', 2),
        'arcane off': (0x1770, 'm_derivedStats.m_disabledSpellTypes+4', 4),
        'divine off': (0x1774, 'm_derivedStats.m_disabledSpellTypes+8', 4),
        'state': ('target', 0x920, 'm_derivedStats.m_generalState', 4),
        **{'spell states %d' % i: ('target', 0xA0C + 4 * i, 'm_derivedStats.m_spellStates+%d' % (4 * i), 4)
           for i in range(8)},
        **{'immune level %d' % i: ('target', 0xAFC + 4 * i,
                                   'm_derivedStats.m_cImmunitiesSpellLevel+%d' % (4 * i), 4)
           for i in range(10)},
        'immunities': ('target', 0xD94, 'm_derivedStats.m_resourceImmunities', 4),
        # one node in the shape of both containers: the exe's text pointer and
        # ours are both at +0x10, the lengths at +0x14 and +0x20
        'tree left': ('tree', 0, None, 4), 'tree root': ('tree', 4, None, 4),
        'tree right': ('tree', 8, None, 4), 'tree nil': ('tree', 0xC, None, 4),
        'node left': ('node', 0, None, 4), 'node up': ('node', 4, None, 4),
        'node right': ('node', 8, None, 4), 'node nil': ('node', 0xC, None, 4),
        'node text': ('node', 0x10, None, 4), 'node length': ('node', 0x14, None, 4),
        'node length ours': ('node', 0x20, None, 4), 'node room': ('node', 0x24, None, 4),
        'ability0 level': ('ability0', 0x10, None, 2), 'ability0 effects': ('ability0', 0x1E, None, 2),
        'ability1 level': ('ability1', 0x10, None, 2), 'ability1 effects': ('ability1', 0x1E, None, 2),
        'effect0 id': ('effect0', 0xC, 'm_effectID', 4), 'effect0 flags': ('effect0', 0x1C, 'm_dwFlags', 4),
        'effect1 id': ('effect1', 0xC, 'm_effectID', 4), 'effect1 flags': ('effect1', 0x1C, 'm_dwFlags', 4),
        'innates': ('game', 0x4C00, 'm_innateSpells', 0), 'songs': ('game', 0x4C08, 'm_songs', 0),
        'shapes': ('game', 0x4C10, 'm_shapeshifts', 0),
        'dimm': ('chitin', 0x542, 'cDimm', 0),
    },
    callees={
        **sprite_model.RESOURCE,
        'has feat': (0x763150, '?sub_763150@CGameSprite@@QAEHI@Z', T, ['u32']),
        'DecodeSpell': (0x45D3E0, '?DecodeSpell@CGameAIBase@@QAEXHAAVCString@@@Z', T, ['u32', 'out']),
        'Demand': (0x54A380, '?Demand@CSpell@@QAEHXZ', T, []),
        'Release': (0x54A3C0, '?Release@CSpell@@QAEHXZ', T, []),
        'GetLevel': (0x54A970, '?GetLevel@CSpell@@QBEFXZ', T, []),
        'GetCasterType': (0x54AD90, '?GetCasterType@CSpell@@QBEFXZ', T, []),
        'GetItemFlags': (0x54AFA0, '?GetItemFlags@CSpell@@QBEIXZ', T, []),
        'GetAbilityCount': (0x54A3E0, '?GetAbilityCount@CSpell@@QAEHXZ', T, []),
        'GetAbility': (0x54A4A0, '?GetAbility@CSpell@@QBEPAUSpell_ability_st@@H@Z', T, ['u32']),
        'GetAbilityEffect': (0x54A510, '?GetAbilityEffect@CSpell@@QAEPAVCGameEffect@@HHPAVCGameObject@@EIE@Z',
                             T, ['u32', 'u32', 'addr', 'u8', 'u32', 'u8']),
        'GetCasterLevel': (0x75E940, '?GetCasterLevel@CGameSprite@@QAEFPAVCSpell@@EI@Z', T,
                           ['addr', 'u8', 'u32']),
        'FindName': (0x5CA160, '?Find@CSpellResRefList@@QAE_NABVCResRef@@AAI@Z', T, ['resref', 'out']),
        'IsVisibleToCaller': (0x727B80, '?IsVisibleToCaller@CGameSprite@@QAEHH@Z', T, ['u32']),
        'Evaluate': (0x4BF140, '?Evaluate@CGameEffectImmunitySpell@@QAEHPAVCGameSprite@@@Z', T, ['addr']),
    },
    virtuals={('effect0', 0): ('delete', ['u32']), ('effect1', 0): ('delete', ['u32'])},
    extra={**sprite_model.STRING_N, 'nil': 0x8D13E8, 'nil_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
           # world.py's search needs these two pairs in extra to keep the
           # hand-written table (run.py resolves but never plants them)
           'chitin_orig': 0x8CF6DC, 'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
           'base_orig': 0x8CF6D8, 'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A')},
    args=[('pTarget', 'val'), ('nSpellId', 'val'), ('flags', 'val')])


def build(side, inp, pe, addrs, ctx):
    m = make(side, inp, pe, addrs, ctx)
    m.add_stub({'name': 'CString', 'kind': 'code', 'addr': addrs['ctorlen' + ('_ours' if side == 'ours' else '')],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': sprite_model.string_n})
    if side == 'orig':      # the exe's containers end at one shared node
        m.uc.mem_write(addrs['nil'], struct.pack('<I', m.objects['tree']))
        # its std::string allocates where ours keeps a short text in place
        for k in ('m_new', 'm_delete'):
            m.stubs[addrs[k + '_orig']]['action'] = lambda _m, a, k=k: (
                m.lib.big_block(a[0]) if k == 'm_new' else 0, None)
    return m


def _set(effects=(), state=0, spell_states=(), spell=NAME, id=2101, target='&target', abilities=((1, None),),
         immune=None, ret=(), known=(), **fields):
    """`effects`: up to two (number, flags); `abilities`: (level, effect count)."""
    out = {'chitin.game': '&game', 'area of this': '&area', 'area type': 1, 'own state': 0,
           'own spell states 128': 0, 'arcane failure': 0, 'divine failure': 0, 'arcane off': 0, 'divine off': 0,
           'state': state, 'immunities': '&tree', 'pTarget': target, 'nSpellId': id, 'flags': 7}
    out.update({'spell states %d' % i: (list(spell_states) + [0] * 8)[i] for i in range(8)})
    out.update({'immune level %d' % i: 0 for i in range(10)})
    root = '&node' if immune is not None else '&tree'
    out.update({'tree left': root, 'tree root': root, 'tree right': root, 'tree nil': 0x100})
    name = immune or b''
    out.update({'node left': '&tree', 'node up': '&tree', 'node right': '&tree', 'node nil': 0,
                'node text': '&text', 'text': name.ljust(16, b'\0'), 'node length': len(name),
                'node length ours': len(name), 'node room': 0x1F})
    for i, (number, dw) in enumerate(effects):
        out['effect%d id' % i], out['effect%d flags' % i] = number, dw
    for i, (level, count) in enumerate(abilities):
        out['ability%d level' % i] = level
        out['ability%d effects' % i] = len(effects) if count is None else count
    out['ret'] = {'Demand': 1, 'Request': 1, 'GetResObject': '&spl', 'GetLevel': 2, 'GetCasterType': 1,
                  'GetAbilityCount': len(abilities), 'GetCasterLevel': 5,
                  'GetAbility': lambda seen: '&ability%d' % seen[1],
                  'GetAbilityEffect': lambda seen: '&effect%d' % seen[2] if seen[2] < len(effects) else 0,
                  'FindName': lambda seen: int(seen[0] in known), **dict(ret)}
    out['out'] = {'DecodeSpell': spell, 'FindName': 3}
    out.update(fields)
    return out


def _bits(k):
    """State bit i of 288 set when bit k of i is."""
    words = [sum(1 << b for b in range(32) if (32 * w + b) >> k & 1) for w in range(9)]
    return {'state': words[0], 'spell_states': words[1:]}


ALL = {'state': 0xFFFFFFFF, 'spell_states': [0xFFFFFFFF] * 8}
VOCALIZE = 1 << (0x9D & 31)

SETS = {
    'no-target': _set(target=0),
    'no-spell-number': _set(id=0),
    'no-target-no-number': _set(target=0, id=0),
    'silenced': _set(**{'own state': 0x1000}),
    'silenced-vocalize': _set(**{'own state': 0x1000, 'own spell states 128': VOCALIZE}),
    'silenced-other-states': _set(**{'own state': 0x1000, 'own spell states 128': 0xFFFFFFFF ^ VOCALIZE}),
    'silenced-feat': _set(ret={'has feat': 1}, **{'own state': 0x1000}),
    'silenced-spell-2219': _set(id=2219, **{'own state': 0x1000}),
    'other-own-states': _set(**{'own state': 0xFFFFEFFF}),
    'no-name': _set(spell=b''),
    'no-file': _set(ret={'Demand': 0}),
    'no-resource': _set(ret={'GetResObject': 0, 'Demand': 0}),
    'outdoor-spell-inside': _set(ret={'GetItemFlags': 0x2000}, **{'area type': 0xFFFE}),
    'outdoor-spell-outside': _set(ret={'GetItemFlags': 0x2000}),
    'other-flags-inside': _set(ret={'GetItemFlags': 0xDFFF}, **{'area type': 0}),
    'arcane-off': _set(**{'arcane off': 1}),
    'arcane-off-2': _set(**{'arcane off': 2}),
    'divine-off-arcane-spell': _set(**{'divine off': 1}),
    'divine-off': _set(ret={'GetCasterType': 2}, **{'divine off': 1}),
    'arcane-fails': _set(**{'arcane failure': 100}),
    'arcane-may-fail': _set(**{'arcane failure': 99, 'divine failure': 100}),
    'arcane-failure-negative': _set(**{'arcane failure': 0xFFFF}),
    'divine-fails': _set(ret={'GetCasterType': 2}, **{'divine failure': 100}),
    'divine-may-fail': _set(ret={'GetCasterType': 2}, **{'divine failure': 99, 'arcane failure': 100}),
    'immune-to-spell': _set(immune=NAME),
    'immune-to-earlier-name': _set(immune=b'SPWI100'),
    'immune-to-later-name': _set(immune=b'SPWI102'),
    'immune-to-prefix': _set(immune=b'SPWI10'),
    'immune-to-longer': _set(immune=NAME + b'A'),
    'immune-to-lower-case': _set(immune=NAME.lower()),
    **{'immune-level-%d' % v: _set(ret={'GetLevel': v}, **{'immune level %d' % v: 1}) for v in range(10)},
    'immune-other-level': _set(**{'immune level 1': 1, 'immune level 3': 1}),
    **{'immune-level-1-known-in-%s' % n: _set(ret={'GetLevel': 1}, known=(n,), **{'immune level 1': 1})
       for n in ('innates', 'songs', 'shapes')},
    'immune-level-2-innate': _set(known=('innates',), **{'immune level 2': 1}),
    'no-ability': _set(ret={'GetAbilityCount': 0}),
    'level-too-low': _set([(3, 0)], abilities=((6, 1),)),
    'level-just-enough': _set([(3, 0)], abilities=((5, 1),)),
    'second-ability-counts': _set([(3, 0), (5, 0)], state=0x4000, abilities=((1, 1), (5, 2))),
    'second-ability-too-high': _set([(3, 0), (5, 0)], state=0x4000, abilities=((1, 1), (6, 2))),
    'caster-level-negative': _set([(3, 0)], ret={'GetCasterLevel': 0xFFFFFFFF}),
    'no-effects': _set(),
    'effect-missing': _set([(3, 0)], abilities=((1, 3),)),
    'effect-unknown': _set([(12, 0), (0x1C5, 0)], **ALL),
    'first-effect-stops': _set([(3, 0), (5, 0)], **ALL),
    'second-effect-stops': _set([(12, 0), (5, 0)], **ALL),
    'immunity-spell-same': _set([(0xCE, 9)], ret={'Evaluate': 0}),
    'immunity-spell-new': _set([(0xCE, 9)], ret={'Evaluate': 1}),
    'immunity-spell-2': _set([(0xCE, 9)], ret={'Evaluate': 2}),
    'immunity-spell-none': _set([(0xCE, 0)], ret={'Evaluate': 0}),
    'invisible-seen': _set([(0x14, 0)], ret={'IsVisibleToCaller': 1}),
    'fire-shield-blue': _set([(0x1A3, 1)], **_bits(0)),
    **{'spell-state-%d-%s' % (v, 'has' if has else 'all-but'): _set(
        [(0x1BB, v)], spell_states=[(0 if has else 0xFFFFFFFF) ^ ((1 << (v & 31)) if w == v >> 5 else 0)
                                    for w in range(8)])
       for v in (0, 1, 31, 32, 157, 255) for has in (1, 0)},
    **{'effect-%#x-bits-%d' % (e, k): _set([(e, 0)], ret={'IsVisibleToCaller': 1, 'Evaluate': 1}, **_bits(k))
       for e in EFFECTS for k in range(9)},
    # the sweep plants flags 0; these two drive the arms that read the flags:
    # FIRESHIELD with flags (76515a: id = (flags != 0) + 5, so 6 = blue, and
    # only spell state 6 set keeps state 5 clear) and SETSPELLSTATE whose flags
    # are the state number itself (765302).
    'fireshield-flags-blue': _set([(0x196, 1)], spell_states=[0x40] + [0] * 7),
    'setspellstate-flags-6': _set([(0x120, 6)], spell_states=[0x40] + [0] * 7),
}

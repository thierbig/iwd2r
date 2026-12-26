"""0x71DAB0 CGameSprite::SetScript.

Seven script slots.  Each frees the script it had, keeps the new one and
stores the script's name where the creature keeps it: in the base stats for
override (0x810), special 2, combat, special 3 and movement; nowhere for
special 1; and for the team script in the creature's own name at +0x4FFC
(0x71DB87-0x71DBAE), not in the base stats, so a script set by an action does
not go into the creature's record.  A level above 6 does nothing.
"""
import sprite_model

SLOTS = ('override', 'special1', 'team', 'special2', 'combat', 'special3', 'movement')
MEMBER = ('m_overrideScript', 'm_special1Script', 'm_teamScript', 'm_special2Script',
          'm_combatScript', 'm_special3Script', 'm_movementScript')
NAMES = {'team name': (0x748, 'm_scriptTeam'), 'special1 name': (0x750, 'm_scriptSpecial1'),
         'override name': (0x810, 'm_scriptOverRide'), 'special2 name': (0x818, 'm_scriptSpecial2'),
         'combat name': (0x820, 'm_scriptCombat'), 'special3 name': (0x828, 'm_scriptSpecial3'),
         'movement name': (0x830, 'm_scriptMovement')}

CASE, build = sprite_model.case(
    0x71DAB0, 'CGameSprite::SetScript', '?SetScript@CGameSprite@@UAEXFPAVCAIScript@@@Z',
    objects={'old': None, 'new': None},
    size={'old': 0x40, 'new': 0x40},
    fields={
        **{s: (0x3F6 + 4 * i, m, 4) for i, (s, m) in enumerate(zip(SLOTS, MEMBER))},
        **{n: (off, 'm_baseStats.' + m, 8) for n, (off, m) in NAMES.items()},
        'own team name': (0x4FFC, 'field_4FFC', 8),
    },
    callees={
        '~CAIScript': (0x40EFC0, '??1CAIScript@@QAE@XZ', 'thiscall', []),
    },
    args=[('level', 'val'), ('script', 'val')])

SCRIPT = b'1FIGHTER' + bytes(range(1, 0x39))
SHORT = b'CUT\0\0\0\0\0' + bytes(range(1, 0x39))


def _set(level, old, text=SCRIPT):
    slots = {s: 0x01010101 * (i + 1) for i, s in enumerate(SLOTS)}
    if level < 7:
        slots[SLOTS[level]] = '&old' if old else 0
    return {**slots, 'level': level, 'script': '&new', 'new': text}


SETS = {}
for _i, _s in enumerate(SLOTS):
    SETS[_s + '-replaces'] = _set(_i, True)
    SETS[_s + '-first'] = _set(_i, False)
SETS['short-name'] = _set(0, True, SHORT)
SETS['short-team-name'] = _set(2, True, SHORT)
SETS['level-7'] = _set(7, True)
SETS['level-0xffff'] = _set(0xFFFF, True)
SETS['level-word'] = _set(0, True) | {'level': 0x70000}

"""0x70E750 CGameSprite::UnmarshalScripts.

The seven script names of the base stats, in the exe's order: each name that is
not empty makes a script, and a script without a response is freed again.
Special 2 (the player's own script) is read with the game's script style.  The
team script leaves its name in the creature as well (0x70E8EE-0x70E907), before
the check for an empty script.

The scripts are loaded elsewhere: the constructor and Read are stubs that set
the number of responses at +0x18 from the set.  The slots start as NULL, as
they are when a creature is loaded: the exe also clears special 1 and team here
without freeing them, which ours leaves out.
"""
import sprite_model

SLOTS = {'override': (0x3F6, 'm_overrideScript', 0x810, 'm_scriptOverRide'),
         'special1': (0x3FA, 'm_special1Script', 0x750, 'm_scriptSpecial1'),
         'team': (0x3FE, 'm_teamScript', 0x748, 'm_scriptTeam'),
         'special2': (0x402, 'm_special2Script', 0x818, 'm_scriptSpecial2'),
         'combat': (0x406, 'm_combatScript', 0x820, 'm_scriptCombat'),
         'special3': (0x40A, 'm_special3Script', 0x828, 'm_scriptSpecial3'),
         'movement': (0x40E, 'm_movementScript', 0x830, 'm_scriptMovement')}

CASE, make = sprite_model.case(
    0x70E750, 'CGameSprite::UnmarshalScripts', '?UnmarshalScripts@CGameSprite@@QAEXXZ',
    world=True, fresh=True,
    fields={
        **{s: (p, m, 4) for s, (p, m, _o, _n) in SLOTS.items()},
        **{s + ' name': (o, 'm_baseStats.' + n, 8) for s, (_p, _m, o, n) in SLOTS.items()},
        'after the names': (0x838, 'm_baseStats.field_294', 1),
        'own team name': (0x4FFC, 'field_4FFC', 8),
        'style': ('game', 0x37E1, 'm_bPlayerScriptStyle', 1),
    },
    callees={
        '~CAIScript': (0x40EFC0, '??1CAIScript@@QAE@XZ', 'thiscall', []),
    },
    extra={'load': 0x45FE00, 'load_ours': ('map', '??0CAIScript@@QAE@VCResRef@@@Z'),
           'read': 0x40F160, 'read_ours': ('map', '?Read@CAIScript@@QAEXVCResRef@@H@Z')})


def build(side, inp, pe, addrs, ctx):
    m = make(side, inp, pe, addrs, ctx)
    counts = list(inp['responses'])

    def load(_m, a):
        name = b''.join(v.to_bytes(4, 'little') for v in a[1:3])
        m.uc.mem_write(a[0], name)
        m.uc.mem_write(a[0] + 0x18, counts.pop(0).to_bytes(4, 'little'))
        return a[0], [m.named(a[0]), name, *(v & 0xFF for v in a[3:])]

    for key, nargs in (('load', 2), ('read', 3)):
        m.add_stub({'name': key, 'kind': 'code', 'addr': addrs[key + ('_ours' if side == 'ours' else '')],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': load})
    return m


def _set(names, responses, style=1, end=0):
    rows = {s: 0 for s in SLOTS}
    rows.update({s + ' name': int.from_bytes(names.get(s, b'').ljust(8, b'\0'), 'little') for s in SLOTS})
    return {'chitin.game': '&game', 'style': style, 'after the names': end, 'own team name': 0,
            'responses': responses, **rows}


ALL = {s: (s.upper().encode() + b'XXXXXXXX')[:8] for s in SLOTS}
SHORT = {s: s.upper().encode()[:5] for s in SLOTS}
SETS = {
    'none': _set({}, []),
    'all-long': _set(ALL, [1] * 7),
    'all-short': _set(SHORT, [3] * 7, style=0),
    'all-empty-scripts': _set(SHORT, [0] * 7),
    'every-other': _set(SHORT, [0, 1, 0, 1, 0, 1, 0]),
    'movement-long': _set({'movement': b'MOVEMENT'}, [2], end=0x41),
    **{'only-' + s: _set({s: SHORT[s]}, [1]) for s in SLOTS},
    **{'only-' + s + '-empty': _set({s: SHORT[s]}, [0]) for s in ('team', 'special2')},
}

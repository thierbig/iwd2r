"""0x544DB0 CRuleTables::GetRaceStringMixed: a race in words.

From the listing 0x544db0..0x545061.  The table at 0x545064: for each of the seven races an
entry for every sub-race; -1 for any other race.

Not run: a sub-race that the race does not have, an assertion on both sides
(for half-elves and half-orcs only the original has it).
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CRuleTables::GetRaceStringMixed', 0x544DB0, '?GetRaceStringMixed@CRuleTables@@QBEXEAAVCString@@E@Z', chitin=True,
    lib=('cstring',), game=0, objects={'this': 'CRuleTables'}, size={'this': 0x2000},
    args=[('race', 'val'), ('text', 'string'), ('sub-race', 'val')], callees=['UtilAssert'] + [('Fetch', 'fetch', 'thiscall', ['u32', 'gone']),
             ('CSound', 'sound', 'thiscall', [], 'quiet'), ('~CSound', 'no-sound', 'thiscall', [], 'quiet')],
    fields={'texts': ('chitin', 0x1CAC, ('m_cTlkTable',), 0)},
    extra={'fetch': 0x7941D0, 'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
           'sound': 0x7A8BB0, 'sound_ours': ('map', '??0CSound@@QAE@XZ'),
           'no-sound': 0x7A8E20, 'no-sound_ours': ('map', '??1CSound@@UAE@XZ')})
build = accessor.builder(CASE)
SETS = {'race-%d-%d' % (r, s): {'race': r, 'sub-race': s, 'text': 'old', 'ret': 1}
        for r, n in enumerate((1, 3, 3, 1, 3, 3, 2, 1, 1)) for s in range(n)}

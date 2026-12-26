"""0x545080 CRuleTables::GetClassStringGameSpy: a class for the server list.

From the listing 0x545080..0x54517c.  The table at 0x545180: talk table entries 40, 10179,
10177, 10186, 10174, 39, 10194, 10173, 10175, 38 and 10176 for classes 1 to 11,
-1 for any other.  The specialist is not looked at.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CRuleTables::GetClassStringGameSpy', 0x545080, '?GetClassStringGameSpy@CRuleTables@@QBEXEIAAVCString@@@Z', chitin=True,
    lib=('cstring',), game=0, objects={'this': 'CRuleTables'}, size={'this': 0x2000},
    args=[('class', 'val'), ('specialist', 'val'), ('text', 'string')], callees=[('Fetch', 'fetch', 'thiscall', ['u32', 'gone']),
             ('CSound', 'sound', 'thiscall', [], 'quiet'), ('~CSound', 'no-sound', 'thiscall', [], 'quiet')],
    fields={'texts': ('chitin', 0x1CAC, ('m_cTlkTable',), 0)},
    extra={'fetch': 0x7941D0, 'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
           'sound': 0x7A8BB0, 'sound_ours': ('map', '??0CSound@@QAE@XZ'),
           'no-sound': 0x7A8E20, 'no-sound_ours': ('map', '??1CSound@@UAE@XZ')})
build = accessor.builder(CASE)
SETS = {'class-%d' % c: {'class': c, 'specialist': 0x4000, 'text': 'old', 'ret': 1}
        for c in (*range(13), 255, 0x101)}

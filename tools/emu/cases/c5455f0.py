"""0x5455F0 CRuleTables::GetGenderStringMixed: a gender in words.

From the listing 0x5455f0..0x5456ba.  Talk table entries 1050 and 1051 for 1 and 2; any
other asserts.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CRuleTables::GetGenderStringMixed', 0x5455F0, '?GetGenderStringMixed@CRuleTables@@QBEXEAAVCString@@@Z', chitin=True,
    lib=('cstring',), game=0, objects={'this': 'CRuleTables'}, size={'this': 0x2000},
    args=[('gender', 'val'), ('text', 'string')], callees=['UtilAssert'] + [('Fetch', 'fetch', 'thiscall', ['u32', 'gone']),
             ('CSound', 'sound', 'thiscall', [], 'quiet'), ('~CSound', 'no-sound', 'thiscall', [], 'quiet')],
    fields={'texts': ('chitin', 0x1CAC, ('m_cTlkTable',), 0)},
    extra={'fetch': 0x7941D0, 'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
           'sound': 0x7A8BB0, 'sound_ours': ('map', '??0CSound@@QAE@XZ'),
           'no-sound': 0x7A8E20, 'no-sound_ours': ('map', '??1CSound@@UAE@XZ')})
build = accessor.builder(CASE)
SETS = {'gender-%d' % g: {'gender': g, 'text': 'old', 'ret': 1} for g in (0, 1, 2, 3, 0x101)}

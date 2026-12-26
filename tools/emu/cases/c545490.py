"""0x545490 CRuleTables::GetAlignmentStringMixed: an alignment in words.

From the listing 0x545490..0x54559d.  The tables at 0x5455a0 and 0x5455c8: talk table
entries 1102 to 1110; any other alignment asserts.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CRuleTables::GetAlignmentStringMixed', 0x545490, '?GetAlignmentStringMixed@CRuleTables@@QBEXEAAVCString@@@Z', chitin=True,
    lib=('cstring',), game=0, objects={'this': 'CRuleTables'}, size={'this': 0x2000},
    args=[('alignment', 'val'), ('text', 'string')], callees=['UtilAssert'] + [('Fetch', 'fetch', 'thiscall', ['u32', 'gone']),
             ('CSound', 'sound', 'thiscall', [], 'quiet'), ('~CSound', 'no-sound', 'thiscall', [], 'quiet')],
    fields={'texts': ('chitin', 0x1CAC, ('m_cTlkTable',), 0)},
    extra={'fetch': 0x7941D0, 'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
           'sound': 0x7A8BB0, 'sound_ours': ('map', '??0CSound@@QAE@XZ'),
           'no-sound': 0x7A8E20, 'no-sound_ours': ('map', '??1CSound@@UAE@XZ')})
build = accessor.builder(CASE)
SETS = {'alignment-%#x' % a: {'alignment': a, 'text': 'old', 'ret': 1}
        for a in (0, 0x10, 0x11, 0x12, 0x13, 0x14, 0x20, 0x21, 0x22, 0x23, 0x30, 0x31, 0x32, 0x33, 0x34, 0x111)}

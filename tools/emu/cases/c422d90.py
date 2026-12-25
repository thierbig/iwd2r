"""0x422D90 CBaldurChitin::GetSoundEnvironment.

NULL game gate (returns 0), then CRuleTables::GetSoundEnvironment 0x545890
with both arguments in order.  The exe passes the game itself: the rule tables
are its first member, and the receiver is reported under that name on both
sides.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetSoundEnvironment',
    'short': 'GetSoundEnvironment',
    'exe': 0x422D90,
    'ours': ('map', '?GetSoundEnvironment@CBaldurChitin@@UAEHAAUEAXPRESET@@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurChitin', 'game': 'CInfGame', 'presetbuf': None},
    'extra': {
        'env': 0x545890,
        'env_ours': ('map', '?GetSoundEnvironment@CRuleTables@@QBEHAAUEAXPRESET@@H@Z'),
    },
    'size': {'presetbuf': 0x40},
    'fields': {
        'm_pObjectGame': ('this', 0x1c54, ('m_pObjectGame',), 4),
        'm_ruleTables': ('game', 0, ('m_ruleTables',), 4),
    },
    'args': [('preset', 'val'), ('environment', 'val')],
    'callees': [('CRuleTables::GetSoundEnvironment', 'env', 'thiscall', ['addr', 'u32'])],
}

build = accessor.builder(CASE)

SETS = {
    'no-game': {'m_pObjectGame': 0, 'preset': '&presetbuf', 'environment': 2, 'ret': 7},
    'forwards': {'m_pObjectGame': '&game', 'preset': '&presetbuf', 'environment': 2, 'ret': 7},
    'negative': {'m_pObjectGame': '&game', 'preset': '&presetbuf', 'environment': 0xffffffff, 'ret': 0xffffffff},
}

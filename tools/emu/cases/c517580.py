"""0x517580 CMultiplayerSettings::~CMultiplayerSettings()

Destroys m_sAreaName; the permission sets have an empty destructor
(0x799CA0), which the exe runs for each and ours leaves out.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::~CMultiplayerSettings',
    'short': 'mpset ~CMultiplayerSettings',
    'exe': 0x517580,
    'ours': ('map', '??1CMultiplayerSettings@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    m = mp.build(side, inp, pe, addrs, [])
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': addrs['s_dtor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': lambda _m, a: (0, [a[0] - m.this_addr])})
    return m


SETS = {'destroy': dict(area_after=False)}

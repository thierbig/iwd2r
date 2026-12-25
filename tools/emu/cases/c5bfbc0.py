"""0x5BFBC0 CMultiplayerSettings::GetAreaStartName()

Returns a copy of m_sAreaName in the caller's CString; the text stored there
is compared.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::GetAreaStartName',
    'short': 'mpset GetAreaStartName',
    'exe': 0x5BFBC0,
    'ours': ('map', '?GetAreaStartName@CMultiplayerSettings@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('result&', bytes(4))])


SETS = {
    'name': dict(area=b'AR4000'),
    'empty': dict(area=b''),
}

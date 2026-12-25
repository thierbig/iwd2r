"""0x4CAFF0 CGameStatsSprite::GetStrongestKill

Copies the string reference at +0 through the argument.
"""
import struct

CASE = {
    'name': 'CGameStatsSprite::GetStrongestKill',
    'short': 'CGameStatsSprite::GetStrongestKill',
    'exe': 0x4CAFF0,
    'ours': ('map', '?GetStrongestKill@CGameStatsSprite@@QAEXAAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameStatsSprite',
    'this_size': 0x94,
    'members': ('m_strStrongestKillName',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx, {'m_strStrongestKillName': struct.pack('<I', inp['name'])},
                [('strName', bytes(4))])
    return m


SETS = {
    'known': dict(name=0x1234),
    'none':  dict(name=0xFFFFFFFF),
}

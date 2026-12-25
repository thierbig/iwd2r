"""Case 0x7A6800 -- CNetwork::SetMaxPlayers(INT).

exe: `cmp eax,6 / jg` (signed) skips the store at +0x6E2, so a negative count
is stored and anything above six keeps the old value.
"""
import network_fixture

CASE = {
    'name': 'CNetwork::SetMaxPlayers',
    'short': 'player limit, signed test against six',
    'exe': 0x7A6800,
    'ours': ('map', '?SetMaxPlayers@CNetwork@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_nMaxPlayers',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, dict(m_nMaxPlayers=4),
                                      [('nMaxPlayers', 'val', inp['n'])])
    return m


SETS = {
    'two': dict(n=2),
    'six': dict(n=6),
    'seven': dict(n=7),
    'zero': dict(n=0),
    'negative': dict(n=-1),
    'int-max': dict(n=0x7FFFFFFF),
}

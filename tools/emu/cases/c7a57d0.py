"""0x7A57D0 CNetwork::SetApplicationOptions.

m_bSessionOptionsDefined (+0x6EB) = 1 and m_dwSessionFlags (+0x6E6) = 0, or
0x40 when bKeepAlive is exactly 1 (`cmp dl,al` 0x7A57D6).  bMigrateHost is not
read.  Ours had dropped the 0x40.
"""
import member_fixture

CASE = {
    'name': 'CNetwork::SetApplicationOptions',
    'short': 'session flags from the keep-alive option',
    'exe': 0x7A57D0,
    'ours': ('map', '?SetApplicationOptions@CNetwork@@QAEXEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {},
}

SETS = {
    'off': dict(args=[0, 0]),
    'keep-alive': dict(args=[1, 0]),
    'migrate-only': dict(args=[0, 1]),
    'both': dict(args=[1, 1]),
    'not-one': dict(args=[2, 0]),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ('B', 'B'))
    return member_fixture.record_changes(m, CASE)

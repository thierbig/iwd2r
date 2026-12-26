"""0x7A57A0 CNetwork::SelectServiceProvider.

Gates: m_bServiceProviderEnumerated (+0x1A) non-zero, 0 <= n <
m_nTotalServiceProviders (+0x20, signed).  Then m_nServiceProvider (+0x1C) = n
and m_bServiceProviderSelected (+0x1B) = 1.  On success AL still holds the byte
read at 0x7A57A0 (`flag-is-returned`).
"""
import member_fixture

CASE = {
    'name': 'CNetwork::SelectServiceProvider',
    'short': 'select a service provider',
    'exe': 0x7A57A0,
    'ours': ('map', '?SelectServiceProvider@CNetwork@@QAEEH@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bServiceProviderEnumerated', 'm_nTotalServiceProviders'),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}

SETS = {
    'first': dict(args=[0], members={'m_bServiceProviderEnumerated': ('B', 1), 'm_nTotalServiceProviders': ('i', 3)}),
    'last': dict(args=[2], members={'m_bServiceProviderEnumerated': ('B', 1), 'm_nTotalServiceProviders': ('i', 3)}),
    'past-end': dict(args=[3], members={'m_bServiceProviderEnumerated': ('B', 1), 'm_nTotalServiceProviders': ('i', 3)}),
    'negative': dict(args=[-1], members={'m_bServiceProviderEnumerated': ('B', 1), 'm_nTotalServiceProviders': ('i', 3)}),
    'not-enumerated': dict(args=[0], members={'m_bServiceProviderEnumerated': ('B', 0), 'm_nTotalServiceProviders': ('i', 3)}),
    'none': dict(args=[0], members={'m_bServiceProviderEnumerated': ('B', 1), 'm_nTotalServiceProviders': ('i', 0)}),
    'flag-is-returned': dict(args=[1], members={'m_bServiceProviderEnumerated': ('B', 85), 'm_nTotalServiceProviders': ('i', 3)}),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ('i',))
    return member_fixture.record_changes(m, CASE)

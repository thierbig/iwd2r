"""0x7A5760 CNetwork::SelectModemAddress.

Gates: m_bModemEnumerated (+0x9F) non-zero, 0 <= n < m_nTotalModemAddresses
(+0xA6, signed).  Then m_nModemAddress (+0xA2) = n and m_bModemAddressSelected
(+0xA0) = 1.  On success AL still holds the m_bModemEnumerated byte read at
0x7A5760, so that byte is the result (`flag-is-returned`); ours gave TRUE.
"""
import member_fixture

CASE = {
    'name': 'CNetwork::SelectModemAddress',
    'short': 'select a modem address',
    'exe': 0x7A5760,
    'ours': ('map', '?SelectModemAddress@CNetwork@@QAEEH@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bModemEnumerated', 'm_nTotalModemAddresses'),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}

SETS = {
    'first': dict(args=[0], members={'m_bModemEnumerated': ('B', 1), 'm_nTotalModemAddresses': ('i', 3)}),
    'last': dict(args=[2], members={'m_bModemEnumerated': ('B', 1), 'm_nTotalModemAddresses': ('i', 3)}),
    'past-end': dict(args=[3], members={'m_bModemEnumerated': ('B', 1), 'm_nTotalModemAddresses': ('i', 3)}),
    'negative': dict(args=[-1], members={'m_bModemEnumerated': ('B', 1), 'm_nTotalModemAddresses': ('i', 3)}),
    'not-enumerated': dict(args=[0], members={'m_bModemEnumerated': ('B', 0), 'm_nTotalModemAddresses': ('i', 3)}),
    'none': dict(args=[0], members={'m_bModemEnumerated': ('B', 1), 'm_nTotalModemAddresses': ('i', 0)}),
    'flag-is-returned': dict(args=[1], members={'m_bModemEnumerated': ('B', 85), 'm_nTotalModemAddresses': ('i', 3)}),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ('i',))
    return member_fixture.record_changes(m, CASE)

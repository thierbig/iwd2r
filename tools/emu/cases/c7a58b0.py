"""0x7A58B0 CNetwork::UnselectModemAddress.

m_bModemAddressSelected (+0xA0) = 0, m_nModemAddress (+0xA2) = -1.
"""
import member_fixture

CASE = {
    'name': 'CNetwork::UnselectModemAddress',
    'short': 'clear the modem selection',
    'exe': 0x7A58B0,
    'ours': ('map', '?UnselectModemAddress@CNetwork@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bModemAddressSelected', 'm_nModemAddress'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {},
}

SETS = {
    'selected': dict(members={'m_bModemAddressSelected': ('B', 1), 'm_nModemAddress': ('i', 3)}),
    'untouched': {},
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ())
    return member_fixture.record_changes(m, CASE)

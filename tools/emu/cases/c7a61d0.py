"""Case 0x7A61D0 -- CNetwork::sub_7A61D0().

exe: `mov al,1 / ret`.  The object is filled so that a read of any flag
would show.
"""
import network_fixture

CASE = {
    'name': 'CNetwork::sub_7A61D0',
    'short': 'constant TRUE',
    'exe': 0x7A61D0,
    'ours': ('map', '?sub_7A61D0@CNetwork@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bSessionEnumerated', 'm_bConnectionEstablished'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, inp)
    return m


SETS = {
    'closed': dict(m_bSessionEnumerated=0, m_bConnectionEstablished=0),
    'open': dict(m_bSessionEnumerated=1, m_bConnectionEstablished=1),
}

"""0x452B50 CNetwork::GetSessionOpen.

exe: `mov al,[ecx+0x6e0]` / `ret`: the byte itself, not a normalised boolean.
The neighbouring bytes hold 0xEE.
"""
import member_fixture

CASE = {
    'name': 'CNetwork::GetSessionOpen',
    'short': 'm_bConnectionEstablished',
    'exe': 0x452B50,
    'ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bConnectionEstablished',),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}

SETS = {
    'no': dict(members={'m_bConnectionEstablished': ('B', 0)}),
    'yes': dict(members={'m_bConnectionEstablished': ('B', 1)}),
    'other': dict(members={'m_bConnectionEstablished': ('B', 0x80)}),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ())
    return member_fixture.record_changes(m, CASE)

"""0x452B60 CNetwork::GetSessionHosting.

exe: `mov al,[ecx+0x6e1]` / `ret`: the byte itself, not a normalised boolean.
The neighbouring bytes hold 0xEE.
"""
import member_fixture

CASE = {
    'name': 'CNetwork::GetSessionHosting',
    'short': 'm_bIsHost',
    'exe': 0x452B60,
    'ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bIsHost',),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}

SETS = {
    'no': dict(members={'m_bIsHost': ('B', 0)}),
    'yes': dict(members={'m_bIsHost': ('B', 1)}),
    'other': dict(members={'m_bIsHost': ('B', 0x80)}),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ())
    return member_fixture.record_changes(m, CASE)

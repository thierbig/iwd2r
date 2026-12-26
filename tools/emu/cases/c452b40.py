"""0x452B40 CNetwork::GetServiceProvider.

exe: `mov eax,[ecx+0x1c]` / `ret`.
"""
import member_fixture

CASE = {
    'name': 'CNetwork::GetServiceProvider',
    'short': 'm_nServiceProvider',
    'exe': 0x452B40,
    'ours': ('map', '?GetServiceProvider@CNetwork@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_nServiceProvider',),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}

SETS = {
    'none': dict(members={'m_nServiceProvider': ('i', -1)}),
    'zero': dict(members={'m_nServiceProvider': ('i', 0)}),
    'wide': dict(members={'m_nServiceProvider': ('I', 0x12345678)}),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ())
    return member_fixture.record_changes(m, CASE)

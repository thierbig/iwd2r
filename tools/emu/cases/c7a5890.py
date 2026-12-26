"""0x7A5890 CNetwork::SetSerialPort.

`cmp eax,1` / `jb`, `cmp eax,4` / `ja`: ports 1 to 4 are stored at +0x102 and
give TRUE; the rest store nothing and give FALSE.  Ours took only port 0.
"""
import member_fixture

CASE = {
    'name': 'CNetwork::SetSerialPort',
    'short': 'ports 1 to 4',
    'exe': 0x7A5890,
    'ours': ('map', '?SetSerialPort@CNetwork@@QAEEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}

SETS = {
    '0': dict(args=[0x0]),
    '1': dict(args=[0x1]),
    '2': dict(args=[0x2]),
    '3': dict(args=[0x3]),
    '4': dict(args=[0x4]),
    '5': dict(args=[0x5]),
    '0x80000001': dict(args=[0x80000001]),
    '0xffffffff': dict(args=[0xffffffff]),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ('I',))
    return member_fixture.record_changes(m, CASE)

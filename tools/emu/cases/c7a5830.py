"""0x7A5830 CNetwork::SetSerialBaudRate.

The compare tree at 0x7A5834-0x7A5878 accepts 0x3840, 0x4B00, 0x9600, 0xDAC0,
0xE100, 0x1C200, 0x1F400 and 0x3E800; those are stored at +0x106 and give TRUE,
anything else stores nothing and gives FALSE.  One refused value sits in each
gap of the tree.
"""
import member_fixture

CASE = {
    'name': 'CNetwork::SetSerialBaudRate',
    'short': 'the eight accepted rates',
    'exe': 0x7A5830,
    'ours': ('map', '?SetSerialBaudRate@CNetwork@@QAEEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}

SETS = {
    '14400': dict(args=[14400]),
    '19200': dict(args=[19200]),
    '38400': dict(args=[38400]),
    '56000': dict(args=[56000]),
    '57600': dict(args=[57600]),
    '115200': dict(args=[115200]),
    '128000': dict(args=[128000]),
    '256000': dict(args=[256000]),
    'no-0': dict(args=[0]),
    'no-9600': dict(args=[9600]),
    'no-28800': dict(args=[28800]),
    'no-38401': dict(args=[38401]),
    'no-56001': dict(args=[56001]),
    'no-57601': dict(args=[57601]),
    'no-115201': dict(args=[115201]),
    'no-128001': dict(args=[128001]),
    'no-4294967295': dict(args=[4294967295]),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ('I',))
    return member_fixture.record_changes(m, CASE)

"""0x788CD0 CDimm::Suspend

Counts +0xE6 up and always returns 1; only a count above 0 (signed `jle`,
0x788CE4) also bumps the WORD +8 and sets +4.
"""
import struct

CASE = {
    'name': 'CDimm::Suspend',
    'short': 'CDimm::Suspend',
    'exe': 0x788CD0,
    'ours': ('map', '?Suspend@CDimm@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0xea,
    'members': ('field_4', 'field_8', 'field_E6'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx, {
        'field_4': struct.pack('<i', 0), 'field_8': struct.pack('<h', inp['f8']),
        'field_E6': struct.pack('<i', inp['count'])})
    return m


SETS = {
    'resumed':  dict(count=0, f8=3),
    'below':    dict(count=-1, f8=3),            # -1 -> 0: not suspended yet
    'negative': dict(count=-5, f8=3),
    'nested':   dict(count=4, f8=-1),            # the WORD at +8 wraps on its own
}

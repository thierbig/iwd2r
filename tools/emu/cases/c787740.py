"""0x787740 CDimm::MemoryAlmostFull

used (+0xDA) + 1200000 (0x124F80) against the limit (+0xD6), as an unsigned
compare (`cmp/sbb/neg`, 0x787751): true only above, not at, the limit.
"""
import struct

CASE = {
    'name': 'CDimm::MemoryAlmostFull',
    'short': 'CDimm::MemoryAlmostFull',
    'exe': 0x787740,
    'ours': ('map', '?MemoryAlmostFull@CDimm@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0xea,
    'members': ('field_D6', 'field_DA'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx, {
        'field_D6': struct.pack('<I', inp['limit']),
        'field_DA': struct.pack('<I', inp['used'])})
    return m


SETS = {
    'empty':    dict(limit=64000000, used=0),
    'equal':    dict(limit=64000000, used=62800000),
    'over':     dict(limit=64000000, used=62800001),
    'unsigned': dict(limit=0x90000000, used=0x10000000),
    'wraps':    dict(limit=64000000, used=0xFFFFFFFF),
}

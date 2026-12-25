"""0x7A8060 CNetwork::FetchSpecificMessage(player, type, subtype, size&).

The visible player of that name (none for an empty name) must have an
initialized window (+0x79A + 0x88n, exactly 1) that holds a complete message of
the type; it is taken out and its size goes straight to the caller's `size`
(`push edi` 0x7A8100).  A compressed one is unpacked by 0x7A86E0, which gets the
same `size` reference, and the packed block is freed.

Ours received the size in a local of its own and never set the caller's.

CheckIncomingQueueSpecific, RemoveFromIncomingQueueSpecific (their own cases:
0x7A2370, 0x7A3380) and UncompressMessage are models that record their
arguments; the remover's three other references are the caller's locals and are
left out of the record.  The lookup of the name runs for real; its odd cases (a
hidden namesake) belong to 0x7A7360.
"""
import struct

import lib_model

CASE = {
    'name': 'CNetwork::FetchSpecificMessage',
    'short': 'take a message of one type from one player',
    'exe': 0x7A8060,
    'ours': ('map', '?FetchSpecificMessage@CNetwork@@QAEPAEABVCString@@EEAAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_psPlayerName', 'm_pbPlayerVisible', 'm_pSlidingWindow'),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {
        **lib_model.extra('cstring', 'mem'),
        'check_orig': 0x7A2370,
        'check_ours': ('map', '?CheckIncomingQueueSpecific@CNetworkWindow@@QAEEEE@Z'),
        'take_orig': 0x7A3380,
        'take_ours': ('map', '?RemoveFromIncomingQueueSpecific@CNetworkWindow@@QAEPAEEEAAI00AAE@Z'),
        'unpack_orig': 0x7A86E0,
        'unpack_ours': ('map', '?UncompressMessage@CNetwork@@QAEPAEPAEAAI@Z'),
    },
}

NAMES = [b'Ann', b'Bob', b'', b'Bob', b'', b'Eve']
SETS = {
    'plain': dict(player=b'Ann'),
    'packed': dict(player=b'Bob', packed=1),
    'packed-any-byte': dict(player=b'Eve', packed=0x80),
    'last-player': dict(player=b'Eve'),
    'hidden': dict(player=b'Ann', visible=[0, 1, 1, 1, 1, 1]),
    'case': dict(player=b'ANN'),
    'no-name': dict(player=b''),
    'window-closed': dict(player=b'Ann', window=0),
    'window-not-one': dict(player=b'Ann', window=2),
    'nothing-waiting': dict(player=b'Ann', waiting=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    BLK_PTR[0] = BLK_LO
    this, size = blk_alloc(CASE['this_size']), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('player', blk_alloc(4), 4, 'ref'), ('type', blk_alloc(4), 4, 'val'),
                 ('subtype', blk_alloc(4), 4, 'val'), ('size', size, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    off = ctx['off'][side]
    m.set_arg('player', 0, pack('<I', lib.new_chars(inp['player'])))
    m.set_arg('type', 0, b'\x4D\xCC\xCC\xCC')
    m.set_arg('subtype', 0, b'\x8A\xCC\xCC\xCC')
    m.set_arg('size', 0, b'\xEE\xEE\xEE\xEE')
    m.set_this(off['m_psPlayerName'], pack('<6I', *[lib.new_chars(n) for n in NAMES]))
    m.set_this(off['m_pbPlayerVisible'], bytes(inp.get('visible', [1] * 6)))
    for i in range(6):
        m.set_this(off['m_pSlidingWindow'] + 0x88 * i, bytes([inp.get('window', 1)]))

    packed, unpacked = lib.big_block(0x20), lib.big_block(0x20)
    lib.blocks[packed] = 'message'

    def store_size(value):
        m.uc.mem_write(size, pack('<I', value))
        m._rec_write(size, 4, value)

    def check(_m, a):
        return 0xCCCCCC00 | inp.get('waiting', 1), [hex(a[0] - this), a[1] & 0xFF, a[2] & 0xFF]

    def take(_m, a):
        if a[5] == size:
            store_size(0x123)
        m.uc.mem_write(a[6], bytes([inp.get('packed', 0)]))
        return packed, [hex(a[0] - this), a[1] & 0xFF, a[2] & 0xFF, a[5] == size]

    def unpack(_m, a):
        if a[2] == size:
            store_size(0x456)
        return unpacked, [a[0] == this, a[1] == packed, a[2] == size]

    for name, nargs, action in (('check', 2, check), ('take', 6, take), ('unpack', 2, unpack)):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{name}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})
    return m

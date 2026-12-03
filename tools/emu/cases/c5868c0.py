"""0x5868C0 CProjectileAreaPoints::Point::Point(x, y, bTaken) [thiscall ctor].

Three stores, no calls (vanilla: [ecx]=x, [ecx+4]=y, byte [ecx+8]=bTaken;
ours src/CProjectileArea.cpp:1735 the same).  Trivially layout-identical
both sides (x 0000 / y 0004 / m_bTaken 0008, sizeof 0xC with the tail
pad), so offsets stay literal and there is no field map -- the case pins
the raw store sequence: x and y as dwords, m_bTaken as a single byte
(the upper bits of the pushed BYTE argument never reach memory).

Returns 'ptr' -- both sides are MSVC ctors that hand `this` back in EAX.
"""

CASE = {
    'name': 'CProjectileAreaPoints::Point::Point',
    'short': 'ProjectilePoints::Point::Point',
    'exe': 0x5868C0,
    'ours': 'CProjectileAreaPoints::Point::Point',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 12,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(12)
    x = blk_alloc(4)
    y = blk_alloc(4)
    taken = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 12,
                [('x', x, 4, 'val'), ('y', y, 4, 'val'),
                 ('bTaken', taken, 4, 'val')])
    import struct
    m.set_arg('x', 0, struct.pack('<i', inp['x']))
    m.set_arg('y', 0, struct.pack('<i', inp['y']))
    m.set_arg('bTaken', 0, struct.pack('<I', inp['bTaken']))
    return m


SETS = {
    # ordinary mid-game point, taken
    'set1-basic': dict(x=100, y=200, bTaken=1),
    # all-zero
    'set2-zero': dict(x=0, y=0, bTaken=0),
    # negative coordinates, taken clear
    'set3-negative': dict(x=-1, y=-2147483648, bTaken=0),
    # INT_MAX coordinates, all-ones taken byte
    'set4-max': dict(x=2147483647, y=2147483647, bTaken=0xFF),
    # taken with the sign bit set -- byte store must keep 0x80 exactly
    'set5-byte-high': dict(x=-5000, y=5000, bTaken=0x80),
}

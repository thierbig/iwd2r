"""0x7A7220 CNetwork::GetPlayerID(INT nPlayerNumber) -> PLAYER_ID.

Slots 0-5 only. For any other number the exe indexes past the three tables;
FindPlayerLocationByID answers -1 for an unknown player and several message
handlers pass that on. Ours answers as for a hidden player: a deliberate
difference, tested by tests/test_network.cpp.
"""
import struct

CASE = {
    'name': 'CNetwork::GetPlayerID',
    'short': 'the id of a visible player, else 0',
    'exe': 0x7A7220,
    'ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_psPlayerName', 'm_pPlayerID', 'm_pbPlayerVisible'),
    'field_mapped': False,
    'extra': {},
    'image': [],
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    num = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nPlayerNumber', num, 4, 'val')])
    off = ctx['off'][side]
    m.set_arg('nPlayerNumber', 0, struct.pack('<i', inp['n']))
    for i in range(6):
        m.set_this(off['m_pPlayerID'] + 4 * i, struct.pack('<I', 0x1100 + i))
        m.set_this(off['m_pbPlayerVisible'] + i, struct.pack('<B', inp['visible'][i]))
    return m


SETS = {
    'first': dict(n=0, visible=(1, 0, 0, 0, 0, 0)),
    'first-hidden': dict(n=0, visible=(0, 1, 1, 1, 1, 1)),
    'last': dict(n=5, visible=(0, 0, 0, 0, 0, 1)),
    'last-hidden': dict(n=5, visible=(1, 1, 1, 1, 1, 0)),
    # the exe compares with 1, not with 0
    'flag-2': dict(n=3, visible=(0, 0, 0, 2, 0, 0)),
}

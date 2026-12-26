"""0x7A7240 CNetwork::GetPlayerName(INT nPlayerNumber, CString& sPlayerName).

Slots 0-5 only. For any other number the exe indexes past the three tables;
FindPlayerLocationByID answers -1 for an unknown player and several message
handlers pass that on. Ours answers as for a hidden player: a deliberate
difference, tested by tests/test_network.cpp.

Both CString assignments are stubbed, with the target, the source slot
(this+0x736 + 4n) and the literal's text compared.
"""
import struct

CASE = {
    'name': 'CNetwork::GetPlayerName',
    'short': 'the name of a visible player, else ""',
    'exe': 0x7A7240,
    'ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_psPlayerName', 'm_pPlayerID', 'm_pbPlayerVisible'),
    'field_mapped': False,
    'extra': {
        'assign_orig': 0x7FCD07,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'assignsz_orig': 0x7FCD57,
        'assignsz_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    },
    'image': [],
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    num, name = blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nPlayerNumber', num, 4, 'val'), ('sPlayerName', name, 4, 'ref')])
    off = ctx['off'][side]
    m.set_arg('nPlayerNumber', 0, struct.pack('<i', inp['n']))
    for i in range(6):
        m.set_this(off['m_pPlayerID'] + 4 * i, struct.pack('<I', 0x1100 + i))
        m.set_this(off['m_pbPlayerVisible'] + i, struct.pack('<B', inp['visible'][i]))
    for key, cstr in (('assign', None), ('assignsz', [None, True])):
        m.add_stub({'name': 'CString::' + key, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_cstr': cstr, 'ret': 'ecx',
                    'default': {'ret': 0}})
    return m


SETS = {
    'first': dict(n=0, visible=(1, 0, 0, 0, 0, 0)),
    'first-hidden': dict(n=0, visible=(0, 1, 1, 1, 1, 1)),
    'last': dict(n=5, visible=(0, 0, 0, 0, 0, 1)),
    'last-hidden': dict(n=5, visible=(1, 1, 1, 1, 1, 0)),
    # the exe compares with 1, not with 0
    'flag-2': dict(n=3, visible=(0, 0, 0, 2, 0, 0)),
}

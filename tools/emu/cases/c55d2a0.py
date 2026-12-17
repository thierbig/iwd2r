"""0x55D2A0 CGameAnimationType84EEB8::IsMirroring().

Three-instruction compare (survey-101c row 0x55d2a0): movzx ax,[this+
0x5E6]; cmp WORD [this+0x5E4],ax; setg -- m_currentBamDirection >
m_extendDirectionTest, signed on the zero-extended BYTE.  Pure field
read: no calls, no writes, nothing stubbed.  The pair is planted at the
offset pair (exe 0x5E4/0x5E6, ours 0x5DE/0x5E0 -- the class's -6 shift,
asserted live from the PDB) and the return is pinned by the sets: gt /
lt / equal / negative SHORT (equal and negative both give 0 through
setg's strict >).
"""

import struct

CASE = {
    'name': 'CGameAnimationType84EEB8::IsMirroring',
    'short': 'CGameAnimationType84EEB8::IsMirroring',
    'exe': 0x55d2a0,
    'ours': ('map', '?IsMirroring@CGameAnimationType84EEB8@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType84EEB8',
    'this_size': 0x680,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, CASE['this_class'])
        dir_off = offs['m_currentBamDirection'][0]
        ext_off = offs['m_extendDirectionTest'][0]
        assert (dir_off, ext_off) == (0x5DE, 0x5E0), (hex(dir_off), hex(ext_off))
    else:
        dir_off, ext_off = 0x5E4, 0x5E6
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.uc.mem_write(this + dir_off, struct.pack('<h', inp['dir']))
    m.uc.mem_write(this + ext_off, struct.pack('<B', inp['ext']))
    return m


SETS = {
    'gt': dict(dir=3, ext=1),
    'lt': dict(dir=1, ext=3),
    'eq': dict(dir=2, ext=2),
    'neg': dict(dir=-2, ext=0),
}

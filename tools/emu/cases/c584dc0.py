"""0x584DC0 IcewindMisc::IsBlind(CGameSprite*) -> BOOLEAN [static, cdecl].

Exe: test 0x40000 (STATE_BLIND) in [pSprite+0x5bc] (m_baseStats.m_generalState),
then in [pSprite+0x920] (m_derivedStats.m_generalState); TRUE when either has it.

Fixture: a sprite blob filled with a per-set decoy byte, then the fields under
test at each side's own offsets (exe literals, ours from the PDB).  The body
makes no calls on either side.  Neither side checks pSprite for NULL.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsBlind',
    'short': 'IsBlind',
    'exe': 0x584DC0,
    'ours': ('map', '?IsBlind@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


# exe literals, sprite-relative
_EXE = {'base': 0x5BC, 'derived': 0x920}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    spr = blk_alloc(0x5100)
    cell = blk_alloc(4)
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        o = layout.our_offsets
        off = {
            'base': (o(pdb, 'CGameSprite')['m_baseStats'][0]
                     + o(pdb, 'CCreatureFileHeader')['m_generalState'][0]),
            'derived': (o(pdb, 'CGameSprite')['m_derivedStats'][0]
                        + o(pdb, 'CDerivedStats')['m_generalState'][0]),
        }
    else:
        off = _EXE

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5100,
                [('pSprite', cell, 4, 'val')])
    m.uc.mem_write(cell, struct.pack('<I', spr))
    # decoy everywhere, then the fields under test
    m.uc.mem_write(spr, bytes([inp['decoy']]) * 0x5100)
    m.uc.mem_write(spr + off['base'], struct.pack('<I', inp['base']))
    m.uc.mem_write(spr + off['derived'], struct.pack('<I', inp['derived']))
    return m


SETS = {
    'neither': {'base': 0, 'derived': 0, 'decoy': 255},
    'base': {'base': 262144, 'derived': 0, 'decoy': 0},
    'derived': {'base': 0, 'derived': 262144, 'decoy': 0},
    'both': {'base': 262144, 'derived': 262144, 'decoy': 0},
    'every-other-state': {'base': 4294705151, 'derived': 4294705151, 'decoy': 255},
    'neighbour-bits': {'base': 131072, 'derived': 524288, 'decoy': 255},
}

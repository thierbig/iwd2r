"""0x5851D0 IcewindMisc::IsDead(CGameSprite*) -> BOOLEAN [static, cdecl].

Exe: [pSprite+0x920] (m_derivedStats.m_generalState): test ah,8 (0x800
STATE_DEAD), then test al,0xc0 (0x40 | 0x80, the frozen and stone deaths).

Fixture: a sprite blob filled with a per-set decoy byte, then the fields under
test at each side's own offsets (exe literals, ours from the PDB).  The body
makes no calls on either side.  Neither side checks pSprite for NULL.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsDead',
    'short': 'IsDead',
    'exe': 0x5851D0,
    'ours': ('map', '?IsDead@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


# exe literals, sprite-relative
_EXE = {'derived': 0x920}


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
    m.uc.mem_write(spr + off['derived'], struct.pack('<I', inp['derived']))
    return m


SETS = {
    'alive': {'derived': 0, 'decoy': 255},
    'dead': {'derived': 2048, 'decoy': 0},
    'bit-6': {'derived': 64, 'decoy': 0},
    'bit-7': {'derived': 128, 'decoy': 0},
    'all-three': {'derived': 2240, 'decoy': 0},
    'every-other-state': {'derived': 4294965055, 'decoy': 255},
    'neighbour-bits': {'derived': 5408, 'decoy': 255},
}

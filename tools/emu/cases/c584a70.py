"""0x584A70 IcewindMisc::IsImmuneToCold(CGameSprite*) -> BOOLEAN [static, cdecl].

Exe: cmp word [pSprite+0x944] (m_derivedStats.m_nResistCold), 0x64; setge al --
a signed 16-bit compare.

Fixture: a sprite blob filled with a per-set decoy byte, then the fields under
test at each side's own offsets (exe literals, ours from the PDB).  The body
makes no calls on either side.  Neither side checks pSprite for NULL.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsImmuneToCold',
    'short': 'IsImmuneToCold',
    'exe': 0x584A70,
    'ours': ('map', '?IsImmuneToCold@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


# exe literals, sprite-relative
_EXE = {'v': 0x944}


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
            'v': (o(pdb, 'CGameSprite')['m_derivedStats'][0]
                  + o(pdb, 'CDerivedStats')['m_nResistCold'][0]),
        }
    else:
        off = _EXE

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5100,
                [('pSprite', cell, 4, 'val')])
    m.uc.mem_write(cell, struct.pack('<I', spr))
    # decoy everywhere, then the fields under test
    m.uc.mem_write(spr, bytes([inp['decoy']]) * 0x5100)
    m.uc.mem_write(spr + off['v'], struct.pack('<h', inp['value']))
    return m


SETS = {
    '99': {'value': 99, 'decoy': 127},
    '100': {'value': 100, 'decoy': 0},
    '101': {'value': 101, 'decoy': 0},
    'zero': {'value': 0, 'decoy': 127},
    'minus-1': {'value': -1, 'decoy': 127},
    'max': {'value': 32767, 'decoy': 0},
    'min': {'value': -32768, 'decoy': 127},
}

"""0x584E10 IcewindMisc::IsMinotaur(CGameSprite*) -> BOOLEAN [static, cdecl].

Exe: [pSprite+0x50f0] (m_animation.m_animation), cmp word [that+4]
(m_animationID), 0xe708; sete al.

Fixture: a sprite blob whose animation pointer (each side's own offset) points
at a type block; the words around the id hold a decoy.  No calls on either
side.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsMinotaur',
    'short': 'IsMinotaur',
    'exe': 0x584E10,
    'ours': ('map', '?IsMinotaur@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    spr = blk_alloc(0x5100)
    anim = blk_alloc(0x10)
    cell = blk_alloc(4)
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        o = layout.our_offsets
        ptr = (o(pdb, 'CGameSprite')['m_animation'][0]
               + o(pdb, 'CGameAnimation')['m_animation'][0])
        idoff = o(pdb, 'CGameAnimationType')['m_animationID'][0]
    else:
        ptr, idoff = 0x50F0, 4

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5100,
                [('pSprite', cell, 4, 'val')])
    m.uc.mem_write(cell, struct.pack('<I', spr))
    m.uc.mem_write(spr + ptr, struct.pack('<I', anim))
    m.uc.mem_write(anim, struct.pack('<H', inp['decoy']) * 8)
    m.uc.mem_write(anim + idoff, struct.pack('<H', inp['value']))
    return m


SETS = {
    'minotaur': {'value': 59144, 'decoy': 0},
    'below': {'value': 59143, 'decoy': 59144},
    'above': {'value': 59145, 'decoy': 59144},
    'low-byte-only': {'value': 8, 'decoy': 59144},
    'zero': {'value': 0, 'decoy': 59144},
}

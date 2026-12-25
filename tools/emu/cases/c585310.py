"""0x585310 IcewindMisc::sub_585310(CGameSprite*) -> BOOLEAN [static, cdecl].

Exe: call [vtable+0x10] = GetAIType, read the byte at +4 (m_nEnemyAlly),
cmp [0x847c3b] = 0x1e (EA_GOODCUTOFF) with it, sbb al,al / inc al: TRUE when
the value is <= 30, unsigned.

Fixture: a sprite blob whose synthetic vtable answers slot +0x10 (GetAIType)
with a seeded block and trips on every other slot.  The field under test is
seeded per set and every other byte of the block holds a decoy that would
flip the answer.  Neither side checks pSprite for NULL.
"""

import struct

CASE = {
    'name': 'IcewindMisc::sub_585310',
    'short': 'sub_585310',
    'exe': 0x585310,
    'ours': ('map', '?sub_585310@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


# exe literal: m_nEnemyAlly inside the GetAIType result block.
_EXE_FIELD = 0x4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    spr = blk_alloc(0x100)      # fake CGameSprite (vtable pointer only)
    vt = blk_alloc(0x40)
    ai = blk_alloc(0x40)        # the CAIObjectType GetAIType returns
    cell = blk_alloc(4)
    aiv, trip = STUB_PAGE + 0x400, STUB_PAGE + 0x440

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CAIObjectType')['m_nEnemyAlly'][0]
    else:
        off = _EXE_FIELD

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x100,
                [('pSprite', cell, 4, 'val')])
    m.uc.mem_write(cell, struct.pack('<I', spr))
    # every other byte of the block holds the decoy, so reading a
    # neighbouring field gives the opposite answer
    m.uc.mem_write(ai, bytes([inp['decoy']]) * 0x3C)
    m.uc.mem_write(ai + off, struct.pack('<B', inp['value']))
    m.uc.mem_write(spr, struct.pack('<I', vt))
    for k in range(16):
        m.uc.mem_write(vt + 4 * k, struct.pack('<I', trip))
    m.uc.mem_write(vt + 0x10, struct.pack('<I', aiv))
    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': aiv, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': ai}})
    m.add_stub({'name': 'unhooked vtable slot', 'kind': 'code',
                'addr': trip, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    return m


SETS = {
    'zero': {'value': 0, 'decoy': 255},
    'pc': {'value': 2, 'decoy': 255},
    'below-cutoff': {'value': 29, 'decoy': 255},
    'cutoff': {'value': 30, 'decoy': 255},
    'above-cutoff': {'value': 31, 'decoy': 0},
    'neutral': {'value': 128, 'decoy': 0},
    'enemy': {'value': 255, 'decoy': 0},
}

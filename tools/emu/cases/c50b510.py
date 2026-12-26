"""0x50B510 CMessageSpriteEquipment::CMessageSpriteEquipment(pSprite, caller, target).

Exe body: base-CMessage vptr, caller -> this+8 / target -> this+4
(out-of-line base ctor), CGameSpriteEquipment member ctor (0x7123F0),
final vptr, then if pSprite: 51-dword copy pSprite+0x4AD8 (m_equipment,
exe inlines GetEquipment) -> this+0xC, byte equip+0xCC (m_selectedWeapon)
-> this+0xD8, word equip+0xCE (m_selectedWeaponAbility) -> this+0xDA,
byte pSprite+0x4C68 (m_nWeaponSet) -> this+0xE0; unconditional
this+0xDC (m_pSprite) = 0 on both paths.  ret 0xC.

Ours (src/CMessage.cpp CMessageSpriteEquipment ctor) matches: out-of-line
base ctor / member ctor / GetEquipment calls via ILT, same loop, same
byte/word/weapon-set copies, same unconditional m_pSprite zeroing.

Fixture: fake CGameSprite blob with planted equipment; ours-side layout
asserts tie our PDB offsets to the exe constants (m_equipment 0x4AD8,
m_items 0, m_selectedWeapon 0xCC, m_selectedWeaponAbility 0xCE,
m_pSprite 0xD0, m_nWeaponSet 0x4C68).  vtable stores zapped (vptr_norm).
The CGameSpriteEquipment member ctor runs unconditionally on both sides
-- stubbed COMPARED no-op (exe 0x7123F0 vs ours ??0CGameSpriteEquipment@@
QAE@XZ, c597e20 pattern).  Ours-only GetEquipment stubbed inline_ok
returning sprite + our m_equipment offset (exe inlines it -- c403f10
single-side precedent).  The base CMessage ctor runs REAL on both sides
(tiny 3-store ctor, Task-184 free-tripwire precedent).  The m_pSprite
slot is preseeded 0xBEEF0000 on the hit set so the final-state compare
proves the explicit zeroing ran rather than untouched memory.

this is 0xE4 (m_nWeaponSet at 0xE0).  Returns 'ptr' (this).
"""

import struct
from pathlib import Path

THIS_SIZE = 0xE4

CASE = {
    'name': 'CMessageSpriteEquipment::CMessageSpriteEquipment',
    'short': 'CMessageSpriteEquipment ctor copies equipment + weapon set',
    'exe': 0x50B510,
    'ours': 'CMessageSpriteEquipment::CMessageSpriteEquipment',
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteEquipment',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_sourceId', 'm_equipment', 'm_nWeaponSet'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {
        'getequip_ours': ('map', '?GetEquipment@CGameSprite@@QAEPAVCGameSpriteEquipment@@XZ'),
        'memctor_orig': 0x7123F0,
        'memctor_ours': ('map', '??0CGameSpriteEquipment@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    equip_base = 0x4AD8   # exe: pSprite+0x4AD8 is m_equipment (decompile)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cg = layout.our_offsets(pdb, 'CGameSprite')
        ce = layout.our_offsets(pdb, 'CGameSpriteEquipment')
        # exe constants the ctor reads inline (0x50B510 decompile)
        assert cg['m_equipment'][0] == equip_base
        assert cg['m_nWeaponSet'][0] == 0x4C68
        assert ce['m_items'][0] == 0
        assert ce['m_selectedWeapon'][0] == 0xCC
        assert ce['m_selectedWeaponAbility'][0] == 0xCE
        assert ce['m_pSprite'][0] == 0xD0
        equip_base = cg['m_equipment'][0]

    this = blk_alloc(THIS_SIZE)
    sprite = blk_alloc(0x4D00)
    equip = sprite + equip_base
    pcell = blk_alloc(4)
    ccell = blk_alloc(4)
    tcell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('pSprite', pcell, 4, 'val'),
                 ('caller', ccell, 4, 'val'),
                 ('target', tcell, 4, 'val')])
    m.uc.mem_write(pcell, struct.pack('<I', sprite if inp['psprite'] else 0))
    m.uc.mem_write(ccell, struct.pack('<I', inp['caller'] & 0xFFFFFFFF))
    m.uc.mem_write(tcell, struct.pack('<I', inp['target'] & 0xFFFFFFFF))
    if inp['psprite']:
        for i in range(51):
            m.uc.mem_write(equip + 4 * i,
                       struct.pack('<I', (inp['itembase'] + i) & 0xFFFFFFFF))
        m.uc.mem_write(equip + 0xCC, struct.pack('<B', inp['sw']))
        m.uc.mem_write(equip + 0xCE, struct.pack('<H', inp['swa']))
        m.uc.mem_write(sprite + 0x4C68, struct.pack('<B', inp['wset']))
        # overwrite witness: ctor must zero m_pSprite explicitly
        m.uc.mem_write(equip + 0xD0, struct.pack('<I', 0xBEEF0000))

    # member ctor: unconditional on both sides -- COMPARED no-op
    m.add_stub({'name': 'CGameSpriteEquipment::CGameSpriteEquipment',
                'kind': 'code', 'addr': addrs['memctor_' + ('ours' if side == 'ours' else 'orig')],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines GetEquipment (reads pSprite+0x4AD8 directly); ours
        # calls it out of line -- single-side inline_ok (c403f10)
        m.add_stub({'name': 'CGameSprite::GetEquipment',
                    'kind': 'code', 'addr': addrs['getequip_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': equip}})
    return m


SETS = {
    # hit path: all planted fields copied into the message
    'set1-copy': dict(psprite=1, caller=0x2C2C, target=0x2D2D,
                      itembase=0x11110000, sw=0x2A, swa=0x2B2B, wset=0x11),
    # NULL sprite: base ctor stores + member ctor + m_pSprite = 0 only
    'set2-null': dict(psprite=0, caller=7, target=8,
                      itembase=0, sw=0, swa=0, wset=0),
    # hit path with extreme ids and 0/0xFF/0xFFFF field values
    'set3-extremes': dict(psprite=1, caller=0xFFFFFFFF, target=0x80000000,
                          itembase=0, sw=0xFF, swa=0xFFFF, wset=0xFF),
}

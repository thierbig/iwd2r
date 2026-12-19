"""0x6D4FC0 CGameAnimationTypeCharacterOld::EquipArmor.

Fixture via tools/emu/equip_fixture.py (CharacterOld derived members drift
+4 for the cells/palette; this-shift -4 keeps embedded cell addresses
identical).  armorLevel < '1' or NULL colors assert; armorLevel >
m_armorMaxCode returns before any call.  Otherwise ClearColorEffects 5/4/0,
m_armorCode store, G1/W2/CA base cells (+G1E/W2E/CAE extends when
MIRROR_BAM is clear), every m_weaponCode bit group (4/8/0x10/0x20/0x40/0x80
and exact 1/2/3) on the a1/a2/a3 base+extend cells, then char palette
SetRange 4,5,0 over the master bitmap.
"""

import struct
import equip_fixture as ef

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::EquipArmor',
    'short': 'CharacterOld::EquipArmor',
    'exe': 0x6D4FC0,
    'ours': ('map',
             '?EquipArmor@CGameAnimationTypeCharacterOld@@UAEXDPAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34B6,
    'members': (
        'm_resRef', 'm_shadowResRef', 'm_heightCode', 'm_heightCodeHelmet',
        'm_armorCode', 'm_armorMaxCode', 'm_weaponCode', 'm_charPalette',
        'm_currentVidCell',
        'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_w2VidCellBase',
        'm_w2VidCellExtend', 'm_caVidCellBase', 'm_caVidCellExtend',
        'm_a1VidCellBase', 'm_a1VidCellExtend', 'm_a2VidCellBase',
        'm_a2VidCellExtend', 'm_a3VidCellBase', 'm_a3VidCellExtend'),
    'field_mapped': True,
    'extra': ef.common_extra(),
    'returns': 'void',
}

_SHIFT_MEMBERS = (
    'm_charPalette', 'm_currentVidCell', 'm_g1VidCellBase',
    'm_g1VidCellExtend', 'm_w2VidCellBase', 'm_w2VidCellExtend',
    'm_caVidCellBase', 'm_caVidCellExtend', 'm_a1VidCellBase',
    'm_a1VidCellExtend', 'm_a2VidCellBase', 'm_a2VidCellExtend',
    'm_a3VidCellBase', 'm_a3VidCellExtend')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine
    BLK_PTR[0] = BLK_LO
    this, a, shift, span = ef.new_this(
        side, ctx, 'm_currentVidCell', CASE['this_size'])
    ef.check_shift(ctx, shift, _SHIFT_MEMBERS)
    args = ef.make_args_blocks([('armorLevel', 4, 'val'),
                                ('colorRangeValues', 4, 'val')])
    m = Machine(side, pe, addrs[side], 'thiscall', this, span, args)
    ef.plant_env(m, side, addrs, ctx, inp)
    off = ctx['off'][side]
    fake_cell = ef.aux(m, 0x100)
    crbuf = ef.aux(m, 0x10)
    ef.set_member_cstr(m, off['m_resRef'], ef.cstr_data(m, b"CA01"))
    ef.set_member_cstr(m, off['m_shadowResRef'],
                       ef.cstr_data(m, b"SHAD"))
    ef.set_member_cstr(m, off['m_heightCode'], ef.cstr_data(m, b"WQL"))
    ef.set_member_cstr(m, off['m_heightCodeHelmet'],
                       ef.cstr_data(m, b"WQM"))
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x10 + i * 6) & 0xFF for i in range(8)]))
    m.set_arg('armorLevel', 0, struct.pack('<I', ord(inp['armor'])))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    pin = dict(inp)
    pin['u8s'] = {'m_weaponCode': inp.get('wc', 0),
                  'm_armorMaxCode': ord(inp.get('maxcode', '4'))}
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, (), 0)
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(armor='4', maxcode='4', wc=0, mirror=0)
SETS = {
    'basic-armor4': dict(_W),
    'armor1': dict(_W, armor='1'),
    'armor5-above-max-returns': dict(_W, armor='5'),
    'mirror-basic': dict(_W, mirror=1),
    'mirror-weapon-all-bits': dict(_W, mirror=1, wc=0xFC),
    'weapon-all-bits': dict(_W, wc=0xFC),
    'weapon-bit4': dict(_W, wc=0x4),
    'weapon-bit8': dict(_W, wc=0x8),
    'weapon-bit10': dict(_W, wc=0x10),
    'weapon-bit20': dict(_W, wc=0x20),
    'weapon-bit40': dict(_W, wc=0x40),
    'weapon-bit80': dict(_W, wc=0x80),
    'weapon-1': dict(_W, wc=1),
    'weapon-2': dict(_W, wc=2),
    'weapon-3': dict(_W, wc=3),
    'weapon-1-with-bits': dict(_W, wc=0x45),
    'assert-armor-low': dict(_W, armor='0'),
    'assert-colors-null': dict(_W, cr_null=1),
}

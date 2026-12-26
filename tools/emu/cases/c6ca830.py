"""0x6CA830 CGameAnimationTypeCharacter::EquipOffHWeapon.

Fixture via tools/emu/equip_fixture.py.  ClearColorEffects 0x25/0x24/0x20;
non-empty resRef: weaponCode becomes 19 only when ((m_weaponCode & 18) == 18
|| m_weaponCode == 4) && m_weaponResRef != "", else 17; A7/A8/A9 on base,
shield and optional helmet cells, G1 shield cell, palette SetRange 0..6,
SequenceSet/FrameSet; empty resRef: code 4 A1/A3/A5 reload, optional weapon
reload when m_weaponResRef != "", a1/a2/a3 shield CancelRequests, optional
helmet reload, g1 shield CancelRequest, NULL current pointers.
"""

import struct
import equip_fixture as ef

CASE = {
    'name': 'CGameAnimationTypeCharacter::EquipOffHWeapon',
    'short': 'Character::EquipOffHWeapon',
    'exe': 0x6CA830,
    'ours': ('map',
             '?EquipOffHWeapon@CGameAnimationTypeCharacter@@QAEXABVCString@@PAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x144E,
    'members': (
        'm_currentVidCell', 'm_currentVidCellShieldBase',
        'm_currentVidCellShield', 'm_currentVidCellHelmetBase',
        'm_weaponResRef', 'm_shieldResRef', 'm_helmetResRef', 'm_heightCode',
        'm_resRef', 'm_armorCode', 'm_weaponCode', 'm_g1VidCellShieldBase',
        'm_a1VidCellShieldBase', 'm_a2VidCellShieldBase',
        'm_a3VidCellShieldBase', 'm_a1VidCellBase', 'm_a2VidCellBase',
        'm_a3VidCellBase', 'm_a1VidCellWeaponBase', 'm_a2VidCellWeaponBase',
        'm_a3VidCellWeaponBase', 'm_a1VidCellHelmetBase',
        'm_a2VidCellHelmetBase', 'm_a3VidCellHelmetBase', 'm_shieldPalette',
        'm_currentBamSequence', 'm_currentBamDirection',
        'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': ef.common_extra(),
    'returns': 'void',
}

_CANCEL_CELLS = ('m_a1VidCellShieldBase', 'm_a2VidCellShieldBase',
                 'm_a3VidCellShieldBase', 'm_g1VidCellShieldBase')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine
    BLK_PTR[0] = BLK_LO
    this, a, shift, span = ef.new_this(
        side, ctx, 'm_currentVidCell', CASE['this_size'])
    args = ef.make_args_blocks([('resRef', 4, 'val'),
                                ('colorRangeValues', 4, 'val')])
    m = Machine(side, pe, addrs[side], 'thiscall', this, span, args)
    ef.plant_env(m, side, addrs, ctx, inp)
    off = ctx['off'][side]
    fake_cell = ef.aux(m, 0x100)
    cancel_obj = ef.aux(m, 0x100)
    crbuf = ef.aux(m, 0x10)
    ef.set_member_cstr(m, off['m_resRef'], ef.cstr_data(m, b"CHMB"))
    ef.set_member_cstr(m, off['m_heightCode'], ef.cstr_data(m, b"WQL"))
    ef.set_member_cstr(m, off['m_weaponResRef'],
                       ef.cstr_data(m, inp.get('weaponres', b"SW01")))
    ef.set_member_cstr(m, off['m_shieldResRef'], ef.cstr_data(m, b"OLD"))
    ef.set_member_cstr(m, off['m_helmetResRef'], ef.cstr_data(m, b"HL01"))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x55 + i * 3) & 0xFF for i in range(8)]))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    ptrs = {
        'm_currentVidCellHelmetBase': (
            'm_g1VidCellHelmetBase' if inp.get('helmet') else 0),
    }
    pin = dict(inp)
    pin['ptrs'] = ptrs
    pin['u16s'] = {'m_currentBamSequence': inp.get('seq', 0),
                   'm_currentBamDirection': inp.get('dir', 0)}
    pin['u8s'] = {'m_extendDirectionTest': inp.get('ext', 0),
                  'm_weaponCode': inp.get('wc', 0),
                  'm_armorCode': ord('1')}
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, _CANCEL_CELLS,
                   cancel_obj)
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(resref=b'SH01', weaponres=b'SW01', wc=4, helmet=0, seq=3, dir=2,
          ext=15, frame=7)
SETS = {
    'wc4-weapon-dual': dict(_W),
    'wc18-weapon-dual': dict(_W, wc=18, helmet=1),
    'wc19-weapon-dual': dict(_W, wc=19, dir=16, ext=15, seq=5, frame=12),
    'wc18-weaponres-empty': dict(_W, wc=18, weaponres=b''),
    'wc4-weaponres-empty': dict(_W, wc=4, weaponres=b''),
    'wc17-weapon': dict(_W, wc=17, helmet=1),
    'wc3-weapon': dict(_W, wc=3),
    'nores-reload-weapon': dict(_W, resref=b'', helmet=1),
    'nores-reload-idle': dict(_W, resref=b'', weaponres=b''),
    'nores-reload-cancel': dict(_W, resref=b'', cancel_live=1),
    'nores-idle-cancel': dict(_W, resref=b'', weaponres=b'',
                              cancel_live=1),
    'assert-null-colors': dict(_W, cr_null=1),
}

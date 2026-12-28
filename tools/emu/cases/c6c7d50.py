"""0x6C7D50 CGameAnimationTypeCharacter::EquipShield.

Fixture via tools/emu/equip_fixture.py.  ClearColorEffects 0x25/0x24/0x20
through vtable slot 0x94; empty resRef cancels the four G1/A1/A2/A3
shield-base cells and NULLs the current pointers.  Non-empty sets the G1
cell, sweeps m_weaponCode (4: A1/A3/A5; 5: returns before the palette;
0x10: a UtilAssert arm; 3: A1 SS; else no A cells), asserts
colorRangeValues, palette SetRange 0..6, SequenceSet both direction arms,
FrameSet(frame id).  Codes 1 and 2 (a bow, a crossbow) are left out: the exe
stops with an assertion, ours returns as for code 5 (DEVIATION in the source).
"""

import struct
import equip_fixture as ef

CASE = {
    'name': 'CGameAnimationTypeCharacter::EquipShield',
    'short': 'Character::EquipShield',
    'exe': 0x6C7D50,
    'ours': ('map',
             '?EquipShield@CGameAnimationTypeCharacter@@UAEXABVCString@@PAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x144E,
    'members': (
        'm_currentVidCell', 'm_shieldResRef', 'm_heightCode', 'm_weaponCode',
        'm_currentVidCellShieldBase', 'm_currentVidCellShield',
        'm_g1VidCellShieldBase', 'm_a1VidCellShieldBase',
        'm_a2VidCellShieldBase', 'm_a3VidCellShieldBase', 'm_shieldPalette',
        'm_currentBamSequence', 'm_currentBamDirection',
        'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': ef.common_extra(),
    'returns': 'void',
}

_CELLS = ('m_g1VidCellShieldBase', 'm_a1VidCellShieldBase',
          'm_a2VidCellShieldBase', 'm_a3VidCellShieldBase')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine
    BLK_PTR[0] = BLK_LO
    this, a, shift, span = ef.new_this(
        side, ctx, 'm_currentVidCell', CASE['this_size'])
    ef.check_shift(ctx, shift, _CELLS)
    args = ef.make_args_blocks([('resRef', 4, 'val'),
                                ('colorRangeValues', 4, 'val')])
    m = Machine(side, pe, addrs[side], 'thiscall', this, span, args)
    ef.plant_env(m, side, addrs, ctx, inp)
    off = ctx['off'][side]
    fake_cell = ef.aux(m, 0x100)
    cancel_obj = ef.aux(m, 0x100)
    crbuf = ef.aux(m, 0x10)
    ef.set_member_cstr(m, off['m_heightCode'], ef.cstr_data(m, b"WQL"))
    ef.set_member_cstr(m, off['m_shieldResRef'], ef.cstr_data(m, b"OLD"))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x11 + i * 9) & 0xFF for i in range(8)]))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    pin = dict(inp)
    pin['u16s'] = {'m_currentBamSequence': inp.get('seq', 0),
                   'm_currentBamDirection': inp.get('dir', 0)}
    pin['u8s'] = {'m_extendDirectionTest': inp.get('ext', 0),
                  'm_weaponCode': inp.get('wc', 0)}
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, _CELLS, cancel_obj)
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(resref=b'SH01', wc=4, seq=3, dir=2, ext=15, frame=7)
SETS = {
    'weapon4': dict(_W),
    'weapon4-dir-extend': dict(_W, dir=16, ext=15, seq=5, frame=12),
    'weapon4-dir-eq': dict(_W, dir=15, ext=15, seq=1, frame=0),
    'weapon5-early-return': dict(_W, wc=5),
    'weapon3': dict(_W, wc=3),
    'weapon0': dict(_W, wc=0),
    'weapon-bit10-assert': dict(_W, wc=0x10),
    'empty-cancel': dict(_W, resref=b'', cancel_live=1),
    'empty-idle': dict(_W, resref=b''),
    'empty-cancel-nullcolors': dict(_W, resref=b'', cancel_live=1,
                                    cr_null=1),
    'assert-null-colors': dict(_W, cr_null=1),
}

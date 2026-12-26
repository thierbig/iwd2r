"""0x6C6FE0 CGameAnimationTypeCharacter::EquipHelmet.

Fixture via tools/emu/equip_fixture.py.  m_bEquipHelmet == 0 returns before any
call; otherwise ClearColorEffects 0x35/0x34/0x30 (virtual slot 0x94), the
m_helmetResRef assignment, the empty-resRef cancel arm (five G1/CA/A1/A2/A3
helmet-base CancelRequests + NULL current pointers), or the equipped arm:
m_weaponCode 4/5/bit-0x10/1/2/3 SetResRef selection, palette SetRange 0..6
over the master bitmap, m_currentVidCellHelmet = base, SequenceSet with both
direction arms and FrameSet(frame id).  colorRangeValues NULL on a non-empty
helmet drives the UtilAssert termination.
"""

import struct
import equip_fixture as ef

CASE = {
    'name': 'CGameAnimationTypeCharacter::EquipHelmet',
    'short': 'Character::EquipHelmet',
    'exe': 0x6C6FE0,
    'ours': ('map',
             '?EquipHelmet@CGameAnimationTypeCharacter@@UAEXABVCString@@PAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x144E,
    'members': (
        'm_currentVidCell', 'm_bEquipHelmet', 'm_helmetResRef',
        'm_heightCodeHelmet', 'm_weaponCode', 'm_currentBamSequence',
        'm_currentBamDirection', 'm_extendDirectionTest',
        'm_currentVidCellHelmetBase', 'm_currentVidCellHelmet',
        'm_g1VidCellHelmetBase', 'm_caVidCellHelmetBase',
        'm_a1VidCellHelmetBase', 'm_a2VidCellHelmetBase',
        'm_a3VidCellHelmetBase', 'm_helmetPalette'),
    'field_mapped': True,
    'extra': ef.common_extra(),
    'returns': 'void',
}

_CELLS = ('m_g1VidCellHelmetBase', 'm_caVidCellHelmetBase',
          'm_a1VidCellHelmetBase', 'm_a2VidCellHelmetBase',
          'm_a3VidCellHelmetBase')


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
    ef.set_member_cstr(m, off['m_heightCodeHelmet'],
                       ef.cstr_data(m, b"WQL"))
    ef.set_member_cstr(m, off['m_helmetResRef'],
                       ef.cstr_data(m, b"OLD"))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x40 + i * 5) & 0xFF for i in range(8)]))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))

    pin = dict(inp)
    pin['u16s'] = {'m_currentBamSequence': inp.get('seq', 0),
                   'm_currentBamDirection': inp.get('dir', 0)}
    pin['u8s'] = {'m_extendDirectionTest': inp.get('ext', 0),
                  'm_weaponCode': inp.get('wc', 0)}
    pin['u32s'] = {'m_bEquipHelmet': inp.get('equip', 1)}
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, _CELLS, cancel_obj)
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(resref=b'HL01', equip=1, wc=0, seq=3, dir=2, ext=15, frame=7)
SETS = {
    'off-returns': dict(_W, equip=0),
    'equip-basic': dict(_W),
    'equip-dir-extend': dict(_W, dir=16, ext=15, seq=4, frame=9),
    'equip-dir-eq': dict(_W, dir=15, ext=15, seq=2, frame=0),
    'weapon4': dict(_W, wc=4),
    'weapon5': dict(_W, wc=5),
    'weapon-bit10': dict(_W, wc=0x10),
    'weapon-bit13': dict(_W, wc=0x13),
    'weapon1': dict(_W, wc=1),
    'weapon2': dict(_W, wc=2),
    'weapon3': dict(_W, wc=3),
    'weapon-other': dict(_W, wc=0x20),
    'empty-cancel': dict(_W, resref=b'', cancel_live=1),
    'empty-idle': dict(_W, resref=b''),
    'empty-cancel-nullcolors': dict(_W, resref=b'', cancel_live=1,
                                    cr_null=1),
    'assert-null-colors': dict(_W, cr_null=1),
}

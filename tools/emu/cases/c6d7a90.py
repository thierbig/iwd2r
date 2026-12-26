"""0x6D7A90 CGameAnimationTypeCharacterOld::EquipShield.

Fixture via tools/emu/equip_fixture.py (CharacterOld shift -4).  ClearColorEffects
0x25/0x24/0x20, m_shieldResRef assignment, empty-resRef cancel arm (five base
and five extend shield cells gated by MIRROR_BAM), or the equipped arm:
w2-vs-g1 shield family from m_currentVidCellBase, weaponCode bit/SA/SX/A1
arms on base+extend cells, palette SetRange 0..6, the MIRROR_BAM sequence
formulas (g1+seq==0 and w2 special case), SequenceSet/FrameSet, and the
colorRangeValues NULL assert.
"""

import struct
import equip_fixture as ef

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::EquipShield',
    'short': 'CharacterOld::EquipShield',
    'exe': 0x6D7A90,
    'ours': ('map',
             '?EquipShield@CGameAnimationTypeCharacterOld@@UAEXABVCString@@PAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34B6,
    'members': (
        'm_resRef', 'm_shadowResRef', 'm_heightCode', 'm_shieldResRef',
        'm_weaponCode', 'm_currentVidCell', 'm_currentVidCellBase',
        'm_currentVidCellShield', 'm_currentVidCellShieldBase',
        'm_currentVidCellShieldExtend',
        'm_g1VidCellBase', 'm_w2VidCellBase',
        'm_g1VidCellShieldBase', 'm_g1VidCellShieldExtend',
        'm_w2VidCellShieldBase', 'm_w2VidCellShieldExtend',
        'm_a1VidCellShieldBase', 'm_a1VidCellShieldExtend',
        'm_a2VidCellShieldBase', 'm_a2VidCellShieldExtend',
        'm_a3VidCellShieldBase', 'm_a3VidCellShieldExtend',
        'm_shieldPalette', 'm_currentBamSequence', 'm_currentBamDirection',
        'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': ef.common_extra(),
    'returns': 'void',
}

_NAMES = ('g1', 'w2', 'a1', 'a2', 'a3')
_CELLS = tuple('m_%sVidCellShield%s' % (n, sfx) for n in _NAMES
               for sfx in ('Base', 'Extend'))
_SHIFT_MEMBERS = (
    'm_weaponCode', 'm_currentVidCell', 'm_currentVidCellBase',
    'm_currentVidCellShield', 'm_currentVidCellShieldBase',
    'm_currentVidCellShieldExtend', 'm_g1VidCellBase', 'm_w2VidCellBase',
    'm_shieldPalette', 'm_currentBamSequence', 'm_currentBamDirection',
    'm_extendDirectionTest') + _CELLS


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine
    BLK_PTR[0] = BLK_LO
    this, a, shift, span = ef.new_this(
        side, ctx, 'm_currentVidCell', CASE['this_size'])
    ef.check_shift(ctx, shift, _SHIFT_MEMBERS)
    args = ef.make_args_blocks([('resRef', 4, 'val'),
                                ('colorRangeValues', 4, 'val')])
    m = Machine(side, pe, addrs[side], 'thiscall', this, span, args)
    ef.plant_env(m, side, addrs, ctx, inp)
    off = ctx['off'][side]
    fake_cell = ef.aux(m, 0x100)
    cancel_obj = ef.aux(m, 0x100)
    crbuf = ef.aux(m, 0x10)
    ef.set_member_cstr(m, off['m_resRef'], ef.cstr_data(m, b"CA01"))
    ef.set_member_cstr(m, off['m_shadowResRef'],
                       ef.cstr_data(m, b"SHAD"))
    ef.set_member_cstr(m, off['m_heightCode'], ef.cstr_data(m, b"WQL"))
    ef.set_member_cstr(m, off['m_shieldResRef'], ef.cstr_data(m, b"OLD"))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x70 + i * 4) & 0xFF for i in range(8)]))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    ptrs = {}
    base = inp.get('base', 'g1')
    if base in ('g1', 'w2'):
        ptrs['m_currentVidCellBase'] = 'm_%sVidCellBase' % base
    else:
        ptrs['m_currentVidCellBase'] = 0
    pin = dict(inp)
    pin['ptrs'] = ptrs
    pin['u16s'] = {'m_currentBamSequence': inp.get('seq', 0),
                   'm_currentBamDirection': inp.get('dir', 0)}
    pin['u8s'] = {'m_extendDirectionTest': inp.get('ext', 0),
                  'm_weaponCode': inp.get('wc', 0)}
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, _CELLS, cancel_obj)
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(resref=b'SH01', wc=0, base='g1', seq=3, dir=2, ext=15, frame=7,
          mirror=0)
SETS = {
    'basic': dict(_W),
    'base-w2': dict(_W, base='w2'),
    'base-other': dict(_W, base='other'),
    'extend-nomirror': dict(_W, dir=16, ext=15, seq=5, frame=9),
    'dir-eq': dict(_W, dir=15, ext=15, seq=2, frame=0),
    'mirror-extend-fake': dict(_W, mirror=1, dir=16, ext=15, seq=3,
                               frame=11),
    'mirror-extend-g1-seq0': dict(_W, mirror=1, dir=16, ext=15, seq=0,
                                  base='g1', frame=11),
    'mirror-extend-g1-seq2': dict(_W, mirror=1, dir=16, ext=15, seq=2,
                                  base='g1'),
    'mirror-extend-w2': dict(_W, mirror=1, dir=16, ext=15, seq=4,
                             base='w2'),
    'mirror-noextend': dict(_W, mirror=1, dir=2, ext=15, seq=1, base='g1'),
    'wc-bit4': dict(_W, wc=0x4),
    'wc-bit8': dict(_W, wc=0x8),
    'wc-bit10': dict(_W, wc=0x10),
    'wc-bit20': dict(_W, wc=0x20),
    'wc-bit40': dict(_W, wc=0x40),
    'wc-bit80': dict(_W, wc=0x80),
    'wc-all-bits': dict(_W, wc=0xFC),
    'wc-all-bits-mirror': dict(_W, wc=0x42, mirror=1),
    'wc-1': dict(_W, wc=1),
    'wc-2': dict(_W, wc=2),
    'wc-3': dict(_W, wc=3),
    'empty-cancel': dict(_W, resref=b'', cancel_live=1),
    'empty-cancel-mirror': dict(_W, resref=b'', cancel_live=1, mirror=1),
    'empty-idle': dict(_W, resref=b''),
    'assert-null-colors': dict(_W, cr_null=1),
}

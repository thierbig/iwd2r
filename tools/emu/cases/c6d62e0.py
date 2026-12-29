"""0x6D62E0 CGameAnimationTypeCharacterOld::EquipHelmet.

Fixture via tools/emu/equip_fixture.py (CharacterOld shift -4 keeps the
embedded cell addresses identical).  m_bEquipHelmet == 0 returns; otherwise
ClearColorEffects 0x35/0x34/0x30, m_helmetResRef assignment, empty-resRef
cancel arm (12 base/extend helmet cells gated by MIRROR_BAM), or the
equipped arm: w2-vs-g1 helmet family from m_currentVidCellBase, weaponCode
bit/SA/SX/A1 arms on base+extend cells, palette SetRange 0..6, the
MIRROR_BAM && direction>extendDirectionTest sequence formulas (with the
g1+seq==0 / w2 special case), SequenceSet/FrameSet, and the colorRangeValues
NULL assert.
"""

import struct
import equip_fixture as ef

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::EquipHelmet',
    'short': 'CharacterOld::EquipHelmet',
    'exe': 0x6D62E0,
    'ours': ('map',
             '?EquipHelmet@CGameAnimationTypeCharacterOld@@UAEXABVCString@@PAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34B6,
    'members': (
        'm_resRef', 'm_shadowResRef', 'm_heightCode', 'm_heightCodeHelmet',
        'm_helmetResRef', 'm_weaponCode', 'm_bEquipHelmet',
        'm_currentVidCell', 'm_currentVidCellBase',
        'm_currentVidCellHelmet', 'm_currentVidCellHelmetBase',
        'm_currentVidCellHelmetExtend',
        'm_g1VidCellBase', 'm_w2VidCellBase',
        'm_g1VidCellHelmetBase', 'm_g1VidCellHelmetExtend',
        'm_w2VidCellHelmetBase', 'm_w2VidCellHelmetExtend',
        'm_caVidCellHelmetBase', 'm_caVidCellHelmetExtend',
        'm_a1VidCellHelmetBase', 'm_a1VidCellHelmetExtend',
        'm_a2VidCellHelmetBase', 'm_a2VidCellHelmetExtend',
        'm_a3VidCellHelmetBase', 'm_a3VidCellHelmetExtend',
        'm_helmetPalette', 'm_currentBamSequence', 'm_currentBamDirection',
        'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': ef.common_extra(),
    'returns': 'void',
}

_NAMES = ('g1', 'w2', 'ca', 'a1', 'a2', 'a3')
_CELLS = tuple('m_%sVidCellHelmet%s' % (n, sfx) for n in _NAMES
               for sfx in ('Base', 'Extend'))
_SHIFT_MEMBERS = (
    'm_weaponCode', 'm_bEquipHelmet', 'm_currentVidCell',
    'm_currentVidCellBase', 'm_currentVidCellHelmet',
    'm_currentVidCellHelmetBase', 'm_currentVidCellHelmetExtend',
    'm_g1VidCellBase', 'm_w2VidCellBase', 'm_helmetPalette',
    'm_currentBamSequence', 'm_currentBamDirection', 'm_extendDirectionTest'
) + _CELLS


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
    ef.set_member_cstr(m, off['m_heightCodeHelmet'],
                       ef.cstr_data(m, b"WQM"))
    ef.set_member_cstr(m, off['m_helmetResRef'], ef.cstr_data(m, b"OLD"))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x60 + i * 4) & 0xFF for i in range(8)]))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    ptrs = {}
    base = inp.get('base', 'g1')
    if base in _NAMES:
        ptrs['m_currentVidCellBase'] = 'm_%sVidCellBase' % base
    else:
        ptrs['m_currentVidCellBase'] = 0
    pin = dict(inp)
    pin['ptrs'] = ptrs
    pin['u16s'] = {'m_currentBamSequence': inp.get('seq', 0),
                   'm_currentBamDirection': inp.get('dir', 0)}
    pin['u8s'] = {'m_extendDirectionTest': inp.get('ext', 0),
                  'm_weaponCode': inp.get('wc', 0)}
    pin['u32s'] = {'m_bEquipHelmet': inp.get('equip', 1)}
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, _CELLS, cancel_obj)
    cur = inp.get('curcell', 'fake')
    if cur in _CELLS or cur in ('m_g1VidCellBase', 'm_w2VidCellBase'):
        cur_abs = ef.embed_abs(a, ctx, cur)
        m.set_this(off['m_currentVidCell'], struct.pack('<I', cur_abs))
        m.set_this(off[cur] + 0xC4,
                   struct.pack('<H', inp.get('frame', 0) & 0xFFFF))
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(resref=b'HL01', equip=1, wc=0, base='g1', curcell='fake',
          seq=3, dir=2, ext=15, frame=7, mirror=0)
SETS = {
    'off-returns': dict(_W, equip=0),
    'basic': dict(_W),
    'base-w2': dict(_W, base='w2'),
    'base-other': dict(_W, base='other'),
    'extend-nomirror': dict(_W, dir=16, ext=15, seq=5, frame=9),
    'dir-eq': dict(_W, dir=15, ext=15, seq=2, frame=0),
    'mirror-extend-fake': dict(_W, mirror=1, dir=16, ext=15, seq=3,
                               frame=11),
    'mirror-extend-g1-seq0': dict(_W, mirror=1, dir=16, ext=15, seq=0,
                                  curcell='m_g1VidCellBase', base='g1',
                                  frame=11),
    'mirror-extend-g1-seq2': dict(_W, mirror=1, dir=16, ext=15, seq=2,
                                  curcell='m_g1VidCellBase', base='g1'),
    'mirror-extend-w2': dict(_W, mirror=1, dir=16, ext=15, seq=4,
                             curcell='m_w2VidCellBase', base='w2'),
    'mirror-noextend': dict(_W, mirror=1, dir=2, ext=15, seq=1,
                            curcell='m_g1VidCellBase'),
    # exe 0x6d79d2 selects on m_currentVidCellBase, not m_currentVidCell:
    # base=w2 + fake curcell forces exe into the 16 arm while ours (which
    # used to read m_currentVidCell) took the 17 arm; dir=18 makes them
    # -1 vs 0.
    'seqsel-w2base-fakecur': dict(_W, mirror=1, dir=18, ext=15, seq=0,
                                  curcell='fake', base='w2'),
    # reverse guard for the same fix: curcell IS &m_g1VidCellBase with
    # seq==0, but base=NULL, so both sides must still take the 17 arm --
    # a selector reading m_currentVidCell would take the 16 arm (-1).
    'seqsel-g1cur-otherbase': dict(_W, mirror=1, dir=18, ext=15, seq=0,
                                   curcell='m_g1VidCellBase', base='other'),
    'wc-bit4': dict(_W, wc=0x4),
    'wc-bit8': dict(_W, wc=0x8),
    'wc-bit10': dict(_W, wc=0x10),
    'wc-bit20': dict(_W, wc=0x20),
    'wc-bit40': dict(_W, wc=0x40),
    'wc-bit80': dict(_W, wc=0x80),
    'wc-all-bits': dict(_W, wc=0xFC),
    'wc-all-bits-mirror': dict(_W, wc=0xFC, mirror=1),
    'wc-1': dict(_W, wc=1),
    'wc-2': dict(_W, wc=2),
    'wc-3': dict(_W, wc=3),
    'empty-cancel': dict(_W, resref=b'', cancel_live=1),
    'empty-cancel-mirror': dict(_W, resref=b'', cancel_live=1, mirror=1),
    'empty-idle': dict(_W, resref=b''),
    'assert-null-colors': dict(_W, cr_null=1),
}

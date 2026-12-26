"""0x6EBBA0 CGameAnimationTypeMonsterIcewindNew::EquipWeapon.

Fixture via tools/emu/equip_fixture.py (MonsterIcewindNew cells drift +2;
this-shift -2).  pAttackProb NULL asserts; field_34E2=0 and ClearColorEffects
21/20/16; the 3-entry field_34E8 weapon search (strcmp/CStringCompare); the
match arm's 14 base-cell -> weapon-cell family mappings (a1/a2/a3/a4/de/gh/
sl/gu/sp/ca/sc/sd/tw/wk), animationID bit-gated SetResRefs (A2/A3/A4/Sp/Ca),
the !MIRROR extend pass, palette SetRange 0..6, SequenceSet both MIRROR
formulas, FrameSet; the no-match and empty-resRef arms cancel all 14 base
(and, when !MIRROR, 14 extend) weapon cells; colorRangeValues NULL on a
match drives the UtilAssert termination.
"""

import struct
import equip_fixture as ef

_ANIMS = ('a1', 'a2', 'a3', 'a4', 'de', 'gh', 'sl', 'gu', 'sp', 'ca',
          'sc', 'sd', 'tw', 'wk')
_BASE_CELLS = tuple('m_%sVidCellBase' % a for a in _ANIMS)
_WEAPON_BASE = tuple('m_%sVidCellWeaponBase' % a for a in _ANIMS)
_WEAPON_EXT = tuple('m_%sVidCellWeaponExtend' % a for a in _ANIMS)
_ALL_CELLS = tuple('m_%sVidCell%s' % (a, sfx) for a in _ANIMS
                   for sfx in ('Base', 'Extend',
                               'WeaponBase', 'WeaponExtend'))
_CANCEL_CELLS = _WEAPON_BASE + _WEAPON_EXT

_SHIFT_MEMBERS = _ALL_CELLS + (
    'm_currentVidCell', 'm_currentVidCellBase', 'm_currentVidCellWeapon',
    'm_currentVidCellWeaponBase', 'm_currentVidCellWeaponExtend',
    'm_weaponPalette', 'm_currentBamSequence', 'm_currentBamDirection',
    'field_34E2', 'field_34E6', 'm_extendDirectionTest')

_MEMBERS = (
    'm_resRef', 'm_animationID', 'm_currentVidCell', 'm_currentVidCellBase',
    'm_currentVidCellWeapon', 'm_currentVidCellWeaponBase',
    'm_currentVidCellWeaponExtend', 'm_weaponPalette',
    'm_currentBamSequence', 'm_currentBamDirection', 'field_34E2',
    'field_34E6', 'm_extendDirectionTest', 'field_34E8') + _ALL_CELLS

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewindNew::EquipWeapon',
    'short': 'MonsterIcewindNew::EquipWeapon',
    'exe': 0x6EBBA0,
    'ours': ('map',
             '?EquipWeapon@CGameAnimationTypeMonsterIcewindNew@@UAEXABVCString@@PAEIPBG@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewindNew',
    'this_size': 0x34FC,
    'members': _MEMBERS,
    'field_mapped': True,
    'extra': ef.common_extra(),
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine
    BLK_PTR[0] = BLK_LO
    this, a, shift, span = ef.new_this(
        side, ctx, 'm_currentVidCell', CASE['this_size'])
    ef.check_shift(ctx, shift, _SHIFT_MEMBERS)
    args = ef.make_args_blocks([('resRef', 4, 'val'),
                                ('colorRangeValues', 4, 'val'),
                                ('itemFlags', 4, 'val'),
                                ('pAttackProb', 4, 'val')])
    m = Machine(side, pe, addrs[side], 'thiscall', this, span, args)
    ef.plant_env(m, side, addrs, ctx, inp)
    off = ctx['off'][side]
    fake_cell = ef.aux(m, 0x100)
    cancel_obj = ef.aux(m, 0x100)
    crbuf = ef.aux(m, 0x10)
    ppbuf = ef.aux(m, 0x10)
    ef.set_member_cstr(m, off['m_resRef'], ef.cstr_data(m, b"ICEW"))
    arr = off['field_34E8']
    for i, txt in enumerate((b'W0', b'W1', b'W2')):
        ef.set_member_cstr(m, arr + 4 * i, ef.cstr_data(m, txt))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x17 + i * 11) & 0xFF for i in range(8)]))
    pp = 0 if inp.get('pp_null') else ppbuf
    if pp:
        at = inp.get('attacks', (0, 0, 0, 0, 0, 0))
        m.uc.mem_write(pp, b''.join(struct.pack('<H', x & 0xFFFF)
                                    for x in at))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    m.set_arg('itemFlags', 0, struct.pack('<I', inp.get('itemFlags', 0)))
    m.set_arg('pAttackProb', 0, struct.pack('<I', pp))
    base = inp.get('base', 'a1')
    ptrs = {
        'm_currentVidCellBase': (
            'm_%sVidCellBase' % base if base in _ANIMS else 0),
        'm_currentVidCellWeaponBase': 'm_a1VidCellWeaponBase',
        'm_currentVidCellWeaponExtend': 'm_a1VidCellWeaponExtend',
        'm_currentVidCellWeapon': 'm_a1VidCellWeaponBase',
    }
    pin = dict(inp)
    pin['ptrs'] = ptrs
    pin['u16s'] = {'m_currentBamSequence': inp.get('seq', 0),
                   'm_currentBamDirection': inp.get('dir', 0),
                   'm_animationID': inp.get('aid', 0xF000)}
    pin['u8s'] = {'m_extendDirectionTest': inp.get('ext', 0)}
    pin['u32s'] = {'field_34E2': 0}
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, _CANCEL_CELLS,
                   cancel_obj)
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(resref=b'W0', base='a1', aid=0xF000, itemFlags=0, seq=3, dir=2,
          ext=15, frame=7, mirror=0, cancel_live=0,
          attacks=(0, 0, 0, 0, 0, 0))
SETS = {
    'match0-a1': dict(_W),
    'match0-a2': dict(_W, base='a2'),
    'match0-a3': dict(_W, base='a3'),
    'match0-a4': dict(_W, base='a4'),
    'match0-de': dict(_W, base='de'),
    'match0-gh': dict(_W, base='gh'),
    'match0-sl': dict(_W, base='sl'),
    'match0-gu': dict(_W, base='gu'),
    'match0-sp': dict(_W, base='sp'),
    'match0-ca': dict(_W, base='ca'),
    'match0-sc': dict(_W, base='sc'),
    'match0-sd': dict(_W, base='sd'),
    'match0-tw': dict(_W, base='tw'),
    'match0-wk': dict(_W, base='wk'),
    'match0-other-base': dict(_W, base='other'),
    'match1-w1': dict(_W, resref=b'W1', aid=0xF000, itemFlags=0x80),
    'match2-w2': dict(_W, resref=b'W2', aid=0xF00F, itemFlags=0x80),
    'match0-nobits': dict(_W, aid=0xF000 & ~0xF),
    'match0-allbits': dict(_W, aid=0xF00F),
    'match0-extend': dict(_W, dir=16, ext=15, seq=5, frame=11),
    'match0-dir-eq': dict(_W, dir=15, ext=15, seq=2, frame=0),
    'match0-mirror-extend': dict(_W, mirror=1, dir=16, ext=15, seq=4,
                                 frame=13),
    'match0-mirror-noextend': dict(_W, mirror=1, dir=9, ext=15, seq=1),
    'nomatch-cancel': dict(_W, resref=b'ZZ', cancel_live=1),
    'nomatch-cancel-mirror': dict(_W, resref=b'V9', cancel_live=1,
                                  mirror=1),
    'empty-cancel': dict(_W, resref=b'', cancel_live=1),
    'empty-cancel-mirror': dict(_W, resref=b'', cancel_live=1, mirror=1),
    'empty-idle': dict(_W, resref=b''),
    'assert-pp-null': dict(_W, pp_null=1),
    'assert-colors-null': dict(_W, cr_null=1),
}

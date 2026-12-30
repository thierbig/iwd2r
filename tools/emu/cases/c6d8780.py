"""0x6D8780 CGameAnimationTypeCharacterOld::EquipWeapon.

Fixture via tools/emu/equip_fixture.py (CharacterOld shift -4).  The 18.9 KB
body: pAttackProb NULL asserts; the three attack-probability groups 0..2
(or-ing m_weaponCode 0x4/0x8/0x10 or two-handed 0x20/0x40/0x80, A1..A6 on
the a1/a2/a3 base/shadow/weapon/shield/helmet cells base+extend with
MIRROR_BAM gating), the bAttackProb[3..5] two-handed/melee branches (code
1/2/3 SA/SX/A1 + asserts), the a1/a2/a3 CancelRequest blocks, the shared
tail ClearColorEffects 21/20/16, weapon/shield palette SetRange loops,
w2-vs-g1 weapon selection, the shield current-pointer store and
SequenceSet/FrameSet, and the empty-resRef cancel arm.  Sets sweep every
probability/flag/mirror/direction arm and drive both the normal
(cancel pRes zero) and cancel-live (pRes planted on all 34 cells) paths,
plus the assert terminations.

The exe zeroes m_weaponCode on entry (0x6d87c2 mov BYTE PTR
[esi+0x34b0],0x0) before the pAttackProb dispatch; ours used to only |=
the new type's bit, so stale bits from a previous equip survived.  Set
p0-wc-preset plants wc=0xff and decides it (was a DIFF, now EQUAL after
the src fix).  NOT tested here: the m_weaponCode consumers (animation-type
reads in other functions), and the SetResRef/CancelRequest/0x786df0
request-manager and CVidPalette::SetRange internals (stubbed; own cases).
"""

import struct
import equip_fixture as ef

_GROUPS = ('a1', 'a2', 'a3')
_GRP_SFX = ('Base', 'Extend', 'ShadowBase', 'ShadowExtend', 'ShieldBase',
            'ShieldExtend', 'HelmetBase', 'HelmetExtend', 'WeaponBase',
            'WeaponExtend')
_CELLS = tuple('m_%sVidCell%s' % (g, sfx) for g in _GROUPS
               for sfx in _GRP_SFX)
_CANCEL_CELLS = _CELLS + (
    'm_g1VidCellWeaponBase', 'm_g1VidCellWeaponExtend',
    'm_w2VidCellWeaponBase', 'm_w2VidCellWeaponExtend')

_SHIFT_MEMBERS = _CANCEL_CELLS + (
    'm_currentVidCell', 'm_currentVidCellBase',
    'm_currentVidCellWeapon', 'm_currentVidCellWeaponBase',
    'm_currentVidCellWeaponExtend', 'm_currentVidCellShield',
    'm_currentVidCellShieldBase', 'm_currentVidCellShieldExtend',
    'm_currentVidCellHelmetBase', 'm_weaponCode', 'm_weaponLeftHand',
    'm_weaponPalette', 'm_shieldPalette', 'm_currentBamSequence',
    'm_currentBamDirection', 'm_extendDirectionTest')

_MEMBERS = (
    'm_resRef', 'm_shadowResRef', 'm_heightCode', 'm_heightCodeHelmet',
    'm_weaponResRef', 'm_shieldResRef', 'm_helmetResRef', 'm_armorCode',
    'm_weaponCode', 'm_weaponLeftHand', 'm_currentVidCell',
    'm_currentVidCellBase', 'm_currentVidCellWeapon',
    'm_currentVidCellWeaponBase', 'm_currentVidCellWeaponExtend',
    'm_currentVidCellShield', 'm_currentVidCellShieldBase',
    'm_currentVidCellShieldExtend', 'm_currentVidCellHelmetBase',
    'm_weaponPalette', 'm_shieldPalette', 'm_currentBamSequence',
    'm_currentBamDirection', 'm_extendDirectionTest',
    'm_g1VidCellBase', 'm_w2VidCellBase') + _CANCEL_CELLS

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::EquipWeapon',
    'short': 'CharacterOld::EquipWeapon',
    'exe': 0x6D8780,
    'ours': ('map',
             '?EquipWeapon@CGameAnimationTypeCharacterOld@@UAEXABVCString@@PAEIPBG@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34B6,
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
    ef.set_member_cstr(m, off['m_resRef'], ef.cstr_data(m, b"CA01"))
    ef.set_member_cstr(m, off['m_shadowResRef'],
                       ef.cstr_data(m, b"SHAD"))
    ef.set_member_cstr(m, off['m_heightCode'], ef.cstr_data(m, b"WQL"))
    ef.set_member_cstr(m, off['m_heightCodeHelmet'],
                       ef.cstr_data(m, b"WQM"))
    ef.set_member_cstr(m, off['m_weaponResRef'], ef.cstr_data(m, b"SW01"))
    ef.set_member_cstr(m, off['m_shieldResRef'], ef.cstr_data(m, b"SH01"))
    ef.set_member_cstr(m, off['m_helmetResRef'], ef.cstr_data(m, b"HL01"))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x2A + i * 3) & 0xFF for i in range(8)]))
    pp = 0 if inp.get('pp_null') else ppbuf
    if pp:
        at = inp.get('attacks', (0, 0, 0, 0, 0, 0))
        m.uc.mem_write(pp, b''.join(struct.pack('<H', x & 0xFFFF)
                                    for x in at))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    m.set_arg('itemFlags', 0, struct.pack('<I', inp.get('itemFlags', 0)))
    m.set_arg('pAttackProb', 0, struct.pack('<I', pp))
    base = inp.get('base', 'g1')
    ptrs = {
        'm_currentVidCellBase': (
            'm_%sVidCellBase' % base if base in ('g1', 'w2') else 0),
        'm_currentVidCellShieldBase': (
            'm_g1VidCellShieldBase' if inp.get('shield_base') else 0),
        'm_currentVidCellShieldExtend': 'm_g1VidCellShieldExtend',
        'm_currentVidCellHelmetBase': (
            'm_g1VidCellHelmetBase' if inp.get('helmet') else 0),
        'm_currentVidCellWeapon': 'm_g1VidCellWeaponBase',
    }
    pin = dict(inp)
    pin['ptrs'] = ptrs
    pin['u16s'] = {'m_currentBamSequence': inp.get('seq', 0),
                   'm_currentBamDirection': inp.get('dir', 0)}
    pin['u8s'] = {'m_extendDirectionTest': inp.get('ext', 0),
                  'm_weaponCode': inp.get('wc', 0),
                  'm_armorCode': ord('1')}
    # cancel_obj must go to the KEYWORD: positionally it would land in the
    # dead cancel_member parameter and the +0xA8 pRes plant would write 0,
    # making every cancel_live set vacuous (guards read 0, tail never calls).
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, _CANCEL_CELLS,
                   cancel_obj=cancel_obj)
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_P0 = (1, 0, 0, 0, 0, 0)
_P1 = (0, 1, 0, 0, 0, 0)
_P2 = (0, 0, 1, 0, 0, 0)
_P3 = (0, 0, 0, 1, 0, 0)
_P4 = (0, 0, 0, 0, 1, 0)
_P5 = (0, 0, 0, 0, 0, 1)
_W = dict(resref=b'SW01', attacks=_P0, itemFlags=0, wc=0, base='g1',
          shield_base=0, helmet=0, seq=3, dir=2, ext=15, frame=7,
          mirror=0, cancel_live=0)
SETS = {
    'p0-onehand': dict(_W),
    'p0-wc-preset': dict(_W, wc=0xff),
    'p0-onehand-cancel': dict(_W, cancel_live=1),
    'p0-onehand-mirror': dict(_W, mirror=1),
    'p0-onehand-shield-helmet': dict(_W, shield_base=1, helmet=1),
    'p0-onehand-nores-cancel': dict(_W, resref=b'', cancel_live=1),
    'p0-twohand': dict(_W, itemFlags=0x2, helmet=1),
    'p0-twohand-cancel': dict(_W, itemFlags=0x2, helmet=1, cancel_live=1),
    'p0-twohand-nores': dict(_W, itemFlags=0x2, resref=b'',
                             cancel_live=1),
    'p1-onehand': dict(_W, attacks=_P1, shield_base=1),
    'p1-onehand-cancel': dict(_W, attacks=_P1, cancel_live=1),
    'p1-twohand': dict(_W, attacks=_P1, itemFlags=0x2, helmet=1),
    'p2-onehand': dict(_W, attacks=_P2, helmet=1, mirror=1),
    'p2-onehand-cancel': dict(_W, attacks=_P2, cancel_live=1),
    'p2-twohand': dict(_W, attacks=_P2, itemFlags=0x2, shield_base=1),
    'p01-combo': dict(_W, attacks=(1, 1, 0, 0, 0, 0), mirror=1),
    'p01-nores-cancel': dict(_W, attacks=(1, 1, 0, 0, 0, 0), resref=b'',
                             cancel_live=1),
    'p012-combo': dict(_W, attacks=(1, 1, 1, 0, 0, 0), mirror=1,
                       helmet=1),
    'p3-sa': dict(_W, attacks=_P3, itemFlags=0x2,
                  base='w2', shield_base=1, helmet=1),
    'p3-sa-mirror': dict(_W, attacks=_P3, itemFlags=0x2, mirror=1),
    'p3-sa-helmet': dict(_W, attacks=_P3, itemFlags=0x2, helmet=1),
    'p3-assert-notwohand': dict(_W, attacks=_P3),
    'p3-assert-nullres': dict(_W, attacks=_P3, itemFlags=0x2, resref=b''),
    'p4-sx': dict(_W, attacks=_P4, itemFlags=0x2, helmet=1),
    'p4-sx-mirror': dict(_W, attacks=_P4, itemFlags=0x2, mirror=1),
    'p4-assert-notwohand': dict(_W, attacks=_P4),
    'p5-melee': dict(_W, attacks=_P5, shield_base=1, helmet=1),
    'p5-melee-cancel': dict(_W, attacks=_P5, cancel_live=1),
    'p5-melee-mirror': dict(_W, attacks=_P5, mirror=1, helmet=1),
    'p5-melee-nores-cancel': dict(_W, attacks=_P5, resref=b'',
                                  cancel_live=1, shield_base=1),
    'p5-melee-nores-idle': dict(_W, attacks=_P5, resref=b''),
    'p5-assert-twohand': dict(_W, attacks=_P5, itemFlags=0x2),
    'all-zero-assert': dict(_W, attacks=(0, 0, 0, 0, 0, 0)),
    'p0-and-p3-assert': dict(_W, attacks=(1, 0, 0, 1, 0, 0)),
    'tail-extend-nomirror': dict(_W, attacks=_P5, dir=16, ext=15, seq=4,
                                 frame=9),
    'tail-mirror-extend-g1-seq0': dict(_W, attacks=_P5, mirror=1, dir=16,
                                       ext=15, seq=0, base='g1'),
    'tail-mirror-extend-g1-seq2': dict(_W, attacks=_P5, mirror=1, dir=16,
                                       ext=15, seq=2, base='g1'),
    'tail-mirror-extend-w2': dict(_W, attacks=_P5, mirror=1, dir=16,
                                  ext=15, seq=3, base='w2'),
    'tail-mirror-noextend': dict(_W, attacks=_P5, mirror=1, dir=2,
                                 ext=15, seq=1, base='g1'),
    'tail-extend-left-hand': dict(_W, attacks=_P5, itemFlags=0x80,
                                  dir=16, ext=15, seq=5),
    'tail-empty-cancel': dict(_W, attacks=_P5, resref=b'',
                              cancel_live=1),
    'tail-empty-mirror-cancel': dict(_W, attacks=_P5, resref=b'',
                                     mirror=1, cancel_live=1),
    'assert-pp-null': dict(_W, pp_null=1),
    'assert-colors-null': dict(_W, attacks=_P5, cr_null=1),
}

"""0x6C9A50 CGameAnimationTypeCharacter::Equip1HWeapon.

Fixture via tools/emu/equip_fixture.py.  ClearColorEffects 21/20/16;
(shield && (m_weaponCode & 17) == 17) -> code 19 A7/A8/A9 arm, else the
code 4 A1/A3/A5 arm (with the shield-base A1/A3/A5 reload when shield &&
m_weaponCode == 3, and the helmet-base reload when a helmet is equipped);
empty resRef cancels a1/a2/a3 weapon bases; tail G1 weapon cell, palette
SetRange 0..6, SequenceSet both direction arms, FrameSet, and the empty-resRef
g1 CancelRequest arm.
"""

import struct
import equip_fixture as ef

CASE = {
    'name': 'CGameAnimationTypeCharacter::Equip1HWeapon',
    'short': 'Character::Equip1HWeapon',
    'exe': 0x6C9A50,
    'ours': ('map',
             '?Equip1HWeapon@CGameAnimationTypeCharacter@@QAEXABVCString@@PAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x144E,
    'members': (
        'm_currentVidCell', 'm_currentVidCellShield',
        'm_currentVidCellShieldBase', 'm_currentVidCellHelmetBase',
        'm_weaponResRef', 'm_shieldResRef', 'm_helmetResRef', 'm_heightCode',
        'm_heightCodeHelmet', 'm_resRef', 'm_armorCode', 'm_weaponCode',
        'm_g1VidCellWeaponBase',
        'm_a1VidCellWeaponBase', 'm_a2VidCellWeaponBase',
        'm_a3VidCellWeaponBase', 'm_a1VidCellBase', 'm_a2VidCellBase',
        'm_a3VidCellBase', 'm_a1VidCellShieldBase', 'm_a2VidCellShieldBase',
        'm_a3VidCellShieldBase', 'm_a1VidCellHelmetBase',
        'm_a2VidCellHelmetBase', 'm_a3VidCellHelmetBase',
        'm_currentVidCellWeaponBase', 'm_currentVidCellWeapon',
        'm_weaponPalette', 'm_currentBamSequence', 'm_currentBamDirection',
        'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': ef.common_extra(),
    'returns': 'void',
}

_CANCEL_CELLS = ('m_a1VidCellWeaponBase', 'm_a2VidCellWeaponBase',
                 'm_a3VidCellWeaponBase', 'm_g1VidCellWeaponBase')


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
    # the ctor leaves m_heightCodeHelmet == m_heightCode ("WQx" then copy);
    # hc_helmet lets a probe set plant a DIFFERENT helmet code so the concat
    # probe can tell WHICH member the exe reads (exe 0x6ca3a4 lea [esi+0x40a])
    ef.set_member_cstr(m, off['m_heightCodeHelmet'],
                       ef.cstr_data(m, inp.get('hc_helmet', b"WQL")))
    ef.set_member_cstr(m, off['m_weaponResRef'], ef.cstr_data(m, b"SW01"))
    ef.set_member_cstr(m, off['m_shieldResRef'], ef.cstr_data(m, b"SH01"))
    ef.set_member_cstr(m, off['m_helmetResRef'], ef.cstr_data(m, b"HL01"))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x22 + i * 7) & 0xFF for i in range(8)]))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    ptrs = {
        'm_currentVidCellShield': (
            'm_g1VidCellShieldBase' if inp.get('shield') else 0),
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
    # Opt-in observability (inp['probe']): per-cell (auto,warn) slots catch
    # the arg pair each SetResRef site passes, the shared concat cell catches
    # the LEFT operand's text of member-left CString concats (last write
    # wins).  The exe's tail G1 site inlines the cell helper (real 0x442990
    # hdr call at 0x6ca70b, receiver edi+0xB4), so its cellbase is skipped
    # while the hdr slot still records on both sides.
    ef.arm_probe(
        m, side, ctx, a,
        ('m_a1VidCellWeaponBase', 'm_a2VidCellWeaponBase',
         'm_a3VidCellWeaponBase', 'm_g1VidCellWeaponBase',
         'm_a1VidCellBase', 'm_a2VidCellBase', 'm_a3VidCellBase',
         'm_a1VidCellShieldBase', 'm_a2VidCellShieldBase',
         'm_a3VidCellShieldBase', 'm_a1VidCellHelmetBase',
         'm_a2VidCellHelmetBase', 'm_a3VidCellHelmetBase'),
        ('m_resRef', 'm_heightCode', 'm_heightCodeHelmet', 'm_weaponResRef',
         'm_shieldResRef', 'm_helmetResRef'),
        inp, cell_skip=('m_g1VidCellWeaponBase',))
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(resref=b'SW01', wc=0, shield=0, helmet=0, seq=3, dir=2, ext=15,
          frame=7)
SETS = {
    'basic-1h': dict(_W),
    'extend-arm': dict(_W, dir=16, ext=15, seq=5, frame=12),
    'dir-eq': dict(_W, dir=15, ext=15, seq=1, frame=0),
    'shield-wc3-shield-cells': dict(_W, shield=1, wc=3),
    'shield-wc17-dual-arm': dict(_W, shield=1, wc=17),
    'shield-wc19-dual-arm': dict(_W, shield=1, wc=19, helmet=1),
    'shield-wc19-nores-cancel': dict(_W, shield=1, wc=19, resref=b'',
                                     cancel_live=1),
    'helmet-reload': dict(_W, helmet=1, wc=4),
    'shield-wc3-helmet': dict(_W, shield=1, wc=3, helmet=1),
    'nores-cancel': dict(_W, resref=b'', cancel_live=1, helmet=1),
    'nores-idle': dict(_W, resref=b''),
    'assert-null-colors': dict(_W, cr_null=1),
    # probe sets (fixture arm_probe): exe 0x6c9b1e/0x6c9b32, 0x6c9bc7/
    # 0x6c9bdb, 0x6c9c6f/0x6c9c83 push cell (0x1,0x1)+hdr (0x0,0x1) in the
    # code-19 arm while ours passed FALSE,FALSE -> weapon cell slots read
    # 0x0101 vs 0x0000 (bSetAutoRequest/bWarningIfMissing probe)
    'probe-wc19-dual': dict(_W, shield=1, wc=19, helmet=1, probe=1),
    # exe 0x6ca39d/0x6ca3a4 lea ebp,[esi+0x40a] = m_heightCodeHelmet feeds
    # the helmet-base concats; ours used m_heightCode.  resRef "" keeps the
    # helmet A1/A3/A5 concats LAST (concat cell is last-write-wins); planted
    # XQL vs WQL tells the members apart.  The -ctl set (helmet code equal)
    # must stay EQUAL: it proves the DIFF set fails on operand identity.
    'probe-helmet-operand': dict(_W, resref=b'', helmet=1, probe=1,
                                 hc_helmet=b'XQL'),
    'probe-helmet-operand-ctl': dict(_W, resref=b'', helmet=1, probe=1,
                                     hc_helmet=b'WQL'),
}

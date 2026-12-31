"""0x6BDCB0 CGameAnimationTypeMonsterLayered::EquipWeapon.

Clean-room fixture through tools/emu/equip_fixture.py: synthetic vtable slot
0x94 (virtual ClearColorEffects 21/20/16), the weapon-search loop over
m_weaponResRef[0..1] (strcmp/CStringCompare), the match arm (g1/g2 weapon
cells, m_nMeleeWeaponReady, m_weaponLeftHand, palette SetRange x7,
SequenceSet/FrameSet), the no-match/empty arms (CancelRequest over the four
g1/g2 weapon cells), and the two assert arms (pAttackProb NULL,
colorRangeValues NULL on a match).  MIRROR_BAM and direction vs
m_extendDirectionTest sweep both cell/sequence formulas.

nomatch-cancel-mirror (mirror=1, cancel_live=1) is the gate-proof set: exe
0x6be119 cmp ds:0x8F8E14,ebp / 0x6be11f jne 0x6be145 (and empty-arm twins
0x6bdd50/0x6bdd56) skip m_currentVidCellWeaponExtend=NULL + the g1/g2
extend CancelRequests under MIRROR_BAM.  It ran DIFF until ffc584322 gated
ours' teardown on !MIRROR_BAM -- but only after the arming bug below was
fixed; with cancel_obj bound to 0 the guards never let a CancelRequest
fire on either side and the gate was invisible (calls 3/3, the 0x4E2E20
lesson).  The resref concat difference (exe resRef[0] via 0x7fa83c char
overload at 0x6bde42/0x6bdeea/0x6bdfa2/0x6be04e vs ours' whole-CString
concat, fixed in 5ec86bf86) stays emu-invisible: both sides' CString
helpers are inline_ok stubs and SetRes is ret-1 faked, so no compared lane
sees the built CResRef.
"""

import struct
import equip_fixture as ef

CASE = {
    'name': 'CGameAnimationTypeMonsterLayered::EquipWeapon',
    'short': 'MonsterLayered::EquipWeapon',
    'exe': 0x6BDCB0,
    'ours': ('map',
             '?EquipWeapon@CGameAnimationTypeMonsterLayered@@UAEXABVCString@@PAEIPBG@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLayered',
    'object': 'CGameAnimationTypeMonsterLayered',
    'size': 1456,
    'this_size': 0xB48,
    'members': (
        'm_resRef', 'm_currentVidCell', 'm_currentVidCellBase',
        'm_currentVidCellExtend', 'm_currentVidCellWeapon',
        'm_currentVidCellWeaponBase', 'm_currentVidCellWeaponExtend',
        'm_g1VidCellBase', 'm_g2VidCellBase',
        'm_g1VidCellWeaponBase', 'm_g1VidCellWeaponExtend',
        'm_g2VidCellWeaponBase', 'm_g2VidCellWeaponExtend',
        'm_weaponPalette', 'm_currentBamSequence', 'm_currentBamDirection',
        'm_weaponLeftHand', 'm_nMeleeWeaponReady', 'm_extendDirectionTest',
        'm_weaponResRef'),
    'field_mapped': True,
    # base_* keys let search() keep this hand-written table (it rebuilds one from
    # sizes.tsv unless chitin_ours+base_ours are both present in extra)
    'extra': dict(ef.common_extra(),
                  base_orig=0x8CF6D8,
                  base_ours=('map', '?g_pChitin@@3PAVCChitin@@A')),
    'returns': 'void',
}

_SHIFT_MEMBERS = (
    'm_currentVidCell', 'm_currentVidCellBase', 'm_currentVidCellExtend',
    'm_currentVidCellWeapon', 'm_currentVidCellWeaponBase',
    'm_currentVidCellWeaponExtend', 'm_g1VidCellBase', 'm_g2VidCellBase',
    'm_g1VidCellWeaponBase', 'm_g1VidCellWeaponExtend',
    'm_g2VidCellWeaponBase', 'm_g2VidCellWeaponExtend', 'm_weaponPalette',
    'm_currentBamSequence', 'm_currentBamDirection', 'm_weaponLeftHand',
    'm_nMeleeWeaponReady', 'm_extendDirectionTest')
_CANCEL_CELLS = ('m_g1VidCellWeaponBase', 'm_g2VidCellWeaponBase',
                 'm_g1VidCellWeaponExtend', 'm_g2VidCellWeaponExtend')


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

    ef.set_member_cstr(m, off['m_resRef'], ef.cstr_data(m, b"MGEN"))
    wbase = off['m_weaponResRef']
    ef.set_member_cstr(m, wbase, ef.cstr_data(m, b"WPN0"))
    ef.set_member_cstr(m, wbase + 4, ef.cstr_data(m, b"WPN1"))

    robj, _rdata = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x20 + i * 7) & 0xFF for i in range(8)]))
    pp = 0 if inp.get('pp_null') else ppbuf
    if pp:
        at = inp.get('attacks', (0, 0, 0, 0, 0, 0))
        m.uc.mem_write(pp, b''.join(struct.pack('<H', x & 0xFFFF)
                                    for x in at))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    m.set_arg('itemFlags', 0, struct.pack('<I', inp.get('itemFlags', 0)))
    m.set_arg('pAttackProb', 0, struct.pack('<I', pp))

    ptrs = {}
    if inp.get('base') == 'g1':
        ptrs['m_currentVidCellBase'] = 'm_g1VidCellBase'
    elif inp.get('base') == 'g2':
        ptrs['m_currentVidCellBase'] = 'm_g2VidCellBase'
    elif inp.get('base') == 'other':
        ptrs['m_currentVidCellBase'] = 0
    else:
        ptrs['m_currentVidCellBase'] = 'm_g1VidCellBase'
    pin = dict(inp)
    pin['ptrs'] = ptrs
    pin['u16s'] = {'m_currentBamSequence': inp.get('seq', 0),
                   'm_currentBamDirection': inp.get('dir', 0)}
    pin['u8s'] = {'m_extendDirectionTest': inp.get('ext', 0)}
    # plant_cells' 8th parameter is the dead legacy `cancel_member` slot
    # (unused in its body); passing cancel_obj positionally bound it there
    # and left the real cancel_obj=0, so the off[name]+0xA8 arming wrote
    # ZERO and both sides' `pRes != NULL` guards (exe 0x6be0fb mov
    # ecx,[esi+0x84e], 0x6be10a [esi+0xa02], gated 0x6be127 [esi+0x928] /
    # 0x6be136 [esi+0xadc]; empty arm 0x6bdd41 [esi+0xa02], 0x6bdd62
    # [esi+0x928]) always skipped -- NO CancelRequest ever recorded, calls
    # 3/3 = only ClearColorEffects (the 0x4E2E20 lesson).  Bind by keyword.
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, _CANCEL_CELLS,
                   cancel_obj=cancel_obj)
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(resref=b'WPN0', mirror=0, seq=3, dir=2, ext=15, frame=7,
          itemFlags=0, base='g1', cancel_live=0, attacks=(0, 0, 0, 0, 0, 0))
SETS = {
    'match0-g1-base-basic': dict(_W),
    'match0-g2-extend-left': dict(_W, base='g2', dir=16, itemFlags=0x80),
    'match0-other-base-g2': dict(_W, base='other', dir=16, itemFlags=0x01),
    'match1-mirror-base': dict(_W, resref=b'WPN1', mirror=1, dir=16,
                               ext=15, seq=5, frame=11),
    'match1-mirror-noextend': dict(_W, resref=b'WPN1', mirror=1, dir=9,
                                   ext=15, seq=2, frame=32767),
    'match0-dir-eq-ext': dict(_W, dir=15, ext=15, seq=1, frame=0),
    'nomatch-cancel': dict(_W, resref=b'ZZZ', cancel_live=1, dir=20),
    'nomatch-cancel-mirror': dict(_W, resref=b'Q', mirror=1, dir=3,
                                  cancel_live=1),
    'nomatch-nores': dict(_W, resref=b'', cancel_live=1),
    'nomatch-nores-idle': dict(_W, resref=b''),
    'assert-pp-null': dict(_W, pp_null=1),
    'assert-colors-null-match': dict(_W, cr_null=1),
}

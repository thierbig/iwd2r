"""0x6C8390 CGameAnimationTypeCharacter::EquipWeapon.

Fixture via tools/emu/equip_fixture.py.  pAttackProb NULL asserts; all-zero
pAttackProb returns; pAttackProb[0..2] dispatch (itemFlags 0x400 -> stubbed
EquipOffHWeapon, itemFlags 0x2 clear -> stubbed Equip1HWeapon, else the
in-body two-handed weaponCode 5 path); pAttackProb[3] (code 1 SA),
pAttackProb[4] (code 2 SX), pAttackProb[5] (code 3 SS); the shared
ClearColorEffects 21/20/16 tail, G1 weapon cell, palette SetRange 0..6,
SequenceSet/FrameSet, the empty-resRef cancel arms (a1/a2/a3 weapon bases and
g1 weapon base) and every UtilAssert arm (non-twohanded, MELEE_1HLR_MASK, null
colors) but one: with a shield present the exe stops, ours takes it off
(DEVIATION in the source).
"""

import struct
import equip_fixture as ef

_EXTRA = ef.common_extra()
_EXTRA.update({
    'eq1h_orig': 0x6C9A50,
    'eq1h_ours': ('map',
                  '?Equip1HWeapon@CGameAnimationTypeCharacter@@QAEXABVCString@@PAE@Z'),
    'eqoff_orig': 0x6CA830,
    'eqoff_ours': ('map',
                   '?EquipOffHWeapon@CGameAnimationTypeCharacter@@QAEXABVCString@@PAE@Z'),
})

CASE = {
    'name': 'CGameAnimationTypeCharacter::EquipWeapon',
    'short': 'Character::EquipWeapon',
    'exe': 0x6C8390,
    'ours': ('map',
             '?EquipWeapon@CGameAnimationTypeCharacter@@UAEXABVCString@@PAEIPBG@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x144E,
    'members': (
        'm_currentVidCell', 'm_currentVidCellShield',
        'm_currentVidCellShieldBase', 'm_currentVidCellHelmetBase',
        'm_currentVidCellWeapon', 'm_currentVidCellWeaponBase',
        'm_resRef', 'm_heightCode', 'm_heightCodeHelmet', 'm_weaponResRef',
        'm_shieldResRef', 'm_helmetResRef', 'm_armorCode', 'm_weaponCode',
        'm_weaponPalette', 'm_g1VidCellWeaponBase',
        'm_a1VidCellWeaponBase', 'm_a2VidCellWeaponBase',
        'm_a3VidCellWeaponBase', 'm_g1VidCellBase', 'm_a1VidCellBase',
        'm_a2VidCellBase', 'm_a3VidCellBase', 'm_g1VidCellShieldBase',
        'm_a1VidCellShieldBase', 'm_g1VidCellHelmetBase',
        'm_a1VidCellHelmetBase', 'm_a2VidCellHelmetBase',
        'm_a3VidCellHelmetBase', 'field_1434', 'm_currentBamSequence',
        'm_currentBamDirection', 'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': _EXTRA,
    'returns': 'void',
}

_CANCEL_CELLS = ('m_a1VidCellWeaponBase', 'm_a2VidCellWeaponBase',
                 'm_a3VidCellWeaponBase', 'm_g1VidCellWeaponBase',
                 'm_a1VidCellBase', 'm_a2VidCellBase', 'm_a3VidCellBase')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine
    BLK_PTR[0] = BLK_LO
    this, a, shift, span = ef.new_this(
        side, ctx, 'm_currentVidCell', CASE['this_size'])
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
    ef.set_member_cstr(m, off['m_resRef'], ef.cstr_data(m, b"CHMB"))
    ef.set_member_cstr(m, off['m_heightCode'], ef.cstr_data(m, b"WQL"))
    ef.set_member_cstr(m, off['m_heightCodeHelmet'],
                       ef.cstr_data(m, b"WQM"))
    ef.set_member_cstr(m, off['m_weaponResRef'], ef.cstr_data(m, b"SW01"))
    ef.set_member_cstr(m, off['m_shieldResRef'], ef.cstr_data(m, b"SH01"))
    ef.set_member_cstr(m, off['m_helmetResRef'], ef.cstr_data(m, b"HL01"))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x30 + i * 5) & 0xFF for i in range(8)]))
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
    ptrs['m_currentVidCellShield'] = (
        'm_g1VidCellShieldBase' if inp.get('shield') else 0)
    ptrs['m_currentVidCellShieldBase'] = (
        'm_g1VidCellShieldBase' if inp.get('shield_base') else 0)
    ptrs['m_currentVidCellHelmetBase'] = (
        'm_g1VidCellHelmetBase' if inp.get('helmet') else 0)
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
    m.add_stub({'name': 'CGameAnimationTypeCharacter::Equip1HWeapon',
                'kind': 'code', 'addr': addrs['eq1h_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameAnimationTypeCharacter::EquipOffHWeapon',
                'kind': 'code', 'addr': addrs['eqoff_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None], 'default': {'ret': 0}})
    return m


_W = dict(resref=b'SW01', attacks=(1, 0, 0, 0, 0, 0), itemFlags=0,
          wc=0, shield=0, shield_base=0, helmet=0, seq=3, dir=2, ext=15,
          frame=7)
SETS = {
    'zero-probs-return': dict(_W, attacks=(0, 0, 0, 0, 0, 0)),
    'assert-pp-null': dict(_W, pp_null=1),
    'twohand-flag-to-offh': dict(_W, itemFlags=0x400),
    'twohand-flag-to-offh-left': dict(_W, itemFlags=0x401),
    'onehand-flag-to-1h': dict(_W, itemFlags=0),
    'onehand-left-to-1h': dict(_W, itemFlags=0x80),
    'twohanded-inline': dict(_W, itemFlags=0x2),
    'twohanded-inline-left': dict(_W, itemFlags=0x82),
    'twohanded-inline-extend': dict(_W, itemFlags=0x2, dir=16, ext=15,
                                    seq=5, frame=9),
    # exe zero-extends m_currentBamDirection (xor eax,eax; mov ax) before the
    # add/sub @0x6c99e1-0x6c9a11 while ours reads a SHORT; the branch is a
    # signed 16-bit jle @0x6c99e8 so dir>=0x8000 takes the PLUS arm, and the
    # two sides differ by exactly 65536 in the dead high bits (stub compares
    # 0xFFFF; ours' SequenceSet takes a short) -- deciding set:
    'twohanded-inline-dir-high': dict(_W, itemFlags=0x2, dir=0x8000,
                                      seq=0x9000, ext=15, frame=9),
    'twohanded-helmet': dict(_W, itemFlags=0x2, helmet=1),
    'twohanded-nores-cancel': dict(_W, itemFlags=0x2, resref=b'',
                                   cancel_live=1),
    'twohanded-nores-helmet': dict(_W, itemFlags=0x2, resref=b'',
                                   helmet=1),
    'spear-prob3': dict(_W, attacks=(0, 0, 0, 1, 0, 0), itemFlags=0x2),
    'spear-prob3-helmet': dict(_W, attacks=(0, 0, 0, 1, 0, 0),
                               itemFlags=0x2, helmet=1),
    'spear-prob3-assert-notwohand': dict(_W, attacks=(0, 0, 0, 1, 0, 0)),
    'spear-prob3-assert-nullres': dict(_W, attacks=(0, 0, 0, 1, 0, 0),
                                       itemFlags=0x2, resref=b''),
    'crossbow-prob4': dict(_W, attacks=(0, 0, 0, 0, 1, 0), itemFlags=0x2,
                           helmet=1),
    'melee-prob5': dict(_W, attacks=(0, 0, 0, 0, 0, 1), itemFlags=0),
    'melee-prob5-shieldbase': dict(_W, attacks=(0, 0, 0, 0, 0, 1),
                                   shield_base=1, helmet=1),
    'melee-prob5-nores-cancel': dict(_W, attacks=(0, 0, 0, 0, 0, 1),
                                     resref=b'', cancel_live=1,
                                     shield_base=1),
    'melee-prob5-sextend': dict(_W, attacks=(0, 0, 0, 0, 0, 1), dir=16,
                                ext=15, seq=4, frame=33),
    'melee-prob5-assert-mask': dict(_W, attacks=(0, 0, 0, 0, 0, 1), wc=0x10),
    'melee-prob5-assert-twohand': dict(_W, attacks=(0, 0, 0, 0, 0, 1),
                                       itemFlags=0x2),
    'assert-null-colors': dict(_W, itemFlags=0x2, cr_null=1),
}

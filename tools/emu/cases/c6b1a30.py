"""Differential emu case: CGameAnimationTypeMonsterLarge::SetColorEffect (orig 0x6b1a30).

SetColorEffect(effectType, colorRange, tintColor, periodLength): switch on
colorRange & 0xF0; case 0x00 asserts m_currentVidCell and branches on
m_falseColor (AddRangeAffect, + SuppressTint x6 when effectType != 0, vs
SetTintColor only when effectType == 0) ; effectType != 0 on the
non-falseColor arm exits without calling anything.  Docstring correction
2026-12-29: the earlier "Monster adds the case 0x10 weapon arm" and
"AddResPaletteAffect" claims were false - raw tables jmptable 0x6b1c04 =
[0x6b1a59, 0x6b1bfc, 0x6b1be3], indextable 0x6b1c10 bytes at +0x00/+0x10/
+0x20/+0x30 = 00/01/01/01, so 0x10/0x20/0x30 all jump 0x6b1bfc (silent
no-op) and >0x30 hits the 0x6b1be3 assert; no weapon-cell (+0x956) read
exists anywhere in 0x6b1a30..0x6b1be3 (both sides: ours also breaks).
Fixture mirrors c6eda20 (MonsterIcewindNew::ClearColorEffects): the entry and
default UTIL_ASSERT arms stop both sides at the same noreturn UtilAssert stub
(masked args); every CVidCell colour method (DeleteRangeAffects, UnsuppressTint,
UnsuppressTintAllRanges, SuppressTint, SetTintColor, DeleteResPaletteAffect,
AddRangeAffect, AddResPaletteAffect) and CVidPalette::SetRange is stubbed by
orig address / ours map symbol, with the same name on both sides.  MIRROR_BAM
is planted per side at its own image .data address.  SetColorRange's palette
range reads *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap(): the exe
inlines the chain (0x8cf6dc -> [P+0x1c54] -> +0x3672), ours calls the two
accessors (stubbed inline_ok returning the same values).  The Virtual loops in
the All methods dispatch through a case-owned fake vtable whose slots 0x94/0x9c/
0xa4 hold each side's own ClearColorEffects / SetColorEffect / SetColorRange
address, so both sides execute their own real inner body.

Cell members are planted at each side's live offsets (ctx['off']: src header
comments vs build PDB) with the c55d3a0 live this-shift: every cell member is
asserted to sit at exe+2 on ours, and ours' this starts 2 bytes below the exe's
so every embedded CVidCell absolute address coincides across sides (receivers
compare unmasked).  field_map bridges the +2 this-relative writes, including
the inlined m_paletteAffects.suppressTints byte store (cell+0xA3) the exe's
UnsuppressTintAllRanges does vs ours' real accessor stub (store_this).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLarge::SetColorEffect',
    'short': 'CGameAnimationTypeMonsterLarge::SetColorEffect',
    'exe': 0x6b1a30,
    'ours': ('map', '?SetColorEffect@CGameAnimationTypeMonsterLarge@@UAEXEEIE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLarge',
    'this_size': 0xC00,
    'members': ('m_currentVidCell', 'm_falseColor', 'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_g2VidCellBase', 'm_g2VidCellExtend', 'm_g3VidCellBase', 'm_g3VidCellExtend', 'm_charPalette'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'dra_orig': 0x7AD400, 'dra_ours': ('map', '?DeleteRangeAffects@CVidCell@@QAEXG@Z'),
        'ust_orig': 0x7AE5B0, 'ust_ours': ('map', '?UnsuppressTint@CVidCell@@QAEXF@Z'),
        'ustall_ours': ('map', '?UnsuppressTintAllRanges@CVidCell@@QAEXXZ'),
        'suppress_orig': 0x7AE590, 'suppress_ours': ('map', '?SuppressTint@CVidCell@@QAEXF@Z'),
        'settint_orig': 0x7ACD60, 'settint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
        'delrp_orig': 0x7AD3A0, 'delrp_ours': ('map', '?DeleteResPaletteAffect@CVidCell@@QAEXXZ'),
        'addrange_orig': 0x7AD280, 'addrange_ours': ('map', '?AddRangeAffect@CVidCell@@QAEXGGIE@Z'),
        'addres_orig': 0x7AE320, 'addres_ours': ('map', '?AddResPaletteAffect@CVidCell@@QAEXGIE@Z'),
        'palrange_orig': 0x7BF7D0,
        'palrange_ours': ('map', '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
        'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'mirror_orig': 0x8F8E14, 'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getbm_ours': ('map', '?GetMasterBitmap@CInfGame@@QAEPAVCVidBitmap@@XZ'),
        'vclear_orig': 0x6b16e0, 'vclear_ours': ('map', '?ClearColorEffects@CGameAnimationTypeMonsterLarge@@UAEXE@Z'),
        'veffect_orig': 0x6b1a30, 'veffect_ours': ('map', '?SetColorEffect@CGameAnimationTypeMonsterLarge@@UAEXEEIE@Z'),
        'vrange_orig': 0x6b1d20, 'vrange_ours': ('map', '?SetColorRange@CGameAnimationTypeMonsterLarge@@UAEXEE@Z'),
    },
}

CELLS = ['m_g1VidCellBase', 'm_g1VidCellExtend', 'm_g2VidCellBase', 'm_g2VidCellExtend', 'm_g3VidCellBase', 'm_g3VidCellExtend']
PALETTES = ['m_charPalette']
ARGS = ['effectType', 'colorRange', 'tintColor', 'periodLength']
CHAIN_P = 0x00802000     # [0x8cf6dc] (g_pBaldurChitin) preseed
CHAIN_G = 0x00804000     # [CHAIN_P+0x1c54] (GetObjectGame result)
BITMAP_V = CHAIN_G + 0x3672
SUPPRESS_TINTS = 0xA3    # CVidCell::m_paletteAffects.suppressTints


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack

    off = ctx['off'][side]
    off_o, off_u = ctx['off']['orig'], ctx['off']['ours']
    shift = off_o['m_currentVidCell'] - off_u['m_currentVidCell']
    assert shift == -2, shift
    fmap = ctx['field_map']
    for name in CELLS:
        assert off_u[name] - off_o[name] == 2, (name, off_o[name], off_u[name])
        assert fmap.get(off_o[name] + SUPPRESS_TINTS) == off_u[name] + SUPPRESS_TINTS, name
    assert set(CELLS) <= set(PALETTES) | set(CELLS)

    BLK_PTR[0] = BLK_LO
    vt = blk_alloc(0x100)
    arg_addrs = {n: blk_alloc(4) for n in ARGS}
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    if side == 'ours' and shift:
        this = ((BLK_PTR[0] + 0xF) & ~0xF) + shift
        BLK_PTR[0] = this + size
    else:
        this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [(n, arg_addrs[n], 4, 'value') for n in ARGS])

    for n in ARGS:
        m.set_arg(n, 0, pack('<I', inp.get({
            'colorRange': 'cr', 'rangeValue': 'rv', 'effectType': 'et',
            'tintColor': 'tint', 'periodLength': 'period'}[n], 0)))

    # entry gate + mode flags
    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp.get('gate_null') else 1))
    m.set_this(off['m_falseColor'], pack('<I', 1 if inp.get('fc') else 0))
    if 'm_currentVidCellWeapon' in off:
        m.set_this(off['m_currentVidCellWeapon'],
                   pack('<I', 0 if inp.get('weapon_null') else 1))
    m.uc.mem_write(addrs['mirror_' + side], pack('<I', inp.get('mirror', 0)))

    # fake vtable: same address both sides, per-side target addresses
    m.set_this(0, pack('<I', vt))
    m.uc.mem_write(vt + 0x94, pack('<I', addrs['vclear_' + side]))
    m.uc.mem_write(vt + 0x9C, pack('<I', addrs['veffect_' + side]))
    m.uc.mem_write(vt + 0xA4, pack('<I', addrs['vrange_' + side]))

    if side == 'orig':
        m.uc.mem_write(0x8CF6DC, pack('<I', CHAIN_P))
        m.uc.mem_write(CHAIN_P + 0x1C54, pack('<I', CHAIN_G))

    stubs = [
        dict(name='CVidCell::DeleteRangeAffects', kind='code',
             addr=addrs['dra_' + side], conv='thiscall', nargs=1, pop=4,
             arg_masks=[None, 0xFFFF], default={'ret': 0}),
        dict(name='CVidCell::UnsuppressTint', kind='code',
             addr=addrs['ust_' + side], conv='thiscall', nargs=1, pop=4,
             arg_masks=[None, 0xFFFF], default={'ret': 0}),
        dict(name='CVidCell::SuppressTint', kind='code',
             addr=addrs['suppress_' + side], conv='thiscall', nargs=1, pop=4,
             arg_masks=[None, 0xFFFF], default={'ret': 0}),
        dict(name='CVidImage::SetTintColor', kind='code',
             addr=addrs['settint_' + side], conv='thiscall', nargs=1, pop=4,
             arg_masks=[None, None], default={'ret': 0}),
        dict(name='CVidCell::DeleteResPaletteAffect', kind='code',
             addr=addrs['delrp_' + side], conv='thiscall', nargs=0, pop=0,
             default={'ret': 0}),
        dict(name='CVidCell::AddRangeAffect', kind='code',
             addr=addrs['addrange_' + side], conv='thiscall', nargs=4, pop=16,
             arg_masks=[None, 0xFF, 0xFFFF, None, 0xFF], default={'ret': 0}),
        dict(name='CVidCell::AddResPaletteAffect', kind='code',
             addr=addrs['addres_' + side], conv='thiscall', nargs=3, pop=12,
             arg_masks=[None, 0xFFFF, None, 0xFF], default={'ret': 0}),
        dict(name='CVidPalette::SetRange', kind='code',
             addr=addrs['palrange_' + side], conv='thiscall', nargs=3, pop=12,
             arg_masks=[0, 0xFFFF, 0xFFFF, None], default={'ret': 0}),
        dict(name='CUtil::UtilAssert', kind='code',
             addr=addrs['assert_' + side], conv='cdecl', nargs=4, pop=0,
             noreturn=True, arg_masks=[0, 0, 0, 0], default={'ret': 0}),
    ]
    if side == 'ours':
        stubs += [
            dict(name='CVidCell::UnsuppressTintAllRanges', kind='code',
                 addr=addrs['ustall_ours'], conv='thiscall', nargs=0, pop=0,
                 action='store_this',
                 stores=[(SUPPRESS_TINTS, 1, 0)], default={'ret': 0},
                 inline_ok=True),
            dict(name='CBaldurChitin::GetObjectGame', kind='code',
                 addr=addrs['getobj_ours'], conv='thiscall', nargs=0, pop=0,
                 default={'ret': CHAIN_P}, inline_ok=True),
            dict(name='CInfGame::GetMasterBitmap', kind='code',
                 addr=addrs['getbm_ours'], conv='thiscall', nargs=0, pop=0,
                 default={'ret': BITMAP_V}, inline_ok=True),
        ]
    for spec in stubs:
        m.add_stub(spec)
    return m


SETS = {'fc-et0-range0': {'cr': 3, 'rv': 42, 'et': 0, 'tint': 1193046, 'period': 30, 'fc': 1, 'mirror': 0, 'gate_null': 0, 'weapon_null': 0}, 'fc-et1-range0': {'cr': 3, 'rv': 42, 'et': 2, 'tint': 1193046, 'period': 30, 'fc': 1, 'mirror': 0, 'gate_null': 0, 'weapon_null': 0}, 'fc-et1-mirror': {'cr': 3, 'rv': 42, 'et': 2, 'tint': 1193046, 'period': 30, 'fc': 1, 'mirror': 1, 'gate_null': 0, 'weapon_null': 0}, 'plain-et0-range0': {'cr': 0, 'rv': 42, 'et': 0, 'tint': 1193046, 'period': 30, 'fc': 0, 'mirror': 0, 'gate_null': 0, 'weapon_null': 0}, 'plain-et1-range0': {'cr': 0, 'rv': 42, 'et': 2, 'tint': 1193046, 'period': 30, 'fc': 0, 'mirror': 0, 'gate_null': 0, 'weapon_null': 0}, 'plain-et1-mirror': {'cr': 0, 'rv': 42, 'et': 2, 'tint': 1193046, 'period': 30, 'fc': 0, 'mirror': 1, 'gate_null': 0, 'weapon_null': 0}, 'range10': {'cr': 16, 'rv': 42, 'et': 1, 'tint': 1193046, 'period': 30, 'fc': 1, 'mirror': 0, 'gate_null': 0, 'weapon_null': 0}, 'range20': {'cr': 32, 'rv': 42, 'et': 1, 'tint': 1193046, 'period': 30, 'fc': 1, 'mirror': 0, 'gate_null': 0, 'weapon_null': 0}, 'range30': {'cr': 48, 'rv': 42, 'et': 1, 'tint': 1193046, 'period': 30, 'fc': 1, 'mirror': 0, 'gate_null': 0, 'weapon_null': 0}, 'default-assert': {'cr': 64, 'rv': 42, 'et': 1, 'tint': 1193046, 'period': 30, 'fc': 1, 'mirror': 0, 'gate_null': 0, 'weapon_null': 0}, 'gate-null': {'cr': 0, 'rv': 42, 'et': 1, 'tint': 1193046, 'period': 30, 'fc': 1, 'mirror': 0, 'gate_null': 1, 'weapon_null': 0}}

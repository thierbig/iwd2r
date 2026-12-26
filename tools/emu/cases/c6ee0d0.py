"""Differential emu case: CGameAnimationTypeMonsterIcewindNew::SetColorEffect (orig 0x6EE0D0).

icewind-new 14 animation body + weapon cells Base/Extend: no m_falseColor; !MIRROR_BAM gates both Extend batches; weapon arms gate on m_currentVidCellWeapon != NULL && GetResRef().IsValid() (SetColorEffect 0x10, SetColorEffectAll/SetColorRange/SetColorRangeAll weapon loops); ClearColorEffectsAll self-dispatches cr and cr|0x10 per range. SetColorEffect(effectType, colorRange, tintColor, periodLength): the switch on colorRange & 0xF0, effectType / falseColor / mirror / layer-pointer arms and the default assert.

Members/states: fields m_currentVidCell(ptr), m_currentVidCellWeapon(ptr); embedded cells 56; pointer-array groups 0; palettes m_charPalette, m_weaponPalette.
Original fix included: case 0x10 is gated on m_currentVidCellWeapon != NULL && GetResRef().IsValid(); the default assert is UTIL_ASSERT(FALSE).


Stubs: DeleteRangeAffects/UnsuppressTint/SuppressTint/AddRangeAffect/DeleteResPaletteAffect/AddResPaletteAffect/SetTintColor/SetRange by exe address or build map name; UtilAssert noreturn both sides so entry and default asserts compare as a termination.

Fixture: this block sized max(CASE this_size, ctx our_end), every state field planted at its side's live offset (ctx['off']); MIRROR_BAM planted at each image's global; the CVidCell colour methods, CResRef::IsValid (exe GetResRef 0x78AA20) and UtilAssert are stubbed by map name; ours' out-of-line UnsuppressTintAllRanges is an inline_ok stub (the exe inlines the suppressTints byte store); a synthetic vtable maps slots 0x94/0x98/0x9C/0xA0/0xA4/0xA8 to the real per-side methods so self-dispatch runs both bodies; the g_pBaldurChitin -> CInfGame -> m_rgbMasterBitmap chain is planted so both sides pass the same bitmap pointer to CVidPalette::SetRange.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewindNew::SetColorEffect',
    'short': 'MonsterIcewindNew::SetColorEffect',
    'exe': 0x6EE0D0,
    'ours': '?SetColorEffect@CGameAnimationTypeMonsterIcewindNew@@UAEXEEIE@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewindNew',
    'this_size': 0x3510,
    'members': ('m_currentVidCell', 'm_currentVidCellWeapon', 'm_a1VidCellBase', 'm_a2VidCellBase', 'm_a3VidCellBase', 'm_a4VidCellBase', 'm_deVidCellBase', 'm_ghVidCellBase', 'm_slVidCellBase', 'm_guVidCellBase', 'm_spVidCellBase', 'm_caVidCellBase', 'm_scVidCellBase', 'm_sdVidCellBase', 'm_twVidCellBase', 'm_wkVidCellBase', 'm_a1VidCellExtend', 'm_a2VidCellExtend', 'm_a3VidCellExtend', 'm_a4VidCellExtend', 'm_deVidCellExtend', 'm_ghVidCellExtend', 'm_slVidCellExtend', 'm_guVidCellExtend', 'm_spVidCellExtend', 'm_caVidCellExtend', 'm_scVidCellExtend', 'm_sdVidCellExtend', 'm_twVidCellExtend', 'm_wkVidCellExtend', 'm_a1VidCellWeaponBase', 'm_a2VidCellWeaponBase', 'm_a3VidCellWeaponBase', 'm_a4VidCellWeaponBase', 'm_deVidCellWeaponBase', 'm_ghVidCellWeaponBase', 'm_slVidCellWeaponBase', 'm_guVidCellWeaponBase', 'm_spVidCellWeaponBase', 'm_caVidCellWeaponBase', 'm_scVidCellWeaponBase', 'm_sdVidCellWeaponBase', 'm_twVidCellWeaponBase', 'm_wkVidCellWeaponBase', 'm_a1VidCellWeaponExtend', 'm_a2VidCellWeaponExtend', 'm_a3VidCellWeaponExtend', 'm_a4VidCellWeaponExtend', 'm_deVidCellWeaponExtend', 'm_ghVidCellWeaponExtend', 'm_slVidCellWeaponExtend', 'm_guVidCellWeaponExtend', 'm_spVidCellWeaponExtend', 'm_caVidCellWeaponExtend', 'm_scVidCellWeaponExtend', 'm_sdVidCellWeaponExtend', 'm_twVidCellWeaponExtend', 'm_wkVidCellWeaponExtend', 'm_charPalette', 'm_weaponPalette'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'clear_orig': 0x6EDA20,
        'clear_ours': ('map', '?ClearColorEffects@CGameAnimationTypeMonsterIcewindNew@@UAEXE@Z'),
        'clearall_orig': 0x6EE070,
        'clearall_ours': ('map', '?ClearColorEffectsAll@CGameAnimationTypeMonsterIcewindNew@@UAEXXZ'),
        'seteff_orig': 0x6EE0D0,
        'seteff_ours': ('map', '?SetColorEffect@CGameAnimationTypeMonsterIcewindNew@@UAEXEEIE@Z'),
        'seteffall_orig': 0x6EE930,
        'seteffall_ours': ('map', '?SetColorEffectAll@CGameAnimationTypeMonsterIcewindNew@@UAEXEIE@Z'),
        'setrange_orig': 0x6EE9E0,
        'setrange_ours': ('map', '?SetColorRange@CGameAnimationTypeMonsterIcewindNew@@UAEXEE@Z'),
        'setrangeall_orig': 0x6EEB10,
        'setrangeall_ours': ('map', '?SetColorRangeAll@CGameAnimationTypeMonsterIcewindNew@@UAEXE@Z'),
        'dra_orig': 0x7AD400,
        'dra_ours': ('map', '?DeleteRangeAffects@CVidCell@@QAEXG@Z'),
        'ust_orig': 0x7AE5B0,
        'ust_ours': ('map', '?UnsuppressTint@CVidCell@@QAEXF@Z'),
        'sup_orig': 0x7AE590,
        'sup_ours': ('map', '?SuppressTint@CVidCell@@QAEXF@Z'),
        'ar_orig': 0x7AD280,
        'ar_ours': ('map', '?AddRangeAffect@CVidCell@@QAEXGGIE@Z'),
        'drp_orig': 0x7AD3A0,
        'drp_ours': ('map', '?DeleteResPaletteAffect@CVidCell@@QAEXXZ'),
        'arp_orig': 0x7AE320,
        'arp_ours': ('map', '?AddResPaletteAffect@CVidCell@@QAEXGIE@Z'),
        'tint_orig': 0x7ACD60,
        'tint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
        'vrange_orig': 0x7BF7D0,
        'vrange_ours': ('map', '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
        'valid_orig': 0x78AA20,
        'valid_ours': ('map', '?IsValid@CResRef@@QBEHXZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'mirror_orig': 0x8F8E14,
        'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
        'unsupall_ours': ('map', '?UnsuppressTintAllRanges@CVidCell@@QAEXXZ'),
    },
}

RECV_MASK = 0
FIELDS = {'m_currentVidCell': 'ptr', 'm_currentVidCellWeapon': 'ptr'}
EMBEDDED = ('m_a1VidCellBase', 'm_a2VidCellBase', 'm_a3VidCellBase', 'm_a4VidCellBase', 'm_deVidCellBase', 'm_ghVidCellBase', 'm_slVidCellBase', 'm_guVidCellBase', 'm_spVidCellBase', 'm_caVidCellBase', 'm_scVidCellBase', 'm_sdVidCellBase', 'm_twVidCellBase', 'm_wkVidCellBase', 'm_a1VidCellExtend', 'm_a2VidCellExtend', 'm_a3VidCellExtend', 'm_a4VidCellExtend', 'm_deVidCellExtend', 'm_ghVidCellExtend', 'm_slVidCellExtend', 'm_guVidCellExtend', 'm_spVidCellExtend', 'm_caVidCellExtend', 'm_scVidCellExtend', 'm_sdVidCellExtend', 'm_twVidCellExtend', 'm_wkVidCellExtend', 'm_a1VidCellWeaponBase', 'm_a2VidCellWeaponBase', 'm_a3VidCellWeaponBase', 'm_a4VidCellWeaponBase', 'm_deVidCellWeaponBase', 'm_ghVidCellWeaponBase', 'm_slVidCellWeaponBase', 'm_guVidCellWeaponBase', 'm_spVidCellWeaponBase', 'm_caVidCellWeaponBase', 'm_scVidCellWeaponBase', 'm_sdVidCellWeaponBase', 'm_twVidCellWeaponBase', 'm_wkVidCellWeaponBase', 'm_a1VidCellWeaponExtend', 'm_a2VidCellWeaponExtend', 'm_a3VidCellWeaponExtend', 'm_a4VidCellWeaponExtend', 'm_deVidCellWeaponExtend', 'm_ghVidCellWeaponExtend', 'm_slVidCellWeaponExtend', 'm_guVidCellWeaponExtend', 'm_spVidCellWeaponExtend', 'm_caVidCellWeaponExtend', 'm_scVidCellWeaponExtend', 'm_sdVidCellWeaponExtend', 'm_twVidCellWeaponExtend', 'm_wkVidCellWeaponExtend')
PTR_GROUPS = ()

ARGS = {
    'clear': ('colorRange',),
    'clearall': (),
    'seteff': ('effectType', 'colorRange', 'tintColor', 'periodLength'),
    'seteffall': ('effectType', 'tintColor', 'periodLength'),
    'setrange': ('colorRange', 'rangeValue'),
    'setrangeall': ('rangeValue',),
}
CASE_KIND = 'seteff'


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    arg_blocks = []
    for name in ARGS[CASE_KIND]:
        arg_blocks.append((name, blk_alloc(4), 4, 'val'))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, arg_blocks)

    def put_arg(name, value):
        m.set_arg(name, 0, pack('<I', value & 0xFFFFFFFF))

    if 'colorRange' in ARGS[CASE_KIND]:
        put_arg('colorRange', inp['cr'])
    if 'effectType' in ARGS[CASE_KIND]:
        put_arg('effectType', inp['et'] & 0xFF)
    if 'tintColor' in ARGS[CASE_KIND]:
        put_arg('tintColor', inp['tint'])
    if 'periodLength' in ARGS[CASE_KIND]:
        put_arg('periodLength', inp['per'] & 0xFF)
    if 'rangeValue' in ARGS[CASE_KIND]:
        put_arg('rangeValue', inp['rv'] & 0xFF)

    off = ctx['off'][side]

    # state fields at each side's live offset (packed exe vs aligned ours)
    for name, kind in FIELDS.items():
        if name == 'm_currentVidCell':
            m.set_this(off[name], pack('<I', 0 if inp.get('gate_null') else 1))
        elif kind == 'bool':
            val = inp.get({'m_falseColor': 'fc', 'm_bExtendDir': 'ext',
                           'm_bEquipHelmet': 'helm'}[name], 0)
            m.set_this(off[name], pack('<I', val))
        elif kind == 'byte':
            m.set_this(off[name], pack('<B', inp['nq'] & 0xFF))
        elif kind == 'ptr':
            pass  # planted below

    # pointer-array receivers: one zeroed 8-cell array per group, identical
    # address on both sides (heap bump) so the receiver addresses witness the
    # 0xDA CVidCell stride and quad index order directly
    for name in PTR_GROUPS:
        arr = m.preseed_heap(8 * 0xDA, b'\0' * (8 * 0xDA), 0)
        m.set_this(off[name], pack('<I', arr))

    # layer vidcell pointers (weapon/shield/helmet) and IsValid map
    valid_pairs = {}
    for name, key in (('m_currentVidCellWeapon', 'wp'),
                      ('m_currentVidCellShield', 'sh'),
                      ('m_currentVidCellHelmet', 'he')):
        if name in FIELDS:
            cell = m.preseed_heap(0x100, b'\0' * 0x100, 0)
            state = inp.get(key, 'null')
            m.set_this(off[name], pack('<I', 0 if state == 'null' else cell))
            if key == 'wp':
                vstr = m.preseed_heap(4, b'A\0\0\0', 0)
                valid_pairs[cell + 0xAC] = {
                    'ret': vstr if state == 'ok' else 0}
    if not valid_pairs:
        # keep the heap bump identical on both sides for every class
        m.preseed_heap(4, b'A\0\0\0', 0)

    # MIRROR_BAM per side's image .data (host write, outside the diff)
    m.uc.mem_write(addrs['mirror_' + side], pack('<I', inp.get('mir', 0)))

    # g_pBaldurChitin -> CInfGame -> m_rgbMasterBitmap chain: both sides
    # compute the same bitmap pointer G0 + 0x3672 (the exe inline adds the
    # master offset; ours runs GetObjectGame/GetMasterBitmap for real)
    G0 = 0x11000000
    chitin = m.preseed_heap(0x2400, b'\0' * 0x2400, 0)
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + 0x1C54, pack('<I', G0))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        master = layout.our_offsets(pdb, 'CInfGame')['m_rgbMasterBitmap'][0]
        assert gog + 4 <= 0x2400
        m.uc.mem_write(chitin + gog, pack('<I', G0 + (0x3672 - master)))

    # synthetic vtable: self-dispatch executes the real per-side methods
    vtbl = m.preseed_heap(0x100, b'\0' * 0x100, 0)
    m.set_this(0, pack('<I', vtbl))
    for slot, key in ((0x94, 'clear'), (0x98, 'clearall'), (0x9C, 'seteff'),
                      (0xA0, 'seteffall'), (0xA4, 'setrange'),
                      (0xA8, 'setrangeall')):
        if key + '_orig' in addrs:
            m.uc.mem_write(vtbl + slot, pack('<I', addrs[key + '_' + side]))

    def stub(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': addrs[key + '_' + side],
                'conv': conv, 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    stub('CVidCell::DeleteRangeAffects', 'dra', 'thiscall', 1, 4,
         arg_masks=[RECV_MASK, 0xFFFF], default={'ret': 0})
    stub('CVidCell::UnsuppressTint', 'ust', 'thiscall', 1, 4,
         arg_masks=[RECV_MASK, 0xFFFF], default={'ret': 0})
    stub('CVidCell::SuppressTint', 'sup', 'thiscall', 1, 4,
         arg_masks=[RECV_MASK, 0xFFFF], default={'ret': 0})
    stub('CVidCell::AddRangeAffect', 'ar', 'thiscall', 4, 16,
         arg_masks=[RECV_MASK, 0xFFFF, 0xFFFF, None, 0xFF],
         default={'ret': 0})
    stub('CVidCell::DeleteResPaletteAffect', 'drp', 'thiscall', 0, 0,
         arg_masks=[RECV_MASK], default={'ret': 0})
    stub('CVidCell::AddResPaletteAffect', 'arp', 'thiscall', 3, 12,
         arg_masks=[RECV_MASK, 0xFFFF, None, 0xFF], default={'ret': 0})
    stub('CVidImage::SetTintColor', 'tint', 'thiscall', 1, 4,
         arg_masks=[RECV_MASK, None], default={'ret': 0})
    stub('CVidPalette::SetRange', 'vrange', 'thiscall', 3, 12,
         arg_masks=[0, 0xFFFF, 0xFFFF, None], default={'ret': 0})
    # the exe calls CResRef::GetResRef 0x78AA20 (returns the resref pointer,
    # caller tests [eax] != 0); ours calls CResRef::IsValid (returns BOOL).
    # One stub name and one ret_by_ecx map keeps the call lanes symmetric;
    # passing the nonzero 'A' pointer satisfies both callers.
    stub('CResRef::IsValid', 'valid', 'thiscall', 0, 0,
         ret_by_ecx=valid_pairs, default={'ret': 0})
    stub('CUtil::UtilAssert', 'assert', 'cdecl', 4, 0,
         noreturn=True, arg_masks=[0, 0, 0, 0], default={'ret': 0})
    if side == 'ours':
        # the exe inlines CVidCell::UnsuppressTintAllRanges (suppressTints
        # byte = 0); ours calls the out-of-line body -- stub it inline_ok so
        # the unrecorded write is the same missing write as the stubbed cell
        # calls (the final state stays all-zero and equal)
        m.add_stub({'name': 'CVidCell::UnsuppressTintAllRanges', 'kind': 'code',
                    'addr': addrs['unsupall_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m

SETS = {
    'body-et0-mirror0': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-et0-mirror1': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-et1-mirror0': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-et1-mirror1': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-nibble5-et1': {'cr': 21, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-null-r10': {'cr': 16, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-bad-resref-r10': {'cr': 16, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'bad', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-et0-mirror0': {'cr': 16, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'ok', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-et0-mirror1': {'cr': 16, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'ok', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-et1-mirror0': {'cr': 16, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'ok', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-et1-mirror1': {'cr': 16, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'ok', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-nibble15-et1': {'cr': 21, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'ok', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'noop-20': {'cr': 32, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'noop-30': {'cr': 48, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'default-assert-40': {'cr': 64, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'gate-null-assert': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 1},
}

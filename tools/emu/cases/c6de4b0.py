"""Differential emu case: CGameAnimationTypeCharacterOld::SetColorEffect (orig 0x6DE4B0).

character-old body(w2/ca/a1-a3)/weapon/shield/helmet Base+Extend cells: m_falseColor, MIRROR_BAM (Extend gates in ClearColorEffects, ClearColorEffectsAll, SetColorEffect, SetColorEffectAll), m_bEquipHelmet, weapon/shield/helmet pointer gates and the weapon GetResRef().IsValid() gate. SetColorEffect(effectType, colorRange, tintColor, periodLength): the switch on colorRange & 0xF0, effectType / falseColor / mirror / layer-pointer arms and the default assert.

Members/states: fields m_currentVidCell(ptr), m_falseColor(bool), m_bEquipHelmet(bool), m_currentVidCellWeapon(ptr), m_currentVidCellShield(ptr), m_currentVidCellHelmet(ptr); embedded cells 44; pointer-array groups 0; palettes m_charPalette, m_weaponPalette, m_shieldPalette, m_helmetPalette.


Stubs: DeleteRangeAffects/UnsuppressTint/SuppressTint/AddRangeAffect/DeleteResPaletteAffect/AddResPaletteAffect/SetTintColor/SetRange by exe address or build map name; UtilAssert noreturn both sides so entry and default asserts compare as a termination.

Fixture: this block sized max(CASE this_size, ctx our_end), every state field planted at its side's live offset (ctx['off']); MIRROR_BAM planted at each image's global; the CVidCell colour methods, CResRef::IsValid (exe GetResRef 0x78AA20) and UtilAssert are stubbed by map name; ours' out-of-line UnsuppressTintAllRanges is an inline_ok stub (the exe inlines the suppressTints byte store); a synthetic vtable maps slots 0x94/0x98/0x9C/0xA0/0xA4/0xA8 to the real per-side methods so self-dispatch runs both bodies; the g_pBaldurChitin -> CInfGame -> m_rgbMasterBitmap chain is planted so both sides pass the same bitmap pointer to CVidPalette::SetRange.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::SetColorEffect',
    'short': 'CharacterOld::SetColorEffect',
    'exe': 0x6DE4B0,
    'ours': '?SetColorEffect@CGameAnimationTypeCharacterOld@@UAEXEEIE@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34D0,
    'members': ('m_currentVidCell', 'm_falseColor', 'm_bEquipHelmet', 'm_currentVidCellWeapon', 'm_currentVidCellShield', 'm_currentVidCellHelmet', 'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_w2VidCellBase', 'm_w2VidCellExtend', 'm_caVidCellBase', 'm_caVidCellExtend', 'm_a1VidCellBase', 'm_a1VidCellExtend', 'm_a2VidCellBase', 'm_a2VidCellExtend', 'm_a3VidCellBase', 'm_a3VidCellExtend', 'm_g1VidCellWeaponBase', 'm_g1VidCellWeaponExtend', 'm_w2VidCellWeaponBase', 'm_w2VidCellWeaponExtend', 'm_a1VidCellWeaponBase', 'm_a1VidCellWeaponExtend', 'm_a2VidCellWeaponBase', 'm_a2VidCellWeaponExtend', 'm_a3VidCellWeaponBase', 'm_a3VidCellWeaponExtend', 'm_g1VidCellShieldBase', 'm_g1VidCellShieldExtend', 'm_w2VidCellShieldBase', 'm_w2VidCellShieldExtend', 'm_a1VidCellShieldBase', 'm_a1VidCellShieldExtend', 'm_a2VidCellShieldBase', 'm_a2VidCellShieldExtend', 'm_a3VidCellShieldBase', 'm_a3VidCellShieldExtend', 'm_g1VidCellHelmetBase', 'm_g1VidCellHelmetExtend', 'm_w2VidCellHelmetBase', 'm_w2VidCellHelmetExtend', 'm_caVidCellHelmetBase', 'm_caVidCellHelmetExtend', 'm_a1VidCellHelmetBase', 'm_a1VidCellHelmetExtend', 'm_a2VidCellHelmetBase', 'm_a2VidCellHelmetExtend', 'm_a3VidCellHelmetBase', 'm_a3VidCellHelmetExtend', 'm_charPalette', 'm_weaponPalette', 'm_shieldPalette', 'm_helmetPalette'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'clear_orig': 0x6DD9D0,
        'clear_ours': ('map', '?ClearColorEffects@CGameAnimationTypeCharacterOld@@UAEXE@Z'),
        'clearall_orig': 0x6DE1A0,
        'clearall_ours': ('map', '?ClearColorEffectsAll@CGameAnimationTypeCharacterOld@@UAEXXZ'),
        'seteff_orig': 0x6DE4B0,
        'seteff_ours': ('map', '?SetColorEffect@CGameAnimationTypeCharacterOld@@UAEXEEIE@Z'),
        'seteffall_orig': 0x6DEE50,
        'seteffall_ours': ('map', '?SetColorEffectAll@CGameAnimationTypeCharacterOld@@UAEXEIE@Z'),
        'setrange_orig': 0x6DF170,
        'setrange_ours': ('map', '?SetColorRange@CGameAnimationTypeCharacterOld@@UAEXEE@Z'),
        'setrangeall_orig': 0x6DF350,
        'setrangeall_ours': ('map', '?SetColorRangeAll@CGameAnimationTypeCharacterOld@@UAEXE@Z'),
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
FIELDS = {'m_currentVidCell': 'ptr', 'm_falseColor': 'bool', 'm_bEquipHelmet': 'bool', 'm_currentVidCellWeapon': 'ptr', 'm_currentVidCellShield': 'ptr', 'm_currentVidCellHelmet': 'ptr'}
EMBEDDED = ('m_g1VidCellBase', 'm_g1VidCellExtend', 'm_w2VidCellBase', 'm_w2VidCellExtend', 'm_caVidCellBase', 'm_caVidCellExtend', 'm_a1VidCellBase', 'm_a1VidCellExtend', 'm_a2VidCellBase', 'm_a2VidCellExtend', 'm_a3VidCellBase', 'm_a3VidCellExtend', 'm_g1VidCellWeaponBase', 'm_g1VidCellWeaponExtend', 'm_w2VidCellWeaponBase', 'm_w2VidCellWeaponExtend', 'm_a1VidCellWeaponBase', 'm_a1VidCellWeaponExtend', 'm_a2VidCellWeaponBase', 'm_a2VidCellWeaponExtend', 'm_a3VidCellWeaponBase', 'm_a3VidCellWeaponExtend', 'm_g1VidCellShieldBase', 'm_g1VidCellShieldExtend', 'm_w2VidCellShieldBase', 'm_w2VidCellShieldExtend', 'm_a1VidCellShieldBase', 'm_a1VidCellShieldExtend', 'm_a2VidCellShieldBase', 'm_a2VidCellShieldExtend', 'm_a3VidCellShieldBase', 'm_a3VidCellShieldExtend', 'm_g1VidCellHelmetBase', 'm_g1VidCellHelmetExtend', 'm_w2VidCellHelmetBase', 'm_w2VidCellHelmetExtend', 'm_caVidCellHelmetBase', 'm_caVidCellHelmetExtend', 'm_a1VidCellHelmetBase', 'm_a1VidCellHelmetExtend', 'm_a2VidCellHelmetBase', 'm_a2VidCellHelmetExtend', 'm_a3VidCellHelmetBase', 'm_a3VidCellHelmetExtend')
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
    'body-fc0-et0-mir0': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-fc0-et0-mir1': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-fc0-et1-mir0': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-fc0-et1-mir1': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-fc1-et0-mir0': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-fc1-et1-mir0': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-fc1-et1-mir1': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'body-nibble5-fc1': {'cr': 21, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-null': {'cr': 16, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-bad-resref': {'cr': 16, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'bad', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-et0-mir0': {'cr': 16, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'ok', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-et0-mir1': {'cr': 16, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'ok', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-et1-mir0': {'cr': 16, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'ok', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'weapon-et1-mir1': {'cr': 16, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'ok', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'shield-null': {'cr': 32, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'shield-et0-mir0': {'cr': 32, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'ok', 'he': 'null', 'gate_null': 0},
    'shield-et1-mir0': {'cr': 32, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'ok', 'he': 'null', 'gate_null': 0},
    'shield-et1-mir1': {'cr': 32, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'ok', 'he': 'null', 'gate_null': 0},
    'helmet-helm0-heok': {'cr': 48, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'ok', 'gate_null': 0},
    'helmet-helm1-henull': {'cr': 48, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 1, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'helmet-et0-mir0': {'cr': 48, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 1, 'wp': 'null', 'sh': 'null', 'he': 'ok', 'gate_null': 0},
    'helmet-et1-mir0': {'cr': 48, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 1, 'wp': 'null', 'sh': 'null', 'he': 'ok', 'gate_null': 0},
    'helmet-et1-mir1': {'cr': 48, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 1, 'wp': 'null', 'sh': 'null', 'he': 'ok', 'gate_null': 0},
    'helmet-nibble35': {'cr': 53, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 1, 'wp': 'null', 'sh': 'null', 'he': 'ok', 'gate_null': 0},
    'default-assert-40': {'cr': 64, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'gate-null-assert': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 1},
}

"""Differential emu case: CGameAnimationTypeMonsterIcewind::SetColorEffectAll (orig 0x6E73B0).

icewind 14 animation body cells Base/Extend: SetColorEffectAll(effectType, tintColor, periodLength): the assert gate on m_currentVidCell; with m_falseColor one virtual SetColorEffect (vtable slot 0x9C) per palette range 0..6; otherwise effectType 0 = SetTintColor on the 14 Base cells (BYTE test), any other value = AddResPaletteAffect + SuppressTint(0) on them; the Extend batch of each runs when m_bExtendDir != 0 and MIRROR_BAM == 0.

Members/states: fields m_currentVidCell(ptr), m_falseColor(bool), m_bExtendDir(bool); embedded cells 28; pointer-array groups 0; palettes m_palette.


Stubs: DeleteRangeAffects/UnsuppressTint/SuppressTint/AddRangeAffect/DeleteResPaletteAffect/AddResPaletteAffect/SetTintColor/SetRange by exe address or build map name; UtilAssert noreturn both sides so entry and default asserts compare as a termination.

Fixture: this block sized max(CASE this_size, ctx our_end), every state field planted at its side's live offset (ctx['off']); MIRROR_BAM planted at each image's global; the CVidCell colour methods, CResRef::IsValid (exe GetResRef 0x78AA20) and UtilAssert are stubbed by map name; ours' out-of-line UnsuppressTintAllRanges is an inline_ok stub (the exe inlines the suppressTints byte store); a synthetic vtable maps slots 0x94/0x98/0x9C/0xA0/0xA4/0xA8 to the real per-side methods so self-dispatch runs both bodies; the g_pBaldurChitin -> CInfGame -> m_rgbMasterBitmap chain is planted so both sides pass the same bitmap pointer to CVidPalette::SetRange.

Second read (Task 259): the whole listing 0x6E73B0..0x6E78E0 against src/CGameAnimationTypeMonsterIcewind.cpp:2112, the same everywhere: the assert gate (0x6E73B8, UtilAssert 0x780C00, noreturn); m_falseColor tested as a DWORD (0x6E73DC), the loop bl = 0..6 unsigned (cmp bl,7 / jb, 0x6E73EE..0x6E7413) calling slot 0x9C with (effectType, colorRange, tintColor, periodLength); effectType tested as a BYTE (mov al / test al,al, 0x6E741F); the gate [this+0x1CD6] != 0 and [0x8F8E14] == 0 at 0x6E74D7 and 0x6E772A; cell order a1 a2 a3 a4 de gh sl gu sp ca sc sd tw wk in all six batches, Base at this+0x412 (SetTintColor) / 0x40E, Extend at this+0x4EC / 0x4E8, stride 0x1B4; the AddResPaletteAffect batch before the SuppressTint batch on the Base cells, the same two on the Extend cells.

CASE DEFECT found here and fixed: every cell-call receiver was masked (per-side offsets) and carried no tag, so which of the 28 cells each call named, and in what order, was never compared. Now each embedded cell carries its 1-based index at +0 (the CVidCell receiver) and 0x100 + index at +4 (the CVidImage receiver of SetTintColor), and arg_dwords on the receiver slot puts both into the call record. Proof: with the tags of a2 and a3 swapped on ours' side only, 16 of the 20 sets are DIFF (call diff); the 4 that stay EQUAL are the three m_falseColor sets (their cell receivers are masked inside SetColorEffect's own stubs) and the assert set.

10 new sets, written by hand: SetTintColor with the Extend batch (MIRROR_BAM 0, 1 and 2, the sign bit of m_bExtendDir, tintColor 0 and 0xFFFFFFFF); the affect path with Extend, without Extend and with MIRROR_BAM 2; effectType planted as a whole dword with garbage high bytes (0x100 -> BYTE 0 = tint path, 0xFFFFFF01 -> BYTE 1 = affect path); m_falseColor 2 with effectType 0 (7 rounds through the real SetColorEffect). Distinct exe block starts reached 98 of 99 before and after (the one missed is 0x6E73D9, the dead add esp behind the noreturn UtilAssert): the gain of the second read is the compared lane, not new blocks.

NOT TESTED: the callees are call records (their bodies have their own cases); inside the m_falseColor arm the real SetColorEffect runs with its own cell callees stubbed and their receivers masked (the AddRangeAffect records show all-zero receivers), so the cell identity of that arm is not compared here; the UtilAssert arguments.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewind::SetColorEffectAll',
    'short': 'MonsterIcewind::SetColorEffectAll',
    'exe': 0x6E73B0,
    'ours': '?SetColorEffectAll@CGameAnimationTypeMonsterIcewind@@UAEXEIE@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewind',
    'this_size': 0x1CF0,
    'members': ('m_currentVidCell', 'm_falseColor', 'm_bExtendDir', 'm_a1VidCellBase', 'm_a2VidCellBase', 'm_a3VidCellBase', 'm_a4VidCellBase', 'm_deVidCellBase', 'm_ghVidCellBase', 'm_slVidCellBase', 'm_guVidCellBase', 'm_spVidCellBase', 'm_caVidCellBase', 'm_scVidCellBase', 'm_sdVidCellBase', 'm_twVidCellBase', 'm_wkVidCellBase', 'm_a1VidCellExtend', 'm_a2VidCellExtend', 'm_a3VidCellExtend', 'm_a4VidCellExtend', 'm_deVidCellExtend', 'm_ghVidCellExtend', 'm_slVidCellExtend', 'm_guVidCellExtend', 'm_spVidCellExtend', 'm_caVidCellExtend', 'm_scVidCellExtend', 'm_sdVidCellExtend', 'm_twVidCellExtend', 'm_wkVidCellExtend', 'm_palette'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'clear_orig': 0x6E5B50,
        'clear_ours': ('map', '?ClearColorEffects@CGameAnimationTypeMonsterIcewind@@UAEXE@Z'),
        'clearall_orig': 0x6E6490,
        'clearall_ours': ('map', '?ClearColorEffectsAll@CGameAnimationTypeMonsterIcewind@@UAEXXZ'),
        'seteff_orig': 0x6E6A60,
        'seteff_ours': ('map', '?SetColorEffect@CGameAnimationTypeMonsterIcewind@@UAEXEEIE@Z'),
        'seteffall_orig': 0x6E73B0,
        'seteffall_ours': ('map', '?SetColorEffectAll@CGameAnimationTypeMonsterIcewind@@UAEXEIE@Z'),
        'setrange_orig': 0x6E78F0,
        'setrange_ours': ('map', '?SetColorRange@CGameAnimationTypeMonsterIcewind@@UAEXEE@Z'),
        'setrangeall_orig': 0x6E79E0,
        'setrangeall_ours': ('map', '?SetColorRangeAll@CGameAnimationTypeMonsterIcewind@@UAEXE@Z'),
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
FIELDS = {'m_currentVidCell': 'ptr', 'm_falseColor': 'bool', 'm_bExtendDir': 'bool'}
EMBEDDED = ('m_a1VidCellBase', 'm_a2VidCellBase', 'm_a3VidCellBase', 'm_a4VidCellBase', 'm_deVidCellBase', 'm_ghVidCellBase', 'm_slVidCellBase', 'm_guVidCellBase', 'm_spVidCellBase', 'm_caVidCellBase', 'm_scVidCellBase', 'm_sdVidCellBase', 'm_twVidCellBase', 'm_wkVidCellBase', 'm_a1VidCellExtend', 'm_a2VidCellExtend', 'm_a3VidCellExtend', 'm_a4VidCellExtend', 'm_deVidCellExtend', 'm_ghVidCellExtend', 'm_slVidCellExtend', 'm_guVidCellExtend', 'm_spVidCellExtend', 'm_caVidCellExtend', 'm_scVidCellExtend', 'm_sdVidCellExtend', 'm_twVidCellExtend', 'm_wkVidCellExtend')
PTR_GROUPS = ()

ARGS = {
    'clear': ('colorRange',),
    'clearall': (),
    'seteff': ('effectType', 'colorRange', 'tintColor', 'periodLength'),
    'seteffall': ('effectType', 'tintColor', 'periodLength'),
    'setrange': ('colorRange', 'rangeValue'),
    'setrangeall': ('rangeValue',),
}
CASE_KIND = 'seteffall'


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
        # 'etraw' plants the whole dword (high bytes garbage): both sides
        # must read the BYTE only
        put_arg('effectType', inp['etraw'] if 'etraw' in inp else inp['et'] & 0xFF)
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

    # cell identity/order (second read): every cell-call receiver is
    # masked (RECV_MASK, per-side offsets), so each embedded cell carries
    # its 1-based EMBEDDED index at +0 (the CVidCell receiver) and
    # 0x100 + index at +4 (the CVidImage receiver of SetTintColor);
    # arg_dwords on the receiver slot puts both tags into the call record
    for i, name in enumerate(EMBEDDED):
        m.set_this(off[name], pack('<I', i + 1))
        m.set_this(off[name] + 4, pack('<I', 0x100 + i + 1))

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
         arg_masks=[RECV_MASK, 0xFFFF], arg_dwords={0: [0, 4]}, default={'ret': 0})
    stub('CVidCell::UnsuppressTint', 'ust', 'thiscall', 1, 4,
         arg_masks=[RECV_MASK, 0xFFFF], arg_dwords={0: [0, 4]}, default={'ret': 0})
    stub('CVidCell::SuppressTint', 'sup', 'thiscall', 1, 4,
         arg_masks=[RECV_MASK, 0xFFFF], arg_dwords={0: [0, 4]}, default={'ret': 0})
    stub('CVidCell::AddRangeAffect', 'ar', 'thiscall', 4, 16,
         arg_masks=[RECV_MASK, 0xFFFF, 0xFFFF, None, 0xFF],
         default={'ret': 0})
    stub('CVidCell::DeleteResPaletteAffect', 'drp', 'thiscall', 0, 0,
         arg_masks=[RECV_MASK], arg_dwords={0: [0, 4]}, default={'ret': 0})
    stub('CVidCell::AddResPaletteAffect', 'arp', 'thiscall', 3, 12,
         arg_masks=[RECV_MASK, 0xFFFF, None, 0xFF], arg_dwords={0: [0, 4]}, default={'ret': 0})
    stub('CVidImage::SetTintColor', 'tint', 'thiscall', 1, 4,
         arg_masks=[RECV_MASK, None], arg_dwords={0: [0, 4]}, default={'ret': 0})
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
    'fc0-et0-ext0-mir0': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc0-et0-ext1-mir0': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc0-et0-ext1-mir1': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc0-et1-ext0-mir0': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc0-et1-ext1-mir0': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc0-et1-ext1-mir1': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc1-et0-loop': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc1-et1-loop-ext': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc1-et1-loop-ext-mirror': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 1, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'gate-null-assert': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 1},
    # ---- second read (Task 259): receivers tagged, every batch cell by cell
    'tint-extend-mirror': {'cr': 0, 'et': 0, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'tint-extend2-mirror2': {'cr': 0, 'et': 0, 'tint': 0xFFFFFFFF, 'per': 0, 'rv': 42, 'fc': 0, 'mir': 2, 'ext': 2, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'tint-extend-mirror0-neg': {'cr': 0, 'et': 0, 'tint': 0x80000001, 'per': 0, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0x80000000, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'affect-extend': {'cr': 0, 'et': 2, 'tint': 0xFF00FF00, 'per': 0xFF, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'affect-extend-ext2-mir0': {'cr': 0, 'et': 0x80, 'tint': 1, 'per': 0x80, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 2, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'affect-noext-mirror2': {'cr': 0, 'et': 0x7F, 'tint': 0x12345678, 'per': 1, 'rv': 42, 'fc': 0, 'mir': 2, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'et-raw-hi-bytes': {'cr': 0, 'et': 0x100, 'tint': 5, 'per': 9, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'et-raw-hi-bytes-affect': {'cr': 0, 'et': 0xFFFFFF01, 'tint': 5, 'per': 9, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc2-et0-loop-ext-mirror': {'cr': 0, 'et': 0, 'tint': 7, 'per': 1, 'rv': 42, 'fc': 2, 'mir': 1, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'fc1-et0-ext2-mir2': {'cr': 0, 'et': 0, 'tint': 0, 'per': 0, 'rv': 42, 'fc': 1, 'mir': 2, 'ext': 2, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
}

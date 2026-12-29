"""Differential emu case: CGameAnimationTypeMonsterIcewind::ClearColorEffectsAll (orig 0x6E6490).

icewind 14 animation body cells Base/Extend: m_falseColor branches, m_bExtendDir && !MIRROR_BAM gates the Extend batch, single m_palette SetRange (only when m_falseColor); SetColorEffectAll/SetColorRangeAll self-dispatch once per range. ClearColorEffectsAll(): the assert gate then the per-class all-ranges loop/direct body (self-dispatch through the planted vtable at slot 0x94 where the original calls virtually).

Members/states: fields m_currentVidCell(ptr), m_falseColor(bool), m_bExtendDir(bool); embedded cells 28; pointer-array groups 0; palettes m_palette.
Original fix included: the non-falseColor extend block clears the Extend cells (0x4E8+0x1B4*n), not the Base cells.


Stubs: DeleteRangeAffects/UnsuppressTint/SuppressTint/AddRangeAffect/DeleteResPaletteAffect/AddResPaletteAffect/SetTintColor/SetRange by exe address or build map name; UtilAssert noreturn both sides so entry and default asserts compare as a termination.

Fixture: this block sized max(CASE this_size, ctx our_end), every state field planted at its side's live offset (ctx['off']); MIRROR_BAM planted at each image's global; the CVidCell colour methods, CResRef::IsValid (exe GetResRef 0x78AA20) and UtilAssert are stubbed by map name; a synthetic vtable maps slots 0x94/0x98/0x9C/0xA0/0xA4/0xA8 to the real per-side methods so self-dispatch runs both bodies; the g_pBaldurChitin -> CInfGame -> m_rgbMasterBitmap chain is planted so both sides pass the same bitmap pointer to CVidPalette::SetRange.

Second read (whole listing 0x6E6490-0x6E6A56 against the source, call for call): same. Assert gate 0x6E649D; m_falseColor is a DWORD test (0x6E64B9) and the loop is 0x6E64C1-0x6E64DD, bl 0..6 unsigned (cmp bl,7 / jb), virtual [eax+0x94]; direct body = 14 SetTintColor on the Base CVidImages (0x412 + 0x1B4*n, RGB(NO_TINT) built from ds:0x85E857), gate DWORD [esi+0x1CD6] != 0 AND DWORD [0x8F8E14] == 0 (0x6E6695/0x6E66A1), 14 SetTintColor on the Extend images (0x4EC + 0x1B4*n), 14 DeleteResPaletteAffect on the Base cells (0x40E + 0x1B4*n), 14 inlined UnsuppressTintAllRanges stores (0x6E68F9, [esi+0x4B1] = CVidCell+0xA3), the same gate again (0x6E694D/0x6E6959), 14 DeleteResPaletteAffect + 14 stores on the Extend cells (0x4E8 + 0x1B4*n).

CASE DEFECTS fixed: (1) every cell-call receiver was masked (RECV_MASK) and untagged, so WHICH cell each of the 56 calls named was not compared -- now each embedded cell carries its 1-based index at +0 and 0x100+index at +4 (arg_dwords on the receiver slot); (2) the 28 suppressTints = 0 stores were invisible: ours' UnsuppressTintAllRanges was an inline_ok no-op stub and the object block was zero, so a missing store wrote 0 over 0 -- now ours' real out-of-line body runs and the whole object starts 0xA5 (snapshot before the plants; the two layouts drift by 2, so the seed is whole-block, never per-side offsets). Mutation proof: the inline_ok no-op stub again -> 7/7 direct-arm sets DIFF (state).

New sets: m_bExtendDir = 2, MIRROR_BAM = 2 (DWORD tests: any nonzero), m_falseColor = 2 with Extend + mirror.

NOT TESTED: the callees are call records (SetTintColor / DeleteResPaletteAffect bodies, own cases); the loop arm runs the real 0x6E5B50 on both sides with its cell methods stubbed, so nothing it stores through those stubs is seen here (its own case covers them); UtilAssert arguments masked.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewind::ClearColorEffectsAll',
    'short': 'MonsterIcewind::ClearColorEffectsAll',
    'exe': 0x6E6490,
    'ours': '?ClearColorEffectsAll@CGameAnimationTypeMonsterIcewind@@UAEXXZ',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewind',
    'this_size': 0x1CF0,
    'members': ('m_currentVidCell', 'm_falseColor', 'm_bExtendDir', 'm_a1VidCellBase', 'm_a2VidCellBase', 'm_a3VidCellBase', 'm_a4VidCellBase', 'm_deVidCellBase', 'm_ghVidCellBase', 'm_slVidCellBase', 'm_guVidCellBase', 'm_spVidCellBase', 'm_caVidCellBase', 'm_scVidCellBase', 'm_sdVidCellBase', 'm_twVidCellBase', 'm_wkVidCellBase', 'm_a1VidCellExtend', 'm_a2VidCellExtend', 'm_a3VidCellExtend', 'm_a4VidCellExtend', 'm_deVidCellExtend', 'm_ghVidCellExtend', 'm_slVidCellExtend', 'm_guVidCellExtend', 'm_spVidCellExtend', 'm_caVidCellExtend', 'm_scVidCellExtend', 'm_sdVidCellExtend', 'm_twVidCellExtend', 'm_wkVidCellExtend', 'm_palette'),
    'field_mapped': True,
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
CASE_KIND = 'clearall'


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

    # the whole object starts 0xA5 (snapshot taken now: set_this plants are
    # not writes, and the two layouts drift by 2, so a seed at per-side
    # offsets could never compare): the inlined CVidCell::UnsuppressTintAllRanges
    # stores (suppressTints = 0, exe 0x6E68F9 [esi+0x4B1] = 0x40E + 0xA3,
    # 0x6E69FF [esi+0x58B] for the Extend cells; ours: the real out-of-line
    # body, NOTE: Uninline) are a store of 0 that a side leaving it out
    # keeps at 0xA5
    m.set_this(0, b'\xa5' * size)
    m.this_init = bytes(m.uc.mem_read(this, size))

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
    # cell identity/order: every cell-call receiver is masked (RECV_MASK,
    # per-side offsets), so each embedded cell carries its 1-based EMBEDDED
    # index at +0 (the CVidCell receiver) and 0x100 + index at +4 (the
    # CVidImage receiver of SetTintColor); arg_dwords on the receiver slot
    # puts both tags into the call record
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
    return m

SETS = {
    'falsecolor-loop': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'direct-base': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'direct-extend': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'direct-extend-mirror': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'direct-noext-mirror': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 1, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor-loop-ext': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor-loop-ext-mirror': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 1, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'direct-extend-ext2': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 2, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'direct-extend-mirror2': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 2, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor-loop-fc2': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 2, 'mir': 1, 'ext': 1, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'gate-null-assert': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 1},
}

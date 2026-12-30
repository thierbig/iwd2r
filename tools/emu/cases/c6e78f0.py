"""Differential emu case: CGameAnimationTypeMonsterIcewind::SetColorRange (orig 0x6E78F0).

SetColorRange(BYTE colorRange, BYTE rangeValue), thiscall ret 8, no store of its own:
  m_falseColor == 0 -> return (0x6E78F4 load, test/je 0x6E798F);
  switch (colorRange & 0xF0): unsigned, cmp 0x30 / ja 0x6E7976 at 0x6E7910, then a dense byte table at 0x6E79A0 (0x00 -> 0x6E7921 body, 0x10/0x20/0x30 -> 0x6E798F return) through the targets at 0x6E7994; above 0x30 is UTIL_ASSERT(FALSE) at 0x6E7976 (noreturn);
  body: UTIL_ASSERT(m_currentVidCell) at 0x6E792B (line 0x697C), then at 0x6E796C CVidPalette::SetRange(colorRange & 0xF, rangeValue, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap()): receiver this+0x1BE6 (m_palette), both args zero-extended bytes (movzx cx,byte / xor dx,dx; mov dl,bl), the bitmap read inline ([g_pBaldurChitin]+0x1C54, then +0x3672).

Second read (2026-12-29): the exe listing (0x6E78F0-0x6E79D0) against src/CGameAnimationTypeMonsterIcewind.cpp:2222 and our compiled 0x53F390: same, branch for branch, no store on either side.  Only the member offsets differ by the pack/align shift (m_currentVidCell +0x402/+0x404, m_palette +0x1BE6/+0x1BE8, m_falseColor +0x1C0E/+0x1C10) and the exe reads the game pointer inline where ours calls the out-of-line CBaldurChitin::GetObjectGame / CInfGame::GetMasterBitmap.  The exe's assert line numbers (0x697C, 0x6986 = the original source's lines) are masked: ours carries the reconstructed lines 2230/2241.

Sets: 22.  m_falseColor 0 (incl. m_bExtendDir set, and a NULL m_currentVidCell) -> no call at all; body with the low nibble 0/1/5/9/15 and rangeValue 0/42/51/128/255 (args compared at the declared WORD width, exact); 0x1F/0x2F/0x3F/0x10/0x20/0x30 -> no call (the switch never looks at the low bits); 0x40/0xF0/0xFF -> default assert; m_falseColor 2 and 0x80000000 open the gate; NULL m_currentVidCell with the gate open -> assert before any SetRange.  The SetRange stub names its receiver by the member it points at ('&m_palette'): the old mask hid the receiver entirely (exe +0x1BE6 vs ours +0x1BE8 never compare as raw tokens); control: expecting +4 on our side alone turns all 7 body sets DIFF.

MEASURED 2026-12-29: 22/22 EQUAL, 9/11 blocks; the two missed blocks are the add esp,0x10 after the two noreturn asserts (0x6E7941, 0x6E798C).

NOT TESTED: the bodies of CVidPalette::SetRange 0x7BF7D0 (own case), UtilAssert 0x780C00 (stubbed noreturn), ours' GetObjectGame/GetMasterBitmap (run for real over the planted chain only).  The CVidCell colour stubs, CResRef::IsValid, ours' UnsuppressTintAllRanges stub and the synthetic vtable (slots 0x94-0xA8) are left from the generated template: SetColorRange makes no vcall and reaches none of them, they only tripwire a call that must not happen.

Members/states: fields m_currentVidCell(ptr), m_falseColor(bool), m_bExtendDir(bool); embedded cells 28; pointer-array groups 0; palettes m_palette.

Stubs: DeleteRangeAffects/UnsuppressTint/SuppressTint/AddRangeAffect/DeleteResPaletteAffect/AddResPaletteAffect/SetTintColor/SetRange by exe address or build map name; UtilAssert noreturn both sides so entry and default asserts compare as a termination.

Fixture: this block sized max(CASE this_size, ctx our_end), every state field planted at its side's live offset (ctx['off']); MIRROR_BAM planted at each image's global; the g_pBaldurChitin -> CInfGame -> m_rgbMasterBitmap chain is planted so both sides pass the same bitmap pointer to CVidPalette::SetRange.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewind::SetColorRange',
    'short': 'MonsterIcewind::SetColorRange',
    'exe': 0x6E78F0,
    'ours': '?SetColorRange@CGameAnimationTypeMonsterIcewind@@UAEXEE@Z',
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
CASE_KIND = 'setrange'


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

    def vrange(mm, raw):
        # CVidPalette::SetRange(unsigned short, unsigned short, CVidBitmap&).
        # The receiver is this + m_palette on both sides, at each side's own
        # offset (exe packed +0x1BE6, ours aligned +0x1BE8), so raw pointer
        # tokens can never agree and the old mask (0) hid the receiver
        # altogether: name the member the receiver points at instead.  Any
        # other receiver keeps its raw 'this+0x..' offset and is a DIFF.
        d = raw[0] - mm.this_addr
        rec = mm._rec_args({'arg_masks': [0, 0xFFFF, 0xFFFF, None]}, raw)
        rec[0] = '&m_palette' if d == off['m_palette'] else 'this+0x%x' % d
        return 0, rec
    stub('CVidPalette::SetRange', 'vrange', 'thiscall', 3, 12, action=vrange)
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
    'falsecolor0-noop': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor0-default-noop-40': {'cr': 64, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor0-gate-null-noop': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 0, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 1},
    'falsecolor1-range0': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor1-nibble5': {'cr': 5, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 51, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor1-noop-10': {'cr': 16, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor1-noop-20': {'cr': 32, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor1-noop-30': {'cr': 48, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor1-default-assert-40': {'cr': 64, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 0},
    'falsecolor1-gate-null-assert': {'cr': 0, 'et': 1, 'tint': 1193046, 'per': 3, 'rv': 42, 'fc': 1, 'mir': 0, 'ext': 0, 'nq': 1, 'helm': 0, 'wp': 'null', 'sh': 'null', 'he': 'null', 'gate_null': 1},
    # second read: the body path with every low nibble and both ends of the
    # range value (the args are compared at the declared WORD width)
    'body-nibble1-rv0': {'cr': 1, 'rv': 0, 'fc': 1},
    'body-nibble15-rv255': {'cr': 15, 'rv': 255, 'fc': 1},
    'body-rv128': {'cr': 9, 'rv': 128, 'fc': 1},
    # the switch tests colorRange & 0xF0 only: the low bits of a no-op range
    # never reach the body
    'noop-1f': {'cr': 0x1F, 'rv': 42, 'fc': 1},
    'noop-2f': {'cr': 0x2F, 'rv': 42, 'fc': 1},
    'noop-3f': {'cr': 0x3F, 'rv': 42, 'fc': 1},
    # the compare is unsigned (ja) against 0x30: both top corners assert
    'default-assert-f0': {'cr': 0xF0, 'rv': 42, 'fc': 1},
    'default-assert-ff': {'cr': 0xFF, 'rv': 42, 'fc': 1},
    # any non-zero m_falseColor opens the gate (test eax,eax), also with the
    # sign bit set
    'falsecolor-neg-nibble5': {'cr': 5, 'rv': 51, 'fc': 0x80000000},
    'falsecolor2-nibble5': {'cr': 5, 'rv': 51, 'fc': 2},
    # the gate reads m_falseColor and nothing else: a set m_bExtendDir or a
    # live m_currentVidCell does not open it
    'falsecolor0-extend1-noop': {'cr': 5, 'rv': 51, 'fc': 0, 'ext': 1},
    'falsecolor0-nibble5-noop': {'cr': 5, 'rv': 51, 'fc': 0},
}

"""Differential emu case: CGameAnimationTypeMonsterIcewindNew::ClearColorEffects (orig 0x6EDA20).

The per-range color-effect clear (survey FUN_006eda20, ported as
CGameAnimationTypeMonsterIcewindNew::ClearColorEffects): the entry assert
(m_currentVidCell != NULL, UtilAssert 0x780C00 at 0x6eda44), then a
switch on colorRange & 0xF0 with the jump table at 0x6EE028/0x6EE038
(> 0x30 -> the default UtilAssert(0x6f5f, ...) at 0x6eda4c, 0x20/0x30 ->
the shared plain-return arm 0x6ee01b):
- case 0x00: 14x CVidCell::DeleteRangeAffects 0x7AD400 over the body
  BASE vidcells (exe 0x40E + 0x1B4*n, 0x40E..0x1A32) then 14x
  CVidCell::UnsuppressTint 0x7AE5B0 over the same receivers, then the
  MIRROR_BAM gate (mov eax,[0x8F8E14] at 0x6edbc2; nonzero -> return),
  else 14x DRA + 14x UST over the body EXTEND vidcells (0x4E8 +
  0x1B4*n, 0x4E8..0x1B0C).
- case 0x10: the same shape over the WEAPON families -- bases 0x1C16 +
  0x1B4*n (0x1C16..0x323A), gate at 0x6ede8b, extends 0x1CF0 + 0x1B4*n
  (0x1CF0..0x3314).
- the range arg to DRA/UST is colorRange & 0xF (both sides movzx).
56 DRA + 56 UST calls total in each listing; ours' listing 0x50B580 has
the identical shape through ILT thunks (14x ILT 0x40AB73 -> DRA
0x81B760, 14x ILT 0x408F53 -> UST 0x81FA90 per batch, gate dword
[0xECDBDC]) with its live offsets from the build PDB (gate 0x3FC,
bases 0x408 + 0x1B4*n, extends 0x4E2 + ..., weapon bases 0x1C10,
weapon extends 0x1CEA).

Kept divergences / fixture notes (verified against both listings):
- UtilAssert arms: the exe's UtilAssert (0x780C00) RETURNS in the live
  image -- after the entry assert it FALLS THROUGH into the switch
  (exe 0x6eda40 `add esp,0x10` then dispatch), and after the default
  assert it runs the epilogue; ours treats UTIL_ASSERT as noreturn
  (nothing follows the call at either assert arm in the 0x50B580
  listing).  The stub is noreturn on BOTH sides, so both runs stop at
  the same callee with the same (all-masked) args -- EQUAL via the
  termination compare.  The exe's post-assert continuation (it would
  still walk the switch over the NULL-gated vidcells) is a kept
  divergence: the fixture's assert sets exist to pin WHERE each side
  stops, not to compare the exe's post-assert drift.
- DRA/UST receivers are per-side offsets (exe this+..., ours this+...)
  and the stubs never dereference them -- receiver masked, the range
  stack arg raw.  The ordered call log (14 DRA then 14 UST per batch,
  per family) plus the receiver-offset asserts below pin which member
  each call hits.
- MIRROR_BAM: exe .data dword [0x8F8E14], ours the CGameAnimationType
  static from the map -- planted per side with the set's value
  (host-side write, outside the diff).
- ours-vs-exe layout pin: every one of the 57 members sits at exe
  offset + a SINGLE constant shift (ours = exe - 6 in the live build),
  asserted per build; family strides 0x1B4 and the base->extend pairing
  0xDA asserted on both sides (guards against silent layout drift; the
  ctx offsets stay the live source used for planting).
- The exe jump-table bytes (0x6EE038) and ours' (0x50BBD0) are decoded
  in the listings, not planted: 0x00 -> arm 0, 0x10 -> arm 1, 0x20/0x30
  -> the shared plain-return arm, everything above 0x30 -> default.

Fixture: this_size 0x3400 (>= ours' live extent); blks this + a 4-byte
colorRange value block (start() pushes the dword as the stack arg; the
callee reads its low byte).  No vtables -- every callee is a direct
call, stubbed on both sides.
"""

import struct

EXE_DRA = 0x7AD400     # CVidCell::DeleteRangeAffects (orig)
EXE_UST = 0x7AE5B0     # CVidCell::UnsuppressTint (orig)
EXE_ASSERT = 0x780C00  # CUtil::UtilAssert (orig)
EXE_MIRROR = 0x8F8E14  # CGameAnimationType::MIRROR_BAM (orig .data)

# exe-side layout (the listing decode / the /* NNNN */ header comments)
EXE_GATE = 0x402       # m_currentVidCell
EXE_BASE0 = 0x40E      # m_a1VidCellBase
EXE_EXT0 = 0x4E8       # m_a1VidCellExtend
EXE_WBASE0 = 0x1C16    # m_a1VidCellWeaponBase
EXE_WEXT0 = 0x1CF0     # m_a1VidCellWeaponExtend
FAM_STRIDE = 0x1B4     # CVidCell stride within a family
FAM_PAIR = 0xDA        # base -> extend pairing within one animation

ANIMS = ('a1', 'a2', 'a3', 'a4', 'de', 'gh', 'sl', 'gu', 'sp', 'ca',
         'sc', 'sd', 'tw', 'wk')
FAMS = ('VidCellBase', 'VidCellExtend', 'VidCellWeaponBase',
        'VidCellWeaponExtend')


def _members():
    names = ['m_currentVidCell']
    for fam in FAMS:
        names += ['m_%s%s' % (a, fam) for a in ANIMS]
    return tuple(names)


CASE = {
    'name': 'CGameAnimationTypeMonsterIcewindNew::ClearColorEffects',
    'short': 'per-range color-effect clear: entry m_currentVidCell assert, '
             'switch on colorRange & 0xF0 (0x00 body bases then extends, '
             '0x10 weapon bases then extends, 0x20/0x30 plain return, '
             'else default assert), 14x CVidCell::DeleteRangeAffects then '
             '14x UnsuppressTint per batch over the 14 animation vidcells, '
             'MIRROR_BAM nonzero skips the extend/weapon-extend batch',
    'exe': 0x6EDA20,
    'ours': ('map', '?ClearColorEffects@CGameAnimationTypeMonsterIcewind'
             'New@@UAEXE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewindNew',
    'this_size': 0x3400,
    'members': _members(),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'dra_orig': EXE_DRA,
        'dra_ours': ('map', '?DeleteRangeAffects@CVidCell@@QAEXG@Z'),
        'ust_orig': EXE_UST,
        'ust_ours': ('map', '?UnsuppressTint@CVidCell@@QAEXF@Z'),
        'assert_orig': EXE_ASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'mirror_orig': EXE_MIRROR,
        'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
    },
}

# W: colorRange 0x00 (body families), MIRROR_BAM 0 (full 56-call walk),
# m_currentVidCell non-null
W = dict(cr=0x00, mirror=0, gate_null=0)

SETS = {
    # body families, MIRROR_BAM clear: 14 DRA + 14 UST over the bases,
    # gate reads 0, 14 DRA + 14 UST over the extends (56 calls)
    'a-walk': dict(W),
    # MIRROR_BAM set: the extend batch is skipped (28 calls)
    'a-mirror-early': dict(W, mirror=1),
    # range 5: the & 0xF arg into every DRA/UST, full 56-call walk
    'b-walk': dict(W, cr=0x15),
    # range 5 with MIRROR_BAM set: 28 calls, arg 5
    'b-mirror-early': dict(W, cr=0x15, mirror=1),
    # range 9: high low-nibble (sign-extension hazard for the SHORT
    # UnsuppressTint arg), full walk
    'b9-range': dict(W, cr=0x19),
    # weapon families, MIRROR_BAM clear: bases then weapon extends
    'w-walk': dict(W, cr=0x10),
    # weapon families with MIRROR_BAM set: 28 calls
    'w-mirror-early': dict(W, cr=0x10, mirror=1),
    # range 3 pin on the weapon path
    'w3-range': dict(W, cr=0x13),
    # 0x20 -> the shared plain-return arm, zero calls
    'plain-20': dict(W, cr=0x20),
    # 0x30 -> the same plain-return arm, zero calls
    'plain-30': dict(W, cr=0x30),
    # 0x40 & 0xF0 = 0x40 > 0x30 -> the default UtilAssert (both sides
    # stop there; see the noreturn note above)
    'nibble-40-default-assert': dict(W, cr=0x40),
    # m_currentVidCell NULL -> the entry UtilAssert (both sides stop)
    'entry-gate-null': dict(W, gate_null=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    crb = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('colorRange', crb, 4, 'value')])
    m.set_arg('colorRange', 0, pack('<I', inp['cr']))

    off = ctx['off'][side]

    # layout pin: one constant shift between ours and the exe across
    # every member, strides and base->extend pairing on both sides
    heads = (('m_currentVidCell', EXE_GATE),
             ('m_a1VidCellBase', EXE_BASE0),
             ('m_a1VidCellExtend', EXE_EXT0),
             ('m_a1VidCellWeaponBase', EXE_WBASE0),
             ('m_a1VidCellWeaponExtend', EXE_WEXT0))
    shift = off['m_currentVidCell'] - EXE_GATE
    for name, exe_off in heads:
        assert off[name] - exe_off == shift, (side, name)
    fams = []
    for fam in FAMS:
        lst = [off['m_%s%s' % (a, fam)] for a in ANIMS]
        assert all(lst[i + 1] - lst[i] == FAM_STRIDE for i in range(13)), fam
        fams.append(lst)
    bases, exts, wb, we = fams
    for lst in (bases, exts, wb, we):
        assert lst[0] - off['m_currentVidCell'] > 0
    for i in range(14):
        assert exts[i] - bases[i] == FAM_PAIR
        assert we[i] - wb[i] == FAM_PAIR
    assert max(max(bases), max(exts), max(wb), max(we)) + FAM_STRIDE <= size
    assert (ctx.get('our_end') or 0) <= size

    # the entry gate: m_currentVidCell non-null unless the set asks
    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else 1))

    # MIRROR_BAM, per side's image .data (host write, outside the diff)
    m.uc.mem_write(addrs['mirror_' + side], pack('<I', inp['mirror']))

    # DeleteRangeAffects(range): receiver per side (masked), the WORD
    # range arg raw -- both sides push movzx(colorRange & 0xF)
    m.add_stub({'name': 'CVidCell::DeleteRangeAffects', 'kind': 'code',
                'addr': EXE_DRA if side == 'orig' else addrs['dra_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})

    # UnsuppressTint(range): same shape (SHORT range, movzx both sides)
    m.add_stub({'name': 'CVidCell::UnsuppressTint', 'kind': 'code',
                'addr': EXE_UST if side == 'orig' else addrs['ust_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})

    # UtilAssert(line, file, expr, 0) cdecl: all args masked (the line
    # literal and the string pointers differ per side); noreturn on
    # BOTH sides so both runs stop at the same callee -- the exe's
    # returning assert is the kept divergence documented above
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': EXE_ASSERT if side == 'orig'
                else addrs['assert_ours'], 'conv': 'cdecl', 'nargs': 4,
                'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})

    return m

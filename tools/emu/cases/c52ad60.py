"""0x52AD60 CProjectileTravelling::CProjectileTravelling(CResRef) -- the BAM
projectile ctor (vtable 0x84D9C4; evidence docs/evidence/52AD60.md; callers
0x51EAF0 DecodeProjectile and the TravellingWeapon family; `ret 8` -- the
resref is passed by value, two content dwords at [esp+4]/[esp+8],
callee-popped).  Fork src class CProjectileTravelling == our
CProjectileBAM (src/CProjectileBAM.cpp:21).

Vanilla order: the exe's CProjectileBAM ctor has the ENTIRE CProjectile
base ctor INLINED (the fork/ours keep it out-of-line), so one vanilla body
stamps the CProjectile vtable 0x84D7B8, then calls CGameObject ctor
0x4C7B30, CGameEffectList ctor 0x5371A0 (runs real both sides -- the exe
callee is ret 4 over a pushed block size 0xa, ours is parameterless and
folds the 0xa into its body), CSound ctor 0x7A8BB0 (arg-less at the call
site -- no push), CResRef default ctor 0x78A960 x3
(m_fireSoundRef / m_arrivalSoundRef / the third CResRef member), the
inlined empty-CString init for m_sVisualEffect (one store of the [0x8C1758]
static pointer, image-specific), then the CProjectileBAM vtable 0x84D9C4,
the immediate/zero member stores (m_speed 20, m_nLifetime 0x7FFF,
field_E6 0x20000, ...), CResRef::operator=(const char*) 0x78AD40 x2 with
the "" literal, the two INVALID_INDEX (-1) stores from [0x851878]
(m_callBackProjectile +0x7A and field_182 +0x182), CVidPalette ctor
0x7BEEA0 with the zero-hoisted WORD [0x85E84A] == 1 (TYPE_RANGE,
src/CVidPalette.cpp:18), CVidBitmap ctor 0x7B2A40, operator new(0xDA)
0x7FC95B with the NULL guard, CVidCell(resref, FALSE) ctor 0x7ACE50 with
the two forwarded resref content dwords, the 16-byte terrain-table copy
from 0x8A8154 (ff050505 05050505 0505ff05 05ff0505), and CString
operator=(const char*) 0x7FCD57 with "".

Statics verified EQUAL: [0x85E84A] WORD == 1 == CVidPalette::TYPE_RANGE;
[0x851878] DWORD == 0xFFFFFFFF == CGameObjectArray::INVALID_INDEX
(src/CGameObjectArray.cpp:43); the terrain source bytes at 0x8A8154 are
byte-identical to ours' ?DEFAULT_VISIBLE_TERRAIN_TABLE@CGameObject@@2QBEB
at VA 0xC5567C.

No base-ctor seam: ours' real out-of-line ??0CProjectile@@QAE@XZ RUNS (not
stubbed) so the port is exercised against the exe's inlined copy; its nine
leaf callees get matched-name stubs on both sides, producing 13 compared
call records in identical order on each side.  Ours additionally calls the
CString default ctor 0x8FDFB0 inside the base ctor where the exe inlines
the empty init as the single [0x8C1758] static-pointer store: ours' real
body (the map alias of 004FCFB0) stores its own empty-string singleton
pointer, so the case leaves it unstubbed -- no call record on either
side, and vptr_norm zeroes both image-relative stores at m_sVisualEffect.
CResRef operator='s "" literal pointer is masked on the
call record (arg_masks [0,1]) because the literal address is
image-specific; the CResRef default ctors' internal writes are abstracted
identically both sides.  Ours' base-ctor tail calls
@__security_check_cookie@4 (0xB98FD4): left unstubbed, its real body is
cmp-only over the intact cookie and preserves registers, so it stays
invisible (c577590 / c42adf0 precedent).  The CVidCell ctor call keeps
d0/d1/FALSE unmasked: the two heap content dwords are the by-value resref
forwarding witness; only ECX (the drifted m_animation address) is masked.
sizeof(CVidCell) drifts (exe 0xDA, ours 0xDC) so operator new's size arg
is masked (arg_masks [None], c423210 bump_new).

Layout: exe sizeof(CProjectileBAM) = 0x2A0, ours 0x2A2 (exe CGameObject
0x6E vs ours 0x70); every member past the base drifts +2 and the case is
field_mapped (exe offsets live as comments on the CProjectile/CProjectileBAM
blocks in src/CProjectile.h / src/CProjectileBAM.h); field_mapped cases get
EQUAL(layout) from the byte-join itself.  this_size 0x2C8 covers both
snapshots with zero-fill.

SETS: one -- the ctor takes only the by-value resref (driven as "SPFIREBL")
and has no data-dependent branches.
"""

CASE = {
    'name': 'CProjectileBAM::CProjectileBAM',
    'short': 'CProjectileBAM::ctor',
    'exe': 0x52AD60,
    'ours': ('map', '??0CProjectileBAM@@QAE@VCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2C8,
    'members': ('m_nSpellLevel', 'm_projectileType', 'm_speed', 'm_sourceId',
                'm_targetId', 'm_nSparkleColour', 'm_driftDecay', 'field_E6',
                'm_pArea', 'm_nStartHeight', 'm_nCurrentHeight',
                'm_nStartDistance', 'field_17C', 'm_callBackProjectile',
                'm_bHasHeight', 'm_bTrackTargetHeight', 'm_bSparkle',
                'm_fireSoundRef', 'm_loopFireSound', 'm_arrivalSoundRef',
                'm_loopArrivalSound', 'field_182', 'm_posExactX', 'm_deltaX',
                'm_targetPos', 'm_driftX', 'm_randomMinX', 'm_randomMaxX',
                'm_posExactY', 'm_deltaY', 'm_driftY', 'm_randomMinY',
                'm_randomMaxY', 'm_bLimitedLifetime', 'm_nLifetime',
                'm_animation', 'm_shadow', 'm_palette', 'field_1E2',
                'field_1CA', 'field_1CE', 'field_1D4', 'field_1C6',
                'field_1DE', 'field_1DA', 'field_29C', 'm_terrainTable',
                'm_sVisualEffect'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'go_orig': 0x4C7B30,
              'go_ours': ('map', '??0CGameObject@@QAE@XZ'),
              'snd_orig': 0x7A8BB0,
              'snd_ours': ('map', '??0CSound@@QAE@XZ'),
              'rrctor_orig': 0x78A960,
              'rrctor_ours': ('map', '??0CResRef@@QAE@XZ'),
              'rrop_orig': 0x78AD40,
              'rrop_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
              'pal_orig': 0x7BEEA0,
              'pal_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
              'bmp_orig': 0x7B2A40,
              'bmp_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
              'nw': 0x7FC95B,
              'nw_ours': ('map', '??2@YAPAXI@Z'),
              'vcell_orig': 0x7ACE50,
              'vcell_ours': ('map', '??0CVidCell@@QAE@VCResRef@@H@Z'),
              'cstr_assign_orig': 0x7FCD57,
              'cstr_assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    this = blk_alloc(CASE['this_size'])
    d0 = blk_alloc(4)
    d1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('ref_d0', d0, 4, 'val'), ('ref_d1', d1, 4, 'val')])
    m.set_arg('ref_d0', 0, b'SPFI')        # "SPFIREBL" low dword
    m.set_arg('ref_d1', 0, b'REBL')        # "SPFIREBL" high dword
    m.add_stub({'name': 'CGameObject::CGameObject', 'kind': 'code',
                'addr': addrs['go_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    # CGameEffectList ctor 0x5371A0 runs REAL both sides (c529ce0
    # precedent): the exe callee is `ret 4` over the pushed block size
    # 0xa, ours is parameterless and folds the 0xa into its body, so a
    # stub could not match arity on both sides without faking a record;
    # unstubbed there is no call record either side and the block-size
    # cell is outside the compared members.
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'arg_masks': [0]})
    m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                'addr': addrs['rrctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'arg_masks': [0]})         # three calls: presence + order
    # op=(const char*) returns CResRef BY VALUE on BOTH images: the exe
    # (0x78AD40, `ret 8` at 78ad7f) and ours (0x6ef960, `ret 8` too --
    # confirmed in the built binary) each take a hidden return-slot
    # pointer + the src pointer and pop both.  nargs=2 records the two
    # pushed dwords; all three dwords are image-specific addresses, and
    # the compared semantics ride on the name + the m_sVisualEffect
    # field bytes.
    m.add_stub({'name': 'CResRef::operator=(const char*)', 'kind': 'code',
                'addr': addrs['rrop_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'default': {'ret': 0},
                'arg_masks': [0, 0, 0]})
    m.add_stub({'name': 'CVidPalette::CVidPalette', 'kind': 'code',
                'addr': addrs['pal_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [0]})         # TYPE_RANGE==1 compared on the call
    m.add_stub({'name': 'CVidBitmap::CVidBitmap', 'kind': 'code',
                'addr': addrs['bmp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'arg_masks': [0]})
    m.add_stub({'name': 'operator_new', 'kind': 'code',
                'addr': addrs['nw_' + side] if side == 'ours'
                else addrs['nw'], 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    m.add_stub({'name': 'CVidCell::CVidCell(CResRef, int)', 'kind': 'code',
                'addr': addrs['vcell_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [0]})         # d0/d1/FALSE compared
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cstr_assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}

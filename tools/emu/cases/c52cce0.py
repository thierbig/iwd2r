"""0x52CCE0 CProjectileExploding::CProjectileExploding(CResRef) -- the
striking/explosion projectile ctor (vtable 0x84DBDC; evidence
docs/evidence/52CCE0.md; callers 0x51EAF0 DecodeProjectile, 0x5297B0
SparkleExplosion, 0x52E230 ExplodingWeapon; `ret 0x8` -- the resref is
passed by value, two content dwords at [esp+4]/[esp+8], callee-popped).

Vanilla order: SEH frame; CProjectileBAM base ctor 0x52AD60 (stubbed
both sides, NOT inline_ok -- the two resref content dwords are the
witness that both sides forward the by-value CResRef: exe pushes
[temp]/[temp+4], ours takes CResRef by value after 70b66941e, same
nargs 2 / pop 8 shape as c531570); vtable stamp `mov [esi], 0x84DBDC`
(image pointer -- vptr_norm zeroes it on both sides); DWORD
+0x7A = INVALID_INDEX (-1) and DWORD +0x182 = INVALID_INDEX
(m_callBackProjectile / field_182); CAIObjectType 11-arg ctor 0x40AE80
onto m_targetType with the eleven immediates (0 x8, -1 in the ninth
slot, 0, 0 -- src/CProjectile.cpp:3318 m_targetType(0,...,-1,0,0));
CString::operator=(const char*) 0x7FCD57 on m_sVisualEffect with ""
(m_sVisualEffect is a CProjectileBAM member, so its default
construction sits inside the stubbed base ctor on both sides and no
bare CString ctor call appears in either body); the WORD/DWORD/BYTE
immediate stores (child type 0x4E, strikes left 1, state 0, linger
period 0x64, linger countdown 0, strike/pre-check range 0x100 x2 via
one ax load, pre-scan 0, burst pending 0, field_1BE 0, cell1/cell2
active 0, check-non-sprites 0, burst type 0xFF); CAIObjectType::Set
0x40B6E0 on m_targetType with the ANYONE static ds:0x8C7748; the two
CVidCell default ctors 0x7ACD70 onto m_explodeCell1 (+0x2FA) and
m_explodeCell2 (+0x3D8); eax = this.

Layout: exe sizeof(CProjectileBAM) = 0x2A0, ours 0x2A2, so every
derived offset drifts by the base delta and the case is field_mapped
(exe comments live on the CProjectileExploding block in
src/CProjectileBAM.h: m_strikeRange 02A0 ... m_explodeCell2 03D8;
field_mapped cases get EQUAL(layout) from the byte-join itself).
sizeof(CVidCell) drifts too (exe 0xDA, ours 0xDC), folded into the
same join; exe sizeof(CProjectileExploding) = 0x4B2 (the
CProjectileExplodingWeapon members start at 04B2), ours grows past it,
so this_size 0x600 covers both snapshots with zero-fill.
vptr_keep_members: m_strikeRange/m_preCheckRange -- both sides store
0x100 to the adjacent pair (exe as two WORD 0x100 immediates at 02A0
and 02A2 via one ax load, ours as one merged dword 0x01000100 at 0x2BC,
MSVC fusing the two WORD stores), and that merged dword lands inside
ours' own image span, so the vptr_norm zap would wrongly zero it as a
vtable stamp; the exemption leaves the data stores comparing by value.

Callees: CAIObjectType::Set is stubbed inline_ok on both sides
(c5756c0 rationale -- the case measures the ctor, not the Set body,
and the exe's ANYONE constant 0x8C7748 lives in a different image than
ours'; the field copies Set would make are out of scope on both sides
alike).  The 11-arg ctor is stubbed on both sides, NOT inline_ok, with
arg_masks [0]: the eleven immediates are compared on the call, while
the ECX slot alone is masked to 0 because m_targetType sits at the
drifted member address (exe this+0x2B4 vs ours) -- the offset itself
is pinned by the layout verdict.  The CVidCell default ctor is stubbed
the same way (NOT inline_ok, arg_masks [0]): two calls per side
witness presence and order; the cells' internal construction is
abstracted identically on both sides (their real bodies touch the
video system and cannot run under the emulator -- same reason
SetTravelAnimation is stubbed in c577590).  CString operator= is the
c531570 assign_ecx stub (deref False, inline_ok True): it stores the
"" literal pointer through ECX -- vptr_norm reduces that image pointer
to 0 on both sides, so the recorded write compares at the mapped
offset; the call record is dropped because the empty-literal address
is image-specific.

SETS: one -- the ctor takes only the by-value resref (driven as
"SPFIREBL", the CResRef the ExplodingWeapon caller 0x52E230 forwards)
and has no data-dependent branches.
"""

CASE = {
    'name': 'CProjectileExploding::CProjectileExploding',
    'short': 'CProjectileExploding::ctor',
    'exe': 0x52CCE0,
    'ours': 'CProjectileExploding::CProjectileExploding',
    'convention': 'thiscall',
    'this_class': 'CProjectileExploding',
    'this_size': 0x600,
    'members': ('m_callBackProjectile', 'm_sVisualEffect', 'field_182',
                'm_strikeRange', 'm_preCheckRange', 'm_childProjectileType',
                'm_strikesLeft', 'm_nState', 'm_lingerPeriod',
                'm_lingerCountdown', 'm_bPreScan', 'm_targetType',
                'm_bBurstPending', 'm_burstType', 'm_bCheckNonSprites',
                'm_bExplodeCell1Active', 'm_explodeCell1',
                'm_bExplodeCell2Active', 'm_explodeCell2', 'field_1BE'),
    'field_mapped': True,
    'vptr_norm': True,
    'vptr_keep_members': ('m_strikeRange', 'm_preCheckRange'),
    'extra': {'base_orig': 0x52AD60,
              'base_ours': ('map', '??0CProjectileBAM@@QAE@VCResRef@@@Z'),
              'objctor_orig': 0x40AE80,
              'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
              'set_orig': 0x40B6E0,
              'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
              'vcctor_orig': 0x7ACD70,
              'vcctor_ours': ('map', '??0CVidCell@@QAE@XZ'),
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
    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['objctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0},
                'arg_masks': [0]})         # mask only ECX (drifted member)
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 0, 'inline_ok': True})
    m.add_stub({'name': 'CVidCell::CVidCell', 'kind': 'code',
                'addr': addrs['vcctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'arg_masks': [0]})         # two calls: presence + order
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cstr_assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}

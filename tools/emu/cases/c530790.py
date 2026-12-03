"""0x530790 CProjectile84D8B8::CProjectile84D8B8(this) -- the base-ctor
family's fourth member (vtable 0x84D8B8, evidence docs/evidence/530790.md;
the fork's labels 0x529490/0x530790 are SWAPPED vs the exe -- exe 0x530790
is the CProjectile84D8B8 ctor, our tree matches the exe).

Vanilla (exe disasm, verified 2026-12-03 against listing
/tmp/task-88-left6/x530790.txt): the whole base CProjectile ctor is
inlined -- the identical body as 0x529490 plus the four derived extras
(CGameObject base 0x4C7B30 at 0x5307b2; effect list at +0x7E via list
ctor 0x5371A0 with `push 0xa` at 0x5307bc/0x5307c4 -- m_nBlockSize = 10
at +0x96; list vtable 0x848544 at 0x5307c9; CSound ctor 0x7A8BB0 at
+0xEE (0x5307da); three CResRef ctors 0x78A960 at +0x152/+0x15E/+0x18A
(0x5307ec/0x5307f9/0x530814); m_sVisualEffect +0x17E = [0x8C1758] nil
pool (0x530803); the base vtable 0x84D7B8 stamped MID-CONSTRUCTION at
0x530825; the zero store set W +0x6E/+0x70/+0x9A/+0xE0/+0x16C/+0x16E,
D +0x72/+0x76/+0xE6/+0xEA/+0x170/+0x15A/+0x166, B +0x17C/+0x16A and the
derived extras D +0xC4/+0xE2; m_callBackProjectile +0x7A = 0xFFFFFFFF
literal (0x530873); two CResRef operator= 0x78AD40 ("") on
+0x152/+0x15E (0x53088c/0x5308a3); D +0x182 = [0x851878]
(0x5308b7)) -- and then the derived stamp `movl $0x84d8b8,(%esi)` at
0x5308be, eax = this, plain ret at 0x5308d3.  Ours
(src/CProjectile.cpp:3184, listing /tmp/task-88-left6/o6b8b40.txt): the
empty-bodied derived ctor compiles to `call ??0CProjectile@@QAE@XZ`
(ILT 0x41d9a8 -> 0x6b93a0, the real base ctor -- row 3's entry point --
whose body performs the same member construction at the shifted layout
per row 3's docstring) followed by `movl $0xc5fbe0,(%esi)` (the derived
vtable, 0x6b8b78) and the explicit re-statement of the exe's inlined
store list at the mapped offsets (src/CProjectile.cpp:3184 -- the
compiler kept the redundant stores because the source restates them),
eax = this (0x6b8c29), plain ret at 0x6b8c50.

Because ours' base ctor runs REAL, the exe's inline store list is
compared against ours' base-ctor-internal store list: same callees in
the same order (list ctor, CSound ctor, three CResRef ctors, two ""
assigns, all real on both sides), same mapped offsets, same constants.
Only the CGameObject base ctor is stubbed on both sides (exe 0x4C7B30;
ours ??0CGameObject@@QAE@XZ = 0x597b60 -- ours reaches it through ILT
0x4149e3 inside CProjectile::CProjectile, the hook at the target still
intercepts, the row-3 precedent), nargs 0, pop 0, ret 'ecx': the exe
CGameObject ctor stores non-zero state and makes nested CAIObjectType
calls with the exe-image literal 0x8C76C8 -- CAIObjectType layout is
the known 64-vs-60-byte divergence, and compared stubs are impossible
for member-subobject callees whose 'this' is blk+0xNN.  The vtable
stores (exe base 0x84D7B8 mid-construction + derived 0x84D8B8 final;
ours base inside the base ctor + derived 0xC5FBE0) are image-span
writes -- kept in the log, invisible to final_state via vptr_norm.

KNOWN-DIVERGENCE (NEEDS-STATE, same as rows 3/4/5 -- 0x529490,
0x57F210, 0x529CE0): the exe's inlined body stores m_nBlockSize = 10
at +0x96 through the list ctor's `push 0xa` (0x5307bc); ours' compat
CList deliberately discards blockSize (compat/mfc_list.h:40-43), so
nothing ever writes 10 on our side.  Fixing it would resize CList ->
CTypedPtrList -> CGameEffectList and shift every containing object
(CGameSprite = Bart's forbidden lane); the row-3 ruling (a9991322f)
applies unchanged -- NOT stubbed around (masking the list ctor on both
sides would write agreed bytes and hide a real difference, which the
brief forbids).

The string lane {'orig': 0x17E, 'ours': 0x194} absorbs the
representation-divergent CString/neighbor region on both sides (exe
nil pool + [0x851878] at +0x182, ours compat CString at +0x194 with
its own -1 pool store at +0x198), exactly as rows 3/4/5.

MEASURED (oracle emu, 2026-12-03): DIFF -- `verdict: DIFF writes
orig=126 ours=188 (kept 66/77) calls 1/1 icount 229/406`; the
final-state diff is exactly ONE byte, printed at ours raw 0xa0
(CGameEffectList +0x18): orig's write log carries ('this',150,4,10)
(exe +0x96 = m_nBlockSize 10) while ours' structural slot stays 0 --
identical to rows 3/4/5, inherited through the shared base
construction.  Everything else agrees: calls 1/1 (the stubbed
CGameObject base ctor on both sides; ours' base CProjectile ctor ran
real through the unstubbed ILT 0x41d9a8 -> 0x6b93a0), ret both = this
(0x12000000 masked display), the write-seq head-diff is store ORDER
only, and the string lane reads b'' on both sides.  ours' write count
(188 vs 0x57F210's 141) is the idempotent RE-STATEMENT: the derived
ctor calls the real base ctor and then restates the exe's inlined
store list per the evidence port -- same values written twice, no
final-state effect.  NEEDS-STATE on the one byte per the row-3 ruling
and the known-limitations clause (one run = the one check).
"""

CASE = {
    'name': 'CProjectile84D8B8::CProjectile84D8B8',
    'short': 'CProjectile84D8B8::ctor',
    'exe': 0x530790,
    'ours': 'CProjectile84D8B8::CProjectile84D8B8',
    'convention': 'thiscall',
    'this_class': 'CProjectile84D8B8',
    'this_size': 0x400,
    'members': ('m_callBackProjectile', 'm_effectList', 'm_sound',
                'm_sVisualEffect', 'm_sourceRes'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: exe VC6 CString m_sVisualEffect (nil pool ptr at
    # +0x17E, neighbor dwords +0x182) vs ours compat CString at +0x194
    'strings': [{'orig': 0x17E, 'ours': 0x194}],
    'extra': {'base_orig': 0x4C7B30,
              'base_ours': ('map', '??0CGameObject@@QAE@XZ')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    # only the CGameObject base ctor is stubbed, on both sides.  The exe's
    # remaining callees run real from the inlined body; ours' base
    # CProjectile ctor runs real (unstubbed ILT target) and its own inner
    # callees run real, so the member-construction store lists meet.
    m.add_stub({'name': 'CGameObject::CGameObject', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    return m


SETS = {
    'set1-ctor': dict(),
}

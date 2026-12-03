"""0x529490 CProjectile::CProjectile(this) -- the base projectile ctor.

Vanilla (exe disasm, verified 2026-12-03 against listing
/tmp/task-88/529490.txt): SEH frame; CGameObject base ctor 0x4C7B30;
effect list at +0x7E via CPtrList_Construct 0x7FB239 with block size
10 (`push 0xa`) -- m_nBlockSize = 10 lands at 0x7E+0x18 = +0x96 -- then
the list vtable 0x848544; CSound ctor 0x7A8BB0 at +0xEE; three CResRef
ctors 0x78A960 at +0x152/+0x15E/+0x18A; m_sVisualEffect +0x17E gets the
nil pool pointer [0x8C1758]; the CProjectile vtable 0x84D7B8; zero
stores W +0x6E/+0x70/+0x9A/+0xE0/+0x16C/+0x16E, D +0x72/+0x76/+0xE6/
+0xEA/+0x170/+0x15A/+0x166/+0x186, B +0x17C/+0x16A; m_callBackProjectile
+0x7A = 0xFFFFFFFF literal; two CResRef operator= 0x78AD40 ("") on
+0x152/+0x15E; D +0x182 = [0x851878] (= 0xFFFFFFFF); plain ret,
eax = this.  Ours (src/CProjectile.cpp:36, listing
/tmp/task-88/op6B9290.txt): the same callee set at the shifted layout --
base CGameObject via ILT 0x4149e3 -> 0x597b60, CGameEffectList ctor
0x594590 at +0x88 (7 zero dwords, NO block size), CSound ctor 0x7D2F90
at +0x100, CResRef ctors 0x6EE660 at +0x164/+0x170/+0x1A0, compat
CString ctor 0x8FD9B0 at +0x194, operator= 0x6EE760 on +0x164/+0x170,
m_callBackProjectile +0x84 = [0xC54834] (= 0xFFFFFFFF, matching the
0x7A literal through field_map /* 007A */), the CSound-shaped constants
and zero stores at the mapped offsets, vtable, return this.

The base ctor is stubbed on both sides (exe 0x4C7B30; ours
??0CGameObject@@QAE@XZ = 0x597b60 -- ours reaches it through ILT
0x4149e3, the hook at the target still intercepts), nargs 0, pop 0,
ret 'ecx': the exe CGameObject ctor stores NON-zero state (0xFFFFFFFF
at +0x6/+0xA, [0x851878] at +0x5C, byte 1 at +0x6A) and makes two
nested CAIObjectType calls with the exe-image literal 0x8C76C8 --
CAIObjectType layout is the known 64-vs-60-byte divergence, and
compared stubs are impossible for member-subobject callees whose
'this' is blk+0xNN.  Everything else runs REAL on both sides: the
list ctor (exe CPtrList_Construct vs ours CGameEffectList), CSound
(both sides share the identical relative member layout and constants;
the only asymmetries are each side's own-image global pointer store
and ours' double vtable store -- image-region writes are kept in the
log but invisible to final_state), the three CResRef ctor/operator=
pairs (zeros; exe two dword stores vs ours one movq is granularity
only), and the string member through the lane.

KNOWN-DIVERGENCE (NEEDS-STATE expected): the exe stores
m_nBlockSize = 10 at +0x96 through CPtrList_Construct's `push 0xa`;
ours' compat CList deliberately discards blockSize
(compat/mfc_list.h:40-43 -- only m_pNodeHead/m_pNodeTail/m_nCount
exist), so ours' CGameEffectList ctor writes a vtable + six zero
dwords and nothing ever writes 10.  Fixing it would resize CList ->
CGameEffectList -> CGameSprite (Bart's forbidden lane), so the row
stays NEEDS-STATE on this one byte; the string lane
{'orig': 0x17E, 'ours': 0x194} absorbs the representation-divergent
CString/neighbor region on both sides (exe nil pool + [0x851878] at
+0x182, ours compat CString at +0x194 with its own -1 pool store at
+0x198).

MEASURED (oracle emu, 2026-12-03): DIFF -- `verdict: DIFF writes
orig=121 ours=135 (kept 64/58) calls 1/1 icount 219/287`; the
final-state diff is exactly ONE byte, printed at ours raw 0xa0
(CGameEffectList +0x18), orig 10 vs ours 0: exe's m_nBlockSize = 10
dword lands at exe 0x96 (list+0x18, ('this',150,4,10) in the orig
write log) while ours' compat CList discards blockSize and the same
structural slot is CGameEffectList::m_newEffect.  Everything else
agrees: calls 1/1 (the stubbed CGameObject base ctor on both sides;
list/CSound/resref/string callees ran real on both), ret both = this
(0x12000000 masked display), all mapped stores (m_callBackProjectile
0x7A->0x84 with both sides 0xFFFFFFFF, the CSound constants
0x64/0x7fffffff/0x300, the zero set) and the kept string-lane bytes
match.

NEEDS-STATE (one real try made): ours' CGameEffectList region is the
same 0x1C size as exe's CPtrList, but the tails mean different things
-- exe CPtrList = vptr + head/tail/count + m_pNodeFree/m_pBlocks/
m_nBlockSize (0x1C bytes), ours = CList (vptr + 3 members, 0x10) +
CGameEffectList's own m_posNext/m_posCurrent/m_newEffect at +0x10/
+0x14/+0x18.  There is no free slot: writing 10 at ours' +0x18
corrupts m_newEffect, and the real fix (store blockSize in compat
CList) grows CList -> CTypedPtrList -> CGameEffectList and shifts
every containing object (CGameSprite = Bart's forbidden lane).
Marked NEEDS-STATE per the known-limitations clause.
"""

CASE = {
    'name': 'CProjectile::CProjectile',
    'short': 'CProjectile::ctor',
    'exe': 0x529490,
    'ours': 'CProjectile::CProjectile',
    'convention': 'thiscall',
    'this_class': 'CProjectile',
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
    # only the CGameObject base ctor is stubbed, on both sides; every
    # other callee (list ctor, CSound ctor, CResRef ctor/operator=,
    # compat CString ctor) runs real.  No allocation happens in either
    # ctor body, so there are no allocator stubs.
    m.add_stub({'name': 'CGameObject::CGameObject', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    return m


SETS = {
    'set1-ctor': dict(),
}

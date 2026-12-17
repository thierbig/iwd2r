"""0x529490 CProjectile::CProjectile(this) -- the base projectile ctor.

Vanilla (exe disasm, verified 2026-12-03 against listing
/tmp/task-88/529490.txt): SEH frame; CGameObject base ctor 0x4C7B30;
effect list at +0x7E via inlined CGameEffectList ctor --
CPtrList_Construct 0x7FB239 with block size 10 (`push 0xa`), so
m_nBlockSize = 10 lands at 0x7E+0x18 = +0x96, then the list vtable
0x848544 and NOTHING else (exe leaves m_posNext/m_posCurrent/
m_newEffect/m_retry uninitialized; the same shape at the only other
inline site 0x44831D); CSound ctor 0x7A8BB0 at +0xEE; three CResRef
ctors 0x78A960 at +0x152/+0x15E/+0x18A; m_sVisualEffect +0x17E gets the
nil pool pointer [0x8C1758]; the CProjectile vtable 0x84D7B8; zero
stores W +0x6E/+0x70/+0x9A/+0xE0/+0x16C/+0x16E, D +0x72/+0x76/+0xE6/
+0xEA/+0x170/+0x15A/+0x166/+0x186, B +0x17C/+0x16A; m_callBackProjectile
+0x7A = 0xFFFFFFFF literal; two CResRef operator= 0x78AD40 ("") on
+0x152/+0x15E; D +0x182 = [0x851878] (= 0xFFFFFFFF); plain ret,
eax = this.  Ours (src/CProjectile.cpp, post-MFC-CList layout): the
same callee set at the shifted layout -- CGameEffectList (compat CList
0x1C with m_nBlockSize, own members +0x1C..+0x28) at +0x88, so
exe +0x9A (m_nSparkleColour) maps to ours +0xB4 and exe list+0x18
(blockSize 10, +0x96) to ours +0xA0; CSound at +0x10C; m_sVisualEffect
+0x1A0, m_sourceRes +0x1AC; m_callBackProjectile +0x84.  Our ctor
(71ba4a5db) stores only the base members + vtable like the exe.

The base ctor is stubbed on both sides (exe 0x4C7B30; ours
??0CGameObject@@QAE@XZ -- ours reaches it through ILT 0x4149e3, the
hook at the target still intercepts), nargs 0, pop 0, ret 'ecx': the
exe CGameObject ctor stores NON-zero state (0xFFFFFFFF at +0x6/+0xA,
[0x851878] at +0x5C, byte 1 at +0x6A) and makes two nested
CAIObjectType calls with the exe-image literal 0x8C76C8 --
CAIObjectType layout is the known 64-vs-60-byte divergence, and
compared stubs are impossible for member-subobject callees whose
'this' is blk+0xNN.  Everything else runs REAL on both sides: the
list ctor (exe inlined CPtrList_Construct + vtable store vs ours
CGameEffectList ctor), CSound (both sides share the identical
relative member layout and constants; the only asymmetries are each
side's own-image global pointer store and ours' double vtable store --
image-region writes are kept in the log but invisible to
final_state), the three CResRef ctor/operator= pairs (zeros; exe two
dword stores vs ours one movq is granularity only), and the string
member through the lane.

pdb_sizeof 436: the PDB keeps DUPLICATE full CProjectile records from
stale TUs (first-wins picks sizeof 424, the pre-MFC-CList layout);
436 = 0x1B4 selects the record the linked codegen used, so the field
map joins exe m_nSparkleColour 0x9A->0xB4, m_sound 0xEE->0x10C,
m_sVisualEffect 0x17E->0x1A0, m_sourceRes 0x18A->0x1AC.

MEASURED (oracle emu, 2026-12-05): EQUAL(state,layout) --
`writes orig=121 ours=134 (kept 64/57) calls 1/1 icount 219/286`,
ret both = this.  State value-equal on every compared cell including
blockSize 10 at list+0x18 on both sides (the pre-relayout one-byte
m_nBlockSize divergence is gone) and the kept string-lane bytes.
The residual write-seq delta is codegen shape only: ours runs a REAL
CGameEffectList ctor (vptr first, then the CList NSDMI zeros, then
m_nBlockSize 10) while the exe inlined CPtrList_Construct (head/tail/
count/free/blocks/blockSize, no vptr) and stored the vtable after;
same values, different order, plus ours' 13 extra zero/granularity
stores (compat CString pool init, movq vs two dword CResRef stores).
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
    # duplicate PDB records from stale TUs: first-wins picks sizeof 424
    # (pre-MFC-CList layout); the linked codegen record is 436 = 0x1B4
    'pdb_sizeof': 402,
    # string lane: exe VC6 CString m_sVisualEffect, nil-pool ptr store
    # at +0x17E (neighbor dwords +0x182).  Since the task-107 relayout
    # ours' m_sVisualEffect sits at the same +0x17E (live PDB record
    # 402; our compiled ctor stores the nil CString slot there too).
    'strings': [{'orig': 0x17E, 'ours': 0x17E,
                'orig_span': (0x17E, 0x182),
                'ours_span': (0x17E, 0x182)}],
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

"""0x57F210 CProjectile85133C::CProjectile85133C(this) -- type 312's
memberless direct-CProjectile ctor (vtable 0x85133C, evidence
docs/evidence/57F210.md).

Vanilla (exe disasm, verified 2026-12-03 against listing
/tmp/task-88/x57F210.txt): the whole base CProjectile ctor is inlined --
the identical body as 0x529490 (CGameObject base 0x4C7B30; effect list
at +0x7E via 0x5371A0 with `push 0xa` block size 10; list vtable
0x848544; CSound ctor 0x7A8BB0 at +0xEE; three CResRef ctors 0x78A960
at +0x152/+0x15E/+0x18A; m_sVisualEffect +0x17E = [0x8C1758] nil pool;
the base vtable 0x84D7B8 stamped MID-CONSTRUCTION at 0x57F2A5; the zero
store set; m_callBackProjectile +0x7A = 0xFFFFFFFF literal; two CResRef
operator= 0x78AD40 ("") on +0x152/+0x15E; +0x182 = [0x851878]) -- and
then the derived stamp `movl $0x85133c,(%esi)` at 0x57F33E, eax = this,
plain ret.  Ours (src/CProjectile.cpp:5059, re-verified 2026-12-05 in
the linked RelWithDebInfo exe post-MFC-CList): the empty-bodied derived
ctor 0x6ba7c0 compiles to `call ??0CProjectile@@QAE@XZ` (ILT 0x41d9a8
-> jmp 0x6baa90, the real base ctor -- 0x529490's entry point, whose
body performs the same member construction at the shifted layout per
that case's docstring) followed by `movl $0xc61f08,(%esi)` (the
derived vtable), eax = this.  Ours' base-ctor vtable stamp inside
??0CProjectile is 0xc61c88.

Because ours' base ctor runs REAL, the exe's inline store list is
compared against ours' base-ctor-internal store list: same callees in
the same order (list ctor, CSound ctor, three CResRef ctors, two ""
assigns, all real on both sides), same mapped offsets, same constants.
Only the CGameObject base ctor is stubbed on both sides (exe 0x4C7B30;
ours ??0CGameObject@@QAE@XZ = 0x598c60 -- ours reaches it through ILT
0x4149de inside ??0CProjectile, the hook at the target still
intercepts, the 0x529490 precedent), nargs 0, pop 0, ret 'ecx': the exe
CGameObject ctor stores non-zero state and makes nested CAIObjectType
calls with the exe-image literal 0x8C76C8 -- CAIObjectType layout is
the known 64-vs-60-byte divergence, and compared stubs are impossible
for member-subobject callees whose 'this' is blk+0xNN.  The vtable
stores (exe base 0x84D7B8 mid-construction + derived 0x85133C final;
ours base 0xc61c88 inside the base ctor + derived 0xc61f08) are
image-span writes -- kept in the log, invisible to final_state via
vptr_norm.

The pre-relayout KNOWN-DIVERGENCE here (exe writes m_nBlockSize = 10
at +0x96 through the list ctor's `push 0xa`; ours' old compat CList
discarded blockSize) is RESOLVED by Task 92: compat CList grew to the
MFC layout (m_nBlockSize at +0x18, stored by the ctor; m_nCount at
+0xC) and ours' CGameEffectList ctor constructs the CPtrList base with
block size 10, so ours writes 10 at list+0x18 = +0xA0, exactly where
the field map puts exe +0x96.  Siblings 0x529490/0x529CE0/0x530790
re-verified EQUAL(state,layout) on the same fix.  0x529490's case also
documents the CGameEffectList ctor revert (aa0c450dd): ours keeps the
NSDMI zero-init of m_posNext/m_posCurrent/m_newEffect/m_retry where
the exe leaves them uninitialized -- all zeros in the emu either way,
a documented divergence.

The string lane {'orig': 0x17E, 'ours': 0x1A0} absorbs the
representation-divergent CString/neighbor region on both sides (exe
nil pool + [0x851878] at +0x182, ours compat CString at +0x1A0 with
its own -1 pool store at +0x1A4; was +0x194/+0x198 pre-MFC), exactly
as 0x529490.

MEASURED (oracle emu, 2026-12-05, post-MFC-CList): EQUAL(state,layout)
-- `writes orig=126 ours=144 (kept 66/62) calls 1/1 icount 229/304`,
ret both = this (0x12000000 masked display).  State value-equal on
every compared cell including blockSize 10 at list+0x18 on both sides
(the pre-relayout one-byte m_nBlockSize divergence is gone) and the
kept string-lane bytes; the write-seq delta is the same codegen-shape
story as 0x529490 (ours runs a REAL CGameEffectList ctor with NSDMI
zeros while the exe inlines CPtrList_Construct and stamps the vtable
after; ours' 18 extra zero/granularity stores).
"""

CASE = {
    'name': 'CProjectile85133C::CProjectile85133C',
    'short': 'CProjectile85133C::ctor',
    'exe': 0x57F210,
    'ours': 'CProjectile85133C::CProjectile85133C',
    'convention': 'thiscall',
    'this_class': 'CProjectile85133C',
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

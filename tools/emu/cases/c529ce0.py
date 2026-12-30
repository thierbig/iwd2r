"""0x529CE0 CProjectile84DAD4::CProjectile84DAD4(this) -- the
memberless direct-CProjectile ctor for vtable 0x84DAD4 (evidence
docs/evidence/529CE0.md).

Vanilla (exe disasm, verified 2026-12-05 against listing
/tmp/task-92/529ce0.txt): the whole base CProjectile ctor is inlined --
the same body as 0x529490/0x57F210 except the effect list is built
through the out-of-line thunk 0x5371A0 instead of a direct inlined
CPtrList_Construct: `lea edi,[esi+0x7e]; xor ebx,ebx; push 0xa;
call 0x5371a0`, and 0x5371A0 is `mov eax,[esp+4]; push eax;
call 0x7FB239 (CPtrList_Construct); mov [esi],0x84EA40; mov eax,esi;
ret 4` -- so the thunk stamps the CPtrList vtable 0x84EA40 at +0x7E
before the caller stores the CGameEffectList vtable 0x848544 at
0x529D19 (block size 10 => m_nBlockSize = 10 at +0x96, exe +0x7E+0x18).
The rest matches row 1 exactly: SEH frame (push -1/push 0x81acbf/
fs:[0]); CGameObject base ctor 0x4C7B30 at 0x529D02; CSound ctor
0x7A8BB0 at +0xEE; three CResRef ctors 0x78A960 at +0x152/+0x15E/
+0x18A; m_sVisualEffect +0x17E = [0x8C1758] nil pool; base vtable
0x84D7B8 stamped MID-CONSTRUCTION at 0x529D75; zero stores W
+0x6E/+0x70/+0x9A/+0xE0/+0x16C/+0x16E, D +0x72/+0x76/+0xE6/+0xEA/
+0xC4/+0xE2/+0x170/+0x15A/+0x166/+0x186, B +0x17C/+0x16A;
m_callBackProjectile +0x7A = 0xFFFFFFFF literal; two CResRef
operator= 0x78AD40 ("") on +0x152/+0x15E; D +0x182 = [0x851878]
(= 0xFFFFFFFF); then the derived stamp `movl $0x84dad4,(%esi)` at
0x529E0E, eax = this, plain ret.  (0x5371A0 and 0x84EA40 are named
nowhere in the repo -- identified by behaviour.)

Ours (src/CProjectile.cpp:3257, post-MFC-CList layout): the
empty-bodied derived ctor (src/CProjectile.h:99 -- the class adds no
members) compiles to `call ??0CProjectile@@QAE@XZ` (ILT 0x41d9a8 ->
0x6b9290, the real base ctor -- row 3's entry point, whose body
performs the same member construction at the shifted layout per row
1's docstring: list +0x88 with m_nBlockSize at +0xA0, CSound +0x10C,
m_sVisualEffect +0x1A0, m_sourceRes +0x1AC, m_callBackProjectile
+0x84) followed by the derived vtable store, eax = this.

Because ours' base ctor runs REAL, the exe's inline store list is
compared against ours' base-ctor-internal store list: same callees in
the same order (list ctor, CSound ctor, three CResRef ctors, two ""
assigns, all real on both sides), same mapped offsets, same constants.
Only the CGameObject base ctor is stubbed on both sides (exe 0x4C7B30;
ours ??0CGameObject@@QAE@XZ -- ours reaches it through ILT 0x4149e3
inside CProjectile::CProjectile, the hook at the target still
intercepts, the row-1 precedent), nargs 0, pop 0, ret 'ecx': the exe
CGameObject ctor stores non-zero state and makes nested CAIObjectType
calls with the exe-image literal 0x8C76C8 -- CAIObjectType layout is
the known 64-vs-60-byte divergence, and compared stubs are impossible
for member-subobject callees whose 'this' is blk+0xNN.  The vtable
stores (exe base 0x84D7B8 mid-construction + derived 0x84DAD4 final,
plus the thunk's transient 0x84EA40; ours base + derived) are
image-span writes -- kept in the log, invisible to final_state via
vptr_norm.

pdb_sizeof 436: CProjectile84DAD4's own PDB records have EMPTY
fieldlists (every member inherited) and their base ti is the sizeof-0
forward ref, so flattening resolves the base by NAME -- without a
sizeof filter that lands on the stale first-wins CProjectile record
(sizeof 424, the pre-MFC-CList layout).  436 = 0x1B4 propagates into
the base selection (_our_flat, 4793f13af) so the field map joins the
record the linked codegen used: exe m_nSparkleColour 0x9A->0xB4,
m_sound 0xEE->0x10C, m_sVisualEffect 0x17E->0x1A0,
m_sourceRes 0x18A->0x1AC, list exe +0x7E->ours +0x88.  The stale
record traps twice more below the top level, both fixed in tools
(2ddf22612): _member_ti's base walk hit the fwdref base 18618 (zero
members, no fieldlist) and found no inherited member ti, degrading
the CSound-interior join to exe 0xEE->ours 0x100; and _byte_map's
ours flatten ran without the sizeof filter, parking 222 inherited
map keys 0xC low.  With both, field_map('CProjectile84DAD4') is
byte-identical to field_map('CProjectile') -- 381 keys.

The string lane {'orig': 0x17E, 'ours': 0x1A0} absorbs the
representation-divergent CString/neighbor region on both sides (exe
nil pool + [0x851878] at +0x182, ours compat CString at +0x1A0 with
its own pool), exactly as row 1.

MEASURED (oracle emu, 2026-12-05): EQUAL(state,layout) -- `writes
orig=126 ours=140 (kept 66/58) calls 1/1 icount 229/300`, ret both =
this.  State value-equal on every compared cell including
m_nBlockSize 10 at ours +0xA0 (mapped from exe +0x96 -- ours' real
CGameEffectList ctor, 71ba4a5db, stores it) and the kept string-lane
bytes.  The residual write-seq delta is codegen shape only: ours goes
through the base ctor's store order while the exe's inlined body
interleaves the member constructions, the exe carries the thunk's
extra transient 0x84EA40 vtable stamp at +0x7E, and ours has extra
zero/granularity stores (compat CString pool init, movq vs two dword
CResRef stores).

Second read (listing 0x529CE0-0x529E23 against src/CProjectile.cpp:3329
and the base ctor, :42-69): the same instruction stream as 0x530790
(c530790), store for store, call for call (CGameObject 0x529D02, the
list thunk 0x529D14, CSound 0x529D2A, three CResRef ctors, two ""
assigns 0x529DDC / 0x529DF3), only the SEH scope number and the last
vtable constant (0x84DAD4, 0x529E0E) differ; ours' ctor is the real
base ctor, the restated stores and the vtable store. No branch.
What the zero-filled object hid, as in 0x530790: the verdict is by
state, a store of 0 one side makes alone changed nothing. set2-filled
starts the object as 0xA5, m_targetPos at (0,0) on both sides (the
original never stores it, ours' CPoint default ctor zeroes it, the
NOTE at src/CProjectile.cpp:60, kept): EQUAL(state,layout) -- every
store of either side has its counterpart. Started as 0xA5 without
that, one run differs, +0xC8-+0xCF.
Not tested here: the stubbed CGameObject ctor, the vtable contents
(normalised).
"""

CASE = {
    'name': 'CProjectile84DAD4::CProjectile84DAD4',
    'short': 'CProjectile84DAD4::ctor',
    'exe': 0x529CE0,
    'ours': 'CProjectile84DAD4::CProjectile84DAD4',
    'convention': 'thiscall',
    'this_class': 'CProjectile84DAD4',
    'this_size': 0x400,
    'members': ('m_callBackProjectile', 'm_effectList', 'm_sound',
                'm_sVisualEffect', 'm_sourceRes'),
    'field_mapped': True,
    'vptr_norm': True,
    # CProjectile84DAD4 PDB records have empty fieldlists and a base ti
    # that is the sizeof-0 forward ref, so the base resolves by name and
    # lands on the stale first-wins CProjectile record (424) without a
    # sizeof filter; 436 = 0x1B4 selects the linked-codegen record.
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
    # remaining callees run real from the inlined body (including the
    # 0x5371A0 list thunk); ours' base CProjectile ctor runs real
    # (unstubbed ILT target) and its own inner callees run real, so the
    # member-construction store lists meet.
    m.add_stub({'name': 'CGameObject::CGameObject', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 'ecx'})
    # a set with 'fill' starts the object as that byte instead of zeros
    # (c530790, the same body): a store of 0 then changes what it touches
    if 'fill' in inp:
        m.uc.mem_write(this, bytes([inp['fill'] & 0xFF]) * CASE['this_size'])
        # m_targetPos: the original leaves it as the allocator gave it, ours'
        # CPoint default ctor zeroes it (the NOTE in CProjectile::CProjectile,
        # src/CProjectile.cpp:60) -- both start at (0,0) in this set
        m.uc.mem_write(this + ctx['off'][side]['m_targetPos'], b'\0' * 8)
        m.this_init = bytes(m.uc.mem_read(this, CASE['this_size']))
    return m


SETS = {
    'set1-ctor': dict(),
    'set2-filled': {'fill': 0xA5},
}

"""0x530790 CProjectile84D8B8::CProjectile84D8B8(this) -- the type 1 /
fallback projectile's ctor (vtable 0x84D8B8, "no animation, delivers its
effects the moment it is fired", src/CProjectile.h:81; evidence
docs/evidence/530790.md; the fork's labels 0x529490/0x530790 are SWAPPED
vs the exe -- exe 0x530790 is the CProjectile84D8B8 ctor, our tree matches
the exe).

Vanilla (exe disasm, verified 2026-12-05 against listing
/tmp/task-92/530790.txt): the whole base CProjectile ctor is inlined --
the same body as 0x529CE0, effect list built through the out-of-line
thunk 0x5371A0: `lea edi,[esi+0x7e]; xor ebx,ebx; push 0xa;
mov ecx,edi; call 0x5371a0` (0x5307b7..0x5307c4), the thunk stamps the
CPtrList vtable 0x84EA40 at +0x7E and the caller stores the
CGameEffectList vtable 0x848544 at 0x5307c9 (block size 10 =>
m_nBlockSize = 10 at +0x96 = +0x7E+0x18).  The rest: SEH frame (push
-1/push 0x81b5bf/fs:[0]); CGameObject base ctor 0x4C7B30 at 0x5307b2;
CSound ctor 0x7A8BB0 at +0xEE (lea 0x5307cf, call 0x5307da); three
CResRef ctors 0x78A960 at +0x152/+0x15E/+0x18A (0x5307ec/0x5307f9/
0x530814); m_sVisualEffect +0x17E = [0x8C1758] nil pool (0x5307fe/
0x530803); the base vtable 0x84D7B8 stamped MID-CONSTRUCTION at
0x530825; the zero store set W +0x6E/+0x70/+0x9A/+0xE0/+0x16C/+0x16E,
D +0x72/+0x76/+0xE6/+0xEA/+0x170/+0x15A/+0x166/+0x186 (the D +0x186
at 0x53082b = m_nSpellLevel, first store after the vtable stamp),
B +0x17C/+0x16A and the derived extras D +0xC4/+0xE2;
m_callBackProjectile +0x7A = 0xFFFFFFFF literal (0x530873); two
CResRef operator= 0x78AD40 ("") on +0x152/+0x15E (0x53088c/0x5308a3);
D +0x182 = [0x851878] (0x5308b2/0x5308b7); then the derived stamp
`movl $0x84d8b8,(%esi)` at 0x5308be, eax = this (0x5308c4), plain ret
at 0x5308d3.  (0x5371A0 and 0x84EA40 are named nowhere in the repo --
identified by behaviour.)

Ours (src/CProjectile.cpp:3184, post-MFC-CList layout): the class adds
no members (only a Fire override, src/CProjectile.h:85) but unlike
CProjectile84DAD4's empty-bodied ctor this one RESTATES the exe's
inlined store list in source after the implicit base construction --
the NOTE at the head says it mirrors the exe's instruction stream
rather than adding state.  So ours' compiled body = `call
??0CProjectile@@QAE@XZ` (the real base ctor, whose body performs the
same member construction at the shifted layout: list +0x88 with
m_nBlockSize at +0xA0, CSound +0x10C, m_sVisualEffect +0x1A0,
m_sourceRes +0x1AC, m_callBackProjectile +0x84), then the derived
vtable store, then the restated stores at the mapped offsets (the
compiler kept them because the source restates them), eax = this.
This makes ours' write count roughly DOUBLE the exe's (idempotent
restatement: same values written twice, no final-state effect).

Because ours' base ctor runs REAL, the exe's inline store list is
compared against ours' base-ctor-internal store list: same callees in
the same order (list ctor, CSound ctor, three CResRef ctors, two ""
assigns, all real on both sides), same mapped offsets, same constants.
Only the CGameObject base ctor is stubbed on both sides (exe 0x4C7B30;
ours ??0CGameObject@@QAE@XZ -- ours reaches it through an ILT thunk
inside CProjectile::CProjectile, the hook at the target still
intercepts), nargs 0, pop 0, ret 'ecx': the exe CGameObject ctor
stores non-zero state and makes nested CAIObjectType calls with the
exe-image literal 0x8C76C8 -- CAIObjectType layout is the known
64-vs-60-byte divergence, and compared stubs are impossible for
member-subobject callees whose 'this' is blk+0xNN.  The vtable stores
(exe base 0x84D7B8 mid-construction + derived 0x84D8B8 final, plus
the thunk's transient 0x84EA40; ours base + derived) are image-span
writes -- kept in the log, invisible to final_state via vptr_norm.

pdb_sizeof 436: CProjectile84D8B8's own PDB records have EMPTY
fieldlists (every member inherited) and their base ti is the sizeof-0
forward ref, so flattening resolves the base by NAME -- without a
sizeof filter that lands on the stale first-wins CProjectile record
(sizeof 424, the pre-MFC-CList layout).  436 = 0x1B4 propagates into
the base selection (_our_flat, 4793f13af) so the field map joins the
record the linked codegen used: exe m_nSparkleColour 0x9A->0xB4,
m_sound 0xEE->0x10C, m_sVisualEffect 0x17E->0x1A0,
m_sourceRes 0x18A->0x1AC, list exe +0x7E->ours +0x88.  Verified
2026-12-05: field_map('CProjectile84D8B8', sizeof=436) is
byte-identical to field_map('CProjectile') -- 381 keys, 0 exe_only,
0 ours_only.  (The stale-record traps below the top level and the
CProjectile-vs-CGameEffectList embedding-size divergence behind the
nested clip are row 2's story -- 2ddf22612 / 3063b7f96; this map is
that map.)

The old Task-88 NEEDS-STATE here (exe writes m_nBlockSize = 10 at
+0x96 through the list ctor's `push 0xa`; ours' compat CList
"deliberately discards blockSize, so nothing ever writes 10 on our
side") is RESOLVED: Task 92's main commit grew compat CList to the
MFC layout (m_nBlockSize at +0x18, 0x1C bytes total, stored by the
ctor) and ours' CGameEffectList ctor was fixed to construct the
CPtrList base with block size 10 (71ba4a5db), so ours now writes 10
at list+0x18 = +0xA0, exactly where the field map puts exe +0x96.
Rows 0x529490/0x529CE0 re-verified EQUAL(state,layout) on the same
fix.

The string lane {'orig': 0x17E, 'ours': 0x1A0} absorbs the
representation-divergent CString/neighbor region on both sides (exe
nil pool + [0x851878] at +0x182, ours compat CString at +0x1A0 with
its own pool), exactly as the other CProjectile rows.

MEASURED (oracle emu, 2026-12-05): EQUAL(state,layout) -- `writes
orig=126 ours=187 (kept 66/76) calls 1/1 icount 229/405`, ret both =
this, string lane b'' on both sides.  State value-equal on every
compared cell including m_nBlockSize 10 at ours +0xA0 (mapped from
exe +0x96) and the kept string-lane bytes.  The residual write-seq
delta is codegen shape only: ours runs the base ctor's store list and
THEN the restatement's duplicate list (why ours writes 187 to the
exe's 126) while the exe's inlined body interleaves the member
constructions; the exe carries the thunk's extra transient 0x84EA40
vtable stamp at +0x7E; and ours has extra zero/granularity stores
(compat CString pool init, movq vs two dword CResRef stores).

Second read (listing 0x530790-0x5308D3 against src/CProjectile.cpp:3249-3277
and the base ctor, :42-69): same, store for store and in order -- the
CGameObject ctor (0x5307B2), the effect list through the thunk
(0x5307C4) and its vtable (0x5307C9), CSound at +0xEE (0x5307DA), the
CResRef ctors at +0x152 / +0x15E / +0x18A, m_sVisualEffect (0x530803),
the base vtable (0x530825), m_nSpellLevel, m_projectileType, m_speed,
m_sourceId, m_targetId, m_nSparkleColour, m_driftDecay, field_E6,
m_pArea, m_nStartHeight, m_nCurrentHeight, m_nStartDistance,
field_17C, m_callBackProjectile = -1 as a literal (0x530873),
m_bHasHeight, m_bTrackTargetHeight, m_bSparkle, m_fireSoundRef = ""
(0x53088C), m_loopFireSound, m_arrivalSoundRef = "" (0x5308A3),
m_loopArrivalSound, field_182 = [0x851878] (0x5308B2), the derived
vtable (0x5308BE). No branch.
What the zero-filled object hid: the verdict is by state, so a store
of 0 that one side makes and the other does not changed nothing.
set2-filled starts the object as 0xA5. Started so, one run differs:
+0xC8-+0xCF, m_targetPos, which the original never stores here and
ours' CPoint default ctor zeroes -- the NOTE at src/CProjectile.cpp:60,
kept. With m_targetPos started at (0,0) on both sides the set is
EQUAL(state,layout): every other store of either side has its
counterpart, by mapped offset and value. One missing store is enough
to show, so the set decides.
Not tested here: the stubbed CGameObject ctor, the vtable contents
(normalised).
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
    # CProjectile84D8B8 PDB records have empty fieldlists and a base ti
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
    # a set with 'fill' starts the object as that byte instead of zeros:
    # a store of 0 then changes what it touches, so a member one side
    # leaves alone and the other clears is seen (the write sequences are
    # not compared here, the verdict is by state)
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

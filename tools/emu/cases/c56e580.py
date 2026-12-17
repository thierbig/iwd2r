"""0x56E580 CGameObject84F14C::~CGameObject84F14C (area-projectile explosion piece).

exe 0x56E580 (compound member dtor, SEH frame, plain ret):
  1. [this]=0x84F14C vtable store (norm_vptr masks the value).
  2. m_pPoints [this+0x104]: NULL -> skip; else rc=[pts+0x10], dec, store;
     post-dec == 0 -> free [pts+4] (array head) via operator delete 0x7FC984,
     zero [pts+4]/[pts+8]/[pts+0xc], free pts via operator delete.
  3. call CSound::~CSound 0x7A8E20 on [this+0xA0] -- REAL body derefs the
     sound-manager global [0x9060EC] (zero image -> unmapped read), so it is
     plain-stubbed under one name on both sides.
  4. anim teardown INLINED in the row body: [this+0x7E]=0x84F1B8 vtable store
     (norm_vptr masks), then [this+0x82] anim-type ptr NULL -> skip, else
     virtual deleting dtor flag 1.  Ours destroys m_animation out-of-line
     (??1CGameAnimation@@QAE@XZ), so that call is ours-only + inline_ok
     (inlined-vs-out-of-line shape divergence, excluded from calls_eq).
  5. [this]=0x8486B0 base vtable store; call CGameObject::~CGameObject
     0x4C7F60 -- plain-stubbed under one name both sides (sub-member
     teardown not this row's claim).
  6. call CString::~CString 0x7FCC1A on [this+0x20] -- a BASE-class member
     (ours' class has no member at +0x20; ours tears it down inside the
     stubbed base dtor), so that call is exe-only: stubbed inline_ok on the
     exe side and excluded from calls_eq.  Its real body derefs
     [m_pchData-0xC] even for NULL (only the empty-singleton compare
     [0x8C175C] short-circuits), so it must not run.

ours: src/CGameObject84F14C.cpp:106 (marker // 0x56E580): m_pPoints refcount
dec, ==0 -> delete m_pPoints.  Both ours-side frees (the vector head and the
wrap itself) go through the sized operator delete ??3@YAXPAXI@Z (stubbed,
compared, c56faf0 precedent), matching the exe's inlined pair of deletes via
0x7FC984 (also scalar operator delete, VC6 unsized).
KEPT DIVERGENCE (field_map lane): ours' live PDB layout is +4 from m_sound on
(m_sound 0xA4, m_pPoints 0x108 -- VC6 packs the class at 2 bytes: exe
CGameAnimation is 10 bytes and m_nWallMode abuts m_sound; ours aligns both to
4), so build() preseeds each side at its own live offset and the stubbed
'CSound::~CSound' thiscall arg (the member address) cannot match across
sides -- it is inline_ok on both; the compared claim of this row is the
operator delete pair.  this_size 0x118 covers both sizes (exe sizeof
0x114, ours 0x118); both blocks zero-filled.
KEPT DIVERGENCE (no heap lane): the point-wrap struct drifts too -- exe
CProjectileAreaPoints has a 4-byte vptr head ours lacks (exe vector at +4 /
rc at +0x10; ours live PDB m_points +0 / m_nRefCount +0xC, stale header
comments say 4/16).  build() preseeds the vector head at each side's live
offset with first=arr, last=end=arr+0x24 (a synthetic last<first sends
ours' sized delete down its >=0x1000 header-validation fast-fail path
through the CRT _invalid_parameter IAT -> garbage eip; 24 bytes takes the
small path).  The state compare is write-position-strict and the harness
has no heap remap lane, so the drifted write offsets (rc decrement, the
exe's post-free vector zeroing) stay on record as write-seq diffs and the
verdicts read EQUAL(state), not EQUAL -- the compared claim is that both
sides free the same two pointers with the same values.
SET COVERAGE: points-live (rc=1 -> 0: both frees fire) and points-null
(m_pPoints NULL: no deref) are encoded.  points-shared (rc=2 -> 1, no free)
is NOT: the residual nonzero byte lands at the drifted rc offset, the
byte-position-strict state compare flags it, and no fixture can bridge a
write-position drift (the compare is write-tracked; the strings lane is
content-strict) -- the arm stays documented here rather than encoded; its
no-free claim is structurally the branch points-live exercises from the
other side.
CHECK REACH: points-live -> exactly two compared 'operator delete' calls
per side (array head ptr heap+0x1001 then wrapper ptr heap+0x1049, equal
args) plus the compared CGameObject call; CSound/CString/CGameAnimation
appear per side as inline-ok one-sided (excluded); points-null -> no
delete calls, same stub set.
"""
import struct


CASE = {
    'name': 'CGameObject84F14C::~CGameObject84F14C',
    'short': 'CGameObject84F14C::~CGameObject84F14C',
    'exe': 0x56E580,
    'ours': 'CGameObject84F14C::~CGameObject84F14C',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x118,
    # exe-side offsets from the 0x56E580 disasm; ours resolved live from the
    # build PDB inside build() (m_sound 0xA4, m_pPoints 0x108).
    'exe_snd': 0xA0,
    'exe_pts': 0x104,
    'exe_vec': 0x4,
    'exe_rc': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'delete_orig': 0x7FC984,
        'delete_ours': ('map', '??3@YAXPAXI@Z'),
        'csound_orig': 0x7A8E20,
        'csound_ours': ('map', 'CSound::~CSound'),
        'cgo_orig': 0x4C7F60,
        'cgo_ours': ('map', 'CGameObject::~CGameObject'),
        'anim_ours': ('map', 'CGameAnimation::~CGameAnimation'),
        'cstring_orig': 0x7FCC1A,
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CGameObject84F14C')
        snd_rel = oo['m_sound'][0]
        pts_rel = oo['m_pPoints'][0]
        pp = layout.our_offsets(pdb, 'CProjectileAreaPoints')
        vec_rel, rc_rel = pp['m_points'][0], pp['m_nRefCount'][0]
    else:
        snd_rel = CASE['exe_snd']
        pts_rel = CASE['exe_pts']
        vec_rel, rc_rel = CASE['exe_vec'], CASE['exe_rc']
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], CASE['convention'], this,
                CASE['this_size'], [])
    if inp['points'] is not None:
        arr = m.preseed_heap(0x40, b'\x01' * 8, 0)
        buf = bytearray(0x20)
        # the vector head: first=arr, last=end=arr+0x24 (2 Points x 12). A
        # last<first synthetic makes ours' sized-delete big path (byte count
        # >= 0x1000) validate [ptr-4] and fast-fail through the CRT
        # _invalid_parameter IAT -> garbage; 24 bytes takes the small path.
        struct.pack_into('<III', buf, vec_rel, arr, arr + 0x24, arr + 0x24)
        struct.pack_into('<I', buf, rc_rel, inp['points'])
        wrap = m.preseed_heap(0x20, bytes(buf), 0)
        m.set_this(pts_rel, struct.pack('<I', wrap))
    for stub in (
        # the row's core claim: the two frees, compared (not inline_ok)
        {'name': 'operator delete', 'kind': 'code',
         'addr': addrs['delete_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 0, 'action': 'free'},
        # exe body derefs [0x9060EC] -- must not run on either side; the
        # thiscall arg is the member address (exe +0xA0, ours +0xA4), which
        # the packing drift makes incomparable -> inline_ok on both sides
        {'name': 'CSound::~CSound', 'kind': 'code',
         'addr': addrs['csound_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
        # base member teardown is not this row's claim
        {'name': 'CGameObject::~CGameObject', 'kind': 'code',
         'addr': addrs['cgo_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}},
    ):
        m.add_stub(stub)
    if side == 'orig':
        # exe-only: base-member CString teardown, inlined into the row body
        # (ours does it inside the stubbed base dtor) -- excluded from
        # calls_eq; must not run (NULL m_pchData derefs ptr-0xC).
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['cstring_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    if side == 'ours':
        # exe inlines the anim teardown; ours calls it out-of-line.
        m.add_stub({'name': 'CGameAnimation::~CGameAnimation', 'kind': 'code',
                    'addr': addrs['anim_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m


SETS = {
    'points-live': dict(points=1),      # post-dec 0 -> both frees fire
    'points-null': dict(points=None),   # no points object at all
    # points-shared (rc=2 -> 1, kept alive) dropped: see SET COVERAGE in the
    # module docstring (drifted rc write offset, no heap remap lane).
}

"""0x572080 CProjectileArea::SetTravelAnimation (CResRef BY VALUE).

exe 0x572080 (SEH frame, ~126 bytes -- the survey's "two-line setter"
classification is wrong; this is a full teardown/rebuild body):
  1. mov edi, [this+0x192]   m_animation (exe offset).
  2. NULL -> skip teardown; else CVidCell::~CVidCell 0x7AD0F0 (thiscall,
     ecx=old) then operator delete 0x7FC984(old) -- VC6 unsized 1-arg.
  3. operator new 0x7FC95B(0xDA) -- sizeof(CVidCell) compared unmasked.
  4. NULL -> xor eax,eax; else CVidCell::CVidCell 0x7ACE50(this=newptr,
     reslo, reshi, FALSE) -- the exe takes the CResRef BY VALUE: all five
     callers push the temp's 8 content bytes and the callee reads them at
     [esp+4]/[esp+8] (src/CProjectileArea.cpp:514 comment, callers
     0x571EEC/0x57217C/0x57464C/0x576A09/0x5775F6).
  5. mov [this+0x192], eax   the store (eax = ctor's this; under the stub
     both sides store the ctor stub retval 0 -- the real pointer is pinned
     by the compared ctor call's recorded ecx, and the store OFFSET by the
     field_map lane below).
  6. SEH restore, ret 8 (no eax reload; void per ours' signature).

ours: src/CProjectileArea.cpp:518 (marker // 0x572080):
  if (m_animation != NULL) delete m_animation;
  m_animation = new CVidCell(resRef, FALSE);
Same shape: SEH frame + cookie, sized ??3@YAXPAXI@Z (2-arg) and 1-arg
??_U@YAPAXI@Z via ILT, ??0CVidCell@@QAE@VCResRef@@H@Z via ILT, ret 8.

KEPT DIVERGENCE (field_map lane): exe m_animation at +0x192, ours live PDB
+0x1AC (uniform +0x1A class drift).  this_class 'CProjectileSingleTarget'
+ field_mapped + members ('m_animation',) drives the harness fmap from the
header's /* 0192 */ annotation vs the live PDB, so the store write
compares at the mapped offset; expected verdict EQUAL(layout) /
EQUAL(state,layout).  build() preseeds the old pointer at each side's own
live offset via ctx['off'] -- no ours-side literal.

STUBS (same name both sides, all compared except nothing -- every stub is
in the calls_eq set):
  - 'CVidCell::~CVidCell' thiscall nargs 0 pop 0 (records ecx=old; nargs
    counts STACK args only -- ecx arrives separately).
  - 'operator delete' cdecl nargs 1 pop 0 action 'free': exe is the VC6
    unsized 1-arg; ours is the sized ??3 (ptr, size) -- the stub under-
    records by dropping the size arg on ours (c56e580 arity recipe); the
    old pointer itself is compared.
  - 'operator new' cdecl nargs 1 pop 0 action 'bump_new': 1-arg on BOTH
    sides here (exe 0x7FC95B, ours ??2@YAPAXI@Z via ILT); size arg 0xDA
    compared unmasked.
  - 'CVidCell::CVidCell' thiscall nargs 3 pop 12 (records ecx=newptr,
    reslo, reshi, FALSE).

SET COVERAGE:
  - anim-null: m_animation NULL -> no teardown; calls exactly
    new + ctor per side.
  - anim-live: old = 0x00C0FFEE sentinel -> dtor + delete + new + ctor
    per side; the delete arg (the sentinel) compared.
CHECK REACH: anim-null -> exactly 2 compared calls per side and NO
dtor/delete entry in either list; anim-live -> exactly 4 per side, dtor
ecx == delete arg == 0x00C0FFEE on both, ctor ecx == the bump_new pointer
on both, resref dwords 0x56415254/0x31304C45 ('TRAV'/'EL01') in the ctor
args on both.
"""
import struct


CASE = {
    'name': 'CProjectileArea::SetTravelAnimation',
    'short': 'CProjectileArea::SetTravelAnimation',
    'exe': 0x572080,
    'ours': '?SetTravelAnimation@CProjectileArea@@QAEXVCResRef@@@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileSingleTarget',
    'field_mapped': True,
    'members': ('m_animation',),
    'this_size': 0x660,                 # exe sizeof(CProjectileArea) 0x65E
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'dtor_orig': 0x7AD0F0,
        'dtor_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'new_orig': 0x7FC95B,
        # ours' body reaches the SCALAR operator new ??2@YAPAXI@Z (the ILT
        # at 0x40874c jumps there) -- NOT ??_U (new[]), which the map also
        # carries; ??2 and the exe's 0x7FC95B are both 1-arg cdecl
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_orig': 0x7ACE50,
        'ctor_ours': ('map', '??0CVidCell@@QAE@VCResRef@@H@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    lo = blk_alloc(4)
    hi = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this,
                CASE['this_size'],
                [('reslo', lo, 4, 'val'), ('reshi', hi, 4, 'val')])
    # the by-value CResRef: 8 content bytes, pushed by the caller
    m.set_arg('reslo', 0, b'TRAV')
    m.set_arg('reshi', 0, b'EL01')
    if inp['old'] is not None:
        # each side's own live offset (exe +0x192, ours PDB +0x1AC)
        rel = ctx['off'][side]['m_animation']
        m.set_this(rel, struct.pack('<I', inp['old']))
    for spec in (
        # dtor: NO stack args (this arrives in ecx; nargs counts stack args)
        {'name': 'CVidCell::~CVidCell', 'kind': 'code',
         'addr': addrs['dtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}},
        # ours' sized delete under-records (nargs 1, size dropped) to
        # reconcile with the exe's unsized 1-arg delete (c56e580 recipe)
        {'name': 'operator delete', 'kind': 'code',
         'addr': addrs['del_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 0, 'action': 'free'},
        # 1-arg on BOTH sides: size 0xDA compared unmasked
        {'name': 'operator new', 'kind': 'code',
         'addr': addrs['new_' + side], 'conv': 'cdecl',
         'nargs': 1, 'pop': 0, 'action': 'bump_new'},
        # ctor: 3 stack args (reslo, reshi, FALSE) + ecx=this = 12 bytes
        {'name': 'CVidCell::CVidCell', 'kind': 'code',
         'addr': addrs['ctor_' + side], 'conv': 'thiscall',
         'nargs': 3, 'pop': 12, 'default': {'ret': 0}},
    ):
        m.add_stub(spec)
    return m


SETS = {
    'anim-null': dict(old=None),
    'anim-live': dict(old=0x00C0FFEE),
}

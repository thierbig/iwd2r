"""Case 0x7A3FD0 -- CNetwork::CNetwork (planted-this ctor over CString/list members).

Both bodies (exe 0x7A3FD0..0x7A4432 listing; ours src/CNetwork.cpp CNetwork::CNetwork,
compiled 0x6AD3A0..~0x6AD800 via ILT+map):

- Exe: SEH prolog (fs:[0] + EH state bytes -- stack/tib lane, dropped), esi=ecx,
  four early byte stores (+0x9D=0, +0x9E=0, +0x116=0 @0x7a4137, +0x796=0), two
  InitializeCriticalSection IAT calls (recv esi+0xF52 / esi+0xF6A), field_0 two
  zero dwords (0x7a415c/0x7a415e), GUID_NULL 4 dwords -> +0x8, bools/bank +0x18..+0x20
  (+0x1C=-1), GUID_NULL -> +0x4C, +0x20 -> 1 (m_nTotalServiceProviders++), five NULL
  ptrs +0x24, +0x9C/+0x9F/+0xA0=0, +0xA2=-1, +0xA6=0, direct [0x8c1758] empty-CString
  global -> +0xFA/+0xFE (0x7a4029/0x7a4037), operator=(LPCSTR) @0x7fcd57 pushed the
  0x8c5cf8 empty literal 75x total (+0xFA +0xFE, 64x session loop @0x7a425b, +0x67C
  +0x682, +0x6FE, 6x player loop @0x7a4399), field_10A dwords +0x10A=0 (0x7a423c)
  +0x10E=0 (0x7a4236) +0x112=4 (0x7a422c) before the session loop, +0x121=0
  +0x122=-1 +0x126=0, GUID_NULL -> +0x66A, +0x67A/+0x680=0, +0x686=1, +0x6D8/+0x6DC
  +0x6E0/+0x6E1=0, +0x6E2=6, +0x6E6/+0x6EA/+0x6EB=0, player loop ([this+0x74E+i]=0,
  operator=, [this+0x772+i]=0, byte +0x76C+i=0, byte +0x766+i=0, push i; call
  CNetworkWindow::Initialize 0x7a2770 recv +0x79A+i*0x88; system window push -1 recv
  +0xACA), +0x78E=-1 +0x78A=-1 +0x732=0 after the loop, CRC32 table 256 dwords
  +0xB52 (shr/xor 0xEDB88320, REAL on both sides), rep stosd field_71A[6]
  (one 24-byte write vs ours' 6x4 -- seq-granularity only, EQUAL(state) fallback),
  +0x118=0 dword (0x7a441c), mov eax,esi / ret (returns this).
- Ours: same member set.  The compiler builds the 6 element arrays with
  __ehvec_ctor (??_L, __stdcall 5 stack args dst/cb/n/ctor/dtor, callee pops 20)
  where the exe uses ConstructElements 0x7e79d2 -- SAME shape: every exe call
  site (0x7a4004/0x7a4024/0x7a405f/0x7a40c4/0x7a40e3/0x7a4110) pushes five stack
  args with dst as a plain push (ECX stale), no caller-side esp fixup => stdcall
  pop 20.  Different helper functions (MFC ConstructElements vs CRT __ehvec_ctor),
  so the pair rides the inline-ok lane like c42aba0's CString ops.
  Ours calls its compat InitializeCriticalSection wrapper (cdecl) where the exe
  goes through the IAT (stdcall) -- same inline-ok lane.  Ours calls CString()
  9x for the direct CString members where the exe stores [0x8c1758] inline --
  ours-only, inline-ok.  All scalar stores + GUID copies + CRC32 loop run REAL
  on both sides and are compared.

Finding fixed in ours before this case (exe listing 0x7a4137/0x7a415c/0x7a415e/
0x7a422c/0x7a4236/0x7a423c/0x7a441c): ours' ctor was missing six exe stores --
field_0 two zero dwords, +0x116=0 byte, +0x10A=0/+0x10E=0/+0x112=4 dwords, +0x118=0
dword.  The +0x112=4 store is non-zero (a real final-state DIFF, not just
uninitialized-memory cosmetics).  The stale header comments ("silent in the exe
ctor", "no known exe accesses") were corrected; +0x117 and +0x11C..+0x120 stay
untouched by both bodies.

Stub contract (same NAME per side so streams compare; ABI-mismatched and
one-sided pairs are inline_ok bookkeeping, c42aba0/c4eda50 precedent):
- CString_op_assign RECORDED both sides: exe 0x7FCD57 / ours ??4CString@@QAEAAV0@PBD@Z,
  thiscall 1 stack arg (the 0x8c5cf8 literal vs ours' literal -- image-valued,
  masked 0), receiver ECX compared: 75 dynamic calls per side pinning WHICH
  members are assigned in WHAT ORDER.  No-write: the assigned value is the
  per-image empty-string singleton, zapped by vptr_norm on both sides.
- WindowInit RECORDED both sides: exe 0x7A2770 / ours ?Initialize@CNetworkWindow@@QAEXH@Z,
  thiscall, slot arg compared (0..5 then -1), receiver compared (+0x79A+i*0x88,
  +0xACA), 7 dynamic calls each.  No-write: windows keep the plant on both
  sides, so timeout/queue fields stay symmetric (running both real would drag
  SetPlayerTimeout/SetNoMessageTimeout subtrees into the budget for zero extra
  observability).
- WindowCtor RECORDED both sides: exe 0x7A1E50 / ours ??0CNetworkWindow@@QAE@XZ,
  thiscall 0 args, receiver +0xACA compared.  No-write.
- InitCritSec inline_ok BOTH sides (stdcall IAT vs cdecl compat wrapper): no-write,
  so the two CRITICAL_SECTION regions keep the plant on both sides (contents are
  OS-defined, not engine semantics).
- ConstructElements/ehvec_ctor inline_ok BOTH sides (both __stdcall 5-arg pop-20,
  different helpers): no-write, ctor/dtor fn-ptr args masked 0; (dst, cb=4,
  n=5/0x14/0x40/6/6 and +0x79A cb=0x88 n=6) recorded per side in the inline-ok
  lane -- ours sizeof(CNetworkWindow)==0x88 shows up in ours' record.
- ours-only CString_ctor inline_ok: 9 receivers (the direct-CString members incl.
  +0x792) recorded; the exe's inline [0x8c1758] stores are image-valued and zap
  to 0 under vptr_norm, ours' stubbed members keep the zero plant -- symmetric.

Plants: the whole 0xF82-byte object comes from the zero-fill blk.  The 'poison'
set fills 0xFF over field_0 [0x0..0x8), field_10A [0x10A..0x120) and the two
CRITICAL_SECTIONs [0xF52..0xF82) -- exactly the regions the real stores / no-write
stubs decide, so the six-store fix is load-bearing (without +0x112=4 the exe ends
that dword at 4 vs ours 0xFF/0).  Full-object poison would be asymmetric: the
stubbed array/CString lanes keep the plant on both sides, so poison outside the
three regions would just restate the plant.

Expected verdict: EQUAL per set; ret = this both sides ('ptr'); call streams
CString_op_assign 75/75, WindowInit 7/7, WindowCtor 1/1; write-seq may diff on
store-order/granularity (player-loop field_772 vs name order, rep stosd vs
4-byte loop) with equal final state -- EQUAL(state).
"""

import struct

# exe listing literals (0x7A3FD0 + callee listings; see docstring citations)
EXE_ASSIGN = 0x7FCD57    # CString::operator=(LPCSTR)
EXE_CONSTRUCT = 0x7E79D2  # ConstructElements<CString/CNetworkWindow> (thiscall, pop 16)
EXE_WCTOR = 0x7A1E50     # CNetworkWindow::CNetworkWindow
EXE_WINIT = 0x7A2770     # CNetworkWindow::Initialize(INT)
EXE_CRIT_IAT = 0x8472D4  # IAT slot, __imp__InitializeCriticalSection@4

THIS_SIZE = 0xF82        # sizeof(CNetwork), exe == ours (CNetwork.h map)

# regions the 'poison' set fills with 0xFF
POISON_REGIONS = (
    (0x000, 0x008),   # field_0 -- exe zeroes two dwords (0x7a415c/0x7a415e)
    (0x10A, 0x120),   # field_10A -- exe writes 5 of these 22 bytes (+0x112=4!)
    (0xF52, 0xF82),   # field_F52/field_F6A CRITICAL_SECTIONs -- no-write stubs
)


CASE = {
    'name': 'CNetwork::CNetwork',
    'short': 'network ctor: member stores + GUID/CRC32 real, arrays/crits stubbed',
    'exe': 0x7A3FD0,
    'ours': ('map', '??0CNetwork@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'assn': EXE_ASSIGN,
        'assn_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'winit': EXE_WINIT,
        'winit_ours': ('map', '?Initialize@CNetworkWindow@@QAEXH@Z'),
        'wctor': EXE_WCTOR,
        'wctor_ours': ('map', '??0CNetworkWindow@@QAE@XZ'),
        'critiat': EXE_CRIT_IAT,
        'critours_ours': ('map', '?InitializeCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'celem': EXE_CONSTRUCT,
        'celem_ours': ('map', '??_L@YGXPAXIIP6EX0@Z1@Z'),
        'sctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO  # per-side bump reset (c4a4fc0 idiom)
    this = blk_alloc(THIS_SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])

    if inp.get('poison'):
        for off, end in POISON_REGIONS:
            m.uc.mem_write(this + off, b'\xff' * (end - off))

    # RECORDED both sides: the 75x member-assign stream (receivers compared).
    # MSVC __thiscall callees clean their own stack args (exe listing: the
    # player loop reads [esp+0x10] with a push outstanding), so pop 4.
    # arg_masks index 0 is the RECEIVER: [None, 0] compares ECX, zeroes the
    # per-image string-literal pointer.
    m.add_stub({'name': 'CString_op_assign', 'kind': 'code',
                'addr': a('assn'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'default': {'ret': 0}})
    # RECORDED both sides: 7 window inits, slot + receiver compared.
    m.add_stub({'name': 'WindowInit', 'kind': 'code',
                'addr': a('winit'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    # RECORDED both sides: system window ctor, receiver compared.
    m.add_stub({'name': 'WindowCtor', 'kind': 'code',
                'addr': a('wctor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})
    # inline-ok both sides: exe stdcall IAT vs ours cdecl compat wrapper.
    if side == 'orig':
        m.add_stub({'name': 'InitCritSec', 'kind': 'iat',
                    'addr': a('critiat'), 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 0}, 'inline_ok': True})
        # ConstructElements is __stdcall with FIVE stack args (dst, cb, n,
        # ctor, dtor): every exe call site pushes dst as a plain stack arg
        # (0x7a4004/24/5f/c4/e3/110), ECX holds only stale values, and there
        # is no caller-side esp fixup -- callee pops 20.
        m.add_stub({'name': 'ConstructElements', 'kind': 'code',
                    'addr': a('celem'), 'conv': 'stdcall', 'nargs': 5,
                    'pop': 20, 'arg_masks': [None, None, None, 1, 1],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        m.add_stub({'name': 'InitCritSec', 'kind': 'code',
                    'addr': a('critours'), 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'default': {'ret': 0}, 'inline_ok': True})
        # ??_L@YGX...: YG = __stdcall -- callee pops its 5 args (20).
        m.add_stub({'name': 'ehvec_ctor', 'kind': 'code',
                    'addr': a('celem'), 'conv': 'stdcall', 'nargs': 5,
                    'pop': 20, 'arg_masks': [None, None, None, 1, 1],
                    'default': {'ret': 0}, 'inline_ok': True})
        # ours-only: 9 direct CString members (exe stores [0x8c1758] inline).
        m.add_stub({'name': 'CString_ctor', 'kind': 'code',
                    'addr': a('sctor'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'inline_ok': True})
    return m


SETS = {
    # plain ctor over the zeroed blk -- the StartEngine ownership shape
    'zero': dict(),
    # field_0 / field_10A / both critical sections poisoned 0xFF: the six
    # exe stores (incl. +0x112=4) must land, the crit/array stubs must not.
    'poison': dict(poison=True),
}

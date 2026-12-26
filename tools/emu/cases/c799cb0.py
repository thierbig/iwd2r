"""0x799CB0 CVidMode::CVidMode.

Differential checks for the video-mode constructor:
  * two CCriticalSection members constructed at +0x28 and +0x4a, in order
  * a CTypedPtrList (exe CPtrList ctor 0x7FB239, bucket count 0xa) at +0x6a:
    list links +0x6e..+0x7e zeroed, +0x82 = 0xa
  * the scalar zero-fill sweep (+0x18..+0x24, +0x98, +0xc2..+0xca, +0xd2,
    +0xd4, +0xdc, +0xe0, +0x9c, +0xe4..+0xf0, +4, +8, +0xc, +0x14, +0x48),
    the constants (+0xa4 = 0xffffff, +0x10 = 1, +0xd8 = 1),
    +0x90 = GetTickCount(), and +0x49 = the NUM_FADE_FRAMES global (20 in
    both images' files)
  * the image-global side effect CVidMode::bInitialized = 1 (image lane:
    exe 0x8FB968, ours' static via the PDB), compared by image_watch --
    final_state replays this/arg/heap only, so image writes never enter
    the generic lanes.

Deviations, all documented ours-side adaptations rather than behaviour:
  * CCriticalSection member ctor stubbed BOTH sides under one name
    (exe 0x7E6C5E is trivial -- zero +vtable; ours' 0x497B20 (via ILT
    thunks 0x4142BD) allocates a 0x30-byte software critical-section
    handle and stores the pointer at member+4 -- ours' platform
    adaptation for kernel CS objects).  The stub keeps the two calls
    themselves in the compared stream (same-name, this = vm+0x28 /
    vm+0x4a on both sides) while hiding the representation difference.
    Records carry this only: the exe's single stack arg (ebx = 0 at
    both call sites) has no ours counterpart, so the exe stub records
    nargs 0 but still pops 4 like the real callee.
  * exe's caller-side InitializeCriticalSection (IAT 0x8472D4, loaded
    into ebp and called twice) is stubbed orig-side only with
    inline_ok: ours has no OS call at all (software CS).  inline_ok
    removes it from the call-stream comparison and discloses it.
  * exe's CPtrList ctor 0x7FB239 runs REAL (trivial, this-lane only);
    ours inlines the same stores.  Unstubbed => no call record either
    side; the five zero links + bucket count 0xa are state-pinned.
  * GetTickCount stubbed both sides to a per-set constant (exe IAT
    0x847300 stdcall; ours' cdecl wrapper ?GetTickCount@@YAIXZ at its
    map body, reached through ILT thunk 0x41208F) => +0x90 pinned.

vptr_norm zeroes each side's own-image vtable stores (exe writes five:
this, both CCritSect members, the list, in the caller; ours writes them
inside the stubbed-away member ctors / inline list init), so the final
state matches.  vptr_keep_members exempts rgbGlobalTint (+0xa4): the
constant 0xffffff stored there would otherwise be zapped on ours only,
because ours' PE image span covers 0xffffff (the bInitialized static
sits at 0x102fc68) while the exe's does not -- a harness artifact, not
a behaviour difference (both sides store the same constant: exe
0x799DBB, ours' compiled ctor before its +4/+0xa8 sweep).
The store ORDER still differs (ours is vtable-first;
ours stores WORD at +0x8e/+0xa8 where the exe uses two BYTE stores), so
the expected verdict is EQUAL(state) -- same final state, same calls,
same return value, sequence not compared.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVidMode::CVidMode',
    'short': 'ctor: crit-sec members, CTypedPtrList(0xa), zero sweep, '
             'GetTickCount, NUM_FADE_FRAMES, bInitialized=1',
    'exe': 0x799CB0,
    'ours': 'CVidMode::CVidMode',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xF4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    # rgbGlobalTint (+0xa4 both sides) holds the CONSTANT 0xffffff, not a
    # vtable pointer -- but ours' PE image span reaches ~0x1030000 (the
    # bInitialized static lives at 0x102fc68), so vptr_norm's own-image
    # zap would eat ours' 0xffffff store (exe 0x799DBB; ours'
    # RelWithDebInfo ctor stores the same constant at +0xa4 before its
    # +4/+0xa8 sweep).  Exempt that member span on both sides so it
    # compares by value; offsets come from the live layouts.
    'vptr_keep_members': ['rgbGlobalTint'],
    'image': [
        {'name': 'bInitialized', 'orig': 0x8FB968,
         'ours': ('map', '?bInitialized@CVidMode@@2HA'), 'size': 4},
    ],
    'extra': {
        'ccsec_orig': 0x7E6C5E,    # exe CCriticalSection::CCriticalSection
        'initcs_orig': 0x8472D4,   # exe IAT InitializeCriticalSection slot
        'gtc_orig': 0x847300,      # exe IAT GetTickCount slot
        'cplist_orig': 0x7FB239,   # exe CPtrList ctor (runs real; unused)
        'ccsec_ours': ('map', '??0CCriticalSection@@QAE@XZ'),
        'gtc_ours': ('map', '?GetTickCount@@YAIXZ'),
    },
    'returns': 'ptr',
}

# fixture keys: gtc (the pinned GetTickCount value; the ctor has no
# branches, so this is the only varying input).
SETS = {
    's1_fresh':    dict(gtc=0x12345678),
    's2_gtc_low':  dict(gtc=0x1),
    's3_gtc_high': dict(gtc=0xFEDCBA98),
    's4_gtc_wrap': dict(gtc=0x9E),
    's5_repeat':   dict(gtc=0x12345678),
    's6_gtc_mid':  dict(gtc=0x7FFFFFFF),
}

JUNK = {}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # fresh zeroed this block (sizeof(CVidMode) = 0xF4 on both sides;
    # our_end guards against ours' layout growing past the exe's).
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, size, [])

    # CCriticalSection ctor: stubbed both sides, one name, this tokens
    # compared (vm+0x28 / vm+0x4a).  The exe passes one stack arg (ebx,
    # 0 at both call sites) and pops it (ret 4); ours takes none -- so
    # records carry [this] only (nargs 0) while the exe stub still pops
    # the arg to keep esp discipline identical.
    m.add_stub({'name': 'CCriticalSection::ctor', 'kind': 'code',
                'addr': addrs['ccsec_' + side], 'conv': 'thiscall',
                'nargs': 0,
                'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 0}})
    if side == 'orig':
        # exe-only OS call, inline_ok (ours = software CS, no OS call).
        m.add_stub({'name': 'InitializeCriticalSection', 'kind': 'iat',
                    'addr': addrs['initcs_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
    # GetTickCount: same name + same pinned ret both sides => +0x90 equal.
    m.add_stub({'name': 'GetTickCount', 'kind': 'iat' if side == 'orig'
                else 'code', 'addr': addrs['gtc_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['gtc']}})
    return m

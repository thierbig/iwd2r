"""0x54D360 CSwitchCDStatus::~CSwitchCDStatus.

Evidence docs/evidence/54D360.md; listing /tmp/task-89-t3b11/x54D360.txt
(end 0x54D460; ours src/CSwitchCDStatus.cpp:42, dtor body 0x7E3700 per
the build map).  Guard arm on field_4 (`test eax,eax` both sides; nonzero writes
field_4 = 0).  Layouts are IDENTICAL per binary through the tail:
releases [this+0x37C]/[+0x4E4]/[+0x59C]/[+0xA9C], member dtors at
0x9F4/0x4F4 (CVidFont), 0x440/0x38C/0x2D8 (CVidMosaic), array dtor over
this+8, 4 x 0xB4 (CVidMosaic[4] field_8), CCriticalSection field_EF8.

The four resource releases call per-overload targets in the exe --
CResMosaic::Release 0x7805A0 twice, CResCell::Release 0x77F820 twice,
both UNCONDITIONAL (`mov ecx,[off]; call`) -- while ours folds all four
into shared CRes::Release (?Release@CRes@@QAEHXZ, 0x6E7B70) behind
test/je null guards (our CResHelper::Release inline).  Stubbed under
ONE name 'CRes::Release' (bodies never run; with non-NULL receivers the
ECX sequences match exactly, order included).

Tail (both sides, all inline_ok/compiler traffic, none of it compared):
the exe decrements a real CRITICAL_SECTION at field_EF8 -- vtable store
0x848218 @0x54d3cf (zapped by vptr_norm), IAT call DeleteCriticalSection
[0x8472D0] (stubbed inline_ok), then FUN_7e6c89 runs for real: it
stores vtable 0x85FC44 @+0xEF8 (zapped) and skips its CloseHandle
[0x847320] branch because +0xEFC seeds 0 (`and [reg+4],0` keeps 0).
Ours' CCriticalSection (32-byte member since the layout change) is NOT
trivial any more: its dtor stores its own vtable @+0xEF8 (zapped by
vptr_norm like the exe's) then calls operator delete([+0xEFC], 0x30)
-> CRT free via the api-ms-win-crt-heap IAT -- the emu maps the PE raw
with imports unbound, so the slot ('import', 'free') is stubbed as an
inline_ok 'iat' stub (with the 0 seed free(0) is a no-op, symmetric to
the exe's inline_ok DeleteCriticalSection); ours never writes +0xEFC.
Both sides seed the tail 0/0 and the write log still compares the
final this-state, so no difference hides in either stub.  Member/array dtors are stubbed but their
RECEIVER ECX values are compared (blk+0x9f4 ... blk+0x2d8 -- order and
offsets on both sides); the eh vector destructor iterator
(??_M@YGXPAXIIP6EX0@Z@Z, cdecl) is stubbed with arg_masks
[None,None,None,0] -- ptr/0xB4/4 compared, the per-side dtor function
pointer arg masked (exe 0x7B0B20 vs ours' 0x407572 thunk, same
semantic function).

Not driven (documented divergence, do not copy): NULL receivers with
field_4 != 0 -- the exe calls Release(ECX=0) four times unconditionally
(the real CResMosaic::Release body would deref NULL), ours null-guards
to zero calls.  Unreachable under the live invariant (field_4 != 0
implies every resource is loaded); ours is strictly safer.

MEASURED (oracle emu, 2026-12-03): see docs/evidence/54D360.md.
"""

import struct

CASE = {
    'name': 'CSwitchCDStatus::~CSwitchCDStatus',
    'short': 'SwitchCDStatus::dtor',
    'exe': 0x54D360,
    'ours': 'CSwitchCDStatus::~CSwitchCDStatus',
    'convention': 'thiscall',
    'this_class': 'CSwitchCDStatus',
    'this_size': 0xF18,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'relmosaic_orig': 0x7805A0,   # CResMosaic::Release
        'relcell_orig': 0x77F820,     # CResCell::Release
        'rel_ours': ('map', '?Release@CRes@@QAEHXZ'),
        'font_orig': 0x792D10,        # CVidFont::~CVidFont
        'font_ours': ('map', '??1CVidFont@@QAE@XZ'),
        'mos_orig': 0x7B0B20,         # CVidMosaic::~CVidMosaic
        'mos_ours': ('map', '??1CVidMosaic@@QAE@XZ'),
        'arrd_orig': 0x7E78DE,        # eh vector destructor iterator
        'arrd_ours': ('map', '??_M@YGXPAXIIP6EX0@Z@Z'),
        # ours' CCriticalSection dtor frees its CRITICAL_SECTION blob:
        # api-ms-win-crt-heap-l1-1-0.dll!free is the only 'free' import
        # of the build (slot resolved live; c505c00 memcpy precedent)
        'free_ours': ('import', 'free'),
    },
    'returns': 'void',
}

_RECV = (0x37C, 0x4E4, 0x59C, 0xA9C)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same addresses on both sides
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.uc.mem_write(this + 4, struct.pack('<I', inp.get('flag4', 0)))
    recv = inp.get('recv', (0, 0, 0, 0))
    for off, val in zip(_RECV, recv):
        m.uc.mem_write(this + off, struct.pack('<I', val))
    # CCriticalSection tail seeded 0/0: exe's FUN_7e6c89 then keeps
    # +0xEFC at 0 (CloseHandle branch dead); ours' dtor frees [+0xEFC]
    # (free(0) no-op) and only stores its vtable at +0xEF8, which
    # vptr_norm zaps on both sides.
    m.uc.mem_write(this + 0xEF8, struct.pack('<II', 0, 0))

    # one name for all four releases: exe's two overloads + ours' shared
    # CRes::Release body, none of which runs (ECX receivers compared)
    for key in ('relmosaic_orig', 'relcell_orig'):
        if side == 'orig':
            m.add_stub({'name': 'CRes::Release', 'kind': 'code',
                        'addr': addrs[key], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'ret': 1})
    if side == 'ours':
        m.add_stub({'name': 'CRes::Release', 'kind': 'code',
                    'addr': addrs['rel_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'ret': 1})
        # CCriticalSection dtor tail: operator delete(ptr,0x30) -> free;
        # the caller pops its own cdecl arg (pop ecx @0xb9af3e), so the
        # stub pops nothing.  inline_ok like the exe's Delete/Close
        # tail stubs above -- nothing compared, nothing hidden (0 seed).
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True})
    m.add_stub({'name': 'CVidFont::~CVidFont', 'kind': 'code',
                'addr': addrs['font_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CVidMosaic::~CVidMosaic', 'kind': 'code',
                'addr': addrs['mos_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'eh vector destructor iterator', 'kind': 'code',
                'addr': addrs['arrd_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, None, 0]})
    if side == 'orig':
        # exe tail: KERNEL32 IAT slots (never driven with +0xEFC = 0)
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': 0x8472D0, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'ret': 1, 'inline_ok': True})
        m.add_stub({'name': 'CloseHandle', 'kind': 'iat',
                    'addr': 0x847320, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'ret': 1, 'inline_ok': True})
    return m


SETS = {
    # field_4 = 0: release body skipped both sides, member/array dtors run
    'flag-zero': dict(flag4=0, recv=(0, 0, 0, 0)),
    # nonzero flag, four distinct receivers -> 4 compared Release ECXs
    'flag-one-distinct': dict(flag4=1, recv=(0x1111, 0x2222, 0x3333, 0x4444)),
    # smallest nonzero receivers (per-call ECX edge)
    'flag-one-low': dict(flag4=1, recv=(1, 2, 3, 4)),
    # duplicate receivers across the four calls
    'flag-one-same': dict(flag4=1, recv=(0x1234, 0x1234, 0x1234, 0x1234)),
    # test eax,eax boundary: high positive
    'flag-max': dict(flag4=0x7FFFFFFF,
                     recv=(0x5555, 0x6666, 0x7777, 0x8888)),
    # negative (sign bit set) still enters the nonzero arm
    'flag-minus-one': dict(flag4=0xFFFFFFFF,
                           recv=(0x9999, 0xAAAA, 0xBBBB, 0xCCCC)),
}

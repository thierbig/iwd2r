"""Case 0x78EBA0: CChitin::RegisterThread (exe) vs the port.

exe 0x78EBA0 / ours ?RegisterThread@CChitin@@QAEXXZ.  void thiscall:
guard cmp word [esi+0x1A26],0xA ja(e) -> UtilAssert(0x29e/0x55e, ...)
noreturn; else id := GetCurrentThreadId() stored at [esi+idx*4+0x19D6]
(m_dwThreadIds), then DuplicateHandle(GetCurrentProcess(),
GetCurrentThread(), GetCurrentProcess(), &m_hThreadHandles[idx], 0,
TRUE, DUPLICATE_SAME_ACCESS) (7 stack pushes, same order both sides),
test eax, je skip, inc word [esi+0x1A26] (m_nThreads), ret.

Seams:
1.  The exe's API calls are indirect through IAT slots in .rdata whose
    file-image contents are DRM-masked (SafeDisc rewrote them to point
    into exe .text: 0x4a35e0/0x4a36c0/0x4a3404/0x4a36ae) -- hooked by
    SLOT with kind 'iat' (magic poked into the slot), names from the
    exe import table: 0x847288 KERNEL32!GetCurrentThreadId,
    0x8470f8 GetCurrentProcess, 0x8472f4 GetCurrentThread,
    0x8470f4 DuplicateHandle.
2.  ours calls the iwd2r_platform:threads.obj cdecl wrappers
    (?GetCurrentThreadId@@YAIXZ etc.; the DuplicateHandle call site
    0x40736f is followed by add esp,0x1C -- caller-clean) hooked kind
    'code' via the map.  Same stub names both sides => compared call
    pairs; per-side kind/pop (exe stdcall callee-pops 0x1C, ours cdecl
    pops 0).
3.  DuplicateHandle's out-param write is materialized with rets_writes
    (slot 3 = lpTargetHandle): the duplicated handle value lands in
    m_hThreadHandles[idx] on both sides and in the compared write
    stream.  The dup-fail set scripts ret 0 with no write; both bodies
    then skip the m_nThreads increment.
4.  UtilAssert is inline_ok on both sides (the guard arm is not
    exercised: all sets keep m_nThreads <= 9; the assert-site constants
    differ -- exe 0x29e/0x8b9ec8/0x8b9ef4 vs ours 0x55e/0xc4baa8/
    0xc4bc98 -- so the arm must stay unreached).

Fixture: this blob 0x1B00 covering the three members at their
static_asserted offsets (m_dwThreadIds 0x19D6 / m_hThreadHandles
0x19FE / m_nThreads 0x1A26, src/CChitin.h:305-306); ids/handles zeroed
explicitly, count planted per set.  No vtable dword is read or written.
"""

import struct

# exe IAT slots (names from the exe import table; contents DRM-masked)
IAT_THREADID = 0x847288
IAT_CURPROC = 0x8470F8
IAT_CURTHREAD = 0x8472F4
IAT_DUPHANDLE = 0x8470F4
EXE_UTIL_ASSERT = 0x780C00

TID = 0x2A4          # scripted GetCurrentThreadId()
NEWH = 0x1A4         # scripted duplicated handle (written via rets_writes)

CASE = {
    'name': 'CChitin::RegisterThread',
    'short': 'append thread id + duplicated handle, bump m_nThreads',
    'exe': 0x78EBA0,
    'ours': ('map', '?RegisterThread@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': (),
    'field_mapped': False,
    'extra': {
        'ua_orig': EXE_UTIL_ASSERT,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gtid_ours': ('map', '?GetCurrentThreadId@@YAIXZ'),
        'gproc_ours': ('map', '?GetCurrentProcess@@YAPAXXZ'),
        'gthread_ours': ('map', '?GetCurrentThread@@YAPAXXZ'),
        'dup_ours': ('map', '?DuplicateHandle@@YAHPAX00PAPAXIHI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    for i in range(10):
        m.uc.mem_write(this + 0x19D6 + 4 * i, pack('<I', 0))   # thread ids
        m.uc.mem_write(this + 0x19FE + 4 * i, pack('<I', 0))   # handles
    m.uc.mem_write(this + 0x1A26, pack('<H', inp['count0']))

    m.add_stub({'name': 'UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})

    if side == 'orig':
        gtid = {'kind': 'iat', 'addr': IAT_THREADID, 'conv': 'stdcall'}
        gproc = {'kind': 'iat', 'addr': IAT_CURPROC, 'conv': 'stdcall'}
        gthread = {'kind': 'iat', 'addr': IAT_CURTHREAD, 'conv': 'stdcall'}
        dup = {'kind': 'iat', 'addr': IAT_DUPHANDLE, 'conv': 'stdcall',
               'nargs': 7, 'pop': 0x1C}
    else:
        gtid = {'kind': 'code', 'conv': 'cdecl',
                'addr': addrs['gtid_ours']}
        gproc = {'kind': 'code', 'conv': 'cdecl',
                 'addr': addrs['gproc_ours']}
        gthread = {'kind': 'code', 'conv': 'cdecl',
                   'addr': addrs['gthread_ours']}
        dup = {'kind': 'code', 'conv': 'cdecl', 'nargs': 7, 'pop': 0,
               'addr': addrs['dup_ours']}

    s = dict(gtid, name='GetCurrentThreadId', nargs=0, pop=0)
    s['rets'] = [TID]
    m.add_stub(s)
    s = dict(gproc, name='GetCurrentProcess', nargs=0, pop=0)
    s['rets'] = [0xFFFFFFFF]
    m.add_stub(s)
    s = dict(gthread, name='GetCurrentThread', nargs=0, pop=0)
    s['rets'] = [0xFFFFFFFE]
    m.add_stub(s)
    if inp.get('dup_ok', True):
        dup['rets'] = [NEWH]
        # slot 3 = lpTargetHandle (stack args, ecx excluded)
        dup['rets_writes'] = [[(3, [NEWH])]]
    else:
        dup['rets'] = [0]
    m.add_stub(dict(dup, name='DuplicateHandle'))
    return m


SETS = {
    # first registration: idx 0, count 0 -> 1
    'rt-first': dict(count0=0),
    # second registration: idx 1, count 1 -> 2
    'rt-second': dict(count0=1),
    # last slot: idx 9, count 9 -> 10 (guard boundary, assert NOT taken)
    'rt-last': dict(count0=9),
    # DuplicateHandle fails: no handle write, count stays 1
    'rt-dupfail': dict(count0=1, dup_ok=False),
}

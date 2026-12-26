"""Case 0x78EC20: CChitin::SuspendThreads (exe) vs the port.

exe 0x78EC20 / ours ?SuspendThreads@CChitin@@QAEXXZ.  void thiscall:
id := GetCurrentThreadId(); for i in 0..m_nThreads-1 (word
[esi+0x1A26]): skip the entry whose m_dwThreadIds[i] == own id,
otherwise SuspendThread(m_hThreadHandles[i]).  The return value is
ignored by both bodies (exe falls straight to inc esi; ours too).

Seams (cloned from c78EBA0):
1.  exe APIs are indirect through DRM-masked IAT slots -- hooked by
    SLOT with kind 'iat': 0x847288 KERNEL32!GetCurrentThreadId (read
    once via call [slot]), 0x847304 KERNEL32!SuspendThread (exe loads
    the slot value into ebp once before the loop, then call ebp per
    iteration -- the magic poked into the slot still lands on the
    stub page).
2.  ours calls the iwd2r_platform:threads.obj cdecl wrappers
    (?GetCurrentThreadId@@YAIXZ via ILT 0x403e36,
    ?SuspendThread@@YAIPAX@Z via ILT 0x4147a4 with caller add esp,4)
    hooked kind 'code' via the map.  Same stub names both sides =>
    compared call pairs; per-side pop (exe stdcall callee-pops 4,
    ours cdecl pops 0).
3.  Fixture identical to c78EBA0: this blob 0x1B00, ids/handles
    zeroed then planted per set (m_dwThreadIds 0x19D6 /
    m_hThreadHandles 0x19FE / m_nThreads 0x1A26, static_asserted at
    src/CChitin.h:305-306).  No vtable dword read or written.

Deltas that stay stream-invisible: exe guards count==0 with an
explicit cmp/jbe before push ebp while ours' first loop-guard ja(e)
covers it (no calls, no writes either way, and the push/pop ebp is
stack-only); exe caches the SuspendThread pointer in ebp while ours
calls the ILT each iteration (the same stub fires per iteration on
both sides); exe does `and eax,0xffff` where ours does movzx.
"""

import struct

# exe IAT slots (contents DRM-masked)
IAT_THREADID = 0x847288
IAT_SUSPEND = 0x847304

TID = 0x2A4          # scripted own GetCurrentThreadId()

CASE = {
    'name': 'CChitin::SuspendThreads',
    'short': 'SuspendThread every registered thread except self',
    'exe': 0x78EC20,
    'ours': ('map', '?SuspendThreads@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gtid_ours': ('map', '?GetCurrentThreadId@@YAIXZ'),
        'susp_ours': ('map', '?SuspendThread@@YAIPAX@Z'),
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
    ids = inp['ids']
    hs = inp['hs']
    for i in range(10):
        m.uc.mem_write(this + 0x19D6 + 4 * i, pack('<I', ids[i]))
        m.uc.mem_write(this + 0x19FE + 4 * i, pack('<I', hs[i]))
    m.uc.mem_write(this + 0x1A26, pack('<H', inp['count0']))

    if side == 'orig':
        gtid = {'kind': 'iat', 'addr': IAT_THREADID, 'conv': 'stdcall'}
        susp = {'kind': 'iat', 'addr': IAT_SUSPEND, 'conv': 'stdcall',
                'nargs': 1, 'pop': 4}
    else:
        gtid = {'kind': 'code', 'conv': 'cdecl',
                'addr': addrs['gtid_ours']}
        susp = {'kind': 'code', 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'addr': addrs['susp_ours']}

    s = dict(gtid, name='GetCurrentThreadId', nargs=0, pop=0)
    s['rets'] = [TID]
    m.add_stub(s)
    s = dict(susp, name='SuspendThread')
    s['rets'] = [0x1]     # previous suspend count; both bodies ignore it
    m.add_stub(s)
    return m


SETS = {
    # no threads registered: straight epilogue, zero calls
    'st-empty': dict(count0=0,
                     ids=[0] * 10, hs=[0] * 10),
    # every entry is the calling thread: loop runs, no suspends
    'st-self-only': dict(count0=2,
                         ids=[TID, TID, 0, 0, 0, 0, 0, 0, 0, 0],
                         hs=[0x1111, 0x2222, 0, 0, 0, 0, 0, 0, 0, 0]),
    # own id first: two suspends (entries 1, 2)
    'st-mixed': dict(count0=3,
                     ids=[TID, 0x402, 0x403, 0, 0, 0, 0, 0, 0, 0],
                     hs=[0x1111, 0x2222, 0x3333, 0, 0, 0, 0, 0, 0, 0]),
    # all ten slots suspend: full loop + guard boundary count0 == 10
    'st-full': dict(count0=10,
                    ids=[0x2A5 + i for i in range(10)],
                    hs=[0x10 + i for i in range(10)]),
}

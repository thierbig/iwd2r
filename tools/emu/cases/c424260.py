"""0x424260 CBaldurChitin::RSThreadMain(void* userInfo) -> void.

The resource-system thread's pump loop (survey row; ours
src/CBaldurChitin.cpp:1038).  Listing 0x424260..0x4242a7 (exe, all
boundaries verified) vs ours 0x48f890..:

    RegisterThread()                    exe 0x78eba0 / ours map
                                        ?RegisterThread@CChitin@@QAEXXZ
    L_top: if (this->m_bExitRSThread    [this+0x374] both sides, DWORD
        [+0x374]) -> return             read `mov eax,[esi+0x374]`;
                                        ours CChitin.h:231 BOOL
    L_body: cDimm.Update()              exe 0x788cf0 receiver
                                        [this+0x542] (cDimm embed,
                                        pinned CChitin.h:283); ours map
                                        ?Update@CDimm@@QAEXXZ, receiver
                                        asserted live == 0x542
        if (!m_bExitRSThread)           re-check 0x42428f
            SuspendThread(              exe: IAT slot 0x847304
                m_hRSThread [+0x378])   hoisted into ebx before the
                                        loop, `call ebx` 0x424298;
                                        ours cdecl platform wrapper
                                        ?SuspendThread@@YAIPAX@Z
                                        (iwd2r_platform threads.obj)
        -> L_top

Exit and re-check are pure READ lanes in the body, so every walk is
driven by PLANTED transitions -- machine.py stub 'flips' (c424180
rule): the SuspendThread stub flips m_bExitRSThread on its nth firing,
the Update stub covers the exit-between-Update-and-Suspend edge.
All walks bounded, stub streams finite.

Comparison surface = stub stream + the recorded flip writes (returns
'void'; eax differs by compiler tail, c42d860 rule).  `this` is one
chitin blk; no other image memory is touched.  userInfo (ret 4 stack
arg) is never derefs'd on either side.

Stub table:
* CChitin::RegisterThread -- real both sides, receiver `this`
  comparable (bookkeeping writes live inside the stubbed body on
  neither side).
* CDimm::Update -- real both sides, receiver this+0x542 comparable.
* kernel32!SuspendThread -- exe iat slot 0x847304 (stdcall pop 4,
  handle arg live) vs ours code cdecl ?SuspendThread@@YAIPAX@Z pop 0
  (c424180 SleepEx rule); flips planted here.

Plants: exit dword [this+0x374], handle dword [this+0x378] (exe
literals asserted live against ours' layout: CChitin.h pins 0x374/
0x378/0x542).

Expected verdicts: all five walks EQUAL -- same stub stream, same
flip write lanes, no other stores anywhere on either side.
"""

import struct
from pathlib import Path

# exe side: frozen offsets (header-pinned both sides).  ours side:
# asserted live in build().
EXIT_REL = 0x374         # CChitin::m_bExitRSThread
HANDLE_REL = 0x378       # CChitin::m_hRSThread
DIMM_REL = 0x542         # CChitin::cDimm embed

CASE = {
    'name': 'CBaldurChitin::RSThreadMain',
    'short': 'RSThreadMain',
    'exe': 0x424260,
    'ours': ('map', '?RSThreadMain@CBaldurChitin@@UAEXPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'rt': 0x78EBA0,
        'rt_ours': ('map', '?RegisterThread@CChitin@@QAEXXZ'),
        'upd': 0x788CF0,
        'upd_ours': ('map', '?Update@CDimm@@QAEXXZ'),
        'suspend': 0x847304,   # KERNEL32!SuspendThread IAT slot
        'suspend_ours': ('map', '?SuspendThread@@YAIPAX@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        off = layout.our_offsets(pdb, 'CChitin')
        assert off['m_bExitRSThread'][0] == EXIT_REL
        assert off['m_hRSThread'][0] == HANDLE_REL
        assert off['cDimm'][0] == DIMM_REL

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    ui = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('userInfo', ui, 4, 'val')])

    exit_abs = this + EXIT_REL
    handle_abs = this + HANDLE_REL

    # -- plants ------------------------------------------------------------
    m.set_arg('userInfo', 0, struct.pack('<I', 0x2211))
    m.uc.mem_write(exit_abs, struct.pack('<I', inp['exit0']))
    m.uc.mem_write(handle_abs, struct.pack('<I', inp['handle']))

    # -- stubs -------------------------------------------------------------
    def flips(spec_list):
        # (nth, which) -> absolute-address flip plan for the stub
        return [{'nth': n, 'addr': exit_abs if w == 'exit' else handle_abs}
                for n, w in inp.get(spec_list, ())]

    m.add_stub({'name': 'CChitin::RegisterThread', 'kind': 'code',
                'addr': a('rt'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::Update', 'kind': 'code',
                'addr': a('upd'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'flips': flips('updflips')})
    m.add_stub({'name': 'kernel32!SuspendThread',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('suspend'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 1,
                'pop': 4 if side == 'orig' else 0, 'default': {'ret': 0},
                'flips': flips('flips')})
    return m


W = dict(exit0=0, handle=0xDEAD2FA, flips=[], updflips=[])

SETS = {
    # entry guard: exit flag planted 1 before the first check, RT only
    'exit-planted': dict(W, exit0=1),
    # one full pass: Update, Suspend (flip exit on it), loop check exits
    'suspend-exit': dict(W, flips=[(1, 'exit')]),
    # loop-back edge: two full passes, exit fires on SuspendThread#2
    'suspend-twice': dict(W, flips=[(2, 'exit')]),
    # exit lands between Update and the re-check -> SuspendThread skipped
    'update-exit': dict(W, updflips=[(1, 'exit')]),
    # different m_hRSThread: handle arg lane stays live on SuspendThread
    'alt-handle': dict(W, handle=0x2FA, flips=[(1, 'exit')]),
}

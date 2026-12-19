"""0x424180 CBaldurChitin::MessageThreadMain(void* userInfo) -> void.

The message thread's pump loop (survey row; ours src/CBaldurChitin.cpp).
Listing 0x424180..0x42420d (exe, all boundaries verified) vs ours
0x48eca0..0x48ed39:

    RegisterThread()                          exe 0x78eba0 / ours ILT
                                              0x418e5d -> 0x4a0460
    L_top: if (this->m_bExitMessageThread     [this+0x37C] both sides
        [+0x37C]) -> return                   (ours CChitin.h:233)
    nMillis = (exe) userInfo via esi          ours reads [ebp-4] -- the
                                              UNINIT nMillis slot, a
                                              preserved-quirk write lane
                                              (see below)
    L_inner1: open = (exe) byte [g_pChitin    ours calls REAL
        +0x1032] at 0x4241a1 -- INLINED       CNetwork::GetSessionOpen
                                              0x6ad490 (ILTED 0x40eeb7)
                                              on the cNetwork embed
                                              (this+0x952) -- one-sided
                                              inline_ok, VALUE pinned by
                                              data flow (rets) + the
                                              planted byte the flip
                                              mirrors
        if (!open || !m_idLocalPlayer         [g_pChitin+0x104C] both
            [+0x104C])                        sides -- inline on ours too
            nMillis = 1000;                   0x4241ba / 0x48ece3
            SleepEx(nMillis, 0)               exe IAT [0x84733c] via
                                              ebx; ours cdecl
                                              ?SleepEx@@YAIIH@Z -- same
                                              name both sides, identical
                                              push order (0; nMillis)
            -> L_top check
    L_inner2: if (exit) -> return
        if (nMillis < 0) -> back to inner1    the js-target ROTATION
                                              differs (exe js 0x424201
                                              outer check; ours js
                                              0x48ecc0 inner1 top) -- NOT
                                              observable: exit is 0 on
                                              every reachable js (a stub
                                              call always precedes, and
                                              every stub call is followed
                                              by an exit check), so both
                                              sides converge on inner1
                                              top with no stub between
        r = CNetwork::ThreadLoop()            exe 0x7a75b0 / ours ILT
                                              0x417616 -> 0x6b0080,
                                              receiver this+0x952 BOTH
                                              sides (comparable unmasked)
        nMillis = r
        if (r > 0) SleepEx(r, 0)
        -> inner2 check

Loop bounds are NOT static: exit and session-open are pure READ lanes in
the body, so every walk is driven by PLANTED transitions -- the new
machine.py stub 'flips' spec (a stubbed call whose nth firing writes a
byte at an absolute address and records it through _rec_write, landing
in the compared write stream at its blk-relative lane both sides).
SleepEx flips drive inner1->inner2 (session open on sleep#1) and the
final exit; ThreadLoop's flip drives the exit out of the negative-r arm.
All five walks are bounded and stub-stream finite.

Dropped lane: exe reuses esi (userInfo) as nMillis; ours reads the
uninit [ebp-4] slot -- different garbage, uncomparable.  Every set
sleeps in inner1 before inner2, so nMillis is always the 1000/r value
when `test esi,esi` consumes it; the uninit read is never observable.

Comparison surface = stub stream (returns 'void' -- eax differs: exe
exits holding the exit-flag load, ours a cmp; c42d860 rule) + recorded
flip writes.  `this` IS g_pChitin's target (single-inheritance base at
0, exe globals 0x8CF6D8 g_pChitin / 0x8CF6DC g_pBaldurChitin), so one
chitin blk serves this + the globals; no other image memory is touched.

Stub table:
* CChitin::RegisterThread -- real both sides, receiver `this` comparable.
* CNetwork::GetSessionOpen -- OURS-ONLY (exe inlines the byte compare at
  0x4241a1), inline_ok; scripted rets mirror the flip-planted byte.
* CNetwork::ThreadLoop -- real both sides, receiver this+0x952
  comparable; scripted rets; optional tl flip.
* kernel32!SleepEx -- exe iat slot 0x84733c (stdcall pop 8) vs ours code
  cdecl pop 0 (c4297c0 rule); flips planted here.

Plants: exit byte [this+0x37C], session-open byte [this+0x1032],
m_idLocalPlayer dword [this+0x104C] (exe literals asserted live against
ours' layout: CChitin+0x37C, CNetwork+0x6E0/+0x6FA, embed 0x952), userInfo
arg 0x2211 (never derefs'd -- a scalar).

Expected verdicts: all five walks EQUAL -- same stub stream, same flip
write lanes, no other stores anywhere on either side.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
EXIT_REL = 0x37C         # CChitin::m_bExitMessageThread
NET_REL = 0x952          # CChitin::cNetwork embed
GUARD_OPEN = 0x1032      # net-rel +0x6E0 m_bConnectionEstablished
IDLP_REL = 0x104C        # net-rel +0x6FA m_idLocalPlayer

CASE = {
    'name': 'CBaldurChitin::MessageThreadMain',
    'short': 'MessageThreadMain',
    'exe': 0x424180,
    'ours': ('map', '?MessageThreadMain@CBaldurChitin@@UAEXPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'rt': 0x78EBA0,
        'rt_ours': ('map', '?RegisterThread@CChitin@@QAEXXZ'),
        # ours-only: exe inlines the session-open byte compare
        'sess_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'tl': 0x7A75B0,
        'tl_ours': ('map', '?ThreadLoop@CNetwork@@QAEHXZ'),
        'sleep': 0x84733C,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        assert layout.our_offsets(pdb, 'CChitin')['m_bExitMessageThread'][0] \
            == EXIT_REL
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == NET_REL
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_idLocalPlayer'][0] == IDLP_REL

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    ui = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('userInfo', ui, 4, 'val')])

    exit_abs = this + EXIT_REL
    sess_abs = this + GUARD_OPEN

    # -- plants ------------------------------------------------------------
    m.set_arg('userInfo', 0, struct.pack('<I', 0x2211))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', this))
    m.uc.mem_write(exit_abs, struct.pack('<B', inp['exit0']))
    m.uc.mem_write(sess_abs, struct.pack('<B', inp['open']))
    m.uc.mem_write(this + IDLP_REL, struct.pack('<I', inp['idlp']))

    # -- stubs -------------------------------------------------------------
    def flips(spec_list):
        # (nth, which) -> absolute-address flip plan for the stub
        return [{'nth': n, 'addr': exit_abs if w == 'exit' else sess_abs}
                for n, w in inp.get(spec_list, ())]

    m.add_stub({'name': 'CChitin::RegisterThread', 'kind': 'code',
                'addr': a('rt'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    # ours-only: exe inlines the byte compare (see docstring)
    m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                'addr': addrs['sess_ours'], 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0], 'rets': inp['sessrets'],
                'inline_ok': True})
    m.add_stub({'name': 'CNetwork::ThreadLoop', 'kind': 'code',
                'addr': a('tl'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': inp['tlrets'], 'flips': flips('tlflips')})
    m.add_stub({'name': 'kernel32!SleepEx',
                'kind': 'iat' if side == 'orig' else 'code', 'addr': a('sleep'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 2,
                'pop': 8 if side == 'orig' else 0, 'default': {'ret': 0},
                'flips': flips('sleep_flips')})
    return m


W = dict(open=0, idlp=0, exit0=0, sleep_flips=[], tlflips=[],
         tlrets=[0], sessrets=[0, 0, 0, 0, 0])

SETS = {
    # one inner1 sleep, exit planted on it: L_top -> L_inner2 -> return
    'sleep-exit': dict(W, sleep_flips=[(1, 'exit')]),
    # inner1 loop-back edge: two full 1000 sleeps before the exit fires
    'sleep-twice': dict(W, sleep_flips=[(2, 'exit')]),
    # session opens mid-loop (flip #1 on sleep#1): inner1 -> inner2,
    # ThreadLoop 500 twice, each r>0 sleep; exit fires on sleep#3
    'tl-pos': dict(W, open=0, idlp=1, sleep_flips=[(1, 'open'), (3, 'exit')],
                   tlrets=[500, 500], sessrets=[0, 1]),
    # r>0 sleep, then r=-5 negative arm (no sleep), js break back to
    # inner1, re-enter inner2, exit planted on ThreadLoop#2
    'tl-mixed': dict(W, open=0, idlp=1, sleep_flips=[(1, 'open')],
                     tlflips=[(2, 'exit')], tlrets=[3, -5],
                     sessrets=[0, 1]),
    # entry guard: exit flag planted 1 before the first check, RT only
    'exit-planted': dict(W, exit0=1),
}

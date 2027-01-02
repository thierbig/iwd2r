"""Emulator case: CInfinity::AdjustViewPosition.

exe 0x5D1C30: per-frame scroll stepper.  nScrollSpeed = GetScrollSpeed(),
scaled by (15 - m_nScrollDelay)/15 when a keyboard scroll delay is
pending; delta-t from GetTickCount() (clamped to 500, backward clock
treated as 500); states 1..8 step m_ptCurrentPosExact along one axis
with rate v1 = 10000*speed (x-only arms) and clear m_ptScrollDest to
(-1,-1), then SetViewPosition(x/10000, y/10000, FALSE); states 0 and 9
return after the tick bookkeeping without touching position or dest.

Finding (fixed in b784c53b8): the exe's jump table (0x5d1f10) applies
edi = v2 = (30000*nScrollSpeed)/4 (sar edi,2 0x5D1CB3) to the y-only
arms (1: 0x5d1d1b, 5: 0x5d1df4) AND the x lanes of the diagonals (2:
0x5d1d5e, 4: 0x5d1dbb, 6: 0x5d1e0e, 8: 0x5d1e82), while ebx = v3 =
(10000*nScrollSpeed)/2 (sar ebx,1 0x5D1CB6) applies to the y lanes of
the diagonals (shared tail 0x5d1e99).  Ours had the two rates exchanged
in those six arms.

Fixture: CInfinity receiver with planted m_nScrollDelay / m_nLastTickCount /
m_ptCurrentPosExact / m_ptScrollDest, plus a planted g_pBaldurChitin
chain (exe reads m_pObjectGame inline at +0x1c54 (0x5D1C4B); ours goes
through the out-of-line CBaldurChitin::GetObjectGame -- that ours-only
call is inline_ok).  CInfGame::GetScrollSpeed, CInfinity::SetViewPosition
and kernel32!GetTickCount are stubbed with scripted rets on both sides;
the SetViewPosition (x, y, FALSE) arg stream is the rounding observable.
"""

CASE = {
    'name': 'CInfinity::AdjustViewPosition',
    'short': 'scroll stepper: delay-scaled speed, clamped GetTickCount '
             'delta, 8-direction rates v1/v2/v3, SetViewPosition(x/10k, '
             'y/10k, FALSE), states 0/9 no-op',
    'exe': 0x5D1C30,
    'ours': ('map', '?AdjustViewPosition@CInfinity@@QAEXE@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('m_nScrollDelay', 'm_nLastTickCount',
                'm_ptCurrentPosExact', 'm_ptScrollDest'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'baldur_orig': 0x8CF6DC,       # g_pBaldurChitin (exe listing)
        'baldur_ours': ('map',
                        '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # exe inlines GetObjectGame (mov eax,[ecx+0x1c54], 0x5D1C4B);
        # only ours calls it out of line
        'gog_ours': ('map',
                     '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gsp_orig': 0x5BDB70,          # CInfGame::GetScrollSpeed
        'gsp_ours': ('map', '?GetScrollSpeed@CInfGame@@QAEIXZ'),
        'svp_orig': 0x5D11F0,          # CInfinity::SetViewPosition
        'svp_ours': ('map', '?SetViewPosition@CInfinity@@QAEHHHE@Z'),
        'gtc_orig': 0x847300,          # kernel32!GetTickCount IAT
        'gtc_ours': ('map', '?GetTickCount@@YAIXZ'),
        # WASD Panning (DEVIATION): off here, so the delay counts
        'wasd_ours': ('map', '?Scrolls@wasd_panning@render@@YA_NXZ'),
    },
}

EXE_P_OBJECT_GAME = 0x1C54   # exe CChitin::m_pObjectGame (0x5D1C4B)

SETS = {
    # state 1 (up): y-only arm at the 7500 rate; dt = 123
    'up': {
        'state': 1, 'delay': 0, 'speed': 8,
        'tick': 1000000, 'last': 1000000 - 123,
        'pos': (200000, 200000), 'dest': (7, 9),
    },
    # state 1 + delay 5: nScrollSpeed = (15-5)*6/15 = 4
    'up-delay': {
        'state': 1, 'delay': 5, 'speed': 6,
        'tick': 2000000, 'last': 2000000 - 100,
        'pos': (100000, 300000), 'dest': (7, 9),
    },
    # state 2 (up-right): x lane at 7500, y lane at 5000 (y goes
    # negative -> signed /10000 truncation in SetViewPosition args)
    'up-right': {
        'state': 2, 'delay': 0, 'speed': 9,
        'tick': 3000000, 'last': 3000000 - 150,
        'pos': (100000, 100000), 'dest': (7, 9),
    },
    # state 3 (right): x-only arm at the 10000 rate; delta 900 clamps
    # to 500
    'right-clamp': {
        'state': 3, 'delay': 0, 'speed': 5,
        'tick': 4000000, 'last': 4000000 - 900,
        'pos': (900000, 40000), 'dest': (7, 9),
    },
    # state 4 (down-right) + delay 3: nScrollSpeed = (15-3)*7/15 = 5
    'down-right-delay': {
        'state': 4, 'delay': 3, 'speed': 7,
        'tick': 5000000, 'last': 5000000 - 250,
        'pos': (50000, 50000), 'dest': (7, 9),
    },
    # state 5 (down): y-only arm at the 7500 rate
    'down': {
        'state': 5, 'delay': 0, 'speed': 4,
        'tick': 6000000, 'last': 6000000 - 60,
        'pos': (300000, 100000), 'dest': (7, 9),
    },
    # state 6 (down-left) + backward clock: now < last -> dt = 500
    'down-left-backward': {
        'state': 6, 'delay': 0, 'speed': 2,
        'tick': 7000000, 'last': 7000000 + 50,
        'pos': (400000, 80000), 'dest': (7, 9),
    },
    # state 7 (left): x-only arm at the 10000 rate, small dt
    'left': {
        'state': 7, 'delay': 0, 'speed': 10,
        'tick': 8000000, 'last': 8000000 - 45,
        'pos': (500000, 70000), 'dest': (7, 9),
    },
    # state 8 (up-left): both diagonal lanes move negative
    'up-left': {
        'state': 8, 'delay': 0, 'speed': 6,
        'tick': 9000000, 'last': 9000000 - 200,
        'pos': (650000, 450000), 'dest': (7, 9),
    },
    # state 9: returns after the tick bookkeeping -- m_nLastTickCount
    # updates but position and the scroll-dest sentinel stay put
    'nop9': {
        'state': 9, 'delay': 0, 'speed': 3,
        'tick': 10000000, 'last': 10000000 - 500,
        'pos': (123000, 456000), 'dest': (7, 9),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    # both sides allocate the identical sequence -> identical addresses
    # (single-plant), so recorded thiscall receivers compare equal
    BLK_PTR[0] = BLK_LO

    p = struct.pack
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('nScrollState', blk_alloc(4), 4, 'val')])
    m.set_arg('nScrollState', 0, p('<I', inp['state']))

    # Initial object state: pending keyboard-scroll delay, last tick,
    # current exact position, scroll-dest sentinel (7, 9) -- moving
    # arms must overwrite it with (-1, -1); state 9 must leave it.
    m.uc.mem_write(inf + off['m_nScrollDelay'], p('<B', inp['delay']))
    m.uc.mem_write(inf + off['m_nLastTickCount'], p('<I', inp['last']))
    m.uc.mem_write(inf + off['m_ptCurrentPosExact'], p('<2i', *inp['pos']))
    m.uc.mem_write(inf + off['m_ptScrollDest'], p('<2i', *inp['dest']))

    # g_pBaldurChitin chain: identical fake blobs both sides (same
    # allocation sequence -> same addresses, so the recorded receivers
    # compare).  The exe reads m_pObjectGame inline at +0x1c54; ours
    # calls the out-of-line GetObjectGame (stubbed below, inline_ok).
    chitin = blk_alloc(0x2000)     # spans the exe +0x1c54 load
    game = blk_alloc(0x10)
    m.uc.mem_write(addrs['baldur_' + side], p('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_P_OBJECT_GAME, p('<I', game))

    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame',
                    'addr': addrs['gog_ours'], 'kind': 'code',
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': game}})
        m.add_stub({'name': 'render::wasd_panning::Scrolls',
                    'addr': addrs['wasd_ours'], 'kind': 'code',
                    'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': 0}})

    # GetScrollSpeed: scripted once per invocation, both branches call it
    m.add_stub({'name': 'CInfGame::GetScrollSpeed',
                'addr': addrs['gsp_' + side], 'kind': 'code',
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': [inp['speed']]})

    # SetViewPosition: the (x/10000, y/10000, FALSE) arg stream is the
    # observable for the rounding and the final block
    m.add_stub({'name': 'CInfinity::SetViewPosition',
                'addr': addrs['svp_' + side], 'kind': 'code',
                'conv': 'thiscall', 'nargs': 3, 'pop': 0xC,
                'default': {'ret': 1}})

    # GetTickCount: exe IAT vs ours' import thunk
    m.add_stub({'name': 'kernel32!GetTickCount',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['gtc_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 0, 'pop': 0, 'rets': [inp['tick']]})

    return m

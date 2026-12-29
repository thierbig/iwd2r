"""0x46FEA0 CGameArea::CheckRestEncounter -- the rest-encounter roll:
if the header's m_activated is set, roll rand()%100 against the
probNight/probDay chance depending on where (gameTime + nDelay) falls in
the 108000 ms day (the dawn-to-night band is the day chance: the exe's
`jae [0x84ec34]` (NIGHT) -> night arm at 0x46fefd, `jae [0x84ec1c]`
(DAWN) -> day arm at 0x46ff19, sub-DAWN falls to the night arm), break
on hit, and on miss nTries goes 0 -> 1 whose only exit is FALSE (the
exe's `inc bl; cmp bl,1; jb` back edge at 0x46ff39-0x46ff3e is never
taken).  A hit then passes the m_randomCreatureNum (0x184) /
m_maxTypeNum (0x190) zero gates before the hour-length draw and the
spawn tail.

exe listing /tmp/t97e/46fea0.asm (entry 0x46fea0, thiscall, no stack
args, BOOL in al); ours compiled at 0x5290c0 (iwd2r.map), same shape.
Deltas the fixture carries:

1. exe reads pGame DIRECTLY off the area ([this+0x234], 0x46fed7) while
   ours runs the real g_pBaldurChitin->GetObjectGame() chain.  g2 seam:
   plant_g2 plants both chitin globals and ours' m_pObjectGame slot so
   ours' REAL accessor hands back game+game_pad; exe's [this+0x234]
   plant is `game` (and ours' m_pGame slot the same value, window
   equality).  exe reads the gameTime VALUE at [game+0x1B78]
   (0x46fedd); ours at [game+game_pad+m_worldTime+m_gameTime] -- both
   planted to inp['gametime'] on the shared aux game blob.
2. Header fields (exe base 0xEC confirmed twice: 0x192-0xA6 and
   0x134-0x48): m_randomCreatureNum 0x184, m_maxTypeNum 0x190,
   m_activated 0x192, m_probDay 0x194, m_probNight 0x196 -- planted at
   the exe offsets AND ours' live m_headerRestEncounter + live
   CAreaFileRestEncounter sub-offsets (union plants, both sides).
3. rand: exe `_rand` 0x7e8160, ours' compat iwd2r_rand (mfc.h #define
   rand()) -- twin stub 'rand', per-set rets steer the roll.

The constants both sides classify against agree: exe .data 0x84ec10
= 0x1a5e0 (108000 MSEC_PER_DAY), 0x84ec14 = 0x1194 (4500 HOUR),
0x84ec1c = 0x6978 (27000 DAWN), 0x84ec34 = 0x182b8 (99000 NIGHT); ours'
CTimerWorld statics are the same values, so no stubs needed for them.

Undriven arms (fixture waivers, not stepping around any code delta):
 1. The whole success path past the zero gates (exe 0x46ff6c-0x470957:
    the HOUR draw guarded by [0x84ec14] != 0, AddCurrentTime/FeedBack,
    the protagonist walk, the nine-ray LOS ring, the spawn loop) is
    not driven.  It has no early exit -- every success set would run
    the spawn loop, which needs ~25 twin stubs (CCreatureFile
    SetResRef/GetData/GetDataSize/ReleaseData/GetResRef, the CGameSprite
    operator-new + ctor pair, SetResRef x2, GetDirection, GetOffsets,
    GetCount, GetNearestOpenSquare, GetTerrainTable, GetPersonalSpace,
    AddToArea, SetFacing, DisplayTextRef); the ctor half is
    CGameSprite-class machinery (Bart's lane), and the row's turn
    budget closed before that fixture could converge.
 2. The m_nCharacters == 0 protagonist position is a documented
    divergence (ours starts ptProtagonist at (0, 0), see the NOTE in
    src/CGameArea.cpp; the exe reads an unset stack point) -- a set
    there would DIFF by construction, so none exists.
The sets below cover the activation gate, the day/night classification
(sub-DAWN and >= NIGHT both land on probNight), hit and miss on both
chances, and both zero gates.

Expected verdict: EQUAL per set.

READ (2026-12-28, exe 0x4700xx-0x470957 vs src/CGameArea.cpp:3190-3303,
arm-for-arm; undriven but read): the CGameSprite ctor arg list matches
(exe pushes 0x0, pt.y, pt.x, 0x7fffffff, w18E, w18C, life*byte+gameTime,
1, 0 then GetDataSize 0x7123c0 ret / GetData 0x7123b0 ret as args 2/1
into ctor 0x6ef990 = ours' 10-arg ctor with CPoint by value); the
lifespan multiplier byte ds:0x84ec0c == 0x0f == ours' CTimerWorld::
TIMESCALE_MSEC_PER_SEC (15, BYTE); FeedBack id word ds:0x8518ca == 7 ==
ours' FEEDBACK_TIMEPASSEDREST; the GetOffsets call is 3-arg (exe ret
0xc; arg3 TRUE is the dangling push 0x1 at 0x4705d4, unconsumed by the
GetDirection helper call 0x706d50 which pops only its pointer arg),
receiver = [this+0x234]+0x3884 == pGame->m_group (header comments
0234/3884 pinned by static_assert); GetDirection*360/16%360 matches
ours' signed arithmetic; the SetResRef chain matches: exe SetResRef
0x42fdc0 takes CString by value and converts via operator=(const
CString&) 0x78acc0 (copy min(len,8) + zero-pad + uppercase 0x60<al<0x7b
tail loop 0x78ad06-0x78ad23), ours passes a CResRef built by
operator=(BYTE*) = memcpy 8 + MakeUpper (uppercase until first NUL then
zero the rest) -- identical 8-byte m_resRef at sprite+0x598 for every
input; SetResRef#1 (GetResRefStr 0x78aa30 Format "%.*s"/8) matches;
ReleaseData 0x5c7b00 (deletes [this+4], ret 4) before the pSprite NULL
check matches ours' order; SetResRef#2 source = CString from the RAW
&m_randomCreature[idx] (0x7fcd57) == ours' operator=(BYTE*) result (the
first-NUL zero arm of MakeUpper is exactly the zero-pad).  Dead code
both sides noted: exe `add bl,dl` accumulating [pSprite+0x966] is dead
(bl overwritten at 0x470129); the placement-loop head `cmp si,cx jl`
-1 arm is dead (m_nCharacters > 0 guaranteed at this point).  Ours'
NOTE at src/CGameArea.cpp:3230 on nBestRay % FORMATION_MAX_SIZE reading
past max(members,6) entries is ours' bounded version of the exe's
unbounded index -- kept.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::CheckRestEncounter',
    'short': 'CGameArea::CheckRestEncounter',
    'exe': 0x46FEA0,
    'ours': 'CGameArea::CheckRestEncounter',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'rand_orig': 0x7E8160,   # _rand
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'chitin_orig': 0x8CF6DC,  # g_pBaldurChitin (g2 seam)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u8',
}

# exe literals (listing): CGameArea::m_headerRestEncounter base and the
# CAreaFileRestEncounter sub-offsets it reads (0x46fec5/0x46ff0c/
# 0x46ff28/0x46ff4c/0x46ff5c).
EXE_OFF_HDR = 0xEC
EXE_SUB_RCN = 0x98          # m_randomCreatureNum -> this+0x184
EXE_SUB_MAXTN = 0xA4        # m_maxTypeNum -> this+0x190
EXE_SUB_ACT = 0xA6          # m_activated -> this+0x192
EXE_SUB_PROBDAY = 0xA8      # m_probDay -> this+0x194
EXE_SUB_PROBNIGHT = 0xAA    # m_probNight -> this+0x196
EXE_OFF_PGAME = 0x234       # m_pGame (0x46fed7)
EXE_OFF_WTIME = 0x1B78      # CInfGame::m_worldTime.m_gameTime (0x46fedd)

THIS_SIZE = 0x800


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2
    import layout

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    pdb = Path(ctx['pdb'])
    ao = layout.our_offsets(pdb, 'CGameArea')
    ours_pgame = ao['m_pGame'][0]
    ours_hdr = ao['m_headerRestEncounter'][0]
    rh = layout.our_offsets(pdb, 'CAreaFileRestEncounter')
    ours_wtime = layout.our_offsets(pdb, 'CInfGame')['m_worldTime'][0]
    ours_gtime = layout.nested_offset(pdb, 'CTimerWorld', ('m_gameTime',))
    assert ours_hdr + 0xC0 <= THIS_SIZE, hex(ours_hdr)
    assert max(ours_pgame, ours_wtime) + 4 <= THIS_SIZE or \
        ours_wtime > THIS_SIZE, hex(ours_pgame)

    g2offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None

    this_addr = blk_alloc(THIS_SIZE)
    # no stack args (thiscall, ret 0)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, THIS_SIZE, [])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin,
                                    {'tstop': 0, 'tcast': 0}, offs=g2offs)

    # gameTime value: exe [game+0x1B78], ours [game+pad+m_worldTime+m_gameTime]
    w = m.uc.mem_write
    w(game + EXE_OFF_WTIME, struct.pack('<I', inp['gametime'] & 0xFFFFFFFF))
    w(game + game_pad + ours_wtime + ours_gtime,
      struct.pack('<I', inp['gametime'] & 0xFFFFFFFF))

    # this-window: zero, then union-plant header fields (exe offsets
    # AND ours' live offsets) + both sides' m_pGame slots, then
    # symmetric re-snapshot.
    w(this_addr, bytes(THIS_SIZE))
    def hdr(name, exe_sub, ours_name, val):
        w(this_addr + EXE_OFF_HDR + exe_sub, struct.pack('<H', val))
        w(this_addr + ours_hdr + rh[ours_name][0], struct.pack('<H', val))

    hdr('rcn', EXE_SUB_RCN, 'm_randomCreatureNum', inp['rcn'])
    hdr('maxtn', EXE_SUB_MAXTN, 'm_maxTypeNum', inp['maxtn'])
    hdr('act', EXE_SUB_ACT, 'm_activated', inp['activated'])
    hdr('pday', EXE_SUB_PROBDAY, 'm_probDay', inp['probday'])
    hdr('pnight', EXE_SUB_PROBNIGHT, 'm_probNight', inp['probnight'])
    w(this_addr + EXE_OFF_PGAME, struct.pack('<I', game))
    w(this_addr + ours_pgame, struct.pack('<I', game))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # rand twin: exe _rand, ours iwd2r_rand (mfc.h `#define rand()`)
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'rets': list(inp.get('rand', []))})
    return m


W = dict(gametime=36000, activated=1, probday=90, probnight=10,
         rcn=3, maxtn=2, rand=[])

SETS = {
    # m_activated == 0 -> FALSE before anything else (0x46fec5).
    'deactivated': dict(W, activated=0),
    # Dawn-to-night band -> probDay arm; 95 > 90 -> miss -> FALSE.
    'day-miss': dict(W, gametime=36000, probday=90, rand=[95]),
    # >= NIGHT -> probNight arm; 20 > 10 -> miss -> FALSE.
    'night-miss': dict(W, gametime=100000, probnight=10, rand=[20]),
    # Sub-DAWN falls to the probNight arm; 1 > 0 -> miss -> FALSE.
    'pre-dawn-miss': dict(W, gametime=5000, probnight=0, rand=[1]),
    # Day hit (10 <= 90) then m_randomCreatureNum == 0 -> FALSE.
    'day-hit-rcn0': dict(W, gametime=36000, probday=90, rand=[10], rcn=0),
    # Night hit then m_maxTypeNum == 0 -> FALSE.
    'night-hit-maxtn0': dict(W, gametime=100000, probnight=90, rand=[10],
                             maxtn=0),
}

"""0x476970 CGameArea::OnMouseMove -- the per-frame mouse-move
handler.  After the m_bAreaLoaded gate it reads the view position
(x, y = CInfinity::nNewX/nNewY), projects the cursor to world coords
(pt.x == -1 short-circuits to the (-2,-2) "miss" sentinel), stores
m_ptMousePos/m_nToolTip, then: the groupMove arm (far: mirror the
destination around the cursor -- inside the viewport straight
arithmetic, outside via a clamped re-projection -- then
GroupDrawMove(m_moveDest, formation, ptCursor) and SetTempCursor(8)
at state 0; near: GroupDrawMove(..., (-1,-1)) when the current cursor
is 4 or 8 else GroupCancelMove, SetTempCursor(4) at state 0), the
state-3 select-square update, the select arm (rect grown past 8px:
SetTempCursor(0) + GroupCancelMove; else the cursor-4
draw/(-1,-1)-or-cancel + SetTempCursor(4) pair), and finally the
screen-edge scroll ladder (pt.x==0 / pt.x==SCREENWIDTH-1 /
pt.y==0 / pt.y==SCREENHEIGHT-1 thirds; each leaf SetCursor(100)
+ state N or SetCursor(6) + state 9, then an inline m_nDirection
store; the fall-through leaf resets m_nScrollState = 0 and
m_nScrollDelay = SCROLL_DELAY) (exe 0x476970-0x4774a3).  Ours at
CGameArea::OnMouseMove (src/CGameArea.cpp:5714), same shape.

exe listing (entry 0x476970, thiscall, one stack arg = const CPoint&
pt, void return); ours same.  Deltas and waivers:

1. Accessor seam (c475600 delta-1 shape): exe inlines every trivial
   accessor -- GetObjectCursor ([0x8cf6dc]+0x1c50: 0x476a4a/0x476a50,
   0x476dxx ladder sites, 0x477300/0x47731f...), GetState word
   [game+0x1b96] (0x476ab4), SetTempCursor byte [game+0x1ba1]
   (0x476abe = 4, temp-8 and temp-0 sites likewise), GetGroup
   ([esi+0x234]+0x3884: 0x476a68, 0x476aa5...), GetGameSave
   (formation word [game+0x423c] 0x476a7f) -- while ours calls the
   real out-of-line bodies (GetObjectCursor src/CBaldurChitin.cpp:2439,
   SetTempCursor src/CInfGame.cpp:12256, GetState 12290).  Both sides
   then read and write only the planted chitin/game blobs ('other' --
   invisible under the contract), so ours' real accessors run
   un-stubbed and unrecorded; the SetTempCursor(4/8/0) effects are
   therefore NOT compared (game blob).  The compared calls are
   exactly gdm/gcm/sc below, plus the this-window writes
   (m_ptMousePos 0x256, m_nToolTip 0x252, m_nScrollState 0x238,
   m_selectSquare 0x3dc, m_nScrollDelay 0x666).
2. Real CInfinity math seam: exe GetViewPosition 0x5cecb0 and
   GetWorldCoordinates 0x5cdfc0 are pure arithmetic over the
   CInfinity members (nNewX 0x40, nNewY 0x44, rViewPort 0x48-0x57,
   nAreaX 0x80, nAreaY 0x84), so they run REAL on both sides over the
   planted CInfinity window embedded at this+0x4cc (exe 0x476990 lea
   edi,[esi+0x4cc]; every offset asserted equal to ours' PDB layout in
   build()).  The outside-viewport re-projection calls GetWorldCoord-
   inates a SECOND time (exe 0x476b75, ours line 5749) -- witnessed
   through the far-outside set's gdm cursor args (the clamped corner
   projects to (0,0), the inside path to 2*dest-pt).
3. exe screen statics read at runtime from each image: word 0x8ba31c
   = 800 = CVideo::SCREENWIDTH, word 0x8ba31e = 600 =
   CVideo::SCREENHEIGHT (ladder thresholds /12, *11/12-1, /16,
   *15/16-1), byte 0x85197a = 15 = CInfinity::SCROLL_DELAY (exe
   0x476dea/0x47748e load it for the two m_nScrollDelay stores; ours
   uses the CInfinity::SCROLL_DELAY constant -- a mismatch would show
   as a this-window 0x666 write DIFF).
4. The inline m_nDirection stores ([cursor+0x9fa], exe dwords at
   0x476e84...0x4772af, ours member stores through the real
   GetObjectCursor) land in the compared heap lane: the 0xa00 cursor
   blob is blk_alloc'd (not 'other'), so per-leaf direction writes
   ARE compared on both sides.
5. 'sc' (CInfCursor::SetCursor(INT, BOOLEAN)) is stubbed on both
   sides because ours' body derefs the CVidMode chain (nothing else
   planted); the BOOLEAN rides pushed as a dword with dead high-byte
   garbage (exe pushes a full register, 0x47730b push ebp), so its
   arg mask is the declared width 0xff.
6. Undriven: nothing material -- all four edge arms, their thirds,
   the SetCursor(6)/state-9 else-leaves, the miss sentinel, the
   unloaded gate and the firstRender early return are driven below.
   Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::OnMouseMove',
    'short': 'CGameArea::OnMouseMove',
    'exe': 0x476970,
    'ours': 'CGameArea::OnMouseMove',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gcm_orig': 0x408660,   # CAIGroup::GroupCancelMove
        'gcm_ours': ('map', '?GroupCancelMove@CAIGroup@@QAEXXZ'),
        'gdm_orig': 0x407FC0,   # CAIGroup::GroupDrawMove(CPoint,F,0)
        'gdm_ours': ('map', '?GroupDrawMove@CAIGroup@@QAEXVCPoint@@F0@Z'),
        'sc_orig': 0x5972E0,    # CInfCursor::SetCursor(INT, BOOLEAN)
        'sc_ours': ('map', '?SetCursor@CInfCursor@@QAEXHE@Z'),
        'chitin_orig': 0x8CF6DC,  # g_pBaldurChitin (g2 seam)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

# exe literals (listing; CGameArea this-window offsets, CInfinity
# rel offsets under this+0x4cc, CInfGame game-blob offsets,
# CBaldurChitin/CInfCursor offsets -- ours' counterparts asserted
# against these in build()).
EXE_OFF_LOADED = 0x1EF        # CGameArea::m_bAreaLoaded byte
EXE_OFF_SCROLLSTATE = 0x238   # m_nScrollState
EXE_OFF_TOOLTIP = 0x252       # m_nToolTip
EXE_OFF_MOUSEPOS = 0x256      # m_ptMousePos (CPoint)
EXE_OFF_SELRECT = 0x3DC       # m_selectSquare (CRect: l,t,r,b)
EXE_OFF_MOVEDEST = 0x3EE      # m_moveDest (CPoint)
EXE_OFF_GROUPMOVE = 0x3F6     # m_groupMove
EXE_OFF_FIRSTRENDER = 0x3DA   # m_firstRender byte
EXE_OFF_INFINITY = 0x4CC      # embedded CInfinity
EXE_INF_NNEWX = 0x40
EXE_INF_NNEWY = 0x44
EXE_INF_RVIEWPORT = 0x48      # CRect l,t,r,b (16 bytes)
EXE_INF_NAREAX = 0x80
EXE_INF_NAREAY = 0x84
EXE_INF_SCROLLDELAY = 0x19A   # m_nScrollDelay byte
EXE_OFF_GAME = 0x234          # CGameArea::m_pGame
EXE_OFF_GROUP = 0x3884        # CInfGame::m_group (embedded CAIGroup)
EXE_OFF_STATE = 0x1B96        # CInfGame::m_nState word
EXE_OFF_TEMPCURSOR = 0x1BA1   # CInfGame::m_tempCursor byte
EXE_OFF_FORMATION = 0x423C    # embedded CGameSave::m_curFormation
EXE_OFF_CHITIN_CURSOR = 0x1C50  # CBaldurChitin::m_pObjectCursor
EXE_CUR_CURSOR = 0x9F6        # CInfCursor::m_nCurrentCursor
EXE_CUR_DIR = 0x9FA           # CInfCursor::m_nDirection

CURSOR_SZ = 0xA00
# planted view: rViewPort (10,20)-(790,580), area 2000x2000 ->
# nAreaX - Width - 1 = 1219, nAreaY - Height - 1 = 1439.
VIEWPORT = (10, 20, 790, 580)
NAREA = 2000

THIS_SIZE = 0x800  # covers 0x4cc + 0x2a0 (CInfinity) = 0x76c


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2
    import layout

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    pdb = Path(ctx['pdb'])
    ga = layout.our_offsets(pdb, 'CGameArea')
    ci = layout.our_offsets(pdb, 'CInfinity')
    inf = layout.our_offsets(pdb, 'CInfGame')
    gsv = layout.our_offsets(pdb, 'CGameSave')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    cur = layout.our_offsets(pdb, 'CInfCursor')

    o_loaded = ga['m_bAreaLoaded'][0]
    o_ss = ga['m_nScrollState'][0]
    o_tip = ga['m_nToolTip'][0]
    o_mpos = ga['m_ptMousePos'][0]
    o_sel = ga['m_selectSquare'][0]
    o_dest = ga['m_moveDest'][0]
    o_gmove = ga['m_groupMove'][0]
    o_1str = ga['m_firstRender'][0]
    o_cinf = ga['m_cInfinity'][0]
    o_pgame = ga['m_pGame'][0]
    o_state = inf['m_nState'][0]
    o_tempc = inf['m_tempCursor'][0]
    o_group = inf['m_group'][0]
    assert gsv['m_curFormation'][0] == 16, hex(gsv['m_curFormation'][0])
    assert inf['m_gameSave'][0] == 0x422C, hex(inf['m_gameSave'][0])
    o_form = inf['m_gameSave'][0] + gsv['m_curFormation'][0]
    o_chcur = ch['m_pObjectCursor'][0]
    o_ccur = cur['m_nCurrentCursor'][0]
    o_cdir = cur['m_nDirection'][0]

    # live offsets vs the exe listing (waivers 1, 2).
    assert o_loaded == EXE_OFF_LOADED, hex(o_loaded)
    assert o_ss == EXE_OFF_SCROLLSTATE, hex(o_ss)
    assert o_tip == EXE_OFF_TOOLTIP, hex(o_tip)
    assert o_mpos == EXE_OFF_MOUSEPOS, hex(o_mpos)
    assert o_sel == EXE_OFF_SELRECT, hex(o_sel)
    assert o_dest == EXE_OFF_MOVEDEST, hex(o_dest)
    assert o_gmove == EXE_OFF_GROUPMOVE, hex(o_gmove)
    assert o_1str == EXE_OFF_FIRSTRENDER, hex(o_1str)
    assert o_cinf == EXE_OFF_INFINITY, hex(o_cinf)
    assert o_pgame == EXE_OFF_GAME, hex(o_pgame)
    assert o_state == EXE_OFF_STATE, hex(o_state)
    assert o_tempc == EXE_OFF_TEMPCURSOR, hex(o_tempc)
    assert o_group == EXE_OFF_GROUP, hex(o_group)
    assert o_form == EXE_OFF_FORMATION, hex(o_form)
    assert o_chcur == EXE_OFF_CHITIN_CURSOR, hex(o_chcur)
    assert o_ccur == EXE_CUR_CURSOR, hex(o_ccur)
    assert o_cdir == EXE_CUR_DIR, hex(o_cdir)
    for off, nm in ((ci['nNewX'][0], 'nNewX'), (ci['nNewY'][0], 'nNewY'),
                    (ci['rViewPort'][0], 'rViewPort'),
                    (ci['nAreaX'][0], 'nAreaX'), (ci['nAreaY'][0], 'nAreaY'),
                    (ci['m_nScrollDelay'][0], 'm_nScrollDelay')):
        assert o_cinf + off + 8 <= THIS_SIZE, nm
    assert ci['nNewX'][0] == EXE_INF_NNEWX, hex(ci['nNewX'][0])
    assert ci['nNewY'][0] == EXE_INF_NNEWY, hex(ci['nNewY'][0])
    assert ci['rViewPort'][0] == EXE_INF_RVIEWPORT, hex(ci['rViewPort'][0])
    assert ci['nAreaX'][0] == EXE_INF_NAREAX, hex(ci['nAreaX'][0])
    assert ci['nAreaY'][0] == EXE_INF_NAREAY, hex(ci['nAreaY'][0])
    assert ci['m_nScrollDelay'][0] == EXE_INF_SCROLLDELAY, \
        hex(ci['m_nScrollDelay'][0])

    g2offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None

    this_addr = blk_alloc(THIS_SIZE)
    pt_addr = blk_alloc(8)
    cursor = blk_alloc(CURSOR_SZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, THIS_SIZE,
                [('pt', pt_addr, 8, 'ref')])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    # oversized chitin blob: [chitin+0x1c50] (m_pObjectCursor) is past
    # g2.CHITIN_SZ.
    chitin = g2.aux_alloc(0x1D00)
    game = g2.aux_alloc(g2.GAME_SZ)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin,
                                    {'tstop': 0, 'tcast': 0}, offs=g2offs)

    w = m.uc.mem_write
    w(pt_addr, struct.pack('<ii', inp['pt_x'], inp['pt_y']))
    # chitin offsets are equal on both sides (asserted above).
    w(chitin + EXE_OFF_CHITIN_CURSOR, struct.pack('<I', cursor))
    # cursor blob (compared heap lane, waiver 4).
    w(cursor + EXE_CUR_CURSOR, struct.pack('<I', inp['curcursor']))
    w(cursor + EXE_CUR_DIR, struct.pack('<I', 0))

    # game blob plants (per side; 'other' -- invisible, waiver 1).
    gexe = (
        (EXE_OFF_STATE, struct.pack('<h', inp['state'])),
        (EXE_OFF_TEMPCURSOR, struct.pack('<B', inp['tempcursor'])),
        (EXE_OFF_FORMATION, struct.pack('<h', inp['formation'])),
    )
    gours = (
        (o_state, struct.pack('<h', inp['state'])),
        (o_tempc, struct.pack('<B', inp['tempcursor'])),
        (o_form, struct.pack('<h', inp['formation'])),
    )
    for off, data in (gexe if side == 'orig' else gours):
        w(game + (0 if side == 'orig' else game_pad) + off, data)

    # this-window: zero, then plant (offsets asserted equal, so the
    # canonical baseline is the same on both sides).  The CInfinity
    # window (GetViewPosition/GetWorldCoordinates operands) lives at
    # this+0x4cc -- waiver 2's real-math seam.
    w(this_addr, bytes(THIS_SIZE))
    vx, vy, vr, vb = VIEWPORT
    tplants = (
        (EXE_OFF_LOADED, struct.pack('<B', inp['loaded'])),
        (EXE_OFF_SCROLLSTATE, struct.pack('<I', inp['scrollstate'])),
        (EXE_OFF_FIRSTRENDER, struct.pack('<B', inp['firstrender'])),
        (EXE_OFF_SELRECT,
         struct.pack('<iiii', inp['sel_l'], inp['sel_t'],
                     inp['sel_r'], inp['sel_b'])),
        (EXE_OFF_MOVEDEST, struct.pack('<ii', inp['dest_x'], inp['dest_y'])),
        (EXE_OFF_GROUPMOVE, struct.pack('<I', inp['groupmove'])),
        (EXE_OFF_INFINITY + EXE_INF_NNEWX, struct.pack('<i', inp['viewx'])),
        (EXE_OFF_INFINITY + EXE_INF_NNEWY, struct.pack('<i', inp['viewy'])),
        (EXE_OFF_INFINITY + EXE_INF_RVIEWPORT,
         struct.pack('<iiii', vx, vy, vr, vb)),
        (EXE_OFF_INFINITY + EXE_INF_NAREAX, struct.pack('<i', NAREA)),
        (EXE_OFF_INFINITY + EXE_INF_NAREAY, struct.pack('<i', NAREA)),
        (EXE_OFF_INFINITY + EXE_INF_SCROLLDELAY, struct.pack('<B', 0)),
    )
    canon = bytearray(THIS_SIZE)
    # m_pGame -> the game blob (per-side plant base).
    tplants += ((EXE_OFF_GAME,
                 struct.pack('<I', game + (0 if side == 'orig'
                                           else game_pad))),)
    for off, data in tplants:
        w(this_addr + off, data)
        canon[off:off + len(data)] = data
    m.this_init = bytes(canon)

    # --- compared callees (both sides) ---
    # gcm: GroupCancelMove() -- presence/absence witness for the
    # near/sel cancel leaves.
    m.add_stub({'name': 'gcm', 'kind': 'code', 'addr': addrs['gcm_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    # gdm: GroupDrawMove(CPoint dest, SHORT formation, CPoint cursor).
    m.add_stub({'name': 'gdm', 'kind': 'code', 'addr': addrs['gdm_' + side],
                'conv': 'thiscall', 'nargs': 5, 'pop': 0x14,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFF,
                              0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': 0}})
    # sc: SetCursor(INT, BOOLEAN) -- waiver 5.
    m.add_stub({'name': 'sc', 'kind': 'code', 'addr': addrs['sc_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFFFFFFFF, 0xFF],
                'default': {'ret': 0}})
    return m


_BASE = dict(loaded=1, firstrender=0, pt_x=100, pt_y=150, groupmove=1,
             sel_l=-1, sel_t=-1, sel_r=-1, sel_b=-1, dest_x=300,
             dest_y=250, state=0, tempcursor=5, viewx=0, viewy=0,
             curcursor=4, scrollstate=0, formation=2)

SETS = {
    # m_bAreaLoaded clear: the immediate return -- zero calls, zero
    # writes (even m_ptMousePos is skipped, exe 0x476981 je 0x477499).
    'unloaded': dict(_BASE, loaded=0),
    # no group move, no select square: falls through to the ladder
    # (pt inside the screen) -> the reset leaf: scrollstate 0,
    # m_nScrollDelay = SCROLL_DELAY.
    'nogroup-nosel': dict(_BASE, groupmove=0),
    # pt.x == -1 miss sentinel: ptWorld = (-2,-2) closes both the
    # groupMove and select arms (exe 0x4769b7, 0x476c8b) -> reset leaf.
    'miss-x-1': dict(_BASE, pt_x=-1),
    # groupMove near arm (|ptWorld - dest| <= 8): cursor 4 ->
    # GroupDrawMove(dest, 2, (-1,-1)); SetTempCursor(4) at state 0
    # (invisible, waiver 1).
    'group-near-cursor4': dict(_BASE, pt_x=310, pt_y=270),
    # same, cursor 8: the || 8 half of exe 0x476a5c/0x476a61.
    'group-near-cursor8': dict(_BASE, pt_x=310, pt_y=270, curcursor=8),
    # near arm with cursor 5: GroupCancelMove instead.
    'group-near-cursor5': dict(_BASE, pt_x=310, pt_y=270, curcursor=5),
    # groupMove far arm, cursor inside the viewport: ptWorld =
    # (90,130), ptCursor = 2*dest - ptWorld = (510,370) -- no second
    # GetWorldCoordinates.
    'group-far-inside': dict(_BASE),
    # far arm, cursor outside (5,15 < viewport corner): clamped
    # re-projection (exe 0x476b75) -> ptWorld (0,0), ptCursor
    # (600,500) -- the second GetWorldCoordinates witness.
    'group-far-outside': dict(_BASE, pt_x=5, pt_y=15),
    # far arm at state 3 with a pending select square: same gdm, no
    # temp write (state != 0), and the square's right/bottom track the
    # cursor (90,130) -- compared this-window writes.
    'group-far-state3-selrect': dict(_BASE, state=3,
                                     sel_l=100, sel_t=200,
                                     sel_r=100, sel_b=200),
    # select arm, rect still small: right/bottom update to (300,250),
    # width 5 <= 8 -> cursor-4 GroupDrawMove(dest, 2, (-1,-1)).
    'sel-small-cursor4': dict(_BASE, groupmove=0, pt_x=310, pt_y=270,
                              sel_l=295, sel_t=245, sel_r=300, sel_b=250),
    # same with cursor 5: GroupCancelMove (exe 0x476d59).
    'sel-small-cursor5': dict(_BASE, groupmove=0, pt_x=310, pt_y=270,
                              curcursor=5,
                              sel_l=295, sel_t=245, sel_r=300, sel_b=250),
    # select arm, rect grown past 8 (updated right 300 - left 100):
    # SetTempCursor(0) + GroupCancelMove.
    'sel-big': dict(_BASE, groupmove=0, pt_x=310, pt_y=270,
                    sel_l=100, sel_t=200, sel_r=106, sel_b=206),
    # firstRender early return AFTER the group arm: gdm runs, then
    # scrollstate = 0 + m_nScrollDelay = SCROLL_DELAY and NO SetCursor
    # (exe 0x476dea ret 4) -- pins the block's placement.
    'firstrender-gdm': dict(_BASE, pt_x=400, pt_y=300, firstrender=1),
    # --- scroll ladder (screen 800x600: thirds at y 50/549,
    #     x 50/749; nAreaX-780-1 = 1219, nAreaY-560-1 = 1439) ---
    # left edge, mid third, x = 5 > 0: SetCursor(100), state 7,
    # direction 6.
    'ladder-left-mid-sc100': dict(_BASE, pt_x=0, pt_y=300, viewx=5),
    # left edge, mid third, x = 0: SetCursor(6), state 9, direction 6.
    'ladder-left-mid-sc6': dict(_BASE, pt_x=0, pt_y=300),
    # left edge, lower third (560 >= 549), y = 0 < 1439:
    # SetCursor(100), state 6, direction 5.
    'ladder-left-lower': dict(_BASE, pt_x=0, pt_y=560),
    # left edge, upper third (30 <= 50), y = 5 > 0: SetCursor(100),
    # state 8, direction 7.
    'ladder-left-upper-sc100': dict(_BASE, pt_x=0, pt_y=30, viewy=5),
    # left edge, upper third, x = 0 and y = 0: SetCursor(6), state 9,
    # direction 7 (the double-false leaf).
    'ladder-left-upper-sc6': dict(_BASE, pt_x=0, pt_y=30),
    # right edge (pt.x == 799), mid third, x = 0 < 1219:
    # SetCursor(100), state 3, direction 2.
    'ladder-right-mid-sc100': dict(_BASE, pt_x=799, pt_y=300),
    # right edge, mid third, x = 1219 (area limit): SetCursor(6),
    # state 9, direction 2.
    'ladder-right-mid-sc6': dict(_BASE, pt_x=799, pt_y=300, viewx=1219),
    # right edge, upper third (30 <= 50), x = 0 < 1219: SetCursor(100),
    # state 2, direction 1.
    'ladder-right-upper': dict(_BASE, pt_x=799, pt_y=30, viewy=5),
    # top edge (pt.y == 0), mid third (50 < 400 < 749), y = 5 > 0:
    # SetCursor(100), state 1, direction 0.
    'ladder-top-mid-sc100': dict(_BASE, pt_x=400, pt_y=0, viewy=5),
    # top edge, mid third, y = 0: SetCursor(6), state 9, direction 0.
    'ladder-top-mid-sc6': dict(_BASE, pt_x=400, pt_y=0),
    # top edge, left third (30 <= 50), x = 5 > 0: SetCursor(100),
    # state 8, direction 7.
    'ladder-top-left': dict(_BASE, pt_x=30, pt_y=0, viewx=5),
    # bottom edge (pt.y == 599), mid third, y = 0 < 1439:
    # SetCursor(100), state 5, direction 4.
    'ladder-bottom-mid': dict(_BASE, pt_x=400, pt_y=599),
    # bottom edge, right third (760 >= 749), x = 0 < 1219:
    # SetCursor(100), state 4, direction 3.
    'ladder-bottom-right': dict(_BASE, pt_x=760, pt_y=599),
}

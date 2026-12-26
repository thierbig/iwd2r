"""0x475600 CGameArea::OnActionButtonClickGround -- the ground
right-click handler.  State 0: if the group changed or the click is
new (pt != m_lastClick), reset m_groupChanged, SetLastClick(pt), and
for a non-empty group read the world's shift key (virtual dispatch),
ClearActions on !shift, then either GroupSetTarget(pt, FORMATION_NONE)
for a single member, or the m_groupMove draw path -- GroupDrawMove(
m_moveDest, formation, 2*m_moveDest - pt) followed by GroupSetTarget(
m_moveDest, ...) -- or GroupSetTarget(pt, formation) straight
(exe 0x475720-0x475858).  State 1: SetLastClick(-1,-1), GetLOSCost of
the click square (pt/16, pt/12) against COST_IMPASSABLE (exe image
byte 0x84d6a3 = 0xff), the pending-cast icon check, UseMagicOnGround,
SetState(0), SetSelectedButton(100), UpdateState (exe 0x475650-0x4756f8).

exe listing (entry 0x475600, thiscall, one stack arg = const CPoint&
pt, void return); ours at CGameArea::OnActionButtonClickGround
(src/CGameArea.cpp:5499), same shape.  Deltas and waivers:

1. Accessor seam: exe inlines every trivial accessor (GetObjectGame
   reads [0x8cf6dc]+0x1c54 at 0x47560e, GetState word [esi+0x1b96]
   0x475607, GetCount byte [group+0x12] 0x475768, GetIconIndex byte
   [esi+0x1b98] 0x4756c0, SetLastClick three stores 0x475752-0x475768
   and 0x475650-0x47566a (the ours-side // NOTE: Uninline. sites),
   SetState word store 0x4756f8, SetSelectedButton dword store
   0x4756ee) while ours calls the real out-of-line bodies (GetState
   src/CInfGame.cpp:12290, SetState 12296, GetIconIndex 12302,
   SetLastClick 12335, ...).  Both sides then read and write only the
   planted game blob in the g2 AUX region ('other' -- invisible under
   the contract), so ours' real accessors run un-stubbed and
   unrecorded over the planted blob (the c475870 delta-1 shape); the
   compared calls are exactly the seven stubbed callees below.  Group
   / buttons / search sub-object pointers come from the same asserted
   offsets on both sides (m_group 0x3884, m_cButtonArray 0x1c78,
   m_search 0x76c).
2. Virtual dispatch seam: exe dispatches GetShiftKey through the
   world object's vtable (mov edx,[ecx] 0x47577f / call [edx+0x44]
   0x475784).  exe side: fake vtable in the AUX region with slot 0x44
   -> the 'shift' stub sentinel (data hole 0x84d6a4, reachable only
   through the planted vtable); ours side: world[0] = ours' own
   compiled ??_7CScreenWorld@@6B@, so ours' call site lands on ours'
   real GetShiftKey address -- the same 'shift' stub.  Both sides
   record exactly one 'shift' call whose return is compared (it
   drives the ClearActions branch; st0-*-shift sets flip it).
3. formation literals verified equal: the single-member path's
   formation comes from the exe image word at 0x8479e8 (= 0x000c)
   vs ours' CAIGroup::FORMATION_NONE = 12 (src/CAIGroup.cpp:19),
   compared in the low 16 bits of the masked 'gst' arg; the draw path
   reads the planted m_curFormation word at CInfGame+0x423c on both
   sides (exe: exe listing 0x4757e5 mov cx,[esi+0x423c], CGameSave
   embedded at 0x423c rel 0; ours: m_gameSave embedded at 0x422c with
   m_curFormation at rel 16 -- base and rel shift cancel, absolute
   address asserted equal in build()).  Sub-dword gst/gdm args are
   masked at their declared widths (VC6 pushes sub-dword params with
   dead high-word garbage); dword args unmasked.
4. The icon arm's legal "none" value is DRIVEN: exe 0x4756ca cmp
   al,0xff / 0x4756cc je 0x4756e9 routes icon 0xff straight into
   UseMagicOnGround, but ours compared BYTE nIconIndex against -1
   (always true for a BYTE) and assert-halted before the cast -- fixed
   to `!= 255` citing 0x4756ca; st1-icon-none proves the fixed arm
   end-to-end.  The genuinely-bad arm (icon not 20/255) stays
   undriven: exe's UtilAssert call RETURNS (0x4756e4 add esp,0x10)
   and 0x4756e7 jmp 0x4756f8 skips UseMagicOnGround but still runs
   SetState/SetSelectedButton/UpdateState, while ours' CUtil::UtilAssert
   is __declspec(noreturn) -- driving it would desync by construction,
   same waiver family as c475870 delta 4.  The switch default (state
   not 0/1) is likewise undriven (exe 0x47563e asserts then returns;
   ours noreturn).
5. 'los' masks every stack arg ([0,0,0,0]): the square CPoint temp and
   nTableIndex live at per-side stack addresses, and the terrain-table
   pointer, while taken from the identical asserted this+0x3fa offset,
   rides in the masked list -- only the BYTE return is compared.
   st1-magic-impassable flips it to 0xff = exe COST_IMPASSABLE image
   byte 0x84d6a3 = ours' CPathSearch::COST_IMPASSABLE = 255
   (src/CPathSearch.cpp:24).  The pt/16 and pt/12 quotients are
   'los' args (masked), so the GRID_SQUARE_SIZE literals ride there
   too; their equality is pinned by the source constants (exe image
   bytes 0x84d6a0/0x84d6a1 = 16/12).
6. Everything else that differs writes only stack temps or the game
   blob ('other'): exe's inlined SetLastClick / SetState /
   SetSelectedButton stores vs ours' real out-of-line bodies, exe's
   [ebx+2] = 0 group-changed reset (0x475745) vs ours' member store,
   exe's [0x851878] (= 0xffffffff) m_lastTarget store vs ours'
   INVALID_INDEX inside SetLastClick.  No exe IMAGE writes on any
   driven path, so there is no exe-only stub family and no IAT seam
   this time.  Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::OnActionButtonClickGround',
    'short': 'CGameArea::OnActionButtonClickGround',
    'exe': 0x475600,
    'ours': 'CGameArea::OnActionButtonClickGround',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'los_orig': 0x547A00,   # CSearchBitmap::GetLOSCost
        'los_ours': ('map', '?GetLOSCost@CSearchBitmap@@QAEEABVCPoint@@PBEAAFE@Z'),
        'umg_orig': 0x5BB980,   # CInfGame::UseMagicOnGround (CPoint by value)
        'umg_ours': ('map', '?UseMagicOnGround@CInfGame@@QAEXVCPoint@@@Z'),
        'clr_orig': 0x408720,   # CAIGroup::ClearActions
        'clr_ours': ('map', '?ClearActions@CAIGroup@@QAEXXZ'),
        'gst_orig': 0x4063E0,   # CAIGroup::GroupSetTarget(CPoint,H,F,0)
        'gst_ours': ('map', '?GroupSetTarget@CAIGroup@@QAEXVCPoint@@HF0@Z'),
        'gdm_orig': 0x407FC0,   # CAIGroup::GroupDrawMove(CPoint,F,0)
        'gdm_ours': ('map', '?GroupDrawMove@CAIGroup@@QAEXVCPoint@@F0@Z'),
        'ups_orig': 0x589100,   # CInfButtonArray::UpdateState
        'ups_ours': ('map', '?UpdateState@CInfButtonArray@@QAEXXZ'),
        'shift_orig': 0x84D6A4,  # sentinel data hole: fake vtable slot
        'shift_ours': ('map', '?GetShiftKey@CScreenWorld@@UAEHXZ'),
        'ua_orig': 0x780C00,    # UtilAssert (exe returns; ours noreturn)
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,  # g_pBaldurChitin (g2 seam)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vtw_ours': ('map', '??_7CScreenWorld@@6B@'),
    },
    'returns': 'void',
}

# exe literals (listing in the docstring; offsets into the CGameArea
# this-window and the CInfGame game blob -- ours' counterparts are
# asserted against these in build()).
EXE_OFF_STATE = 0x1B96        # CInfGame::m_nState word
EXE_OFF_ICON = 0x1B98         # m_iconIndex byte
EXE_OFF_LASTCLICK = 0x4AA6    # m_lastClick CPoint (x, y)
EXE_OFF_GROUP = 0x3884        # embedded CAIGroup
EXE_OFF_CHANGED = 0x2         # CAIGroup::m_groupChanged (group-rel)
EXE_OFF_COUNT = 0x12          # memberList(6) + CPtrList::m_nCount(12)
EXE_OFF_FORMATION = 0x423C    # embedded CGameSave::m_curFormation (rel 0)
EXE_OFF_WORLD = 0x1C88        # CBaldurChitin::m_pEngineWorld
EXE_OFF_MOVEDEST = 0x3EE      # CGameArea::m_moveDest (CPoint)
EXE_OFF_GROUPMOVE = 0x3F6     # m_groupMove
EXE_OFF_TERRAIN = 0x3FA       # m_terrainTable BYTE[16]

THIS_SIZE = 0x800


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2
    import layout

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    pdb = Path(ctx['pdb'])
    inf = layout.our_offsets(pdb, 'CInfGame')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    ga = layout.our_offsets(pdb, 'CGameArea')
    caig = layout.our_offsets(pdb, 'CAIGroup')
    plist = layout.our_offsets(pdb, 'CPtrList')
    gsv = layout.our_offsets(pdb, 'CGameSave')

    o_state = inf['m_nState'][0]
    o_icon = inf['m_iconIndex'][0]
    o_lc = inf['m_lastClick'][0]
    o_group = inf['m_group'][0]
    o_changed = o_group + caig['m_groupChanged'][0]
    o_count = o_group + caig['m_memberList'][0] + plist['m_nCount'][0]
    # ours embeds CGameSave at 0x422c with m_curFormation at rel 16;
    # exe embeds it at 0x423c with the formation at rel 0 -- the
    # absolute CInfGame-relative address is 0x423c on both sides
    # (waiver 3).
    assert gsv['m_curFormation'][0] == 16, hex(gsv['m_curFormation'][0])
    assert inf['m_gameSave'][0] == 0x422C, hex(inf['m_gameSave'][0])
    o_form = inf['m_gameSave'][0] + gsv['m_curFormation'][0]
    o_world = ch['m_pEngineWorld'][0]
    o_dest = ga['m_moveDest'][0]
    o_gmove = ga['m_groupMove'][0]
    o_terr = ga['m_terrainTable'][0]

    # live offsets vs the exe listing (waivers 1 and 3).
    assert o_state == EXE_OFF_STATE, hex(o_state)
    assert o_icon == EXE_OFF_ICON, hex(o_icon)
    assert o_lc == EXE_OFF_LASTCLICK, hex(o_lc)
    assert o_changed == EXE_OFF_GROUP + EXE_OFF_CHANGED, hex(o_changed)
    assert o_count == EXE_OFF_GROUP + EXE_OFF_COUNT, hex(o_count)
    assert o_form == EXE_OFF_FORMATION, hex(o_form)
    assert o_world == EXE_OFF_WORLD, hex(o_world)
    assert o_dest == EXE_OFF_MOVEDEST, hex(o_dest)
    assert o_gmove == EXE_OFF_GROUPMOVE, hex(o_gmove)
    assert o_terr == EXE_OFF_TERRAIN, hex(o_terr)
    for off in (o_dest, o_gmove, o_terr):
        assert off + 4 <= THIS_SIZE, hex(off)

    g2offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None

    this_addr = blk_alloc(THIS_SIZE)
    pt_addr = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, THIS_SIZE,
                [('pt', pt_addr, 8, 'ref')])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    # oversized chitin blob: exe derefs [chitin+0x1c88] (m_pEngineWorld),
    # past g2.CHITIN_SZ.
    chitin = g2.aux_alloc(0x1D00)
    game = g2.aux_alloc(g2.GAME_SZ)
    world = g2.aux_alloc(0x40)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin,
                                    {'tstop': 0, 'tcast': 0}, offs=g2offs)

    w = m.uc.mem_write
    w(pt_addr, struct.pack('<ii', inp['pt_x'], inp['pt_y']))
    w(chitin + EXE_OFF_WORLD, struct.pack('<I', world))

    if side == 'orig':
        # waiver 2: fake world vtable in AUX, slot 0x44 -> the 'shift'
        # sentinel (only reachable through this vtable).
        vt = g2.aux_alloc(0x80)
        w(vt + 0x44, struct.pack('<I', addrs['shift_orig']))
        w(world, struct.pack('<I', vt))
    else:
        # ours plants its own compiled CScreenWorld vftable: its call
        # site and vtable agree by construction, so the virtual (or
        # devirtualized) dispatch lands on ours' real GetShiftKey
        # address = the 'shift' stub target.
        w(world, struct.pack('<I', addrs['vtw_ours']))

    # game blob plants (per side: exe reads at game+off, ours at
    # game+game_pad+off; equal here because game_pad == 0 for this
    # build, but never assumed).  All 'other' -- invisible.
    gexe = (
        (EXE_OFF_STATE, struct.pack('<h', inp['state'])),
        (EXE_OFF_ICON, struct.pack('<B', inp['icon'])),
        (EXE_OFF_LASTCLICK, struct.pack('<ii', inp['lcx'], inp['lcy'])),
        (EXE_OFF_GROUP + EXE_OFF_CHANGED, struct.pack('<I', inp['changed'])),
        (EXE_OFF_GROUP + EXE_OFF_COUNT, struct.pack('<I', inp['count'])),
        (EXE_OFF_FORMATION, struct.pack('<h', inp['formation'])),
    )
    gours = (
        (o_state, struct.pack('<h', inp['state'])),
        (o_icon, struct.pack('<B', inp['icon'])),
        (o_lc, struct.pack('<ii', inp['lcx'], inp['lcy'])),
        (o_changed, struct.pack('<I', inp['changed'])),
        (o_count, struct.pack('<I', inp['count'])),
        (o_form, struct.pack('<h', inp['formation'])),
    )
    for off, data in (gexe if side == 'orig' else gours):
        w(game + (0 if side == 'orig' else game_pad) + off, data)

    # this-window: zero, then plant (offsets asserted equal on both
    # sides, so the canonical baseline is the same on both sides).
    w(this_addr, bytes(THIS_SIZE))
    tplants = (
        (EXE_OFF_MOVEDEST, struct.pack('<ii', inp['dest_x'], inp['dest_y'])),
        (EXE_OFF_GROUPMOVE, struct.pack('<I', inp['groupmove'])),
        # m_terrainTable content is never read ('los' is stubbed and
        # its pointer arg masked) -- left zero.
    )
    canon = bytearray(THIS_SIZE)
    for off, data in tplants:
        w(this_addr + off, data)
        canon[off:off + len(data)] = data
    m.this_init = bytes(canon)

    # --- compared callees (both sides) ---
    # los: CSearchBitmap::GetLOSCost(this=&m_search, const CPoint&,
    # const BYTE*, SHORT&, BOOL) -- all four stack args are pointers/
    # masked values (waiver 5); the BYTE return is compared.
    m.add_stub({'name': 'los', 'kind': 'code', 'addr': addrs['los_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 0x10,
                'arg_masks': [0, 0, 0, 0],
                'default': {'ret': inp['los']}})
    # umg: UseMagicOnGround(CPoint by value) -- pt dwords compared.
    m.add_stub({'name': 'umg', 'kind': 'code', 'addr': addrs['umg_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': 0}})
    # clr: ClearActions() -- presence/absence is the shift witness.
    m.add_stub({'name': 'clr', 'kind': 'code', 'addr': addrs['clr_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    # gst: GroupSetTarget(CPoint, BOOL, SHORT formation, CPoint).
    m.add_stub({'name': 'gst', 'kind': 'code', 'addr': addrs['gst_' + side],
                'conv': 'thiscall', 'nargs': 6, 'pop': 0x18,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFF,
                              0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': 0}})
    # gdm: GroupDrawMove(CPoint, SHORT formation, CPoint).
    m.add_stub({'name': 'gdm', 'kind': 'code', 'addr': addrs['gdm_' + side],
                'conv': 'thiscall', 'nargs': 5, 'pop': 0x14,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFF,
                              0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': 0}})
    # ups: CInfButtonArray::UpdateState() -- end of the state-1 path.
    m.add_stub({'name': 'ups', 'kind': 'code', 'addr': addrs['ups_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    # shift: GetShiftKey through the world vtable (waiver 2); the
    # return drives ClearActions.
    m.add_stub({'name': 'shift', 'kind': 'code',
                'addr': addrs['shift_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['shift']}})
    # ua: noreturn on both sides (waiver 4); never driven by these sets.
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True,
                'default': {'ret': 0}})
    return m


_BASE = dict(state=0, changed=0, lcx=0x111, lcy=0x222, pt_x=100,
             pt_y=150, count=1, shift=0, groupmove=1, dest_x=300,
             dest_y=250, formation=2, icon=0x14, los=0x10)

SETS = {
    # state 0, count 1, no shift: ClearActions then GroupSetTarget(pt,
    # bShift=0, FORMATION_NONE, (-1,-1)) -- the exe reads formation
    # from image word 0x8479e8 (= 0x000c), ours from the
    # CAIGroup::FORMATION_NONE constant (waiver 3).
    'st0-single-noshift': dict(_BASE),
    # state 0, count 3, shift: no ClearActions, GroupDrawMove over
    # m_moveDest with cursor = 2*m_moveDest - pt = (500,350), then
    # GroupSetTarget(m_moveDest, 1, formation, (500,350)).
    'st0-multi-shift-draw': dict(_BASE, count=3, shift=1),
    # state 0, count 3, shift, m_groupMove zero: straight
    # GroupSetTarget(pt, 1, formation, (-1,-1)).
    'st0-multi-shift-nomove': dict(_BASE, count=3, shift=1,
                                   groupmove=0),
    # same click (pt == m_lastClick), unchanged group: the early exit
    # -- zero calls on both sides.
    'st0-sameclick-exit': dict(_BASE, lcx=100, lcy=150),
    # same click but m_groupChanged set: the disjunct alone proceeds
    # (single member, shift set -> no ClearActions).
    'st0-changed-single': dict(_BASE, lcx=100, lcy=150, changed=1,
                               shift=1),
    # empty group: passes the click gate but exits at the count gate
    # BEFORE the shift dispatch -- zero calls, no 'shift' recorded
    # (pins the gate order on ours' side).
    'st0-empty-group': dict(_BASE, lcx=100, lcy=150, changed=1,
                            shift=1, count=0),
    # state 1 (cast pending): GetLOSCost 0x10 (< COST_IMPASSABLE),
    # icon 20 ok -> UseMagicOnGround(pt), SetState(0),
    # SetSelectedButton(100), UpdateState.
    'st1-magic-ok': dict(_BASE, state=1, los=0x10),
    # state 1 with the los return flipped to COST_IMPASSABLE (0xff =
    # exe image byte 0x84d6a3 = ours' CPathSearch::COST_IMPASSABLE):
    # exits right after GetLOSCost -- the 'los' flip witness.
    'st1-magic-impassable': dict(_BASE, state=1, los=0xFF),
    # state 1 with the legal "no icon" value 0xff: exe 0x4756ca routes
    # it into the cast; ours pre-fix assert-halted (BYTE != -1 always
    # true) -- drives the fixed arm (waiver 4).
    'st1-icon-none': dict(_BASE, state=1, icon=0xFF, los=0x10),
}

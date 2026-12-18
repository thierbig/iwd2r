"""CGameArea::OnFormationButtonDown (exe 0x476680) vs ours.

exe decode (0x476680, thiscall ret 4, one arg = const CPoint& pt):

- entry inlines gameState: [0x8CF6DC] g_pBaldurChitin -> +0x1C54
  m_pObjectGame -> word +0x1B96 m_nState (read early, test deferred).
- GetWorldCoordinates 0x5CDFC0 (ecx = this+0x4CC m_cInfinity, sret
  scratch + &pt) runs unconditionally before any guard; the exe derefs
  EAX as the sret pointer right after each call (0x47674D mov
  ecx,[eax] after the FIXME re-call), so the stub hands back stack
  arg 0 ('ret': 'arg0' -- machine.py normalizes both sides' slots to
  'STACK*' in the call stream).
- guards (fail -> 0x4767D4 end, NO stores): pt.x >= [esi+0x514],
  pt.x < [esi+0x51C], pt.y >= [esi+0x518], pt.y < [esi+0x520]
  (rViewPort left/right/top/bottom), then test bx (state) != 0.
- 0x4766xx: cmp [esi+0x3DC] (m_selectSquare.left), -1; jne 0x4767C1
  (-9 arm).  Inlined PointToTile: world.y / byte [0x84EDD7]
  (SQUARE_SIZEY), imul word [esi+0x866] (m_visibility.m_nWidth),
  world.x / byte [0x84EDD6] (SQUARE_SIZEX), add, movsx -> push tile
  (width multiplies the y quotient; the sum equals ours'
  x/SIZEX + m_nWidth * y/SIZEY);
  lea ecx,[esi+0x860]; IsTileExplored 0x553BD0; test al,al; je
  0x4767C1 (-9 arm).
- hit path: SECOND GetWorldCoordinates 0x5CDFC0 (0x476748 -- the
  source's FIXME-faithful re-call) -> stores to m_moveDest
  [esi+0x3EE]/[esi+0x3F2] (0x47674F/0x476758) BEFORE the count/cursor
  tests.
- 0x47676A byte [m_pGame+0x3896] (= m_group 0x3884 + 0x12: the MFC
  CPtrList m_nCount low byte inside CAIGroup::GetCount, inlined by the
  exe compiler); test bl,bl; jbe 0x4767D4 (count == 0 -> end, NO
  stores, but moveDest keeps the second-GWC values).
- 0x47677A cmp dword [[bc+0x1C50]+0x9F6] (CInfCursor::m_nCurrentCursor), 4;
  FINDING (fixed in fix(CGameArea::OnFormationButtonDown 0x476680)):
  0x476781 jne 0x4767AD lands on the shared tail pop edi / mov dword
  [esi+0x3F6],1 -- the exe stores m_groupMove = 1 WITHOUT calling
  GroupDrawMove when the cursor != 4.  Ours nested the store inside
  the cursor == 4 branch and stored nothing.
- cursor == 4: GroupDrawMove 0x407FC0 on ecx = [esi+0x234]+0x3884
  (&m_group) with 5 stack dwords = dest.x, dest.y (second-GWC values),
  formation zero-extended from word [m_pGame+0x423C]
  (m_gameSave 0x422C + m_curFormation +0x10), then CPoint(-1,-1)
  (pushed -1, -1); pop 0x14.  Falls into 0x4767AD -> m_groupMove = 1.
- else-arm 0x4767C1: -9/-9 into [esi+0x3EE]/[esi+0x3F2] (m_moveDest),
  fall through to the end (no groupmove store).

Stub plan: GetWorldCoordinates (sret CPoint BOTH sides -- TWO
rets_writes entries consumed one per call (machine.py per-call
counter), the hit path calls it twice, and spec-level 'ret': 'arg0'
returns each call's own sret slot), IsTileExplored and GroupDrawMove
stubbed both sides (exe at the listing addresses above, ours via map).
CAIGroup::GetCount is stubbed OURS side only with inline_ok (c534c10
rule): the exe inlines the MFC CPtrList m_nCount byte read, and
CPtrList is not in ours' pdb so the real GetCount chain cannot be
layout-seeded; inline_ok drops the record from the compare
(machine.py filters flagged records on both sides).  PointToTile runs
REAL on ours (pure arithmetic; the exe inlines the same div/imul/add,
so no call exists on either side).  GetState, GetGroup, GetGameSave,
GetObjectGame and GetObjectCursor run REAL on ours (trivial field
getters, c4767e0 rule); ours' count byte and formation word are seeded
through m_gameSave->m_curFormation instead of exe-literal offsets.
Square sizes are seeded 32/32 (exe bytes 0x84EDD6 = SQUARE_SIZEX
(x divisor) / 0x84EDD7 = SQUARE_SIZEY (y divisor), both really 32;
first run proved the axis assignment empirically: with D6=16/D7=32
the exe computed (768/32)*64 + 1024/16 = 1600 vs ours 1568).  ours'
SQUARE_SIZEX/SIZEY are same-TU `const BYTE = 32` definitions in
CVisibility.cpp, so ours' compiler folds them into PointToTile --
seeding ours' static storage is a no-op and the exe byte seeds MUST
be 32/32 to match (distinct-value pinning impossible).  All
CInfGame/CGameArea/CBaldurChitin/CInfCursor/CVisibilityMap offsets
are layout-resolved on ours and probe-equal to the exe literals in
_EXE_OFFS.
"""

from struct import pack

CASE = {
    'name': 'CGameArea::OnFormationButtonDown',
    'short': 'c476680',
    'exe': 0x476680,
    'ours': 'CGameArea::OnFormationButtonDown',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x880,     # covers m_visibility 0x860 + m_nWidth 0x866
    'members': [],
    'field_mapped': False,
    'extra': {
        'gwc_orig': 0x5CDFC0,
        'gwc_ours': ('map', '?GetWorldCoordinates@CInfinity@@'
                     'QAE?AVCPoint@@ABV2@@Z'),
        'vis_orig': 0x553BD0,
        'vis_ours': ('map', '?IsTileExplored@CVisibilityMap@@QAEEH@Z'),
        'gdm_orig': 0x407FC0,
        'gdm_ours': ('map', '?GroupDrawMove@CAIGroup@@'
                     'QAEXVCPoint@@F0@Z'),
        # ours side only (inline_ok stub); 'map' resolves against ours'
        # map regardless of side, so no orig entry exists.
        'gc_ours': ('map', '?GetCount@CAIGroup@@QAEEXZ'),
        'sqx_orig': 0x84EDD6,   # exe SQUARE_SIZEX byte (x divisor)
        'sqx_ours': ('map', '?SQUARE_SIZEX@CVisibilityMap@@2EB'),
        'sqy_orig': 0x84EDD7,   # exe SQUARE_SIZEY byte (y divisor)
        'sqy_ours': ('map', '?SQUARE_SIZEY@CVisibilityMap@@2EB'),
        'gpbc_orig': 0x8CF6DC,
        'gpbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    'movedest': 0x3EE,    # 0x47674F .x / 0x476758 .y (+0x3F2) stores
    'groupmove': 0x3F6,   # 0x4767AE store 1
    'selsq': 0x3DC,       # cmp [esi+0x3dc],-1
    'pgame': 0x234,       # 0x476783 mov ecx,[esi+0x234]
    'rvleft': 0x514,      # 0x4766xx rViewPort.left
    'rvtop': 0x518,
    'rvright': 0x51C,
    'rvbottom': 0x520,
    'vis': 0x860,         # 0x47672D lea ecx,[esi+0x860]
    'viswidth': 0x866,    # 0x47671C imul cx,word [esi+0x866]
    'pobjgame': 0x1C54,   # 0x476764 mov edx,[ecx+0x1c54]
    'state': 0x1B96,      # word read at entry
    'pcursor': 0x1C50,    # 0x476774 mov ecx,[ecx+0x1c50]
    'curcur': 0x9F6,      # 0x47677A cmp dword [ecx+0x9f6],4
    'groupcount': 0x3896, # 0x47676A byte [edx+0x3896] (m_group+0x12)
    'formation': 0x423C,  # 0x476793 mov dx,word [ecx+0x423c]
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        ig = layout.our_offsets(pdb, 'CInfGame')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        cu = layout.our_offsets(pdb, 'CInfCursor')
        gs = layout.our_offsets(pdb, 'CGameSave')
        off = {
            'movedest': ga['m_moveDest'][0],
            'groupmove': ga['m_groupMove'][0],
            'selsq': ga['m_selectSquare'][0],
            'pgame': ga['m_pGame'][0],
            'rvleft': layout.nested_offset(pdb, 'CGameArea',
                                           ('m_cInfinity', 'rViewPort')),
            'vis': ga['m_visibility'][0],
            'viswidth': layout.nested_offset(pdb, 'CGameArea',
                                             ('m_visibility', 'm_nWidth')),
            'pobjgame': bc['m_pObjectGame'][0],
            'state': ig['m_nState'][0],
            'pcursor': bc['m_pObjectCursor'][0],
            'curcur': cu['m_nCurrentCursor'][0],
            # ours' formation is reached through the real GetGameSave()
            # getter, which returns &m_gameSave: m_gameSave is an
            # EMBEDDED CGameSave (static_assert offsetof == 0x422C), so
            # the word lives at m_pGame + gamesave + formation.
            'gamesave': ig['m_gameSave'][0],
            'formation': gs['m_curFormation'][0],
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    npt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pt', npt, 8, 'ref')])
    m.uc.mem_write(npt, pack('<ii', inp['ptx'], inp['pty']))

    chitin = BLK_LO + 0x2000
    cg = BLK_LO + 0x4000
    cursor = BLK_LO + 0x6000
    m.uc.mem_write(addrs['gpbc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['pobjgame'], pack('<I', cg))
    m.uc.mem_write(chitin + off['pcursor'], pack('<I', cursor))
    m.uc.mem_write(cg + off['state'], pack('<h', inp['state']))
    if side == 'orig':
        # exe inlines the count byte (MFC CPtrList m_nCount low byte at
        # m_group+0x12) and the formation word (m_gameSave+0x10).
        m.uc.mem_write(cg + off['groupcount'],
                       pack('<B', inp['groupcount']))
        m.uc.mem_write(cg + off['formation'],
                       pack('<h', inp['formation']))
    else:
        # ours reads the count through the inline_ok stub (no MFC seed
        # possible) and the formation through the real GetGameSave(),
        # which returns &m_gameSave -- m_gameSave is an EMBEDDED
        # CGameSave, so the word is seeded inside the cg block.
        m.uc.mem_write(cg + off['gamesave'] + off['formation'],
                       pack('<h', inp['formation']))
    m.uc.mem_write(cursor + off['curcur'], pack('<i', inp['cursor']))

    m.set_this(off['pgame'], pack('<I', cg))
    m.set_this(off['selsq'], pack('<i', inp['selleft']))
    m.set_this(off['movedest'], pack('<ii', 77, 88))
    m.set_this(off['groupmove'], pack('<I', 0))
    m.set_this(off['rvleft'], pack('<iiii', inp['rvl'], inp['rvt'],
                                   inp['rvr'], inp['rvb']))
    m.set_this(off['viswidth'], pack('<h', inp['visw']))
    # Square sizes: exe bytes 0x84EDD6 (SQUARE_SIZEX, x divisor) /
    # 0x84EDD7 (SQUARE_SIZEY, y divisor), ours' two statics via map.
    # Both seeds are 32: ours' consts are same-TU const BYTE = 32,
    # compile-time folded into ours' PointToTile, so the exe byte reads
    # must see the same values ours' folded constants hold.
    m.uc.mem_write(addrs['sqx_' + side], pack('<B', 32))
    m.uc.mem_write(addrs['sqy_' + side], pack('<B', 32))

    m.add_stub({
        'name': 'CInfinity::GetWorldCoordinates', 'kind': 'func',
        'addr': addrs['gwc_' + side], 'conv': 'thiscall', 'nargs': 2,
        'pop': 8,
        # arg0 = this+0x4CC on both sides (exact); arg1 = each side's own
        # stack sret scratch (masked); arg2 = the shared pt block (exact).
        'arg_masks': [None, 0, None],
        'default': {'ret': 0},
        # exe derefs EAX as the sret pointer right after each call
        # (0x47674D mov ecx,[eax] after the FIXME re-call), so hand back
        # stack arg 0 -- each call's own sret slot.
        'ret': 'arg0',
        # the hit path calls it TWICE (entry + FIXME re-call); both
        # return the same world point.  rets_writes entries are consumed
        # one per call (machine.py per-call counter, exhausting to none).
        'rets_writes': [[(0, [(inp['wmx'], 4), (inp['wmy'], 4)])],
                        [(0, [(inp['wmx'], 4), (inp['wmy'], 4)])]],
    })
    m.add_stub({
        'name': 'CVisibilityMap::IsTileExplored', 'kind': 'func',
        'addr': addrs['vis_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4,
        # arg0 = &m_visibility on both sides (exact); arg1 = tile index
        # (exact -- world/square-size/width are all seeded equal and
        # ours' real PointToTile runs the exe's inlined arithmetic).
        'arg_masks': [None, None],
        'default': {'ret': inp['explored']},
    })
    m.add_stub({
        'name': 'CAIGroup::GroupDrawMove', 'kind': 'func',
        'addr': addrs['gdm_' + side], 'conv': 'thiscall', 'nargs': 6,
        'pop': 0x14,
        # this=&m_group + CPoint dest (2) + SHORT formation (the exe
        # zero-extends the word; seeds stay positive so both extensions
        # agree) + CPoint(-1,-1).  All exact.
        'arg_masks': [None, None, None, None, None, None],
        'default': {'ret': 0},
    })
    if side == 'ours':
        # exe inlines the count read (byte [m_group+0x12], MFC CPtrList
        # m_nCount low byte -- CPtrList is not in ours' pdb, so the real
        # GetCount chain can't be layout-seeded).  c534c10 rule: stub
        # ours side only with inline_ok so the record drops out of the
        # calls compare (machine.py filters flagged records both sides).
        m.add_stub({
            'name': 'CAIGroup::GetCount', 'kind': 'func',
            'addr': addrs['gc_ours'], 'conv': 'thiscall', 'nargs': 0,
            'pop': 0, 'arg_masks': [None],
            'default': {'ret': inp['groupcount']},
            'inline_ok': True,
        })
    return m


_SETS_BASE = {
    'ptx': 600, 'pty': 400,
    'state': 0,
    'selleft': -1,
    'explored': 1,
    'groupcount': 3,
    'cursor': 4,
    'formation': 5,
    'visw': 64,
    'wmx': 1024, 'wmy': 768,
    'rvl': 100, 'rvt': 50, 'rvr': 1300, 'rvb': 750,
}

SETS = {
    # Hit arm: all guards pass, cursor 4 -> GroupDrawMove(dest=(wmx,wmy),
    # formation 5, (-1,-1)) then the shared m_groupMove=1 store.
    'hit-full': dict(_SETS_BASE),
    # Count boundary 1 (jbe tests the zero byte only).
    'count-one': {**_SETS_BASE, 'groupcount': 1},
    # FINDING PIN (fixed): cursor != 4 -> NO GroupDrawMove, but the exe's
    # shared tail still stores m_groupMove=1 (0x476781 jne 0x4767AD ->
    # 0x4767AE).  Ours used to skip the store entirely.
    'finding-cursor-not4': {**_SETS_BASE, 'cursor': 9},
    # count 0 -> jbe 0x4767D4: m_moveDest written by the second GWC, no
    # groupmove store, no GroupDrawMove.
    'group-zero': {**_SETS_BASE, 'groupcount': 0},
    # Unexplored tile -> -9/-9 arm; the IsTileExplored record (arg =
    # 1024/32 + 64*(768/32) = 1568) is still compared.
    'unexplored': {**_SETS_BASE, 'explored': 0},
    # selectSquare.left != -1 -> short-circuit: NO IsTileExplored call
    # on either side, -9/-9 arm.
    'selsq-set': {**_SETS_BASE, 'selleft': 5},
    # Viewport bounds: exactly one GWC call, no stores.
    'pt-left': {**_SETS_BASE, 'ptx': 99},
    'pt-right': {**_SETS_BASE, 'ptx': 1300},
    'pt-top': {**_SETS_BASE, 'pty': 49},
    'pt-bottom': {**_SETS_BASE, 'pty': 750},
    # gameState != 0 -> no stores.
    'state-three': {**_SETS_BASE, 'state': 3},
}

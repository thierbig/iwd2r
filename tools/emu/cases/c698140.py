"""0x698140 CUIControlButtonWorldDeathLoad::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module (3 seeds + 4 steered); they
reach 23 of the 30 basic blocks of the original, all EQUAL.

Steered:
- 0x698153 UTIL_ASSERT(pWorld != NULL) (exe line 12190, ours
  src/CScreenWorld.cpp:7017) via world-null (chitin.m_pEngineWorld: 0).
- 0x698182 UTIL_ASSERT(pGame != NULL) (line 12195, ours 7023) via
  game-null (chitin.m_pObjectGame: 0).
- 0x6981BF UTIL_ASSERT(pLoad != NULL) (line 12208, ours 7029) via
  load-null (chitin.m_pEngineLoad: 0).
- the multiplayer branch (0x6981e7 guards: inlined GetSessionOpen
  reads [g_pChitin+0x1032] == cNetwork.m_bConnectionEstablished
  0x952+0x6e0; m_bArbitrationLockStatus is read inlined at
  [pGame+0x1c42] == m_multiplayerSettings.m_bArbitrationLockStatus
  0x1bb2+0x90) via mp-open, which runs the GetFixedOrderCharacterId
  loop on both sides: ObjectControlRequest 0x430980 (mixed valid ids
  and one INVALID_INDEX skip), ObjectControl 0x430c50,
  SetArbitrationLockAllowInput 0x519170, SetArbitrationLockStatus
  0x519120, DestroyGame 0x59fb50 -- EQUAL.

Missed, classified:
- 0x698168/0x698197/0x6981D4 dead tails behind the noreturn
  UtilAssert 0x780C00 call sites 0x698153/0x698182/0x6981BF.
- 0x698226/0x69823E the inlined GetFixedOrderCharacterId nSlot >= 6
  defensive arms (the bound check is emitted twice); the loop counter
  bl runs 0..5 (inc bl / cmp bl,6 / jb), so both arms never execute.
- 0x698234/0x69824C mid-block fall-throughs inside the blocks that
  start at 0x69822A/0x698242; the only jumps into them live in the
  dead 0x698226/0x69823E arms, so they are never UC_HOOK_BLOCK block
  starts -- mp-open executes both (the INVALID_INDEX compare at
  0x698234 and the push at 0x69824C feed the ObjectControlRequest
  stream above) but the block census cannot credit them.
"""
import world

CASE = world.case(0x698140, 379, 'CUIControlButtonWorldDeathLoad', 'CUIControlButtonWorldDeathLoad::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 10},
    'world-null': {'seed': 6, 'set': {'chitin.m_pEngineWorld': 0}},
    'game-null': {'seed': 6, 'set': {'chitin.m_pObjectGame': 0}},
    'load-null': {'seed': 6, 'set': {'chitin.m_pEngineLoad': 0}},
    'mp-open': {'seed': 6,
                'set': {'chitin.cNetwork.m_bConnectionEstablished': 1,
                        'chitin.m_pObjectGame.m_multiplayerSettings.m_bArbitrationLockStatus': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

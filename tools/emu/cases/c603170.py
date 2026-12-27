"""0x603170 CUIControlButtonConnectionLoadGame::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 32
basic blocks of the original (27 with the assert set below).
assert-pconnection-null fires the assert at 0x60319C (line 7491,
pConnection != NULL) on both sides via chitin.m_pEngineConnection: 0.
Still missed, and why:
- 0x60324F/0x603276: the pPanel != NULL (7518) / pButton != NULL (7520)
  asserts need CUIManager::GetPanel(6) / CUIPanel::GetControl(10) to
  return NULL.  Both are really executed over the planted panel list --
  nested-path ret pins ('chitin.m_pEngineConnection+0x30.GetPanel(0x6)',
  '....GetControl(0xa)', with and without '.ret') and the manager's
  m_bInitialized: 0 are silent no-ops, so no spelling found this pass.
- 0x6031B1/0x603264/0x60328B: dead add esp,0x10 tails behind the
  noreturn UtilAssert 0x780c00 of the three asserts.
"""
import world

CASE = world.case(0x603170, 517, 'CUIControlButtonConnectionLoadGame', 'CUIControlButtonConnectionLoadGame::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
    'assert-pconnection-null': {'seed': 5, 'set': {'chitin.m_pEngineConnection': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

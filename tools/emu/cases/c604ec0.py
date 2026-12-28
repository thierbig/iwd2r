"""0x604EC0 CUIControlTextDisplayConnection604E90::OnItemSelected, in a made-up world (tools/emu/world.py).

7 sets; they reach 10 of the 12 basic blocks of the original.
- guid-true: GetSessionGUID#0.ret=1 opens the TRUE arm 0x604f3d (the 16-byte
  m_sessionGuid copy to pConnection+0x47a).
- panel-null: GetPanel(0x5) = 0 fires the UTIL_ASSERT(pPanel != NULL) block
  0x604f09 (line 5291). Without the pPanel fix ours crashed there
  (UC_ERR_READ_UNMAPPED reading pPanel->m_nID); the exe asserts instead.
- engine-null: m_pEngineConnection = 0 fires UTIL_ASSERT(pConnection != NULL)
  block 0x604ed4 (line 8876).
0x604ee9/0x604f1e are the dead add-esp tails behind the noreturn UtilAssert
0x780c00 calls of the two assertions -- unreachable.
"""
import world

CASE = world.case(0x604EC0, 177, 'CUIControlTextDisplayConnection604E90', 'CUIControlTextDisplayConnection604E90::OnItemSelected')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'guid-true': {'seed': 0, 'set': {'GetSessionGUID#0.ret': 1}},
    'panel-null': {'seed': 0, 'set': {'chitin.m_pEngineConnection+0x30.GetPanel(0x5)': 0}},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineConnection': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

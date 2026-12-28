"""0x5D4190 CScreenChapter::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

11 sets; they reach 37 of the 39 basic blocks of the original.
- engine-null: chitin.m_pObjectGame = 0 fires the UTIL_ASSERT(pGame != NULL)
  block 0x5d41a6 (line 1086).
- state-4-text-null / state-4-text-live: m_nEngineState = 4 drives the
  inlined StopText copy, m_pTextList = 0 adds its skip arm and the shared
  SelectEngine tail 0x5d4253.
0x5d41bb is the dead add-esp,0x10 tail behind the noreturn UtilAssert
0x780c00 of the 1086 assertion -- unreachable.
0x5d4356 is the failed-new arm (operator new returns NULL, AddMessage(NULL,
FALSE) + Sleep(25) still run); ours' throwing new cannot produce it.
"""
import world

CASE = world.case(0x5D4190, 486, 'CScreenChapter', 'CScreenChapter::OnDoneButtonClick', real=('CScreenChapter::StopText',))

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 3, 'set': {'IsSoundPlaying#0.ret': 1}},
    'draw-4': {'seed': 22},
    'draw-5': {'seed': 2, 'set': {'this.m_nEngineState': 3}},
    'draw-6': {'seed': 10},
    'draw-7': {'seed': 12},
    'engine-null': {'seed': 3, 'set': {'chitin.m_pObjectGame': 0}},
    'state-4-text-null': {'seed': 3, 'set': {'this.m_nEngineState': 4, 'this.m_pTextList': 0}},
    'state-4-text-live': {'seed': 3, 'set': {'this.m_nEngineState': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

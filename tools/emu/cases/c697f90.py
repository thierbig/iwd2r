"""0x697F90 CUIControlButtonClock::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 8 basic
blocks of the original.
paused pins chitin.pActiveEngine equal to chitin.m_pEngineWorld so the
three-way active-engine comparison matches and CScreenWorld::TogglePauseGame
(0x68dfd0) runs (0x697FDB); world-null pins m_pEngineWorld to NULL so the
pWorld != NULL assertion (0x2dc9, line 11721) fires at 0x697FA0.
The only unreached block is 0x697FB5, the dead add esp,0x10 tail behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x697F90, 92, 'CUIControlButtonClock', 'CUIControlButtonClock::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'paused': {'seed': 0, 'set': {'chitin.m_pEngineWorld': 0x20030100, 'chitin.pActiveEngine': 0x20030100}},
    'world-null': {'seed': 0, 'set': {'chitin.m_pEngineWorld': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

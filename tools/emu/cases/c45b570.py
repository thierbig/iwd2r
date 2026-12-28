"""0x45B570 CTimerWorld::IsNight, in a made-up world (tools/emu/world.py).

6 sets; they reach all 4 basic blocks of the original.  draw-3..5 pin
m_gameTime: the drawn seeds all land in the night half, so 0x45b58a
(the FALSE return, day time) was never run; draw-4/5 hold the exact
TIME_NIGHT / TIME_DAWN-1 edges (jae 0x45b580 vs jb 0x45b588).
"""
import world

CASE = world.case(0x45B570, 35, 'CTimerWorld', 'CTimerWorld::IsNight', ours=('map', '?IsNight@CTimerWorld@@QAEEXZ'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0, 'set': {'this.m_gameTime': 50000}},   # day: FALSE arm 0x45b58a
    'draw-4': {'seed': 0, 'set': {'this.m_gameTime': 99000}},   # == TIME_NIGHT: jae 0x45b580
    'draw-5': {'seed': 0, 'set': {'this.m_gameTime': 27000}},   # == TIME_DAWN: jb 0x45b588 NOT taken -> FALSE arm
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

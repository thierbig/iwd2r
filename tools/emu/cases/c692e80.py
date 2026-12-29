"""0x692E80 CScreenWorld::StopDeath, in a made-up world (tools/emu/world.py).

5 sets; they reach 26 of the 27 basic blocks of the original.
draw-4 plants chitin.m_pObjectGame = 0 (the exe reads it at
[chitin+0x1c54] first), so both sides fire the pGame != NULL assert at
0x692E93 (id 0x1eff, InfScreenWorld.cpp line 7935) and end EQUAL(assert).
No set reaches 0x692EA8: it is only the add esp,0x10 tail behind the
noreturn CUtil::UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x692E80, 325, 'CScreenWorld', 'CScreenWorld::StopDeath')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 31, 'set': {'chitin.m_pObjectGame': 0,}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

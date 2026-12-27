"""0x66A400 CScreenSpellbook::DrawFlash, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 17 of the 18
basic blocks of the original.
draw-6 plants chitin.pActiveEngine = 0 so the exe's inlined
GetCurrentVideoMode NULL arm at 0x66A41F runs (with
m_pFlashCurrentSpell = 0 the flash body stays skipped).
The last miss 0x66A521 is the dead add esp,0x10 tail behind the
noreturn UtilAssert 0x780C00 (the assert arm 0x66A50B itself fires
with BKRender stubbed FALSE).
"""
import world

CASE = world.case(0x66A400, 307, 'CScreenSpellbook', 'CScreenSpellbook::DrawFlash')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 0, 'set': {'this.m_pFlashCurrentSpell': 0}},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 5},
    'draw-6': {'seed': 4, 'set': {'chitin.pActiveEngine': 0,
                                  'this.m_pFlashCurrentSpell': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x5D4CF0 CUIControlButtonChapterReplay::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 search draws reach 11 of the 13 basic blocks of the original.
'pchapter-null' plants chitin.m_pEngineChapter = 0 and drives the
pChapter-null assert at 0x5D4D18 (both sides terminate in assert()); the
last miss is the dead `add esp,0x10` tail 0x5D4D2D behind the noreturn
UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5D4CF0, 230, 'CUIControlButtonChapterReplay', 'CUIControlButtonChapterReplay::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'pchapter-null': {'seed': 1, 'set': {'chitin.m_pEngineChapter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

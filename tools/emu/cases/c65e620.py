"""0x65E620 CUIControlButtonSaveSave::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 5
basic blocks of the original. assert-null plants chitin.m_pEngineSave
(exe [chitin+0x1c7c] read at 0x65e626) to 0 so both sides fire the
pSave!=NULL assert at 0x65e643 (InfScreenSave.cpp:2912) and end
EQUAL(assert); the 1 miss (0x65e648) is the dead add esp,0x10 behind
noreturn UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x65E620, 62, 'CUIControlButtonSaveSave', 'CUIControlButtonSaveSave::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # fire the pSave!=NULL assert (exe tests [chitin+0x1c7c] at 0x65e62c)
    'assert-null': {'seed': 0, 'set': {'chitin.m_pEngineSave': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

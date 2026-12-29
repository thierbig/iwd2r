"""0x65F840 CUIControlButtonSaveError::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original. assert-null plants chitin.m_pEngineSave
(exe [chitin+0x1c7c] read at 0x65f85e) to 0 so both sides fire the
pSave!=NULL assert at 0x65f87b (InfScreenSave.cpp:3617) and end
EQUAL(assert); the 1 miss (0x65f880) is the dead add esp,0x10 behind
noreturn UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x65F840, 168, 'CUIControlButtonSaveError', 'CUIControlButtonSaveError::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # fire the pSave!=NULL assert (exe tests [chitin+0x1c7c] at 0x65f864)
    'assert-null': {'seed': 0, 'set': {'chitin.m_pEngineSave': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

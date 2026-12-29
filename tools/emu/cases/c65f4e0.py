"""0x65F4E0 CUIControlButtonSavePopupDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original. assert-null plants chitin.m_pEngineSave
(exe [chitin+0x1c7c] read at 0x65f4e6) to 0 so both sides fire the
pSave!=NULL assert at 0x65f4f0 (InfScreenSave.cpp:3508) and end
EQUAL(assert); --one proves the arm runs (UtilAssert line 0xdb4) but
the block counter cannot credit it (mid-TB fallthrough behind the
not-taken jne 0x65f4ee), and 0x65f505 is the dead add esp,0x10 behind
noreturn UtilAssert 0x780c00.

Side-by-side vs src/CScreenSave.cpp:2132: exe mov esi,[eax+0x1c7c]
test->jne 0x65f508, assert 0x65f4f0 push 0xdb4=3508 file 0x8b47b8,
then mov ecx,esi call 0x65b6a0 OnDoneButtonClick == ours
pSave->OnDoneButtonClick().
"""
import world

CASE = world.case(0x65F4E0, 51, 'CUIControlButtonSavePopupDone', 'CUIControlButtonSavePopupDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # fire the pSave!=NULL assert (exe tests [chitin+0x1c7c] at 0x65f4ec)
    'assert-null': {'seed': 0, 'set': {'chitin.m_pEngineSave': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

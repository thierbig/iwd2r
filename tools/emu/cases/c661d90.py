"""0x661D90 CScreenSinglePlayer::UpdateMainPanel, in a made-up world (tools/emu/world.py).

10 sets (6 found by the search in that module, 4 made by hand); they
reach 20 of the 24 basic blocks of the original. panel-null /
btn-modify-null / btn-done-null pin the stubbed GetPanel(0) /
GetControl(0x2b) / GetControl(0x1c) rets to 0 and fire the 0x661DA5,
0x661E18 and 0x661E4E assertions (EQUAL(assert) both sides).
settings-null binds the __LINE__: 1667 assertion at 0x661DF0: the exe
inlines CInfGame::GetMultiplayerSettings (`add ecx,0x1bb2` at
0x661DE7), ours calls 0x453060 -- so the case runs that getter FOR REAL
on our side (real= below) and pins the game pointer to 0xFFFFE44E, the
one value for which game + 0x1BB2 is NULL: both sides assert (1667 in
the exe, 1021 in ours). modify-off / done-off / both-off flip the
stubbed IsModifyButtonClickable 0x663640 and IsMainDoneButtonClickable
0x661860 answers to 0: each answer is only handed on to
CUIControlButton::SetEnabled 0x4D57C0, compared as a call.
Still unreached: the four dead `add esp,0x10` tails 0x661DBA, 0x661E06,
0x661E2D, 0x661E63 after each noreturn 0x780C00 assert call.
Not tested here: the six UpdateMainPanelCharacter 0x662170 calls run as
stubs (own case); the two clickable tests run as stubs (own cases).
"""
import world

CASE = world.case(0x661D90, 233, 'CScreenSinglePlayer', 'CScreenSinglePlayer::UpdateMainPanel', real=('CInfGame::GetMultiplayerSettings',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'panel-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x0)': 0,
    }},
    'btn-modify-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x0).GetControl(0x2b)': 0,
    }},
    'btn-done-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x0).GetControl(0x1c)': 0,
    }},
    'settings-null': {'seed': 0, 'set': {
        'chitin.m_pObjectGame': 0xFFFFE44E,
    }},
    'modify-off': {'seed': 0, 'set': {
        'IsModifyButtonClickable#0.ret': 0,
    }},
    'done-off': {'seed': 0, 'set': {
        'IsMainDoneButtonClickable#0.ret': 0,
    }},
    'both-off': {'seed': 0, 'set': {
        'IsModifyButtonClickable#0.ret': 0,
        'IsMainDoneButtonClickable#0.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

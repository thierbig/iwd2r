"""0x661D90 CScreenSinglePlayer::UpdateMainPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 24
basic blocks of the original. panel-null / btn-modify-null /
btn-done-null pin the stubbed GetPanel(0) / GetControl(0x2b) /
GetControl(0x1c) rets to 0 and fire the 0x661DA5, 0x661E18 and
0x661E4E assertions (EQUAL(assert) both sides).
Still unreached: 0x661DF0 = the __LINE__: 1667 assert on
GetMultiplayerSettings() -- the exe inlines it (`add ecx,0x1bb2`) while
ours calls the stubbed 0x453060, so no pin moves both sides; and the
four dead `add esp,0x10` tails 0x661DBA, 0x661E06, 0x661E2D, 0x661E63
after each noreturn 0x780C00 assert call.
"""
import world

CASE = world.case(0x661D90, 233, 'CScreenSinglePlayer', 'CScreenSinglePlayer::UpdateMainPanel')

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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

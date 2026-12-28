"""0x665470 CScreenSinglePlayer::UpdateHelp, in a made-up world (tools/emu/world.py).

5 sets: draw-0 to draw-2 found by the search in that module, the other
two written by hand next to the original (task 258). Together they
reach 13 of the 15 basic blocks of the original.

The hand-written sets:
- panel-null: GetPanel(7) answers NULL (lookup key, seed 0 draws the
  arguments 7, 1), the assertion at 0x6654C4 (3820) fires
  (EQUAL(assert)).
- control-null: GetControl(1) answers NULL, the assertion at 0x6654F1
  (3822) fires (EQUAL(assert)).

The original was read start to end next to ours: STR_RES (szText from
the empty string, CSound 0x7A8BB0), GetPanel 0x4D4000, GetControl
0x4D2CA0, RemoveAll 0x4E2B50, Fetch 0x7941D0, UpdateText "%s"
0x427C20, ~CSound 0x7A8E20, ~CString: the same order and arguments.
No difference in the source.

Not reached: 0x6654D9 and 0x665506, the dead add esp behind the two
assertions. A 'GetPanel#0.ret' style pin is not read here (silent
no-op): the answers of GetPanel and GetControl are pinned by their
lookup keys.
"""
import world

CASE = world.case(0x665470, 263, 'CScreenSinglePlayer', 'CScreenSinglePlayer::UpdateHelp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'panel-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x7)': 0,
    }},
    'control-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x7).GetControl(0x1)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

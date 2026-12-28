"""0x65B580 CScreenSave::IsDoneButtonClickable, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 22
basic blocks of the original.
'no-edit' pins the pure-answered CUIPanel::GetControl(3) to 0 (its set key
is the receiver tag, no .ret), so both sides fire their pEdit assert
(0x65B5FE / ours line 1097) instead of reading the edit box.
Still unreachable: 0x65B5A7 (GetTopPopup NULL arm — both sides fault on
the m_nID read of the NULL panel, verdict NULL, not a case set) and the
two dead add-esp tails 0x65B5EC / 0x65B613 behind the noreturn assert.
"""
import world

CASE = world.case(0x65B580, 275, 'CScreenSave', 'CScreenSave::IsDoneButtonClickable')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 7},
    'no-edit': {'seed': 0,
                'set': {'this.m_lPopupStack.n2.data.GetControl(0x3)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

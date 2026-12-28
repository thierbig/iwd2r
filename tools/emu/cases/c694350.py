"""0x694350 CScreenWorld::GetChatEditBoxStatus, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach all 20 basic
blocks of the original.
edit-null pins CUIPanel::GetControl(3) to NULL (pEdit == NULL arm
0x69442B + 0x694439: sChatText = "" via operator=(char const*) from
the empty string 0x8C5CF8, bInputCapture = FALSE); panel-19 pins the
GetPanel_22_0() panel's m_nID to 19 so the switch picks dwEditId = 5
(0x6943C6) and CUIPanel::GetControl(5) runs.
"""
import world

CASE = world.case(0x694350, 262, 'CScreenWorld', 'CScreenWorld::GetChatEditBoxStatus')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'edit-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x16).GetControl(0x3)': 0}},
    'panel-19': {'seed': 0, 'set': {'this+0x30.GetPanel(0x16).m_nID': 19}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

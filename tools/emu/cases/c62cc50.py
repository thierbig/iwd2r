"""0x62CC50 CScreenInventory::UpdateHelp, in a made-up world (tools/emu/world.py).

5 sets; they reach 13 of the 15 basic blocks of the original (11 when
the row list was made). Three plain sets from the search and two written by
hand: 'panel-null' (CUIManager::GetPanel gives nothing, the assertion at
0x62CCA4 fires on both sides) and 'text-null' (CUIPanel::GetControl gives
nothing, the assertion at 0x62CCD1 fires on both sides).

Not tested: what the player reads. CTlkTable::Fetch and UpdateText are
stubs (their own cases), so the text only ever is the empty string that
the CString constructor of STR_RES::szText leaves. 0x62CCB9 and 0x62CCE6
are the dead add esp behind the assertions.
"""
import world

CASE = world.case(0x62CC50, 263, 'CScreenInventory', 'CScreenInventory::UpdateHelp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x7)': 0}},
    'text-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x7).GetControl(0x1)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

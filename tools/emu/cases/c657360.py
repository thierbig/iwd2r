"""0x657360 CScreenOptions::UpdateHelp, in a made-up world (tools/emu/world.py).

5 sets; together they reach 13 of the 15 basic blocks of the original.
Three plain sets from the search. Two are written by hand and end in the
assertions, on both sides alike:
- 'no-panel': the manager has no panel with the given id (assert, line 2777).
- 'no-text': the panel is there but has no control with the given id
  (assert, line 2779).
What is left are the two 'add esp' tails behind the assertions, which
never run.

Read side by side, the original does what ours does, in this order: an
empty STR_RES (text "" and a sound); CUIManager::GetPanel(dwPanelId) on
the screen's manager (this + 0x30); GetControl(dwTextId); RemoveAll;
CTlkTable::Fetch(dwStrId, strRes); UpdateText(pText, "%s", szText);
the sound and the text are destroyed.  RemoveAll runs before Fetch.

Not tested: what the callees do (GetPanel, GetControl, RemoveAll, Fetch,
UpdateText are stubbed).
"""
import world

CASE = world.case(0x657360, 263, 'CScreenOptions', 'CScreenOptions::UpdateHelp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-panel': {'seed': 0, 'set': {'arg0': 5, 'this+0x30.GetPanel(0x5)': 0}},
    'no-text': {'seed': 0, 'set': {'arg0': 5, 'arg1': 6, 'this+0x30.GetPanel(0x5).GetControl(0x6)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

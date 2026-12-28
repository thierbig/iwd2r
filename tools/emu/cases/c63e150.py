"""0x63E150 CScreenLoad::sub_63E150, in a made-up world (tools/emu/world.py).

5 sets; together they reach 19 of the 21 basic blocks of the original.
Three plain sets from the search. Two are written by hand and end in the
assertions, on both sides alike:
- 'no-text': the panel's control 1 is not there (assert, line 2120).
- 'no-button': the text control is there but control 10 is not (assert,
  line 2126); the text control's RemoveAll and UpdateText run before it.
What is left are the two 'add esp' tails behind the assertions, which
never run.

Read side by side, the original does what ours does, in this order:
m_nNumErrorButtons = 1; an empty STR_RES (text "" and a sound);
CTlkTable::Fetch(24111); SetChannel(0, 0), SetFireForget(TRUE), Play(FALSE)
on the sound; GetControl(1), RemoveAll, UpdateText(pText, "%s", szText);
GetControl(10); FetchString(24116) into the parameter's old stack slot,
which the calling code no longer needs; the button's virtual SetText.

Not tested: what the callees do (Fetch, Play, RemoveAll, UpdateText,
FetchString, SetText are stubbed).
"""
import world

CASE = world.case(0x63E150, 358, 'CScreenLoad', 'CScreenLoad::sub_63E150')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-text': {'seed': 0, 'set': {'arg0.GetControl(0x1)': 0}},
    'no-button': {'seed': 0, 'set': {'arg0.GetControl(0xa)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

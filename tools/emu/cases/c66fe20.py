"""0x66FE20 CScreenStart::ResetErrorPanel, in a made-up world (tools/emu/world.py).

11 sets; they reach 33 of the 38 basic blocks of the original.
draw-0..draw-5 were found by the search in that module.
buttons-none, buttons-one and buttons-distinct are written by hand: the
panel id is 1, 2 and 3, so the switch at 0x66FE44..0x66FE93 stores 0, 1 and
2 to m_nNumErrorButtons over a planted 2, 2 and 1 (the search sets never
planted that member, so the store could have gone missing), the error text
id is 20692 and the three button strings are 15417, 13727 and 13913. The
loop at 0x66FF65 then runs 0, 1 and 2 rounds and hands FetchString a
different array element each round (the pointer steps 4 at 0x66FFF8 and the
bound is read again at 0x66FFF0; in the search sets every element was 1, so
both rounds looked alike).
The GetControl pins fire the asserts at 0x66FF25 (line 1639, control 0
NULL) and 0x66FF8D (line 1648, loop control NULL); draw-2 fires the switch
default assert of line 1626 at 0x66FE60.
Not tested here: every callee is a stub - CTlkTable::Fetch 0x7941D0, the
CSound ctor 0x7A8BB0, SetChannel 0x7AA4B0, SetFireForget 0x7A8F60, Play
0x7A9B10 and dtor 0x7A8E20, CUIPanel::GetControl 0x4D2CA0,
CUIControlTextDisplay::RemoveAll 0x4E2B50, CBaldurEngine::UpdateText
0x427C20 and FetchString 0x427B60, the SetText vcall and ~CString 0x7FCC1A
- so only the arguments are compared, not the text that reaches the screen
or the sound.
Unreachable, both sides: 0x66FE65 (with the epilogue copy 0x66FE68),
0x66FF2A and 0x66FF92 are dead add esp,0x10 tails behind noreturn
UtilAssert 0x780C00, and 0x66FF9E (+tail 0x66FFB4) is the loop index range
assert of line 1701: it needs m_nNumErrorButtons of 4 or more, the switch
stored 0..2 and no callee writes that member.
"""
import world

CASE = world.case(0x66FE20, 548, 'CScreenStart', 'CScreenStart::ResetErrorPanel')

T = {
    'this.m_dwErrorTextId': 20692,
    'this.m_strErrorButtonText[0]': 15417,
    'this.m_strErrorButtonText[1]': 13727,
    'this.m_strErrorButtonText[2]': 13913,
}

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 0, 'set': {'arg0.m_nID': 2}},
    'draw-4': {'seed': 0, 'set': {'arg0.m_nID': 3}},
    'draw-5': {'seed': 7, 'set': {'CUIControlButton->SetText#1.ret': 5}},
    'assert-667': {'seed': 7, 'set': {'arg0.GetControl(0x0)': 0}},
    'assert-670': {'seed': 0, 'set': {'arg0.m_nID': 2, 'arg0.GetControl(0x1)': 0}},
    'buttons-none': {'seed': 7, 'set': dict(T, **{'arg0.m_nID': 1, 'this.m_nNumErrorButtons': 2})},
    'buttons-one': {'seed': 7, 'set': dict(T, **{'arg0.m_nID': 2, 'this.m_nNumErrorButtons': 2})},
    'buttons-distinct': {'seed': 7, 'set': dict(T, **{'arg0.m_nID': 3, 'this.m_nNumErrorButtons': 1})},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

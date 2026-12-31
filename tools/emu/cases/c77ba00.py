"""0x77BA00 CUIControlButtonExpandDialogChatSmall::OnLButtonUp, in a made-up world (tools/emu/world.py).

16 sets: 3 found by the search in that module (they reach 39 of the 39
basic blocks of the original) and 13 written by hand for the guards
whose fail jumps no block count shows: IsOver's four edges, m_bActive,
the missing dialog display, which panel's id is compared.
Every block is reached.

Second read (listing 0x77BA00-0x77BC51 against
src/CUIControlFactory.cpp:4404-4444 and CUIControlBase.h:56-59): same,
call for call -- IsOver inline (0x77BA20-0x77BA4F, four signed inclusive
compares), m_bActive (0x77BA5B), m_pActiveDialogDisplay (0x77BA66) and
its panel's m_nID against GetPanel_21_0() (0x77BA7A-0x77BA87), then
GetPanel_19_0, GetPanel, FrameSet, m_bPressed = FALSE, InvalidateRect,
SetActive FALSE / TRUE, GetControl(1) and (3) stored into
m_pActiveDialogDisplay / m_pActiveChatDisplay, CopyDisplay x2,
InvalidateRect, the pressed button's FrameSet and InvalidateRect,
CopyChatEditBox, GetText / SetText of control 0x10000009, SetPortrait
of control 11, InvalidateRect.
What the three seeds did not show: all three pass IsOver and are active.
The hand-written sets: a point on each edge runs the body (17 calls);
one pixel outside left / top / right / bottom leaves after two calls,
each by its own jump (icount 32 / 36 / 40 / 44); x = -1 against origin
0 leaves like "left" (signed compare); m_bActive 0 and a NULL display
leave too. The button's m_bPressed starts as 1 to see it cleared
(this+0x134); the dialog panel's id alone equals GetPanel_21_0() (33;
this button's panel is 0x55) and the body still runs; a new panel whose
button is not pressed makes no second FrameSet (15 calls).
Ours compares x's two bounds before y's, the original y >= top second:
four comparisons without side effects, same result.
Not tested here: the bodies of the stubbed callees (SetActive,
InvalidateRect, GetControl, CopyDisplay, CopyChatEditBox, GetPanel_19_0 /
21_0, SetText).
"""
import world

CASE = world.case(0x77BA00, 596, 'CUIControlButtonExpandDialogChatSmall', 'CUIControlButtonExpandDialogChatSmall::OnLButtonUp', real=('CUIControlButtonSinglePlayerPortrait::SetPortrait',))

# IsOver's four edges (origin (-7,-9), size 9x9) and the three guards before
# the panel id compare; seed 1's world elsewhere, the panel id equal where the
# body should run.
EDGE = {'GetPanel_21_0#0.ret': 0, 'this.m_ptOrigin.0': -7, 'this.m_ptOrigin.4': -9,
        'this.m_size.0': 9, 'this.m_size.4': 9, 'this.m_bPressed': 1}   # pressed, to see it cleared
PANEL0 = 'this.m_pPanel.m_pManager.GetPanel(0x0).'
DISPLAY = 'chitin.m_pEngineWorld.m_pActiveDialogDisplay'

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetPanel_21_0#0.ret': 0}},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 33},
    'edge-left-top': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': -7, 'arg0.4': -9})},
    'edge-right': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': 2, 'arg0.4': -9})},
    'edge-bottom': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': -7, 'arg0.4': 0})},
    'edge-right-bottom': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': 2, 'arg0.4': 0})},
    'out-left': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': -8, 'arg0.4': -9})},
    'out-right': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': 3, 'arg0.4': -9})},
    'out-top': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': -7, 'arg0.4': -10})},
    'out-bottom': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': -7, 'arg0.4': 1})},
    # x = -1 against origin 0: signed (jl) says outside, unsigned (jb) inside
    'out-negative-x': {'seed': 1, 'set': {'GetPanel_21_0#0.ret': 0, 'this.m_ptOrigin.0': 0,
                                        'this.m_ptOrigin.4': 0, 'this.m_size.0': 9,
                                        'this.m_size.4': 9, 'arg0.0': -1, 'arg0.4': 4}},
    'inactive': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': -3, 'arg0.4': -5,
                                               'this.m_bActive': 0})},
    'no-display': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': -3, 'arg0.4': -5, DISPLAY: 0})},
    # the dialog panel's id (33) is the one compared: neither this button's panel (0x55)
    # nor the new panel has it, and GetPanel_21_0() gives 33; the body still runs
    'id-is-the-dialog-panel-s': {'seed': 1, 'set': dict(EDGE, **{
        'arg0.0': -3, 'arg0.4': -5, 'GetPanel_21_0#0.ret': 33,
        DISPLAY + '.m_pPanel.m_nID': 33, 'this.m_pPanel.m_nID': 0x55})},
    # the button of the new panel is not pressed: no second FrameSet (the FALSE arm)
    'button-unpressed': {'seed': 1, 'set': dict(EDGE, **{'arg0.0': -3, 'arg0.4': -5,
                                                       PANEL0 + 'GetControl(0x0).m_bPressed': 0})},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

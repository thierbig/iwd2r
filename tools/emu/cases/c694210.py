"""0x694210 CScreenWorld::CopyChatEditBox, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 32 of the 32
basic blocks of the original.
focus-copy pins m_cUIManager.m_pFocusedControl (exe this+0x44) to the same
made-up CUIControlEdit that arg0.GetControl(0x5) returns, so the
`m_pFocusedControl == pFromEdit` compare falls through and both sides run
the SetCapture(pToEdit, KEYBOARD) arm 0x6942FE (this is the focus-follows-copy
path: the user was typing in the from-chat box when a copy moves the text to
the to-chat box).
"""
import world

CASE = world.case(0x694210, 320, 'CScreenWorld', 'CScreenWorld::CopyChatEditBox')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg1.m_nID': 21, 'arg0.m_nID': 22}},
    'draw-1': {'seed': 1, 'set': {'arg1.m_nID': 22, 'arg0.m_nID': 23}},
    'draw-2': {'seed': 3, 'set': {'arg1.m_nID': 22, 'arg0.m_nID': 19}},
    'draw-3': {'seed': 24, 'set': {'arg1.m_nID': 23, 'arg0.m_nID': 23}},
    'draw-4': {'seed': 2, 'set': {'arg1.m_nID': 21, 'arg0.m_nID': 22}},
    'draw-5': {'seed': 4, 'set': {'arg1.m_nID': 22, 'arg0.m_nID': 21}},
    # focus-follows-copy: pFromEdit is also the focused control, so the copy
    # moves keyboard capture to the to-chat box (exe 0x6942FE: lea ecx,[eax+0x30]
    # + call 0x4D4030 CUIManager::SetCapture with the KEYBOARD byte ds:0x84c89e)
    'focus-copy': {'seed': 0, 'set': {'arg0.m_nID': 19, 'arg1.m_nID': 21,
                                      'arg0.GetControl(0x5)': '&edit5:CUIControlEdit',
                                      'this.m_cUIManager.m_pFocusedControl': '&edit5:CUIControlEdit'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x694510 CScreenWorld::BeginChatMessage, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 24 of the 25
basic blocks of the original.
0x6945BB is the dead eax=0 arm of the SECOND session-gate read: the top
gate tested al=[chitin+0x1032] and [chitin+0x96e] vs ds:0x85e65c, and
0x694590-0x6945B4 re-tests the same two bytes after the unhide path.
Between the reads run only the [esi+0x11ca]=0 store, UnhideInterface
0x692850 (writes only screen/panel view state - full dis read; callees
0x5cecb0/0x5d11f0/0x4d45e0 + user32 CopyRect/InvalidateRect) and the
GetManager vcall [edx+0xcc] (slot 0x33 = CBaldurEngine::GetManager in
ours, a pure getter; its result is tested with cmp [eax],0 = CUIManager
+0x0 m_bHidden, matching ours' m_bHidden guard). The two gate bytes are
cNetwork.m_bConnectionEstablished and the service provider, written
only by the CNetwork session-lifecycle methods 0x7A3FD0/0x7A5A60/
0x7A6270 - none of them called here - so single-threaded the re-read
cannot flip and je 0x6945BB never fires; the compiler kept the reload
only because UnhideInterface could theoretically clobber globals. Ours
re-reads the same gates for the same 22/0 ternary
(src/CScreenWorld.cpp:5080-5086), so both sides always pick the same
panel id. No src change.
"""
import world

CASE = world.case(0x694510, 267, 'CScreenWorld', 'CScreenWorld::BeginChatMessage')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'this+0x30.GetPanel(0x16).GetControl(0x3):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).GetControl(0x5):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).m_nID': 22,
        'this+0x30.GetPanel(0x16).m_bActive': 1,
    }},
    'draw-1': {'seed': 7, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'this+0x30.GetPanel(0x16).GetControl(0x3):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).GetControl(0x5):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).m_nID': 21,
        'this+0x30.GetPanel(0x16).m_bActive': 1,
    }},
    'draw-2': {'seed': 10, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'this+0x30.GetPanel(0x16).GetControl(0x3):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).GetControl(0x5):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).m_nID': 19,
        'this+0x30.GetPanel(0x16).m_bActive': 1,
    }},
    'draw-3': {'seed': 21, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'this+0x30.GetPanel(0x16).GetControl(0x3):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).GetControl(0x5):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).m_nID': 21,
        'this+0x30.GetPanel(0x16).m_bActive': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

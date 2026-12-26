"""0x6629E0 CScreenSinglePlayer::OnMainDoneButtonClick, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 124 of the 185
basic blocks of the original.
No set reaches the assertions at 0x662A27, 0x662A55, 0x662C18. No set reaches
0x662A3C, 0x662E6F (CBaldurMessage::SendProgressBarStatus), 0x662EB9, 0x662ED7,
0x662ED9, 0x662EFA (CBaldurMessage::KickOutWaitingForSignal), 0x662F0E,
0x662F10, 0x662F1E, 0x662F2B (CBaldurMessage::SendProgressBarStatus), 0x662F80,
0x662F84 (CBaldurMessage::PollSpecificMessageType), 0x662FA6, 0x662FAC
(CBaldurMessage::OnProgressBarStatus) and 40 further blocks.

Without the fix (0x662D8C, the wait counts the remaining ticks) the sets
draw-0, draw-6, draw-8 differ.
"""
import world

CASE = world.case(0x6629E0, 3154, 'CScreenSinglePlayer', 'CScreenSinglePlayer::OnMainDoneButtonClick')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 2, 'set': {'DirectoryRemoveFiles#0.ret': 2}},
    'draw-2': {'seed': 2, 'set': {'DirectoryRemoveFiles#0.ret': 2, 'DemandResourceFromServer#1.ret': 0}},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 2, 'set': {'DirectoryRemoveFiles#0.ret': 2, 'DemandResourceFromServer#0.ret': 0}},
    'draw-5': {'seed': 18},
    'draw-6': {'seed': 13, 'set': {
        'this.m_cUIManager.m_pFocusedControl': 0,
        'PollSpecificMessageType#1.ret': 0,
    }},
    'draw-7': {'seed': 0},
    'draw-8': {'seed': 12},
    'draw-9': {'seed': 2, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-10': {'seed': 17},
    'draw-11': {'seed': 34},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

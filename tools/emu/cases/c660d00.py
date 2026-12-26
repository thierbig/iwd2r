"""0x660D00 CScreenSinglePlayer::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 84 of the 105
basic blocks of the original.
No set reaches 0x660D84, 0x660DC3
(CScreenSinglePlayer::IsMainDoneButtonClickable), 0x660DCA, 0x660DD2, 0x660F2D,
0x660F3B, 0x66104D, 0x661051, 0x661138, 0x661143
(CMultiplayerSettings::SetPlayerReady), 0x661168, 0x6611DA, 0x6611E4, 0x6611E9
(CScreenSinglePlayer::OnCancelButtonClick) and 6 further blocks.

Without the fix (commit ab9ad646a) the sets draw-0, draw-1, draw-3, draw-5,
draw-6 differ.
"""
import world

CASE = world.case(0x660D00, 1442, 'CScreenSinglePlayer', 'CScreenSinglePlayer::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 5, 'set': {'chitin.cNetwork.m_nHostPlayer': 3, 'this.m_lPopupStack.n2.data.m_nID': 5}},
    'draw-1': {'seed': 19, 'set': {
        'chitin.cNetwork.m_nHostPlayer': 1,
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.count': 3,
        'this.field_45C': 1,
    }},
    'draw-2': {'seed': 19, 'set': {
        'chitin.cNetwork.m_nHostPlayer': 1,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-3': {'seed': 19, 'set': {
        'chitin.cNetwork.m_nHostPlayer': 1,
        'this.m_lPopupStack.n2.data.m_nID': 10,
        'this.m_lPopupStack.count': 3,
        'this.field_45C': 1,
    }},
    'draw-4': {'seed': 2, 'set': {
        'chitin.cNetwork.m_nHostPlayer': 5,
        'this.m_lPopupStack.n2.data.m_nID': 10,
    }},
    'draw-5': {'seed': 4, 'set': {'chitin.cNetwork.m_nHostPlayer': 1, 'this.m_lPopupStack.n2.data.m_nID': 8}},
    'draw-6': {'seed': 39, 'set': {
        'chitin.cNetwork.m_nHostPlayer': 0,
        'this.m_lPopupStack.n2.data.m_nID': 8,
    }},
    'draw-7': {'seed': 1, 'set': {
        'chitin.cNetwork.m_nHostPlayer': 1,
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'HandleBlockingMessages#0.ret': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

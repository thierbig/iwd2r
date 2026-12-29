"""0x670140 CScreenStart::ResetVersionMismatchPanel, in a made-up world (tools/emu/world.py).

11 sets: 6 found by the search, 5 written by hand; together they reach 23 of the 24
basic blocks of the original.

Read against the listing: GetControl(0) 0x670160, RemoveAll 0x4E2B50, the two
SetToken calls (server string 0x605AA0, client string 0x605AD0), the switch on the
BYTE m_nVersionControlShutdownReason at chitin+0x4976 (0x670231, masked 0xFF):
1 -> 11830 (0x670260), 2 -> 11832 (0x670259), 3 -> 1614 (0x670252), else -1
(0x67024D); then FetchString 0x427B60 and UpdateText(this, pText, "%s", text)
0x427C20. The search's seeds only ever drew the reasons 0 (default), 1 and 3, so
the arm for 2 was not tested: reason-2-11832 was added by hand.
text-null-1853 (hand): GetControl(0) answers NULL; the assert 0x73D (line 1853)
fires on both sides (UtilAssert 0x780C00 at 0x67017B).
No set reaches 0x670180: the stack repair behind that assert, which does not return.

Without the fix (commit ab9ad646a) the sets draw-0, draw-1, draw-2, draw-3,
draw-4, draw-5 differ.
"""
import world

CASE = world.case(0x670140, 369, 'CScreenStart', 'CScreenStart::ResetVersionMismatchPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 84},
    'draw-3': {'seed': 84, 'set': {'chitin.m_cBaldurMessage.m_nVersionControlShutdownReason': 3}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2},
    'text-null-1853': {'seed': 0, 'set': {'arg0.GetControl(0x0)': 0}},
    'reason-0-default': {'seed': 0, 'set': {
        'chitin.m_cBaldurMessage.m_nVersionControlShutdownReason': 0,
    }},
    'reason-1-11830': {'seed': 0, 'set': {
        'chitin.m_cBaldurMessage.m_nVersionControlShutdownReason': 1,
    }},
    'reason-2-11832': {'seed': 0, 'set': {
        'chitin.m_cBaldurMessage.m_nVersionControlShutdownReason': 2,
    }},
    'reason-3-1614': {'seed': 0, 'set': {
        'chitin.m_cBaldurMessage.m_nVersionControlShutdownReason': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

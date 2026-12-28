"""0x6636D0 CScreenSinglePlayer::OnModifyButtonClick, in a made-up world (tools/emu/world.py).

8 sets: draw-0 to draw-3 found by the search in that module, the other
four written by hand next to the original (task 258). Together they
reach 18 of the 20 basic blocks of the original.

The hand-written sets:
- null-game: chitin.m_pObjectGame is NULL, the assertion at 0x6636FB
  (2707) fires (EQUAL(assert)).
- not-clickable: IsModifyButtonClickable answers 0, the return at
  0x6637FD without a write.
- save-not-hosting: CanSaveGame answers TRUE and cNetwork.m_bIsHost is
  0, so the original goes from 0x6637C7 to 0x6637F0 and calls
  m_cBaldurMessage.SendArbitrationLockRequestToServer(TRUE) (0x42CAD0).
  Ours had no else arm there (DIFF, calls 4/3) until the fix of task
  258; now the call is the same.
- save-hosting: CanSaveGame TRUE and m_bIsHost 1: the two calls of the
  hosting arm (0x6637C9, 0x6637DA).

The two network calls only matter in a session with a host and a
second player; the callees are stubs here.

Not reached: 0x663710, the dead add esp behind the assertion.
"""
import world

CASE = world.case(0x6636D0, 318, 'CScreenSinglePlayer', 'CScreenSinglePlayer::OnModifyButtonClick')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 11},
    'null-game': {'seed': 0, 'set': {
        'chitin.m_pObjectGame': 0,
    }},
    'not-clickable': {'seed': 4, 'set': {
        'IsModifyButtonClickable#0.ret': 0,
    }},
    'save-not-hosting': {'seed': 5, 'set': {
        'CanSaveGame#0.ret': 1,
        'chitin.cNetwork.m_bIsHost': 0,
    }},
    'save-hosting': {'seed': 5, 'set': {
        'CanSaveGame#0.ret': 1,
        'chitin.cNetwork.m_bIsHost': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

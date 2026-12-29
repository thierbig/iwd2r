"""0x77BC80 CUIControlTextDisplayDialog::OnItemSelected, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; plus one hand set that pins
field_11BA = 0 and GetTickCount#0 = 1000 so tick > field_11BA + 600
drives the dialog-advance arm (0x77BCCA responseMarker store, 0x77BCEA
field_11BA update; random draws never get tick > +600).  0x77BCF0 does
not count in the advance set alone: it is the mid-TB fall-through join
behind the 0x77BCEA store (block counter only fires at TB starts); the
draws reach it via the je/jbe arms.
"""
import world

CASE = world.case(0x77BC80, 118, 'CUIControlTextDisplayDialog', 'CUIControlTextDisplayDialog::OnItemSelected')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 367},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'advance': {'seed': 0, 'set': {
        'arg0': 1,
        'chitin.m_pEngineWorld.m_bInControlOfDialog': 1,
        'chitin.m_pEngineWorld.field_11BA': 0,
        'GetTickCount#0': 1000,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

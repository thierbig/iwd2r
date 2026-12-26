"""0x60EF70 CScreenCreateChar::UpdateArcaneSpellsPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 73 of the 85
basic blocks of the original.
No set reaches the assertions at 0x60F04C, 0x60F0AF, 0x60F11C. No set reaches
0x60F26C (CDimm::ReleaseResObject), 0x60F2BB (CDimm::ReleaseResObject),
0x60F39C (CDimm::ReleaseResObject), 0x60F3E9 (CDimm::ReleaseResObject).

Without the fix (0x60F202, the spell is demanded before it is read and
released) the sets draw-0, draw-1, draw-4, draw-5 differ.

Left out: the original makes a second CSpell for the test of each spell, so the
resource is asked for twice (those four calls are not compared); a list count
beyond the list, where ours asserts.
"""
import world

CASE = world.case(0x60EF70, 1216, 'CScreenCreateChar', 'CScreenCreateChar::UpdateArcaneSpellsPanel', skip=('CDimm::GetResObject', 'CRes::Request', 'CRes::CancelRequest', 'CDimm::ReleaseResObject'))

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 31},
    'draw-5': {'seed': 28},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

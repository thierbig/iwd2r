"""0x5C0520 CInfGame::GetSaveGames, in a made-up world (tools/emu/world.py).

The three draw sets, found by the search in that module, reach 15 of
the 38 basic blocks of the original: FindFirstFileA returns
INVALID_HANDLE_VALUE with nothing pinned (world.py imports), so the
whole enumeration body never runs.

The pinned sets drive the enumeration (tools/emu/world.py find stubs
fill the caller's WIN32_FIND_DATA from '<tag>#<k>.data' / '.attr').
GetSaveGames keeps DIRECTORY entries only (attr & 0x10, the test at
0x5c0620), skips "." and ".." (the Compares at 0x5c0635/0x5c064b), and
then asks SaveGameExists 0x5c0890; dir-nosave pins that answer FALSE
(the stub draws it from the set, 'SaveGameExists#0'), so the entry is
dropped and the loop goes on to FindNextFileA.  Left out: every set
whose SaveGameExists answer is TRUE, for a placed node can never be
compared: the original's real AddTail allocates through CPlex::Create,
whose stub (tools/emu/world.py plex, orig side only) carves the node
from a block it owns while ours plain-news one (m_new 0xc + a CString
copy ctor) -- the c5c3540 world model -- so the changed streams can
never agree; ours itself is right.
5c056b is a block-edge artifact: its only entries are the je at
0x5c055e (malloc == 0, and neither malloc stub can fail) and
fall-through from 0x5c0569, which unicorn executes inside the same
translation block as 0x5c0569, so the block hook never fires there.
"""
import world

CASE = world.case(0x5C0520, 527, 'CInfGame', 'CInfGame::GetSaveGames', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'valid-eof': {'seed': 0, 'set': {
        'FindFirstFileA#0': 0x1500, 'FindFirstFileA#0.data': 'ambsound.wav',
        'FindFirstFileA#0.attr': 0x20, 'FindNextFileA#0': 0}},
    'dots': {'seed': 0, 'set': {
        'FindFirstFileA#0': 0x1500, 'FindFirstFileA#0.data': '.',
        'FindFirstFileA#0.attr': 0x10,
        'FindNextFileA#0': 1, 'FindNextFileA#0.data': '..',
        'FindNextFileA#0.attr': 0x10,
        'FindNextFileA#1': 0}},
    'dir-nosave': {'seed': 0, 'set': {
        'FindFirstFileA#0': 0x1500, 'FindFirstFileA#0.data': 'nosave',
        'FindFirstFileA#0.attr': 0x10, 'SaveGameExists#0.ret': 0,
        'FindNextFileA#0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

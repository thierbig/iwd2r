"""0x5C3540 CInfGame::GetSounds, in a made-up world (tools/emu/world.py).

The three draw sets, found by the search in that module, reach 15 of
the 42 basic blocks of the original: FindFirstFileA's handle comes
from the set, and with nothing pinned the loop body never runs.

The pinned sets drive the directory enumeration.  The find stubs fill
the caller's WIN32_FIND_DATA from '<name>#<k>.data' / '.attr' set keys
(tools/emu/world.py), so a set can present real entries: GetSounds
keeps DIRECTORY entries only (attr & 0x10, the test at 0x5c363c),
skips "." and ".." (the strcmps at 0x5c3626/0x5c3631), and wants a
name of 1..0x1f bytes (GetLength 0x7fd0f0, the cmp at 0x5c3656).
Left out: the operator new returning NULL path, the ebx cap of 0x7ffe
entries (32766 inserts is too slow to emulate), and every set that
adds a list node.  An add cannot be compared: the original's real
AddTail allocates the node through CPlex::Create, whose stub here
(tools/emu/world.py plex) writes m_nBlockSize = 1 "one node per
block, as ours makes them" over the 10 the ctor stored at 0x7fb45a
(mov [eax+0x18],ecx), while ours keeps the ctor's 10 - a deliberate
world model, so the changed streams can never agree once a node is
placed.  ours itself is right: the exe ctor 0x7fb43d stores all of
m_pNodeHead/m_pNodeTail/m_nCount/m_pNodeFree/m_pBlocks/m_nBlockSize
and nothing in AddTail touches m_nBlockSize again.
"""
import world

CASE = world.case(0x5C3540, 551, 'CInfGame', 'CInfGame::GetSounds', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'dots': {'seed': 0, 'set': {
        'FindFirstFileA#0': 0x1500, 'FindFirstFileA#0.data': '.',
        'FindFirstFileA#0.attr': 0x10,
        'FindNextFileA#0': 1, 'FindNextFileA#0.data': '..',
        'FindNextFileA#0.attr': 0x10,
        'FindNextFileA#1': 0}},
    'empty-name': {'seed': 0, 'set': {
        'FindFirstFileA#0': 0x1500, 'FindFirstFileA#0.attr': 0x10,
        'FindNextFileA#0': 0}},
    'long-name': {'seed': 0, 'set': {
        'FindFirstFileA#0': 0x1500, 'FindFirstFileA#0.data': 'a' * 40,
        'FindFirstFileA#0.attr': 0x10, 'FindNextFileA#0': 0}},
    'not-dir': {'seed': 0, 'set': {
        'FindFirstFileA#0': 0x1500, 'FindFirstFileA#0.data': 'ambsound.wav',
        'FindFirstFileA#0.attr': 0x20, 'FindNextFileA#0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

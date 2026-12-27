"""0x5C3010 CInfGame::GetPortraits, in a made-up world (tools/emu/world.py).

5 sets, steered deeper than the old 3 (15 of 36 blocks): the find stubs
now answer one real file and the two node-free skips - a DIRECTORY entry
(the attr test at 0x5c3125) and a 9-char name (the length gate at
0x5c3145, jg 0x5c31a4) - so the loop, the attribute mask and the length
gate all run.

Left out, on purpose: the shapes that add a list node (one file, the
same name twice, a name that inserts before the head) reach the sorted
walk (0x5c3153..0x5c31a3, union 35 of 36 with this case) but cannot be
compared - the harness CPlex stub (world.py plex, "one node, as ours
makes them") writes m_nBlockSize=1 over the 10 the exe ctor stored at
0x7fb45a, while ours keeps the ctor's 10; ours is right and the case is
shaped around the world model, as in row 0x5C3540. The dup-file shape
did hide a real difference: the exe walk has no equality break (compare
0x7e7a54 at 0x5c3171, test/jl 0x5c317b to InsertBefore only, fall
through to GetNext 0x5c317d and AddTail 0x5c3197), so the exe keeps
duplicate portrait names; ours broke on == and dropped them - fixed in
ours (92870806a), after which orig and ours match node for node in that
shape. Also out: the operator-new NULL path (0x5c3059, dead in the
world) and the 0x7fff-entry cap (0x5c3151, 32767 finds too slow).
"""
import world

CASE = world.case(0x5C3010, 512, 'CInfGame', 'CInfGame::GetPortraits', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'dir-file': {'seed': 0, 'set': {
        'FindFirstFileA#0': 1, 'FindFirstFileA#0.data': 'SUB.BMP', 'FindFirstFileA#0.attr': 0x10,
        'FindNextFileA#0': 0}},
    'long-name': {'seed': 0, 'set': {
        'FindFirstFileA#0': 1, 'FindFirstFileA#0.data': 'ABCDEFGHI.BMP', 'FindFirstFileA#0.attr': 0x20,
        'FindNextFileA#0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

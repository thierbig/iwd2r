"""0x5C2280 CInfGame::GetScripts, in a made-up world (tools/emu/world.py).

3 draw sets, found by the search in that module, plus dup-name: the
directory answers AB.BAM then AB.WAV - two entries that SpanExcluding
and MakeUpper fold to the same key AB - so the sorted walk (compare
0x7e7a54 at 0x5c241e, test/jl 0x5c2428, fall through to the inline
GetNext 0x5c242a) meets its own name a second time.  The exe has no
equality break and adds the duplicate as a second node (count 2);
ours broke on == and dropped it - fixed in ours (7441b4f67), after
which both sides match node for node in this set.

skip 'new#0+0x18' is the list's m_nBlockSize, a cell the model itself
fakes: the harness plex stub (tools/emu/world.py) writes 1 over it so
the original's real AddTail chains one free node off the fake block,
as ours' one-node allocation makes them, while the ctor stored 10
(mov [eax+0x18],ecx at 0x7fb45a) and nothing in AddTail writes the
cell again - the exe and ours are both 10 in reality, so no real
difference can hide in it.  Left out: the operator new NULL path and
the 0x3fff-entry cap (16383 finds too slow to emulate).
"""
import world

CASE = world.case(0x5C2280, 573, 'CInfGame', 'CInfGame::GetScripts', clean=True,
                  skip=('new#0+0x18',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'dup-name': {'seed': 0, 'set': {
        'FindFirstFileA#0': 1, 'FindFirstFileA#0.data': 'AB.BAM', 'FindFirstFileA#0.attr': 0x20,
        'FindNextFileA#0': 1, 'FindNextFileA#0.data': 'AB.WAV', 'FindNextFileA#0.attr': 0x20,
        'FindNextFileA#1': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

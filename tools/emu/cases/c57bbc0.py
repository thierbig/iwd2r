"""0x57BBC0 IcewindCProjectileScorcher::InitializeOffsets, in a made-up world (tools/emu/world.py).

The one static table of the scorcher bolt.  With m_offsetsInitialized (exe
0x8E52E8) not TRUE the static vector<CPoint> m_offsets (exe 0x8E52D0) is
brought to 16 points (points of (0, 0) inserted at the end while it is
smaller, the points from the 16th on erased while it is bigger), the 16
offsets are stored in the order of the table at 0x85BB38, and the flag is
set to 1.  A cdecl static: no this, no argument, void.

Second read (2026-12-30), listing 0x57BBC0-0x57BE76 against
src/CProjectile.cpp:5361-5394 and against our 0x709DD0: same.  The flag
test is != 1 (0x57BBC8), size() is called on the vector (0x57BBDF) and
compared unsigned with the count byte [0x85BB48] = 0x10 (0x57BBE6, a
second time at 0x57BC19), the smaller vector gets insert(finish,
16 - size, a zero point) (0x57BC07; finish read at 0x57BBE9 before the
second size()), the bigger one erase(first + 16, finish) (0x57BC32), an
equal one nothing.  Then 32 stores: x at [first + 8*i], y at [first + 8*i
+ 4], i the byte the table at 0x85BB38 gives in the order 12, 11, 10, 9,
8, 7, 6, 5, 4, 3, 2, 1, 0, 15, 14, 13, with the values of the source; the
flag byte is set to 1 at 0x57BE6B.  Ours stores the same 16 indices with
the same values (32 mov dword [eax+off], imm; checked by a script), takes
the first pointer without the exe's leading allocator byte (ours at
0xFCE7A8: first, finish, end), and skips erase when first + 16 == finish,
where the exe calls it with an empty range.

Sets: draw-0..2 are the search's (the vector empty, as after the load of
the program: insert makes 16 points in a new block).  The preset-* sets
plant the vector's three pointers on both sides over a made array of
points: 8 of 16 (the insert fills in place), 4 of 4 (the insert moves the
four old points into a new block), 16 of 16 (nothing before the stores),
20 of 20 and 20 of 32 (the erase), 3 of 5 with the flag 2 (not TRUE, so
the table is made all the same).  The already-* sets start with the flag 1:
the function returns at 0x57BE73 and changes nothing.  CASE['image']
compares the three pointers and the flag byte byte for byte; the points
are the world's objects, compared by their changes.

11 sets, 11 of the 11 basic blocks of the original.  Not tested: the
bodies of insert (0x57AB70) and erase (0x582230) beyond what these calls
need of them; a vector bigger than 16 does not occur in the game (only
this function writes it), so that arm is the set's alone.
"""
import world

CASE = world.case(0x57BBC0, 695, None, 'IcewindCProjectileScorcher::InitializeOffsets')

# the exe's statics: the vector's allocator byte at +0, then first, finish, end
VEC_ORIG = 0x8E52D0
FLAG_ORIG = 0x8E52E8

# ours: the flag byte, then the vector at +4 without the allocator byte
CASE['extra'].update({
    'moffs_ours': ('map', '?m_offsets@IcewindCProjectileScorcher@@2V?$vector@VCPoint@@'
                         'V?$allocator@VCPoint@@@std@@@std@@A'),
    'moffs_flag_ours': ('map', '?m_offsetsInitialized@IcewindCProjectileScorcher@@2EA'),
})
CASE['image'] = [
    {'name': 'm_offsets (first, finish, end)', 'orig': VEC_ORIG + 4, 'ours': ('map', CASE['extra']['moffs_ours'][1]),
     'size': 12},
    {'name': 'm_offsetsInitialized', 'orig': FLAG_ORIG, 'ours': ('map', CASE['extra']['moffs_flag_ours'][1]),
     'size': 1},
]

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'preset-8-of-16': {'seed': 0, 'have': 8, 'room': 16},
    'preset-4-of-4': {'seed': 0, 'have': 4, 'room': 4},
    'preset-16-of-16': {'seed': 1, 'have': 16, 'room': 16},
    'preset-20-of-20': {'seed': 0, 'have': 20, 'room': 20},
    'preset-20-of-32': {'seed': 2, 'have': 20, 'room': 32},
    'flag-2-3-of-5': {'seed': 1, 'have': 3, 'room': 5, 'init': 2},
    'already-16': {'seed': 0, 'have': 16, 'room': 16, 'init': 1},
    'already-empty': {'seed': 0, 'init': 1},
}


def build(side, inp, pe, addrs, ctx):
    if side == 'orig':
        world._NOW['shared'] = world.settle(CASE, inp, pe, addrs, ctx)   # what world.build does
    m, w = world.assemble(CASE, side, inp, pe, addrs, ctx, world._NOW['shared'])
    have, room = inp.get('have', 0), inp.get('room', 0)
    if room:
        items = w.sh.place('moffs.items', f'array:CPoint:{room}')
        first = VEC_ORIG + 4 if side == 'orig' else addrs['moffs_ours']
        for i, v in enumerate((items, items + 8 * have, items + 8 * room)):
            w.store(first + 4 * i, 4, v)
    if inp.get('init'):
        w.store(FLAG_ORIG if side == 'orig' else addrs['moffs_flag_ours'], 1, inp['init'])
    return m

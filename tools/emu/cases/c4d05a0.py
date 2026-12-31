"""0x4D05A0 GameSpyRc4Crypt -- byte-cursor RC4 stream over a live state.

exe (68 instrs, ret 0xc stdcall) and ours (src/CGameSpy.cpp:65,
?GameSpyRc4Crypt@@YGXPAEH0@Z): nI/nJ cursors load from pState[0x100]/
[0x101]; per byte: nI += pData[n]+1, nJ += pState[nI], swap
pState[nI]/pState[nJ], pData[n] ^= pState[(BYTE)(pState[nI]+pState[nJ])];
cursors stored back at +0x100/+0x101 (0x4d065a/0x4d0660).  The exe's
cursor wraps use the VC6 signed-modulo dance (and 0x800000ff / jns /
dec / or 0xffffff00 / inc) -- value-identical to ours' static_cast<BYTE>
at every input; the loop compare is movsx edi,si (signed 16-bit counter)
vs ours' full INT n -- identical for every nLength below 0x8000, and
nLength <= 0 skips on both sides (exe 0x4d05bf jle 0x4d066b / ours
for-condition), so no deviation is papered over.

Pure leaf function, no stubs (c4d0520 pattern): the 0xAA-prefilled
blocks with 4 guard tails are the tripwire -- an OOB read/write or a
differing cursor width lands as a final-state DIFF.  pData is a
DATA_MAX=0x40 ref block, nLength a 'val' cell, pState 0x102 ref block
(256-byte S-box + the two cursor bytes), all seeded deterministically
per set.  Boundary coverage: nLength 0 and negative (store-back still
writes the unchanged cursors), 1, 16, full 0x40; cursors 0xff/0xff
(wrap through 0); all-zero S-box; 0xFF-heavy data.  Companion to the
KSA case c4d0520 (0x4D0520) and the fix it cites (5f609847f); the
in-tree callers push 6-byte payloads (src/CGameSpy.cpp:381/443), the
0x40 set is the max-width sibling.

Second read (listing 0x4D05A0-0x4D067A against the source): same for every
length below 0x8000 -- the two cursors, the unsigned wraps, the swap, the
byte xored with the sum of the swapped pair, the cursors stored back after
the loop and on the empty path.  nLength is read once, at the loop's end.
New set: 0x7FFF bytes, the last length on which the two agree (nmax sets
the size of the data block).  Not a set: 0x8000 -- measured once, the exe
faults at 0x4D05D5 reading buf[-0x8000] after 32768 rounds (its counter is
16-bit and compared signed), ours returns after 32768 rounds; ours keeps
the INT index on purpose (DEVIATION, src/CGameSpy.cpp).
"""

import struct

CASE = {
    'name': 'GameSpyRc4Crypt',
    'short': 'GameSpyRc4Crypt',
    'exe': 0x4D05A0,
    'ours': ('map', '?GameSpyRc4Crypt@@YGXPAEH0@Z'),
    'convention': 'stdcall',
    'this_class': None,
    'this_size': 4,
    'members': (),
    'extra': {},
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
}

DATA_MAX = 0x40
STATE_SIZE = 0x102
GUARD = 4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    anchor = blk_alloc(4)
    dsize = inp.get('nmax', DATA_MAX)
    datablk = blk_alloc(dsize + GUARD)
    stateblk = blk_alloc(STATE_SIZE + GUARD)

    data = bytes(((inp['dseed'] * (i + 2)) ^ (i >> 8 if inp.get('vary') else 0)) & 0xFF for i in range(dsize))
    sbox = bytes((inp['sseed'] * (i + 1)) & 0xFF for i in range(0x100))
    state = sbox + bytes([inp['ci'] & 0xFF, inp['cj'] & 0xFF])

    m = Machine(side, pe, addrs[side], 'stdcall', anchor, 4,
                [('pdata', datablk, dsize + GUARD, 'ref'),
                 ('nlen', blk_alloc(4), 4, 'val'),
                 ('pstate', stateblk, STATE_SIZE + GUARD, 'ref')])
    m.set_arg('nlen', 0, pack('<i', inp['n']))
    m.uc.mem_write(datablk, b'\xaa' * (dsize + GUARD))
    m.uc.mem_write(datablk, data)
    m.uc.mem_write(stateblk, b'\xaa' * (STATE_SIZE + GUARD))
    m.uc.mem_write(stateblk, state)
    return m


SETS = {
    's01-len0':       {'n': 0,     'sseed': 0x37, 'dseed': 0x5B, 'ci': 0x11, 'cj': 0x22},
    's02-len-negative': {'n': -1,  'sseed': 0x37, 'dseed': 0x5B, 'ci': 0x11, 'cj': 0x22},
    's03-len1':       {'n': 1,     'sseed': 0x37, 'dseed': 0x5B, 'ci': 0x00, 'cj': 0x00},
    's04-len16':      {'n': 16,    'sseed': 0x37, 'dseed': 0x5B, 'ci': 0x11, 'cj': 0x22},
    's05-len0x40':    {'n': 0x40,  'sseed': 0x2B, 'dseed': 0x11, 'ci': 0x33, 'cj': 0x44},
    's06-cursors-ff': {'n': 8,     'sseed': 0x5B, 'dseed': 0x37, 'ci': 0xFF, 'cj': 0xFF},
    's07-zero-sbox':  {'n': 16,    'sseed': 0x00, 'dseed': 0x5B, 'ci': 0x00, 'cj': 0x00},
    's08-data-ff':    {'n': 16,    'sseed': 0x37, 'dseed': 0xFF, 'ci': 0x80, 'cj': 0x7F},
    # the last length on which the exe's 16-bit counter and ours agree
    's09-len0x7fff': {'n': 0x7FFF, 'nmax': 0x7FFF, 'vary': 1, 'sseed': 0x37, 'dseed': 0x5B, 'ci': 0x11, 'cj': 0x22},
}

"""0x5C0890 CInfGame::SaveGameExists, in a made-up world (tools/emu/world.py).

5 sets; they reach all 16 basic blocks of the original. The two
opened-* sets make the stock CreateFileA/ReadFile import fakes succeed
(pinned through the shared store, the same mechanism a 'set' pin
uses): opened-ok reads the real 8-byte "GAMEV2.2" save signature
(TRUE at the repz cmps 0x5C0983), opened-bad-sig reads other bytes so
the compare fails into the FALSE arm at 0x5C0989; the draws cover the
open-failed arm (INVALID_HANDLE -> je 0x5C098B) and the close/return
join.
"""
import world

CASE = world.case(0x5C0890, 296, 'CInfGame', 'CInfGame::SaveGameExists', clean=True)

import struct


def _i_createfile(w, a):
    # Unpinned keeps the stock fake (INVALID_HANDLE_VALUE: no real
    # files). A set pin names the returned handle instead.
    h = w.sh.set.get('CreateFileA')
    return ((h if isinstance(h, int) else 0xFFFFFFFF), None)


def _i_readfile(w, a):
    # Write 8 bytes at the caller's buffer and the count; ReadFileSig
    # 0 (or unpinned) is the real save signature, nonzero is other
    # bytes.
    sig = b'GAMEV2.2' if w.sh.set.get('ReadFileSig', 0) == 0 else b'NOTGAME2'
    w.store(a[1], 4, struct.unpack('<I', sig[:4])[0])
    w.store(a[1] + 4, 4, struct.unpack('<I', sig[4:8])[0])
    w.store(a[3], 4, min(a[2], 8))
    return (1, [repr(sig)])


world.IMPORTS['CreateFileA'] = ('S', 7, _i_createfile)
world.IMPORTS['ReadFile'] = ('S', 5, _i_readfile)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # opened-ok: the open succeeds and the read returns "GAMEV2.2" ->
    # the compare at 0x5C0983 matches -> TRUE.
    'opened-ok': {'seed': 0, 'set': {'CreateFileA': 0x1000, 'ReadFileSig': 0}},
    # opened-bad-sig: same open, other bytes -> the compare at
    # 0x5C0983 fails -> the FALSE arm at 0x5C0989.
    'opened-bad-sig': {'seed': 0, 'set': {'CreateFileA': 0x1000, 'ReadFileSig': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

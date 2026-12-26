"""0x5A7740 UpgradeCreatureFileToV21, in a made-up world (tools/emu/world.py).

A creature file of version 2.0 or 9.2, made here, becomes one of version 2.1
in the same buffer.  The step it calls, UpgradeCreatureFileV20ToV21
(0x5A3DB0), runs for real, so these sets compare that function too: every
class, every rung of the experience ladder and the five lists.
"""
import random
import struct

import world

CASE = world.case(0x5A7740, 506, None, 'UpgradeCreatureFileToV21', convention='thiscall', plain=True,
                  real=('UpgradeCreatureFileV20ToV21',))
SIZE = 2048


def old(seed, sig=b'CRE V2.0', cls=2, xp=0, size=SIZE, put=(), **count):
    """The file as dwords: known spells, records with their spells, items, effects."""
    rng = random.Random(seed)
    data = bytearray(rng.randrange(256) for _ in range(size))
    data[:8] = sig
    struct.pack_into('<I', data, 0x14, xp)
    data[0x2DB] = cls
    data[0x33] = count.get('v2', 0)
    known, records, spells = count.get('known', 0), count.get('records', 0), count.get('spells', 0)
    items, effects = count.get('items', 1), count.get('effects', 0)
    at = 0x33C
    struct.pack_into('<II', data, 0x308, at, known)
    at += 12 * known
    struct.pack_into('<II', data, 0x310, at, records)
    for k in range(records):
        struct.pack_into('<I', data, at + 0xC, spells)
        at += 16
    struct.pack_into('<II', data, 0x318, at, records * spells)
    at += 12 * records * spells
    struct.pack_into('<I', data, 0x320, at)
    at += 0x50
    struct.pack_into('<II', data, 0x324, at, items)
    at += 20 * items
    struct.pack_into('<II', data, 0x32C, at, effects)
    for off, raw in dict(put).items():
        data[off:off + len(raw)] = raw
    out = {f'arg0.0x0[{i}]': v for i, v in enumerate(struct.unpack(f'<{size // 4}I', data))}
    out['arg0.0x0:type'] = f'array:INT:{size // 4}'
    out['arg1.0x0'] = size
    return {'seed': seed, 'set': out}


LADDER = (1, 0x78, 0x79, 0xAF, 0xB0, 0x1A4, 0x1A5, 0x578, 0x579, 0x7D0, 0x7D1, 0xFA0, 0xFA1, 0x1770, 0x1771, 0x1F40,
          0x1F41, 0x2710, 0x2711, 0x2EE0, 0x2EE1, 0x3A98, 0x3A99, 0x4E20, 0x4E21, 0x7530, 0x7531, 0xC350, 0xC351)
CLASSES = (*range(1, 21), *range(202, 211))
SETS = {f'class {c}': old(c, cls=c, xp=LADDER[i], known=i % 4, records=i % 3, spells=1 + i % 2, effects=i % 2, v2=i % 4 // 2)
        for i, c in enumerate(CLASSES)}
SETS.update({f'V9.2, {xp} points': old(300 + i, b'CRE V9.2', cls=i % 20, xp=xp,
                                       put={0x53: bytes([i % 9]), 0x2DB: bytes([255 if i % 3 == 0 else i % 20])})
             for i, xp in enumerate((0,) + LADDER)})
SETS.update({
    'low levels': old(401, cls=10, xp=5000, put={0x234: b'\1\2\3\4'}),
    'levels of a triple class': old(402, cls=17, xp=90000, put={0x234: b'\x09\x0A\x0B\x0C'}),
    'new already': old(403, b'CRE V2.1'),
    'another version': old(404, b'CRE V9.1'),
})


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

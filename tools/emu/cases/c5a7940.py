"""0x5A7940 UpgradeCreatureFileToV22, in a made-up world (tools/emu/world.py).

A creature file of version 2.1, made here, becomes one of version 2.2 in a
new buffer.  The conversion itself, UpgradeCreatureFileV21ToV22 (0x5A5060),
and the spell lists it builds run for real, so these sets compare them too.
"""
import random
import struct

import world

CASE = world.case(0x5A7940, 148, None, 'UpgradeCreatureFileToV22', convention='thiscall', plain=True,
                  skip=('m_delete',),       # the two STLs grow a vector in different steps
                  real=('UpgradeCreatureFileV21ToV22', 'CGameSpriteSpellList::Add', 'CGameSpriteSpellList::Find',
                        'CGameSpriteGroupedSpellList::Add', 'CGameSpriteGroupedSpellList::Find',
                        'CSpellResRefList::Find'))
GAME = 'chitin.m_pObjectGame.'
LISTS = {'m_spells': b'SPWI', 'm_innateSpells': b'SPIN', 'm_songs': b'SPSO', 'm_shapeshifts': b'SPSH'}
NAMES = {}
for part, stem in LISTS.items():
    NAMES.update({f'{GAME}{part}.m_nCount': 12, f'{GAME}{part}.m_pList:type': 'array:CResRef:12'})
    NAMES.update({f'{GAME}{part}.m_pList[{i}]': b'%s%02d' % (stem, i) for i in range(12)})
CASTERS = (2, 3, 4, 7, 8, 10, 11)


def v21(seed, sig=b'CRE V2.1', cls=11, flat=3, headers=2, known=2, items=1, effects=1, v2=1, grow=0, put=()):
    rng = random.Random(seed)
    data = bytearray(rng.randrange(256) for _ in range(0x3EE))
    data[:8] = sig
    data[0x33] = v2
    data[0x387] = cls
    slots, rows = set(), []

    def pick():
        gone = rng.randrange(9) == 0
        inborn = rng.randrange(3) == 0
        part = rng.choice(('m_innateSpells', 'm_songs', 'm_shapeshifts')) if inborn else 'm_spells'
        name = b'SPGONE' if gone else b'%s%02d' % (LISTS[part], rng.randrange(6))
        return part, name, gone, 2 if inborn else rng.randrange(2)
    body = b''
    for _ in range(flat):
        part, name, gone, kind = pick()
        level = rng.randrange(9)
        if not gone:
            slots.add((part, name, level if part == 'm_spells' else 0))
        rows.append((name, level, kind))
        body += name.ljust(8, b'\0') + struct.pack('<HH', level, kind)
    pool = b''
    head = b''
    for h in range(headers):
        kind = 2 if h % 3 == 2 else h % 2
        level = rows[h % len(rows)][1] if rows else h
        head += struct.pack('<HHHHII', level, rng.randrange(9), rng.randrange(9), kind, h * known, known)
        for _ in range(known):
            name = rng.choice(rows)[0] if rows and rng.randrange(3) else pick()[1]
            pool += name.ljust(8, b'\0') + struct.pack('<I', rng.randrange(4))
    at = 0x3EE
    struct.pack_into('<IIIII', data, 0x3BA, at, flat, at + len(body), headers, at + len(body) + len(head))
    body += head + pool
    at += len(body)
    struct.pack_into('<IIIII', data, 0x3D2, at, at + 0x68, items, at + 0x68 + 20 * items, effects)
    tail = 0x68 + 20 * items + effects * (0x108 if v2 else 0x30)
    data += body + bytes(rng.randrange(256) for _ in range(tail))
    for off, raw in dict(put).items():
        data[off:off + len(raw)] = raw
    new = 900 + 0x2AA + 75 * 8 + 16 * len(slots) + tail + grow
    data += bytes(-len(data) % 4)
    out = {f'arg2[{i}]': v for i, v in enumerate(struct.unpack(f'<{len(data) // 4}I', data))}
    out.update({'arg2:type': f'array:INT:{len(data) // 4}', 'arg0.0x0:type': f'array:INT:{new // 4 + 1}', 'arg1.0x0': new})
    return {'seed': seed, 'set': {**NAMES, **out}}


SETS = {f'class {c}': v21(c, cls=c, flat=c % 5, headers=c % 4, known=1 + c % 3, items=c % 3, effects=c % 2, v2=c % 2)
        for c in range(0, 13)}
SETS.update({f'caster {c}, {n} spells': v21(100 * n + c, cls=c, flat=n, headers=6, known=5)
             for c, n in zip(CASTERS, (6, 9, 12, 18, 24, 30, 36))})
SETS.update({
    'class 255': v21(50, cls=255),
    'level out of range': v21(51, put={0x3EE + 8: b'\x09\0'}),
    'length wrong': v21(52, grow=16),
    'new already': v21(53, b'CRE V2.2'),
    'another version': v21(54, b'CRE V2.0'),
    'no file': {'seed': 55, 'set': {**NAMES, 'arg2': 0}},
})


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

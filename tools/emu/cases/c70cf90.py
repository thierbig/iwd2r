"""0x70CF90 CGameSprite::Unmarshal, in a made-up world (tools/emu/world.py).

The creature file is made here, byte for byte (`cre`): the 900 bytes of base
statistics behind the signature, the table of offsets and the lists it names.
Not among the sets: a file of a version nobody knows (V9.1).  The original
deletes its caller's buffer then (0x70E6F6); ours leaves it alone.
"""
import random
import struct

import world

CASE = world.case(0x70CF90, 6078, 'CGameSprite', 'CGameSprite::Unmarshal', clean=True, plain=('new#0', 'new#1'),
                  ours=('map', '?Unmarshal@CGameSprite@@QAEXPAEHGH@Z'),
                  slots={('CTypedPtrList<CPtrList, CButtonData*>', 4): (['UINT'], 'void')})

HEAD, OFFS, DATA = 900, 900 + 0x2AA, 1584


def cre(seed, sig=b'CRE V2.2', lists=1, put=(), size=4096, version=1, at_key='arg0', fill=16):
    """{'arg0[i]': dword} of a creature file.  `lists` entries in every spell
    list, `put` {file offset: bytes} on top."""
    rng = random.Random(seed)
    data = bytearray(rng.randrange(fill) for _ in range(HEAD)) + bytearray(size - HEAD)
    data[:8] = sig
    at = [DATA]

    def spells(off, count, n):
        struct.pack_into('<I', data, HEAD + off, at[0])
        struct.pack_into('<I', data, HEAD + count, n)
        for _ in range(n):
            struct.pack_into('<4I', data, at[0], rng.choice((3, rng.randrange(40))), rng.randrange(4), rng.randrange(4), 0)
            at[0] += 16
        struct.pack_into('<2I', data, at[0], rng.randrange(9), rng.randrange(9))
        at[0] += 8
    for b in range(0x32):
        data[HEAD + b] = rng.randrange(2, 12)
    data[HEAD + 0x10:HEAD + 0x30] = b'GUARD'.ljust(32, b'\0')
    struct.pack_into('<I', data, HEAD + 0x32, rng.randrange(1 << 11))
    for k in range(63):
        spells(0x36 + 4 * k, 0x132 + 4 * k, lists if k % 11 == seed % 11 else 0)
    for k in range(9):
        spells(0x22E + 4 * k, 0x252 + 4 * k, lists if k == seed % 9 else 0)
    for k in range(3):
        spells(0x276 + 8 * k, 0x27A + 8 * k, lists)
    struct.pack_into('<5I', data, HEAD + 0x28E, at[0], at[0] + 0x70, 1, at[0] + 0x100, 1)
    data[8 + 0x2B] = version
    data[HEAD + 0x2A2:HEAD + 0x2AA] = b'10GUARD\0'
    for off, raw in dict(put).items():
        data[off:off + len(raw)] = raw
    out = {f'{at_key}[{i}]': v for i, v in enumerate(struct.unpack(f'<{size // 4}I', data))}
    out[f'{at_key}:type'] = f'array:INT:{size // 4}'
    # what the reader counts down to 0
    out['arg1'] = at[0] - (DATA - OFFS) + 0x68 + 20 + (0x108 if version else 0x30)
    return out


# the names of the spells: number 3 of each list is one that a patch took out
GAME = 'chitin.m_pObjectGame.'
NAMES = {}
for part in ('m_spells', 'm_innateSpells', 'm_songs', 'm_shapeshifts'):
    NAMES.update({f'{GAME}{part}.m_nCount': 40, f'{GAME}{part}.m_pList:type': 'array:CResRef:40',
                  f'{GAME}{part}.m_pList[3]': b'**GONE'})


NAMES.update({f'GetNumQuickWeaponSlots#{k}.ret': 2 for k in range(4)})


def one(seed, more={}, **kw):
    return {'seed': seed, 'set': {**NAMES, **cre(seed, **kw), **more}}


def old(seed, sig):
    """An older file: the two converters are stubbed and hand back the file
    `cre` makes (their own cases convert)."""
    v21, v22 = 'UpgradeCreatureFileToV21#0.out0', 'UpgradeCreatureFileToV22#0.out0'
    new = cre(seed, at_key=v22)
    return one(seed, {**new, 'UpgradeCreatureFileToV22#0.out1': new['arg1'], **cre(seed, b'CRE V2.1', at_key=v21),
                      'UpgradeCreatureFileToV21#0.out1': 2000, 'arg1': 1900,
                      'ComputeCreatureFileV21ToV22Delta#0.ret': 48}, sig=sig, fill=1, version=0)


BLUR = 'this.m_derivedStats.m_visualEffects'
OPT = f'{GAME}m_cOptions.m_nNightmareMode'
B = 8                                          # the statistics start behind the signature
SETS = {
    'plain': one(1),
    'effects of the old kind': one(2, version=0),
    'hard-mode creature': one(3, {OPT: 1, 'arg3': 0, 'this.m_type': 2}, put={B + 0x2FB: b'\0', B + 0x1C: b'\x14\0\x15\0'}),
    'hard-mode enemy': one(4, {OPT: 1, 'arg3': 0, 'this.m_type': 1}, put={B + 0x2FB: b'\2', HEAD: b'\xFF'}),
    'hard-mode friend': one(5, {OPT: 1, 'arg3': 0, 'this.m_type': 1}, put={B + 0x2FB: b'\0', HEAD: b'\2'}),
    'hard mode done before': one(6, {OPT: 1, 'arg3': 0}, put={B + 0x2FB: b'\1'}),
    'no class': one(7, put={HEAD + 3: b'\0'}),
    'class 255': one(8, put={HEAD + 3: b'\xFF'}),
    'subrace 255': one(9, put={B + 0x25B: b'\xFF'}),
    'subrace 0': one(10, put={B + 0x25B: b'\0'}),
    'no scripts, no colours': one(11, put={B + 0x1A4: b'\xFF', B + 0x1AC: b'\xFF', B + 0x24: b'\xFF' * 7}),
    'favoured enemies': one(12, put={B + 0x253: b'\0\1\0\2\0\3\0\0'}),
    'full lists': one(13, lists=4),
    'no spells': one(14, lists=0),
    'dead': one(15, put={B + 0x18: b'\0\x08\0\0'}),
    'party creature': one(16, {'IsPC#0.ret': 1}),
    'too long': one(17, {'arg1': 4096}),
    'too short': one(18, {'arg1': 901}),
    'flying': one(19, {'CGameAnimationType->GetListType#0.ret': 2, 'arg2': 5}),
    'flying, blurred': one(20, {'CGameAnimationType->GetListType#0.ret': 2, 'arg2': 0xFFFD, BLUR: 1 << 24}),
    'V2.1 file': old(21, b'CRE V2.1'),
    'V2.0 file': old(22, b'CRE V2.0'),
    'V9.2 file': old(23, b'CRE V9.2'),
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

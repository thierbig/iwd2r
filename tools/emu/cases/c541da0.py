"""0x541DA0 CRuleTables::GetClassString, in a made-up world (tools/emu/world.py).

39 sets: 31 found by the search in that module plus 8 steering sets.  The
search drew every specialist power of two except the six below 0x40, so
the whole MONK (and 0x38) and PALADIN (and 0x7) specialist chains stayed
unreached -- all 12 missed blocks were those six string-return arms, two
basic blocks each (541f91/541fa1 541fa8/541fb8 541fbf/541fcf MONK,
541fff/54200f 542016/542026 54202d/54203d PALADIN).  The 8 sets cover
each bit once, and the two mixed-bit sets fall through the whole chain
to the plain-class default after a non-zero mask.
"""
import world

CASE = world.case(0x541DA0, 1054, 'CRuleTables', 'CRuleTables::GetClassString', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), clean=True)

SETS = {
    'draw-0': {'seed': 34, 'set': {'arg0': 11, 'arg1': 524288}},
    'draw-1': {'seed': 52, 'set': {'arg0': 3, 'arg1': 16384}},
    'draw-2': {'seed': 1, 'set': {'arg0': 3, 'arg1': 2097152}},
    'draw-3': {'seed': 6, 'set': {'arg0': 11, 'arg1': 4096}},
    'draw-4': {'seed': 6, 'set': {'arg0': 6, 'arg1': 4096}},
    'draw-5': {'seed': 22, 'set': {'arg0': 7, 'arg1': 65536}},
    'draw-6': {'seed': 30, 'set': {'arg0': 3, 'arg1': 262144}},
    'draw-7': {'seed': 1, 'set': {'arg0': 3, 'arg1': 8388608}},
    'draw-8': {'seed': 7, 'set': {'arg0': 11, 'arg1': 512}},
    'draw-9': {'seed': 0, 'set': {'arg0': 12, 'arg1': 65536}},
    'draw-10': {'seed': 1, 'set': {'arg0': 5, 'arg1': 8388608}},
    'draw-11': {'seed': 2, 'set': {'arg0': 9, 'arg1': 8192}},
    'draw-12': {'seed': 4, 'set': {'arg0': 8, 'arg1': 524288}},
    'draw-13': {'seed': 5, 'set': {'arg0': 10, 'arg1': 1024}},
    'draw-14': {'seed': 7, 'set': {'arg0': 11, 'arg1': 64}},
    'draw-15': {'seed': 8, 'set': {'arg0': 2, 'arg1': 256}},
    'draw-16': {'seed': 9, 'set': {'arg0': 4, 'arg1': 4096}},
    'draw-17': {'seed': 10, 'set': {'arg0': 3, 'arg1': 524288}},
    'draw-18': {'seed': 20, 'set': {'arg0': 1, 'arg1': 512}},
    'draw-19': {'seed': 57, 'set': {'arg0': 11, 'arg1': 256}},
    'draw-20': {'seed': 0, 'set': {'arg0': 3, 'arg1': 65536}},
    'draw-21': {'seed': 0, 'set': {'arg0': 3, 'arg1': 4194304}},
    'draw-22': {'seed': 1, 'set': {'arg0': 11, 'arg1': 2048}},
    'draw-23': {'seed': 1, 'set': {'arg0': 3, 'arg1': 1048576}},
    'draw-24': {'seed': 2, 'set': {'arg0': 11, 'arg1': 8192}},
    'draw-25': {'seed': 4, 'set': {'arg0': 11, 'arg1': 1024}},
    'draw-26': {'seed': 4, 'set': {'arg0': 11, 'arg1': 128}},
    'draw-27': {'seed': 4, 'set': {'arg0': 3, 'arg1': 131072}},
    'draw-28': {'seed': 8, 'set': {'arg0': 3, 'arg1': 32768}},
    'draw-29': {'seed': 3, 'set': {'arg0': 0, 'arg1': 4194304}},
    'draw-30': {'seed': 11, 'set': {'arg0': 0, 'arg1': 4194304}},
    # MONK (class 6) specialist chain `and 0x38` at 0x541f64: je 0x541fbf
    # (OLD_ORDER 0x8), je 0x541fa8 (BROKEN_ONES 0x10), je 0x541f91
    # (DARK_MOON 0x20), else plain MONK at 0x541f7a.
    'monk-old-order': {'seed': 41, 'set': {'arg0': 6, 'arg1': 0x8}},
    'monk-broken-ones': {'seed': 42, 'set': {'arg0': 6, 'arg1': 0x10}},
    'monk-dark-moon': {'seed': 43, 'set': {'arg0': 6, 'arg1': 0x20}},
    'monk-all-bits': {'seed': 44, 'set': {'arg0': 6, 'arg1': 0x38}},
    # PALADIN (class 7) specialist chain `and 0x7` at 0x541fd6: je
    # 0x54202d (ILMATER 0x1), je 0x542016 (HELM 0x2), je 0x541fff
    # (MYSTRA 0x4), else plain PALADIN at 0x541fe8.
    'paladin-ilmater': {'seed': 45, 'set': {'arg0': 7, 'arg1': 0x1}},
    'paladin-helm': {'seed': 46, 'set': {'arg0': 7, 'arg1': 0x2}},
    'paladin-mystra': {'seed': 47, 'set': {'arg0': 7, 'arg1': 0x4}},
    'paladin-ilmater-mystra': {'seed': 48, 'set': {'arg0': 7, 'arg1': 0x5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

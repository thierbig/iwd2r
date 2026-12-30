"""0x761C50 CGameSprite::SpellCastEffect, in a made-up world (tools/emu/world.py).

17 sets, found by the search in that module; they reach 114 of the 130
basic blocks of the original.
"""
import world

CASE = world.case(0x761C50, 2103, 'CGameSprite', 'CGameSprite::SpellCastEffect', clean=True)

SETS = {
    'draw-0': {'seed': 4, 'set': {'arg1': b'EFFM1:2', 'arg2': 14, 'arg3': 16, 'this.field_753A': 0}},
    'draw-1': {'seed': 1, 'set': {'arg1': b'EFFM1:2', 'arg2': 28, 'arg3': 0, 'this.field_753A': 0}},
    'draw-2': {'seed': 8, 'set': {
        'arg1': b'EFFM1:2',
        'arg2': 27,
        'arg3': 0,
        'this.field_753A': 0,
        'GetResObject#0.ret': 0,
    }},
    'draw-3': {'seed': 15, 'set': {
        'arg1': b'EFFM1:2',
        'arg2': 12,
        'arg3': 16,
        'this.field_753A': 0,
        'GetResObject#1.ret': 0,
    }},
    'draw-4': {'seed': 9, 'set': {'arg1': b'EFFM1:2', 'arg2': 20, 'arg3': 16, 'this.field_753A': 0}},
    'draw-5': {'seed': 29, 'set': {'arg1': b'EFFM1:2', 'arg2': 15, 'arg3': 0, 'this.field_753A': 0}},
    'draw-6': {'seed': 0, 'set': {'arg1': b'EFFM1:2', 'arg2': 9, 'arg3': 0, 'this.field_753A': 1}},
    'draw-7': {'seed': 2, 'set': {'arg1': b'EFFM1:2', 'arg2': 33, 'arg3': 0, 'this.field_753A': 0}},
    'draw-8': {'seed': 7, 'set': {'arg1': b'EFFM1:2', 'arg2': 31, 'arg3': 16, 'this.field_753A': 0}},
    'draw-9': {'seed': 17, 'set': {'arg1': b'EFFM1:2', 'arg2': 13, 'arg3': 16, 'this.field_753A': 0}},
    'draw-10': {'seed': 18, 'set': {'arg1': b'EFFM1:2', 'arg2': 23, 'arg3': 16, 'this.field_753A': 0}},
    'draw-11': {'seed': 19, 'set': {'arg1': b'EFFM1:2', 'arg2': 34, 'arg3': 0, 'this.field_753A': 0}},
    'draw-12': {'seed': 20, 'set': {'arg1': b'EFFM1:2', 'arg2': 17, 'arg3': 0, 'this.field_753A': 0}},
    'draw-13': {'seed': 18, 'set': {'arg1': b'EFFM1:2', 'arg2': 11, 'arg3': 16, 'this.field_753A': 0}},
    'draw-14': {'seed': 2, 'set': {'arg1': b'EFFM1:2', 'arg2': 21, 'arg3': 0, 'this.field_753A': 0}},
    'draw-15': {'seed': 15, 'set': {'arg1': b'EFFM1:2', 'arg2': 12, 'arg3': 16, 'this.field_753A': 0}},
    'draw-16': {'seed': 10, 'set': {'arg1': b'EFFM1:2', 'arg2': 33, 'arg3': 0, 'this.field_753A': 0}},
    # out-of-range nID1 -> the default arm 0x7621eb (neither set-driven nor
    # pinned by the jump-table decode): ClearItemEffect + duration 0 + 4.
    'draw-17': {'seed': 4, 'set': {'arg1': b'EFFM1:2', 'arg2': 8, 'arg3': 0, 'this.field_753A': 0}},
    # glow arms the committed sets never drove (jump-table-pinned, now live):
    'draw-18': {'seed': 1, 'set': {'arg1': b'EFFM1:2', 'arg2': 9, 'arg3': 0, 'this.field_753A': 0}},
    'draw-19': {'seed': 8, 'set': {'arg1': b'EFFM1:2', 'arg2': 10, 'arg3': 16, 'this.field_753A': 0}},
    'draw-20': {'seed': 15, 'set': {'arg1': b'EFFM1:2', 'arg2': 16, 'arg3': 0, 'this.field_753A': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

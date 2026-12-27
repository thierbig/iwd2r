"""0x73C6A0 CGameSprite::sub_73C6A0, in a made-up world (tools/emu/world.py).

15 sets (12 draws plus one NULL-arg set per parameter); they reach 21 of
the 24 basic blocks of the original.  The three NULL sets fire the entry
guards in turn (UtilAssert 0x780c00, ObjCreatureAI.cpp lines 9840/9841/
9842 = the exe's push 0x2670/0x2671/0x2672 at 0x73c6a9/0x73c6c9/0x73c6eb)
and both sides assert alike, so they count as EQUAL(assert).  The three
missed (0x73c6be, 0x73c6df, 0x73c700) are the add esp,0x10 tails after
each noreturn assert: they execute only by fall-through from the call
return, so the block hook never fires for them.
"""
import world

CASE = world.case(0x73C6A0, 272, 'CGameSprite', 'CGameSprite::sub_73C6A0')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 23},
    'draw-2': {'seed': 1, 'set': {'arg2.0x1c': 8}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 4},
    'draw-7': {'seed': 12},
    'draw-8': {'seed': 18},
    'draw-9': {'seed': 0, 'set': {'arg2.0x1c': 2}},
    'draw-10': {'seed': 1},
    'draw-11': {'seed': 5},
    # the three entry guards, one per parameter
    'null-target': {'seed': 4, 'set': {'arg0': 0}},
    'null-weapon': {'seed': 4, 'set': {'arg1': 0}},
    'null-attack': {'seed': 4, 'set': {'arg2': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

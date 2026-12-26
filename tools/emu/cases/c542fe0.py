"""0x542FE0 CRuleTables::GetStartingGold, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 20 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x542FE0, 337, 'CRuleTables', 'CRuleTables::GetStartingGold', clean=True)

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'GetClassLevel#0.ret': 3,
        'GetClassLevel#1.ret': 30,
        'GetClassLevel#2.ret': 3,
        'GetClassLevel#3.ret': 3,
        'GetClassLevel#4.ret': 20,
        'GetClassLevel#5.ret': 20,
        'GetClassLevel#6.ret': 1,
        'GetClassLevel#7.ret': 3,
        'GetClassLevel#8.ret': 0,
        'GetClassLevel#9.ret': 0,
        'GetClassLevel#10.ret': 3,
        'GetClassLevel#11.ret': 3,
    }},
    'draw-1': {'seed': 1, 'set': {
        'GetClassLevel#0.ret': 1,
        'GetClassLevel#1.ret': 0,
        'GetClassLevel#2.ret': 0,
        'GetClassLevel#3.ret': 1,
        'GetClassLevel#4.ret': 30,
        'GetClassLevel#5.ret': 30,
        'GetClassLevel#6.ret': 0,
        'GetClassLevel#7.ret': 30,
        'GetClassLevel#8.ret': 3,
        'GetClassLevel#9.ret': 0,
        'GetClassLevel#10.ret': 20,
        'GetClassLevel#11.ret': 3,
    }},
    'draw-2': {'seed': 15, 'set': {
        'GetClassLevel#0.ret': 20,
        'GetClassLevel#1.ret': 1,
        'GetClassLevel#2.ret': 30,
        'GetClassLevel#3.ret': 30,
        'GetClassLevel#4.ret': 3,
        'GetClassLevel#5.ret': 3,
        'GetClassLevel#6.ret': 20,
        'GetClassLevel#7.ret': 1,
        'GetClassLevel#8.ret': 20,
        'GetClassLevel#9.ret': 20,
        'GetClassLevel#10.ret': 0,
        'GetClassLevel#11.ret': 3,
    }},
    'draw-3': {'seed': 4, 'set': {
        'GetClassLevel#0.ret': 0,
        'GetClassLevel#1.ret': 20,
        'GetClassLevel#2.ret': 0,
        'GetClassLevel#3.ret': 3,
        'GetClassLevel#4.ret': 20,
        'GetClassLevel#5.ret': 0,
        'GetClassLevel#6.ret': 0,
        'GetClassLevel#7.ret': 20,
        'GetClassLevel#8.ret': 0,
        'GetClassLevel#9.ret': 1,
        'GetClassLevel#10.ret': 30,
        'GetClassLevel#11.ret': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

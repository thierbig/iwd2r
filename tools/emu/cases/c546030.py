"""0x546030 CRuleTables::GetClassAbilityTable, in a made-up world (tools/emu/world.py).

23 sets, found by the search in that module; they reach 35 of the 36
basic blocks of the original. (block 546165 is the assert-return tail: the assert callee never returns in the emulator)
"""
import world

CASE = world.case(0x546030, 317, 'CRuleTables', 'CRuleTables::GetClassAbilityTable', clean=True)

SETS = {
    'draw-0': {'seed': 6, 'set': {'arg0': 3, 'arg1': 65536}, 'fix': {}},
    'draw-1': {'seed': 1, 'set': {'arg0': 3, 'arg1': 1193046}, 'fix': {}},
    'draw-2': {'seed': 0, 'set': {'arg0': 3, 'arg1': 8388608}, 'fix': {}},
    'draw-3': {'seed': 2, 'set': {'arg0': 3, 'arg1': 262144}, 'fix': {}},
    'draw-4': {'seed': 0, 'set': {'arg0': 255}, 'fix': {}},
    'draw-5': {'seed': 1, 'set': {'arg0': 7}, 'fix': {}},
    'draw-6': {'seed': 2, 'set': {'arg0': 2}, 'fix': {}},
    'draw-7': {'seed': 5, 'set': {'arg0': 11}, 'fix': {}},
    'draw-8': {'seed': 7, 'set': {'arg0': 4}, 'fix': {}},
    'draw-9': {'seed': 8, 'set': {'arg0': 9}, 'fix': {}},
    'draw-10': {'seed': 11, 'set': {'arg0': 5}, 'fix': {}},
    'draw-11': {'seed': 15, 'set': {'arg0': 8}, 'fix': {}},
    'draw-12': {'seed': 16, 'set': {'arg0': 10}, 'fix': {}},
    'draw-13': {'seed': 21, 'fix': {}},
    'draw-14': {'seed': 37, 'set': {'arg0': 6}, 'fix': {}},
    'draw-15': {'seed': 39, 'set': {'arg0': 3, 'arg1': 1048576}, 'fix': {}},
    'draw-16': {'seed': 0, 'set': {'arg0': 3, 'arg1': 131072}, 'fix': {}},
    'draw-17': {'seed': 5, 'set': {'arg0': 3, 'arg1': 2097152}, 'fix': {}},
    'draw-18': {'seed': 5, 'set': {'arg0': 3, 'arg1': 32768}, 'fix': {}},
    'draw-19': {'seed': 6, 'set': {'arg0': 3, 'arg1': 524288}, 'fix': {}},
    'draw-20': {'seed': 6, 'set': {'arg0': 3, 'arg1': 4194304}, 'fix': {}},
    'draw-21': {'seed': 6, 'set': {'arg0': 3, 'arg1': 65536}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-22': {'seed': 1, 'set': {'arg0': 3, 'arg1': 1193046}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

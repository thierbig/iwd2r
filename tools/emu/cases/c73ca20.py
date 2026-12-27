"""0x73CA20 CGameSprite::sub_73CA20, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original. The two NULL-arg sets fire the asserts at
0x73CA2E (curWeapon, ObjCreatureAI.cpp 9988) and 0x73CA4E (curAttack,
9989). Still unreached: the dead `add esp,0x10` tails 0x73CA43 and
0x73CA63 after the noreturn asserts.
"""
import world

CASE = world.case(0x73CA20, 137, 'CGameSprite', 'CGameSprite::sub_73CA20', clean=True)

SETS = {
    'draw-0': {'seed': 931, 'set': {'arg1.0x0': 2}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    # null-weapon: curWeapon == NULL fires the assert at 0x73CA2E
    # (ObjCreatureAI.cpp 9988).
    'null-weapon': {'seed': 0, 'set': {'arg0': 0}},
    # null-attack: curAttack == NULL fires the assert at 0x73CA4E
    # (ObjCreatureAI.cpp 9989).
    'null-attack': {'seed': 0, 'set': {'arg1': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

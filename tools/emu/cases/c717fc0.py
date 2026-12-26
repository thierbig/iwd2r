"""0x717FC0 CGameSprite::sub_717FC0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 55 of the 81
basic blocks of the original. Only sets that make a list: where there is none, the original forgets to free the empty list and ours frees it.
"""
import world

CASE = world.case(0x717FC0, 967, 'CGameSprite', 'CGameSprite::sub_717FC0', skip=('m_delete',), pure=('CSpell::GetAbility', 'CSpell::GetAbilityCount'))

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg1': 3,
        'GetCasterLevel#0.ret': 0,
        'Demand#0.ret': 1,
        'tack.GetAbilityCount()': 3,
        'tack.GetAbility(0x0).0x0': 262400,
        'tack.GetAbility(0x0).0x10': 1,
        'tack.GetAbility(0x1).0x0': 262400,
        'tack.GetAbility(0x1).0x10': 1,
        'tack.GetAbility(0x2).0x0': 262144,
        'tack.GetAbility(0x2).0x10': 3,
    }},
    'draw-1': {'seed': 7, 'set': {
        'arg1': 2,
        'GetCasterLevel#0.ret': 20,
        'Demand#0.ret': 1,
        'tack.GetAbilityCount()': 2,
        'tack.GetAbility(0x0).0x0': 262400,
        'tack.GetAbility(0x0).0x10': 1,
        'tack.GetAbility(0x1).0x0': 262144,
        'tack.GetAbility(0x1).0x10': 3,
        'tack.GetAbility(0x2).0x0': 262144,
        'tack.GetAbility(0x2).0x10': 3,
    }},
    'draw-2': {'seed': 0, 'set': {
        'arg1': 3,
        'GetCasterLevel#0.ret': 0,
        'Demand#0.ret': 1,
        'tack.GetAbilityCount()': 3,
        'tack.GetAbility(0x0).0x0': 262400,
        'tack.GetAbility(0x0).0x10': 1,
        'tack.GetAbility(0x1).0x0': 262400,
        'tack.GetAbility(0x1).0x10': 1,
        'tack.GetAbility(0x2).0x0': 262144,
        'tack.GetAbility(0x2).0x10': 3,
        'GetGenericName#5.ret': 5,
    }},
    'draw-3': {'seed': 0, 'set': {
        'arg1': 3,
        'GetCasterLevel#0.ret': 0,
        'Demand#0.ret': 1,
        'tack.GetAbilityCount()': 3,
        'tack.GetAbility(0x0).0x0': 262400,
        'tack.GetAbility(0x0).0x10': 1,
        'tack.GetAbility(0x1).0x0': 262400,
        'tack.GetAbility(0x1).0x10': 1,
        'tack.GetAbility(0x2).0x0': 262144,
        'tack.GetAbility(0x2).0x10': 3,
        'new#5.0x10': 1347,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

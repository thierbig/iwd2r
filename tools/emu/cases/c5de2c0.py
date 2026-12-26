"""0x5DE2C0 CScreenCharacter::UpdateEquipmentInformation, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 334 of the 369
basic blocks of the original. GetAC and sub_723EA0 are left out of the ordered calls: the original fetches the label text before it asks them, ours after, inside one argument list. Their results still show in the text.
"""
import world

CASE = world.case(0x5DE2C0, 5703, 'CScreenCharacter', 'CScreenCharacter::UpdateEquipmentInformation', skip=('CGameSprite::GetAC', 'CGameSprite::sub_723EA0'))

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3, 'set': {'GetIterativeAttackBonus#12.ret': 1, 'GetAbility#2.ret': 254}},
    'draw-5': {'seed': 3, 'set': {'sub_73CA20#0.ret': 2, 'UpdateTextNoTrim#13.ret': 4294967290}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

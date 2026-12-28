"""0x762890 CGameSprite::SetFeatValue, in a made-up world (tools/emu/world.py).

80 sets, found by the search in that module; they reach 86 of the 113
basic blocks of the original.  The 27 still missed are the head NUMFEATS
assert arm (7628b4) and the 26 per-case UtilAssert arms (e.g. 76293b,
762965): entered by FALLTHROUGH from a not-taken `cmp ebx,MAX; jle store`,
they run mid-TB and the TB-start block hook cannot count them - every
store arm, the default arm and both dispatch paths are driven.
"""
import world

CASE = world.case(0x762890, 1236, 'CGameSprite', 'CGameSprite::SetFeatValue', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 17},
    'draw-1': {'seed': 33},
    'draw-2': {'seed': 58},
    'draw-3': {'seed': 66},
    'draw-4': {'seed': 24, 'set': {'arg0': 39}},
    'draw-5': {'seed': 24, 'set': {'arg0': 44}},
    'draw-6': {'seed': 24, 'set': {'arg0': 63}},
    'draw-7': {'seed': 24, 'set': {'arg0': 38}},
    'draw-8': {'seed': 24, 'set': {'arg0': 41}},
    'draw-9': {'seed': 14, 'set': {'arg0': 40}},
    'draw-10': {'seed': 4, 'set': {'arg1': 0, 'arg0': 8}},
    'draw-11': {'seed': 24, 'set': {'arg0': 60, 'arg1': 12}},
    'draw-12': {'seed': 17, 'set': {'arg0': 22, 'arg1': 10}},
    'draw-13': {'seed': 17, 'set': {'arg0': 55, 'arg1': 4097}},
    'draw-14': {'seed': 17, 'set': {'arg0': 43}},
    'draw-15': {'seed': 17, 'set': {'arg0': 53}},
    'draw-16': {'seed': 17, 'set': {'arg0': 21}},
    'draw-17': {'seed': 17, 'set': {'arg0': 20}},
    'draw-18': {'seed': 1, 'set': {'arg0': 18, 'arg1': 2}},
    'draw-19': {'seed': 1, 'set': {'arg0': 57, 'arg1': 8268}},
    'draw-20': {'seed': 1, 'set': {'arg0': 64, 'arg1': 78}},
    'draw-21': {'seed': 24, 'set': {'arg0': 42, 'arg1': 4}},
    'draw-22': {'seed': 1, 'set': {'arg0': 54, 'arg1': 16460}},
    'draw-23': {'seed': 1, 'set': {'arg0': 62, 'arg1': 14}},
    'draw-24': {'seed': 17, 'set': {'arg0': 69, 'arg1': 66}},
    'draw-25': {'seed': 17, 'set': {'arg0': 23, 'arg1': 7}},
    'draw-26': {'seed': 0},
    'draw-27': {'seed': 4},
    'draw-28': {'seed': 49},
    'draw-29': {'seed': 66, 'set': {'arg1': 3}},
    'draw-30': {'seed': 58, 'set': {'arg1': 67}},
    'draw-31': {'seed': 1, 'set': {'arg0': 3, 'arg1': 76}},
    'draw-32': {'seed': 17, 'set': {'arg1': 31, 'arg0': 8}},
    'draw-33': {'seed': 24, 'set': {'arg0': 39, 'arg1': 4}},
    'draw-34': {'seed': 24, 'set': {'arg0': 44, 'arg1': 4}},
    'draw-35': {'seed': 24, 'set': {'arg0': 38, 'arg1': 4}},
    'draw-36': {'seed': 24, 'set': {'arg0': 63, 'arg1': 3}},
    'draw-37': {'seed': 24, 'set': {'arg0': 41, 'arg1': 4}},
    'draw-38': {'seed': 14, 'set': {'arg0': 40, 'arg1': 4}},
    'draw-39': {'seed': 24, 'set': {'arg0': 60, 'arg1': 2}},
    'draw-40': {'seed': 17, 'set': {'arg0': 22}},
    'draw-41': {'seed': 17, 'set': {'arg0': 55}},
    'draw-42': {'seed': 17, 'set': {'arg0': 43, 'arg1': 4}},
    'draw-43': {'seed': 17, 'set': {'arg0': 53, 'arg1': 4}},
    'draw-44': {'seed': 17, 'set': {'arg0': 21, 'arg1': 4}},
    'draw-45': {'seed': 17, 'set': {'arg0': 20, 'arg1': 4}},
    'draw-46': {'seed': 1, 'set': {'arg0': 57, 'arg1': 3}},
    'draw-47': {'seed': 1, 'set': {'arg0': 18, 'arg1': 4}},
    'draw-48': {'seed': 1, 'set': {'arg0': 64, 'arg1': 2}},
    'draw-49': {'seed': 24, 'set': {'arg0': 42, 'arg1': 3}},
    'draw-50': {'seed': 1, 'set': {'arg0': 62, 'arg1': 2}},
    'draw-51': {'seed': 1, 'set': {'arg0': 54, 'arg1': 3}},
    'draw-52': {'seed': 17, 'set': {'arg0': 69}},
    'draw-53': {'seed': 17, 'set': {'arg0': 23}},
    'draw-54': {'seed': 1},
    'draw-55': {'seed': 2},
    # store-path drives (arg1 = 1 <= every case MAX) for feats whose store
    # block was only hit via seed-default arg1 or not at all
    'draw-56': {'seed': 1, 'set': {'arg0': 4, 'arg1': 1}},
    'draw-57': {'seed': 1, 'set': {'arg0': 5, 'arg1': 1}},
    'draw-58': {'seed': 17, 'set': {'arg0': 20, 'arg1': 1}},
    'draw-59': {'seed': 17, 'set': {'arg0': 21, 'arg1': 1}},
    'draw-60': {'seed': 17, 'set': {'arg0': 22, 'arg1': 1}},
    'draw-61': {'seed': 17, 'set': {'arg0': 23, 'arg1': 1}},
    'draw-62': {'seed': 24, 'set': {'arg0': 38, 'arg1': 1}},
    'draw-63': {'seed': 24, 'set': {'arg0': 39, 'arg1': 1}},
    'draw-64': {'seed': 14, 'set': {'arg0': 40, 'arg1': 1}},
    'draw-65': {'seed': 24, 'set': {'arg0': 41, 'arg1': 1}},
    'draw-66': {'seed': 17, 'set': {'arg0': 43, 'arg1': 1}},
    'draw-67': {'seed': 24, 'set': {'arg0': 44, 'arg1': 1}},
    'draw-68': {'seed': 17, 'set': {'arg0': 53, 'arg1': 1}},
    'draw-69': {'seed': 17, 'set': {'arg0': 55, 'arg1': 1}},
    'draw-70': {'seed': 1, 'set': {'arg0': 56, 'arg1': 1}},
    'draw-71': {'seed': 24, 'set': {'arg0': 61, 'arg1': 1}},
    'draw-72': {'seed': 24, 'set': {'arg0': 63, 'arg1': 1}},
    'draw-73': {'seed': 17, 'set': {'arg0': 69, 'arg1': 1}},
    # assert-path drives at MAX+1 for the four cases no set covered at all
    # (4 ARMORED_ARCANA / 5 CLEAVE / 56 QUARTERSTAFF max 3, 61 FOCUS_EVOCATION
    # max 2) - fires the UtilAssert arm behind `cmp ebx,MAX; jle store`
    'draw-74': {'seed': 1, 'set': {'arg0': 4, 'arg1': 4}},
    'draw-75': {'seed': 1, 'set': {'arg0': 5, 'arg1': 4}},
    'draw-76': {'seed': 1, 'set': {'arg0': 56, 'arg1': 4}},
    'draw-77': {'seed': 24, 'set': {'arg0': 61, 'arg1': 3}},
    # NUMFEATS assert arm: arg0 >= 75 fails the unsigned `cmp edi,0x4b; jb`
    'draw-78': {'seed': 1, 'set': {'arg0': 75, 'arg1': 1}},
    # ARMOR_PROFICIENCY (feat 3) store arm - the only case whose store block
    # no earlier set drove (draw-31 covers only its MAX+1 assert arm)
    'draw-79': {'seed': 1, 'set': {'arg0': 3, 'arg1': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

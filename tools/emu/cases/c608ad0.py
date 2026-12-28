"""0x608AD0 CScreenCreateChar::ResetPopupPanel, in a made-up world (tools/emu/world.py).

26 sets, found by the search in that module plus one planted here; they
reach 55 of the 55 basic blocks of the original. bio-51 pins arg0 = 51
so the switch's ResetBiographyPanel arm 0x608CE4 runs (exe dt[18] maps
popup id 51 -> 0x608CE4 -> call 0x609170 = ours' ResetBiographyPanel,
src/CScreenCreateChar.cpp:1280; 0x608CF1 is its pop edi, a TB start
after the call returns). The search's 25 sets covered every used popup
id 1..21 and 52..55 but skipped 51.
"""
import world

CASE = world.case(0x608AD0, 570, 'CScreenCreateChar', 'CScreenCreateChar::ResetPopupPanel')

SETS = {
    'draw-0': {'seed': 6, 'set': {'arg0': 15}},
    'draw-1': {'seed': 4, 'set': {'arg0': 17}},
    'draw-2': {'seed': 16, 'set': {'arg0': 4}},
    'draw-3': {'seed': 0, 'set': {'arg0': 55}},
    'draw-4': {'seed': 1, 'set': {'arg0': 54}},
    'draw-5': {'seed': 3, 'set': {'arg0': 19}},
    'draw-6': {'seed': 5, 'set': {'arg0': 1}},
    'draw-7': {'seed': 7, 'set': {'arg0': 18}},
    'draw-8': {'seed': 8, 'set': {'arg0': 3}},
    'draw-9': {'seed': 9, 'set': {'arg0': 21}},
    'draw-10': {'seed': 11, 'set': {'arg0': 6}},
    'draw-11': {'seed': 14, 'set': {'arg0': 20}},
    'draw-12': {'seed': 15, 'set': {'arg0': 52}},
    'draw-13': {'seed': 17, 'set': {'arg0': 8}},
    'draw-14': {'seed': 18, 'set': {'arg0': 13}},
    'draw-15': {'seed': 22, 'set': {'arg0': 53}},
    'draw-16': {'seed': 23, 'set': {'arg0': 2}},
    'draw-17': {'seed': 30, 'set': {'arg0': 5}},
    'draw-18': {'seed': 33, 'set': {'arg0': 11}},
    'draw-19': {'seed': 0, 'set': {'arg0': 7}},
    'draw-20': {'seed': 4, 'set': {'arg0': 17, 'this.m_bPickingDomainSpells': 1}},
    'draw-21': {'seed': 6, 'set': {'arg0': 16}},
    'draw-22': {'seed': 7, 'set': {'arg0': 12}},
    'draw-23': {'seed': 2, 'set': {'arg0': 55}},
    'draw-24': {'seed': 10, 'set': {'arg0': 17}},
    'bio-51': {'seed': 24, 'set': {'arg0': 51}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

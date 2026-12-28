"""0x4C0890 CGameEffectList::ModifyAllOfType, in a made-up world (tools/emu/world.py).

3 sets; they reach all 9 basic blocks of the original.  'empty' pins the
list head NULL (this.0x4, found by the run's own fix pass) for the
empty-list return 0x4c08d1; the drawn sets never leave the list empty.
"""
import world

CASE = world.case(0x4C0890, 73, 'CGameEffectList', 'CGameEffectList::ModifyAllOfType', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-3': {'seed': 4},
    'empty': {'seed': 0, 'set': {'this.0x4': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

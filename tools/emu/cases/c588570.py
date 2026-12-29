"""0x588570 CInfButtonArray::sub_588570, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach all 20 basic
blocks of the original.  The switch selects on nType (arg1): 1 ->
SetSelectedWeaponButton, 2/4/6 -> ReadySpell(buttonNum, nType, FALSE),
3 -> ReadyItem(buttonNum, FALSE), anything else skips the switch.
draw-6 pins nType=2 (the arm the earlier case never drew) and draw-7
pins nType=6 so the case no longer relies on a lucky random draw for
it; the GetDeny retry loop (rc 4/5 retries, rc 0 falls into the
switch, anything else returns) is exercised by draw-0.
"""
import world

CASE = world.case(0x588570, 271, None, 'CInfButtonArray::sub_588570')

SETS = {
    'draw-0': {'seed': 4, 'set': {'GetDeny#0.ret': 4}},
    'draw-1': {'seed': 25},
    'draw-2': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_group.m_memberList.count': 2, 'arg1': 3}},
    'draw-3': {'seed': 22},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_group.m_memberList.count': 3}},
    'draw-6': {'seed': 0, 'set': {'arg1': 2}},
    'draw-7': {'seed': 0, 'set': {'arg1': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

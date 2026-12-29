"""0x7142D0 CGameSprite::SetSelectedWeaponButton, in a made-up world (tools/emu/world.py).

6 sets: 5 found by the search in that module, plus one hand-written set that
drives the buttonNum >= 8 assert arm the fix commit c5a529f1f restored (orig
UtilAssert 0x8abf34/0x8b7674/id 0x3e05 at 0x714353..0x714364, ours line 9970).
They reach 12 of the 13 basic blocks; the last, 0x714369, is the dead
mov eax,[esp+0x28]/add esp,0x10 tail behind the noreturn UtilAssert.
"""
import world

CASE = world.case(0x7142D0, 305, 'CGameSprite', 'CGameSprite::SetSelectedWeaponButton', clean=True)

SETS = {
    'draw-0': {'seed': 935, 'set': {'arg0': 3, 'this.m_equipment.m_items[42]': 0}},
    'draw-1': {'seed': 0, 'set': {'arg0': 3, 'this.m_equipment.m_items[42]': 0}},
    'draw-2': {'seed': 0, 'set': {'arg0': 1, 'this.m_equipment.m_items[42]': 0}},
    'draw-3': {'seed': 0, 'set': {'arg0': 4}},
    'draw-4': {'seed': 1, 'set': {'arg0': 5}},
    'assert-8': {'seed': 0, 'set': {'arg0': 8, 'this.m_equipment.m_items[42]': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

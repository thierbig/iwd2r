"""0x6AB4D0 CGameAnimationTypeMonster::GetAnimationPalette, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original. false-color and weapon-false-color take the
two palette-return arms. Still unreached: 0x6AB510 (block entered only by
fall-through after the noreturn assert) and the dead tail 0x6AB55B.
"""
import world

CASE = world.case(0x6AB4D0, 148, 'CGameAnimationTypeMonster', 'CGameAnimationTypeMonster::GetAnimationPalette', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 2, 'set': {'this.m_currentVidCell': 0}},
    'draw-4': {'seed': 9},
    'draw-5': {'seed': 11},
    # false-color: range 0 with m_falseColor set returns &m_charPalette.
    'false-color': {'seed': 2, 'set': {'arg0': 0, 'this.m_falseColor': 1}},
    # weapon-false-color: range 0x10 with m_currentVidCellWeapon and
    # m_falseColor set returns &m_weaponPalette.
    'weapon-false-color': {'seed': 0, 'set': {'arg0': 0x10, 'this.m_currentVidCellWeapon': 0x1000, 'this.m_falseColor': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

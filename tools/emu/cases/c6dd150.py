"""0x6DD150 CGameAnimationTypeCharacterOld::GetAnimationPalette, in a made-up world (tools/emu/world.py).

10 sets: the 7 found by the search in that module, plus 3 steered by hand
into the untested switch arms — the weapon arm (jump table 0x6dd224 entry 1,
0x6dd1ab: planted CVidCell with a nonzero cResRef so the real CResRef::
GetResRef 0x78AA20 walks the chain to return &m_weaponPalette; a zeroed
resref takes the je 0x6dd21e invalid arm) and the shield arm (0x6dd1d3).
Together they reach 18 of the 20 basic blocks. The two left, 6dd194 and
6dd21b, are structural: dead tails after the noreturn UtilAssert 0x780C00
(the default arm's assert already fires as EQUAL(assert) via draw-1/draw-2).
"""
import world

CASE = world.case(0x6DD150, 212, 'CGameAnimationTypeCharacterOld', 'CGameAnimationTypeCharacterOld::GetAnimationPalette', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0, 'set': {'arg0': 48}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 1, 'set': {'this.m_currentVidCell': 0}},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 9},
    'weapon-palette': {'seed': 1, 'set': {
        'arg0': 0x10,
        'this.m_currentVidCellWeapon': '&vidcell:CVidCell',
        'vidcell.cResRef.m_resRef.0': 0x41,
    }},
    'weapon-invalid': {'seed': 1, 'set': {
        'arg0': 0x10,
        'this.m_currentVidCellWeapon': '&vidcell:CVidCell',
        'vidcell.cResRef.m_resRef.0': 0,
    }},
    'shield-palette': {'seed': 1, 'set': {
        'arg0': 0x20,
        'this.m_currentVidCellShield': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

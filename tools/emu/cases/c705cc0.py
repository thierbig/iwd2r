"""0x705CC0 CGameSprite::GetMapScreenColor, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 33 of the 39
basic blocks of the original.
"""
import world

CASE = world.case(0x705CC0, 773, 'CGameSprite', 'CGameSprite::GetMapScreenColor', clean=True)

SETS = {
    'draw-0': {'seed': 29},
    'draw-1': {'seed': 2, 'set': {'this.m_moraleFailure': 0, 'this.m_remotePlayerID': 1}},
    'draw-2': {'seed': 293},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 293, 'set': {'GetCharacterPortraitNum#0.ret': 256}},
    'draw-6': {'seed': 2, 'set': {'this.m_moraleFailure': 0}},
    'draw-7': {'seed': 6, 'set': {
        'GetCharacterPortraitNum#0.ret': 255,
        'CWarp->GetPickedCharacter#0.ret': 3,
        'this.m_liveTypeAI.m_nEnemyAlly': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

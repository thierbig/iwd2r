"""0x705CC0 CGameSprite::GetMapScreenColor, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 38 of the 39
basic blocks of the original.  The one missed, 0x705d37, is the dead
tail after the noreturn UtilAssert at 0x705d21 (an enemyAlly byte
outside all nine enum classes).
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
    # EA_NEUTRAL (128) picks the third color constant (0x705d16,
    # mov ebx,ds:0x85c18c) — the only enemyAlly class no draw hit.
    'marker-neutral': {'seed': 0, 'set': {'this.m_liveTypeAI.m_nEnemyAlly': 128}},
    # The picked-sprite flash blends over PICKED_FLASH_PERIOD=20 in four
    # 5-tick quarters (0x705e33 movsx ecx,ds:0x85c19c; quarter at
    # 0x705e46; tests at 0x705e4b, 0x705e8b.., 0x705efc); the draws all
    # land in quarter 2, so pin nAUCounter (chitin+0x190e) into the
    # other three.
    'flash-q1': {'seed': 0, 'set': {
        'chitin.nAUCounter': 0,
        'this.m_liveTypeAI.m_nEnemyAlly': 2,
        'GetCharacterPortraitNum#0.ret': 3,
        'CWarp->GetPickedCharacter#0.ret': 3,
    }},
    'flash-q3': {'seed': 0, 'set': {
        'chitin.nAUCounter': 11,
        'this.m_liveTypeAI.m_nEnemyAlly': 2,
        'GetCharacterPortraitNum#0.ret': 3,
        'CWarp->GetPickedCharacter#0.ret': 3,
    }},
    'flash-q4': {'seed': 0, 'set': {
        'chitin.nAUCounter': 17,
        'this.m_liveTypeAI.m_nEnemyAlly': 2,
        'GetCharacterPortraitNum#0.ret': 3,
        'CWarp->GetPickedCharacter#0.ret': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

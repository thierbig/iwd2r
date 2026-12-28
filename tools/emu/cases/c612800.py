"""0x612800 CScreenCreateChar::UpdateCharacterAppearance, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module plus one planted here; they
reach 16 of the 17 basic blocks of the original. share-retry pins
GetShare#0/#1/#2.ret to SHARED/DENIED/SUCCESS so the retry loop head
0x61281D runs on three TB starts. 0x6128EA is the dead add esp,0x10
behind the noreturn UtilAssert 0x780C00 (the assert block 0x6128D4
itself fires in draw-1, push 0x841 = 2113 matches ours' SetSequence
assert) - structurally dark. Side-by-side reading found the exe swaps
pSprite->m_animation.m_animation to the screen's fresh animation around
UnequipAll/EquipAll (61288f save / 612898 plant / 6128b8 restore) so the
equipment visuals land in the preview animation; ours lacked that swap
(fixed in src after this case was written). The emu cannot see the
swap - UnequipAll/EquipAll are stubs that never read the pointer - so
both sides stay EQUAL with or without it; the fix rests on the reading.
"""
import world

CASE = world.case(0x612800, 293, 'CScreenCreateChar', 'CScreenCreateChar::UpdateCharacterAppearance')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {
        'EquipAll#0.ret': 2,
        'CGameAnimationType->SetSequence#0.ret': 1,
        'SetAnimationType#0.ret': 0,
    }},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'share-retry': {'seed': 0, 'set': {
        'GetShare#0.ret': 4,      # SHARED -> loop back to 0x61281D
        'GetShare#1.ret': 5,      # DENIED -> loop back again
        'GetShare#2.ret': 0,      # SUCCESS -> proceed
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

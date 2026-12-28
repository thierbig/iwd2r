"""0x5D50F0 CScreenCharacter::ResetBiography, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module plus hand-added class arms; they
reach 16 of the 17 basic blocks of the original.
The exe dispatches GetBestClass() (called on &pSprite+0x920 at 0x5D50FE) through
`dec eax; cmp eax,0xa; ja 0x5D51AE; jmp [eax*4+0x5D51E8]`; the jump table maps
classes 1..11 to 27862/19425/19422/19421/19423/27860/19427/19429/19428/27863/
19430, exactly the constants our switch writes. Each arm stores
[edi+0x744] (m_baseStats.m_biography) and returns directly.
draw-12/13 drive the two arms the search missed: class 4 (DRUID, block
0x5D5114) and class 7 (PALADIN, block 0x5D515A). draw-14 (class 12) takes the
ja default to the first assert at 0x5D51AE, EQUAL(assert).
Still unreached, and undrivable: 0x5D51C4 is a SECOND noreturn UtilAssert
(0x780C00, line 0xcb=203) placed behind the first one - reachable only if the
first assert returned, which it never does; 0x5D51DA is the dead `add esp,0x20`
tail behind those noreturn calls (the tail's `mov [edi+0x744],esi` would store
the xor'd zero from 0x5D50FC).
"""
import world

CASE = world.case(0x5D50F0, 246, None, 'CScreenCharacter::ResetBiography')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 17},
    'draw-6': {'seed': 28},
    'draw-7': {'seed': 0, 'set': {'GetBestClass#0.ret': 6}},
    'draw-8': {'seed': 3, 'set': {'GetBestClass#0.ret': 3}},
    'draw-9': {'seed': 3, 'set': {'GetBestClass#0.ret': 2}},
    'draw-10': {'seed': 1},
    'draw-11': {'seed': 5},
    # Class 4 (DRUID): jump-table entry 3 -> block 0x5D5114, bio 19421.
    'draw-12': {'seed': 0, 'set': {'GetBestClass#0.ret': 4}},
    # Class 7 (PALADIN): jump-table entry 6 -> block 0x5D515A, bio 19427.
    'draw-13': {'seed': 0, 'set': {'GetBestClass#0.ret': 7}},
    # Class 12 is outside the dec/cmp/ja range check -> default assert
    # 0x5D51AE (line 0xc7=199), EQUAL(assert).
    'draw-14': {'seed': 0, 'set': {'GetBestClass#0.ret': 12}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

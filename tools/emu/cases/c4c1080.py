"""0x4C1080 CPersistantEffect::PlaySound, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 24 of the 33
basic blocks of the original.  Set clear-arm pins CResRef::operator==
0x78ABB0 to "arg res equals the empty resref" (0x8C5CF8) so the exe's
inlined CSound::SetResRef clear arm (0x4C118A SetRes(NULL), 0x4C119C
operator=("") 0x78AD40, jmp 0x4C11A1) runs; its blocks are entered by
fall-through after the je 0x4C1186 and so are executed but never counted
by the block hook (mid-TB family, cf. task-245).  Unreached blocks:
0x4C1121 operator-new-returns-NULL arm; 0x4C1159..0x4C1171 the
release-held-res arm of the inlined SetResRef -- dead here because the
CSound was just constructed (ctor zeroes the held CRes), reachable only
when SetResRef is called twice on one CSound.
"""
import world

CASE = world.case(0x4C1080, 486, 'CPersistantEffect', 'CPersistantEffect::PlaySound', ours=('map', '?PlaySoundA@CPersistantEffect@@QAEXABVCResRef@@PAVCGameSprite@@@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'clear-arm': {'seed': 4, 'set': {'CResRef::operator==#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

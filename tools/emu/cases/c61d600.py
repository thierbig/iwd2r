"""0x61D600 CUIControlButtonCharGenAppearanceRight::OnLButtonClick, in a made-up world (tools/emu/world.py).

9 sets, 28 -> all 32 basic blocks of the original (the add-esp tails are
fall-through inside the assert blocks; see the tail note below).

- loop-shared: the first GetDeny returns SHARED (4) so the retry loop at
  0x61D657 runs once (exe 0x61d679/0x61d681 je back), then succeeds and the
  body still runs on the second deny's creature.
- gender-default: m_startTypeAI.m_nGender = 3 hits the switch default in the
  inlined IncCurrentPortrait -> UtilAssert 5575 (exe 0x61d6d1..0x61d6ee, ours
  inside IncCurrentPortrait) instead of the 51/32 modulo (0x33/0x20).
- assert-null-engine: pGame NULL drives the assert at 0x61D638 (line 13675,
  pGame != NULL && pCreateChar != NULL) EQUAL(assert).
The add-esp tail instructions 0x61d64e and 0x61d6e7..0x61d6ee never execute
as instruction PCs (their blocks ARE reached - a call does not end a block,
but noreturn UtilAssert 0x780c00 stops the machine); 0x61d800 is the common
epilogue every path flows into.
"""
import world

CASE = world.case(0x61D600, 532, 'CUIControlButtonCharGenAppearanceRight', 'CUIControlButtonCharGenAppearanceRight::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'GetDeny#0.out2.m_startTypeAI.m_nGender': 2}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 19},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 22},
    'loop-shared': {'seed': 0, 'set': {
        'GetDeny#0.ret': 4,                    # SHARED: retry once, then deny again
        'GetDeny#1.ret': 0,                    # SUCCESS
        'GetDeny#1.out2.m_startTypeAI.m_nGender': 2,
    }},
    'gender-default': {'seed': 0, 'set': {
        'GetDeny#0.ret': 0,
        'GetDeny#0.out2.m_startTypeAI.m_nGender': 3,
    }},
    'assert-null-engine': {'seed': 40, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x66E6A0 CUIControlButtonSpellbookSpellInfoIcon::Render, in a made-up world (tools/emu/world.py).

8 sets: the 5 the search of that module found, plus count-neg (seed 7) and
two variants of it.  count-neg plants m_nRenderCount = 0xffff (-1 as the
SHORT at this+0x132 the exe reads at 66e6e6) and reached the whole reload
path CResRef::operator== (40f940, 66e7e7) -> CVidCell::SetResRef's inline
body (66e7f4..66e8c4) -> CDimm::GetResObject -> CRes::Request ->
GetCurrentFrameSize -> Render.  That set was a real FINDING: the exe skips
the decrement for any count <= 0 (test ax,ax; jle 66e704 -- SIGNED), ours
decremented on != 0 and wrote this+0x132=fe where the exe did not; fixed in
src (Render now decrements only when m_nRenderCount > 0) -- the set stays
as the reproducer, now EQUAL.  reload-fail pins GetResObject#0.ret = 0 so
SetResRef's request fails (pRes NULL at 66e8d6/66e8fc); count-neg-dtor
pins the dtor ret as the search's second form did.

Together they reach 44 of the 51 basic blocks.  Still unreached: 66e7ff,
66e810, 66e814, 66e81f, 66e83b, 66e85c are the arms of SetResRef's inline
reload that need a CVidCell already holding a cached res -- vcIcon is a
fresh local and its stubbed ctor starts it empty, no set input can fill
it; 66e98c is the dead add esp tail behind the noreturn UtilAssert (the
stubbed CVidCell::Render never returns 0).
"""
import world

CASE = world.case(0x66E6A0, 826, 'CUIControlButtonSpellbookSpellInfoIcon', 'CUIControlButtonSpellbookSpellInfoIcon::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 6},
    'count-neg': {'seed': 7},
    'count-neg-dtor': {'seed': 7, 'set': {'~CVidCell#0.ret': 0}},
    'reload-fail': {'seed': 7, 'set': {'GetResObject#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

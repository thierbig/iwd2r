"""0x481A10 CGameContainer::FillPoly, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 24 of the 25
basic blocks of the original. draw-empty pins 0 rectangles so the exe's
`jle 0x481c19` (esi = field_8D6 count <= 0) jumps straight to the CVidPoly
dtor leader 0x481c19; with rects on screen the exit loop count drives the
same leader by fallthrough off the not-taken `jl 0x481ae6`.
pvid-null pins arg1 (pVidMode) to 0 so the exe's second NULL check
`cmp [esp+0x9c],ebx / jne 0x481a5f` (esp+0x9c = the pVidMode stack arg)
falls through into the UtilAssert body 0x481a47 (line 2691,
pInfinity/pVidMode NULL) and both sides stop at the noreturn assert
EQUAL: ours' UTIL_ASSERT(pInfinity != NULL && pVidMode != NULL) is the
same condition (pInfinity = &pArea->m_cInfinity both sides, so only
pVidMode can be NULL in a real plant; the first check `cmp edi,ebx /
je 0x481a47` fires only for arg0 == -0x4cc). The assert id differs by
line number (exe 0xa83 = 2691 vs ours 0x687) but the noreturn verdict
compares callee name and the calls made before it, which match.
Behind the noreturn UtilAssert 0x780c00 the `add esp,0x10` at 0x481a5c is
dead. Nothing to drive.
"""
import world

CASE = world.case(0x481A10, 568, 'CGameContainer', 'CGameContainer::FillPoly', skip=('CBaldurEngine::CheckEnableLeftPanel',))

SETS = {
    'draw-0': {'seed': 864, 'set': {
        'this.field_8D6.0x4': '&rects:CRect*',
        'this.field_8D6.0x8': 5,
        'FXUnlock#0.ret': 1,
    }},
    'draw-1': {'seed': 0, 'set': {'this.field_8D6.0x4': '&rects:CRect*', 'this.field_8D6.0x8': 5}},
    'draw-2': {'seed': 2, 'set': {'this.field_8D6.0x4': '&rects:CRect*', 'this.field_8D6.0x8': 5}},
    'draw-empty': {'seed': 864, 'set': {'this.field_8D6.0x8': 0}},
    'pvid-null': {'seed': 864, 'set': {'arg1': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

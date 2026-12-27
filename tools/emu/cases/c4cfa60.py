"""0x4CFA60 CGameTrigger::Render, in a made-up world (tools/emu/world.py).

7 sets: the 5 search draws plus two steered arms.  Together they reach
33 of the 37 basic blocks.  Still unreached: 4cfa82 is the add esp tail
behind the noreturn UTIL_ASSERT(pVidMode) (the 'assert' set fires the
assert itself); 4cfaff, 4cfb62 and 4cfbc2 are the xor eax,eax arms with
pActiveEngine == NULL -- the exe then calls the real PackColor with a
NULL this and dies (three novm probes ERRORed on the orig side,
icount<=40), so those states are exe-hostile and out of reach.
"""
import world

CASE = world.case(0x4CFA60, 443, 'CGameTrigger', 'CGameTrigger::Render', clean=True)

SETS = {
    'draw-0': {'seed': 22},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 17},
    # NULL pVidMode -> the UTIL_ASSERT at the top (4cfa6d/4cfa82).
    'assert': {'seed': 22, 'set': {'arg1': 0}},
    # The rgbAction arm: type 0, armed+detected trap, id == the area's
    # m_iPicked, game state 2 / icon 36, not 3d-accelerated, with an
    # active engine so GetCurrentVideoMode() is non-NULL (4cfafa).
    'deep-act': {'seed': 22, 'set': {
        'this.m_triggerType': 0, 'this.m_trapActivated': 1,
        'this.m_trapDetected': 1, 'this.m_id': 7,
        'this.m_pArea.m_iPicked': 7,
        'chitin.m_pObjectGame.m_nState': 2,
        'chitin.m_pObjectGame.m_iconIndex': 36,
        'chitin.cVideo.m_bIs3dAccelerated': 0,
        'chitin.pActiveEngine.pVidMode.m_nWidth': 800}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

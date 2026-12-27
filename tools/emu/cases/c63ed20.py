"""0x63ED20 CUIControlButtonLoadScreenShot::Render, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module plus pinned paths; they reach
17 of the 18 basic blocks of the original (verify run: 9 EQUAL +
1 EQUAL(assert), see the evidence doc for the exact tally).

Deeper-sets history: the search first dug out two real differences.
- The clip rectangle goes BY VALUE into CScreenLoad::DrawScreenShot in the
  original (0x63d712 ret 0x18 in 0x63D460; caller builds a stack copy at
  0x63ee39..0x63ee5f before call 0x63ee71) while ours took const CRect&.
  Fixed in src (commit 6c21f947d); after the fix the search went from
  {'EQUAL': 175, 'DIFF': 285} to all EQUAL on every seed.
- The render-count gate: the original decrements only for POSITIVE counts
  (0x63ed6e test ax,ax; 0x63ed71 jle 0x63edbb; SHORT at this+0x132) while
  ours used != 0, so a negative count drew AND decremented (DIFF record
  ours ['changed', ['this+0x132=fe']]). Fixed in src (commit 1f1f6cfbf,
  all four sibling Renders); 'negcount' below pins that path.

Set roles:
- draw-0..3: plain draws (count nonzero, inactive-render allowed).
- lock-dec: count 2 -> the CSingleLock lock/decrement lane
  (0x63ed73/0x63ed87/0x63ed9a/0x63edaa).
- force-zerocount: bForce (arg0) with count 0 -> passes the count gate via
  bForce and the 0x63ed71 jle skips the decrement.
- force-count: bForce with count 2 -> draws and decrements.
- negcount: count -1 -> the exe draws WITHOUT decrementing; the pre-fix
  ours decremented to 0xfe (the DIFF this set keeps pinned).
- null-engine-load: g_pBaldurChitin->m_pEngineLoad NULL -> the assert block
  0x63edcf (exe UtilAssert 0x780C00 with __LINE__ 2672; ours
  UTIL_ASSERT in CScreenLoad.cpp), terminating as EQUAL(assert).

0x63ede4 is unreachable: it sits behind the noreturn assert at 0x63edcf.

No stub return drives control flow inside this function (IntersectRect and
the CSingleLock results are unused), so there is no stub-flip set here.
"""
import world

CASE = world.case(0x63ED20, 363, 'CUIControlButtonLoadScreenShot', 'CUIControlButtonLoadScreenShot::Render')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 9},
    'lock-dec': {'seed': 21, 'set': {'m_bActive': 1, 'm_nRenderCount': 2}},
    'force-zerocount': {'seed': 22, 'set': {'m_bActive': 1, 'm_nRenderCount': 0, 'arg0': 1, 'm_nID': 3}},
    'force-count': {'seed': 23, 'set': {'m_bActive': 1, 'm_nRenderCount': 2, 'arg0': 1, 'm_nID': 3}},
    'negcount': {'seed': 24, 'set': {'m_bActive': 1, 'm_nRenderCount': -1}},
    'negcount-force': {'seed': 26, 'set': {'m_bActive': 1, 'm_nRenderCount': -1, 'arg0': 1, 'm_nID': 3}},
    'null-engine-load': {'seed': 25, 'set': {'m_bActive': 1, 'm_nRenderCount': 2, 'chitin.m_pEngineLoad': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

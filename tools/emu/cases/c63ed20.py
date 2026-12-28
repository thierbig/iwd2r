"""0x63ED20 CUIControlButtonLoadScreenShot::Render, in a made-up world (tools/emu/world.py).

12 sets, pinned paths; they reach 17 of the 18 basic blocks of the
original (verify run: 11 EQUAL + 1 EQUAL(assert), see the evidence doc).

Task 258 (read side by side, no stub drives anything here, no loop):
every store, call and branch of the original has its statement in ours
(0x63ed3d m_bActive, 0x63ed45 m_bInactiveRender, 0x63ed5d/0x63ed63 the
count/bForce gates, 0x63ed71 jle, 0x63ed9a dec WORD, 0x63edc1 m_pEngineLoad,
0x63ee22 IntersectRect, 0x63ee3c/0x63ee6d the top-left corner,
0x63ee71 DrawScreenShot(m_nID - 1, &corner, rClip by value) ret 0x18).
The old sets pinned their members FLAT ('m_bActive', 'm_nRenderCount',
'm_nID'): flat pins are silent no-ops, so 'lock-dec', 'negcount' and
'null-engine-load' returned FALSE at 0x63ed4e without doing anything, and
'force-zerocount'/'force-count' ran on a drawn nonzero count.  Now pinned
as 'this.<member>'; one --one run each shows the path.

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
- inactive-off: not active, no inactive render -> FALSE at 0x63ed4e.
- inactive-render: m_bActive 0, m_bInactiveRender 1 -> draws and decrements.
- draw-0..3: plain draws over four draws of the rectangles.
- lock-dec: count 2 -> the CSingleLock ctor/Lock/Unlock/dtor lane
  (0x63ed73/0x63ed87/0x63ed9a/0x63edaa), count 2 -> 1.
- zerocount-noforce: count 0, bForce 0 -> FALSE at 0x63ed67.
- force-zerocount: bForce (arg0) with count 0 -> passes the count gate via
  bForce and the 0x63ed71 jle skips the decrement (count stays 0).
- force-count: bForce with count 2 -> draws and decrements.
- negcount: count -1 -> the exe draws WITHOUT decrementing; the pre-fix
  ours decremented to 0xfe (the DIFF this set keeps pinned).
- negcount-force: the same with bForce.
- null-engine-load: g_pBaldurChitin->m_pEngineLoad NULL -> the assert block
  0x63edcf (exe UtilAssert 0x780C00 with __LINE__ 2672; ours
  UTIL_ASSERT in CScreenLoad.cpp), terminating as EQUAL(assert).

Not tested: 0x63ede4 (add esp,0x10 behind the noreturn assert) and the
four CSingleLock calls run as stubs on the original's side (0x7e6cbb /
0x7e6ce2 / 0x7e6cf7 x2, inlined in ours): only the manager+0x56 receiver
and the INFINITE argument are compared.

No stub return drives control flow inside this function (IntersectRect and
the CSingleLock results are unused), so there is no stub-flip set here.
"""
import world

CASE = world.case(0x63ED20, 363, 'CUIControlButtonLoadScreenShot', 'CUIControlButtonLoadScreenShot::Render')

SETS = {
    'inactive-off': {'seed': 4, 'set': {'this.m_bActive': 0, 'this.m_bInactiveRender': 0}},
    'inactive-render': {'seed': 0, 'set': {'this.m_bActive': 0, 'this.m_bInactiveRender': 1, 'this.m_nRenderCount': 1}},
    'draw-0': {'seed': 4, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': 3}},
    'draw-1': {'seed': 0, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': 3}},
    'draw-2': {'seed': 6, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': 3}},
    'draw-3': {'seed': 9, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': 3}},
    'lock-dec': {'seed': 21, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': 2}},
    'zerocount-noforce': {'seed': 27, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': 0, 'arg0': 0}},
    'force-zerocount': {'seed': 22, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': 0, 'arg0': 1, 'this.m_nID': 3}},
    'force-count': {'seed': 23, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': 2, 'arg0': 1, 'this.m_nID': 3}},
    'negcount': {'seed': 24, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': -1}},
    'negcount-force': {'seed': 26, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': -1, 'arg0': 1, 'this.m_nID': 3}},
    'null-engine-load': {'seed': 25, 'set': {'this.m_bActive': 1, 'this.m_nRenderCount': 2, 'chitin.m_pEngineLoad': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

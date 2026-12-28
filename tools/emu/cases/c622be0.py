"""0x622BE0 CUIControlScrollBarCharGenFeats::OnScrollUp, in a made-up world (tools/emu/world.py).

6 sets; they reach 6 of the 9 basic blocks of the original.
No set reaches 0x622c08, 0x622c52 (dead add esp,0x10 behind the noreturn
UtilAssert 0x780C00) or 0x622c3d (the second pCreateChar NULL assert,
inside the inlined UpdateScrollBar: both loads read the same pinned
cell, so the machine always dies at the first assert when it is NULL).
neg-top found a real exe diff, fixed in src (224903772): the exe
zero-extends m_nTopFeat before the max(x-1,0) clamp (0x622C0D mov
ax,[esi+0x14ac], setl clamp 0x622C17..0x622C1D clamps the 32-bit
result only), so -1 wraps to 0xFFFE where ours clamped to 0;
engine-null pins m_pEngineCreateChar NULL -> the 17144 assert
(0x622bf3, EQUAL(assert)); top-zero pins the setl clamp boundary.
"""
import world

CASE = world.case(0x622BE0, 148, 'CUIControlScrollBarCharGenFeats', 'CUIControlScrollBarCharGenFeats::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 30}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 2}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 30}},
    'neg-top': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': -1}},
    'top-zero': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 0}},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

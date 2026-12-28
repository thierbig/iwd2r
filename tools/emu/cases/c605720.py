"""0x605720 CUIControlButtonConnection605570::OnLButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 20 of the 22
basic blocks of the original.
id-3 drives the default arm's UTIL_ASSERT(FALSE) at 0x605798 (__LINE__ 9246);
engine-null fires the pConnection assert at 0x60574B (__LINE__ 9208).
The only misses left are the dead add-esp,0x10 tails behind the noreturn
UtilAssert 0x780c00 (0x605760, 0x6057AE).
"""
import world

CASE = world.case(0x605720, 281, 'CUIControlButtonConnection605570', 'CUIControlButtonConnection605570::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 2}},
    'draw-1': {'seed': 0, 'set': {'this.m_nID': 1}},
    'draw-2': {'seed': 5, 'set': {'this.m_nID': 2}},
    'draw-3': {'seed': 17, 'set': {'this.m_nID': 1}},
    'draw-4': {'seed': 2, 'set': {'this.m_nID': 1}},
    'draw-5': {'seed': 3, 'set': {'this.m_nID': 1}},
    'id-3': {'seed': 0, 'set': {'this.m_nID': 3}},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineConnection': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x65BA80 CScreenSave::FreeGameSlots, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 29 of the 30
basic blocks of the original.
0x65BBD6 is the loop-tail join, entered only by FALLTHROUGH (its je at
0x65BBC4 fires only on a NULL slot pointer, but the seven member reads
before it -- first `mov eax,[ecx+0x10]` at 0x65BAA1 -- deref that same
slot and fault first, so the je can never fire on a completing run).
Fallthrough-entered leaders never fire the block hook; the traces prove
the tail runs on both sides: items[0..6] each complete ~dtor + delete,
and every following iteration only happens through 0x65BBD6's
`mov eax,[esi+0x458]; inc edi; cmp/jl`.
"""
import world

CASE = world.case(0x65BA80, 378, 'CScreenSave', 'CScreenSave::FreeGameSlots')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_aGameSlots.items[1].m_cBmpResPortrait4.m_pData': 0,
        'this.m_aGameSlots.items[3].m_cBmpResPortrait0.m_pData': 0,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_aGameSlots.items[0].m_cBmpResPortrait3.m_pData': 0,
        'this.m_aGameSlots.items[0].m_cBmpResPortrait1.m_pData': 0,
        'this.m_aGameSlots.items[0].m_cResScreenShot.m_pData': 0,
    }},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1, 'set': {'this.m_aGameSlots.items[2].m_cBmpResPortrait2.m_pData': 0}},
    'draw-4': {'seed': 0, 'set': {
        'this.m_aGameSlots.items[0].m_cBmpResPortrait4.m_pData': 0,
        'this.m_aGameSlots.items[0].m_cBmpResPortrait5.m_pData': 0,
    }},
    'draw-5': {'seed': 6},
    'draw-6': {'seed': 21},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

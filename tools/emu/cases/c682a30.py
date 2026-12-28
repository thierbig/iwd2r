"""0x682A30 CUIControlButtonStoreStoreSpell::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets; they reach 27 of the 30 basic blocks of the original.
assert-store fires the pStore != NULL assert at 0x682A65 (line 12197),
assert-ptext fires the GetControl(0x17) NULL assert at 0x682B3C (line 12216)
- both EQUAL(assert).
The three unreached blocks 0x682A7A / 0x682AB1 / 0x682B51 are the dead
`add esp,0x10` tails behind the noreturn UtilAssert 0x780C00 calls.
"""
import world

CASE = world.case(0x682A30, 457, 'CUIControlButtonStoreStoreSpell', 'CUIControlButtonStoreStoreSpell::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 724},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 9},
    # pStore NULL -> assert at 0x682A65 (line 12197)
    'assert-store': {'seed': 724, 'set': {'chitin.m_pEngineStore': 0}},
    # panel id 5 passes, GetControl(0x17) NULL -> assert at 0x682B3C (line 12216)
    'assert-ptext': {'seed': 724, 'set': {
        'this.m_pPanel.m_nID': 5,
        'this.m_pPanel.GetControl(0x17)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

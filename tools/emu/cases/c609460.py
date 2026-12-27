"""0x609460 CScreenCreateChar::ResetCustomPortraitsPanel, in a made-up world (tools/emu/world.py).

8 sets: the 5 search draws plus pgame-null, ctrl1-null and ctrl0-null; they
reach 24 of the 31 basic blocks of the original.
pgame-null plants chitin.m_pObjectGame 0 (0x609476 assert, EQUAL(assert));
ctrl1-null / ctrl0-null place arg0 as a CUIPanel and make GetControl(0x1) /
GetControl(0x0) return 0 — both sides fire the 0x609518 / 0x60957D asserts
(EQUAL(assert)), but those blocks are fall-through-only (entered past
`jne`), so UC_HOOK_BLOCK never counts them.
Still missed: those two + 0x60948B/0x6094AE/0x6094D7/0x60952D/0x609592 —
dead tails after the noreturn UtilAssert calls.
"""
import world

CASE = world.case(0x609460, 377, 'CScreenCreateChar', 'CScreenCreateChar::ResetCustomPortraitsPanel')

SETS = {
    'draw-0': {'seed': 222, 'set': {'this.m_pPortraits': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'GetPortraits#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pPortraits': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'UpdatePortraitList#1.ret': 1}},
    'pgame-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'ctrl1-null': {'seed': 0, 'set': {
        'arg0': '&panel:CUIPanel*',
        'panel.GetControl(0x1)': 0,
    }},
    'ctrl0-null': {'seed': 0, 'set': {
        'arg0': '&panel:CUIPanel*',
        'panel.GetControl(0x0)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

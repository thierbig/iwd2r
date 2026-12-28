"""0x4E5EE0 CUIControlEditScrollBar::OnPageDown, in a made-up world (tools/emu/world.py).

7 sets; they reach 30 of the 33 basic blocks of the original. The exe inlines
CUIControlEditMultiLineScroller::OnPageDown AND CUIControlScrollBar::AdjustScrollBar
into these 436 bytes; ours keeps both out-of-line (NOTE: Uninline,
src/CUIControlEditMultiLine.cpp) -- record counts differ, semantics match.

The three unreached blocks are counter-invisible, not unreached: 0x4E5F5E and
0x4E6021 are entered by fallthrough of not-taken jle (4e5f5c, 4e6013), 0x4E602B
by fallthrough of not-taken jge 4e6029, and the block hook only fires at TB
starts. --one traces prove all three: field_87A(10)<field_878(11) resets
field_86E to 0 and runs 4e5f5e -> 4e5f6a jmp -> 4e6021 -> quotient 0 < 60 ->
4e602b min-clamp -> +0x144=0; field_86E=0 arg0=3 runs 4e6015 -> 4e6021 ->
quotient 6 < 60 -> 4e602b -> +0x144=6; records identical both sides.
above-0x7fff differs without the fix: the original drops bit 15 of the count.

Generated search sets that plant field_892 = 0 or 1 DIFF and must not ship:
GetControl then resolves to the scroller itself / an unpinned control (the game
always targets the CUIControlEditScrollBar), so AdjustScrollBar's hard-coded
CUIControlScrollBar offsets 0x142/0x144/0x146 alias the scroller's CVidMosaic
interior (m_paletteAffects.pRangeTints[1..3]) -- and ours' layout there is +2
vs the exe's (field_maps reconciles), so the same offset aliases different
members per side. Fixture artifact, not a code difference: ours' 0x4E4C80
AdjustScrollBar is arm-for-arm identical to the exe's inlined body.
"""
import world

CASE = world.case(0x4E5EE0, 436, 'CUIControlEditScrollBar', 'CUIControlEditScrollBar::OnPageDown')

SETS = {
    'draw-0': {'seed': 6, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 40,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 60,
        'this.field_144': 33,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 3,
    }},
    'draw-1': {'seed': 21, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 4,
        'this.m_pPanel.GetControl(0x1).field_87A': 0,
        'this.m_pPanel.GetControl(0x1).field_86E': 1,
        'this.field_142': 1,
        'this.field_144': 100,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 1,
    }},
    'draw-2': {'seed': 18, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 4,
        'this.m_pPanel.GetControl(0x1).field_87A': 4,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 1,
        'this.field_144': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 4294967295,
    }},
    'draw-3': {'seed': 14, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 4,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 60,
        'this.field_144': 100,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 0,
    }},
    'draw-4': {'seed': 8, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 40,
        'this.m_pPanel.GetControl(0x1).field_86E': 0,
        'this.field_142': 100,
        'this.field_144': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 32767,
    }},
    'draw-5': {'seed': 20, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 0,
        'this.m_pPanel.GetControl(0x1).field_87A': 0,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 100,
        'this.field_144': 100,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 4294967295,
    }},
    'above-0x7fff': {'seed': 6, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 40,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 60,
        'this.field_144': 33,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 0xFFFF,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x4E3770 CUIControlTextDisplay::SetItemTextColor, in a made-up world (tools/emu/world.py).

7 sets. The search's 5 reach 13 of the 19 basic blocks of the original.
pos-null pins arg0 = NULL so the exe takes the posBossItem==NULL assert
block 0x4E37D9 (line 6953, ours asserts the same -> EQUAL(assert); the
tails 0x4E37C7/0x4E37EE behind UtilAssert 0x780C00 stay dead).
recolor-walk pins the walk's stay-condition: both nodes' data claim
m_posBoss == n0's fixed slot (0x20030100), so the exe's
[data+8] == posBossItem check at 0x4E3819 passes into the store arm
0x4E381E (m_rgbTextColor at data+0x14) and 0x4E3822.
"""
import world

CASE = world.case(0x4E3770, 269, 'CUIControlTextDisplay', 'CUIControlTextDisplay::SetItemTextColor')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-2': {'seed': 17, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-3': {'seed': 9, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-4': {'seed': 12, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'this.m_plstStrings.count': 3,
    }},
    'pos-null': {'seed': 21, 'set': {
        'this.field_AAF': 0,
        'arg0': 0,
        'this.m_plstStrings.count': 3,
    }},
    'recolor-walk': {'seed': 33, 'set': {
        'this.m_posHighlightedItem': 0,
        # 'node:<elem>:<left>:<idx>': left=1 links n0.pNext -> n1 so the
        # walk takes its second iteration (world.py content())
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:1:0',
        'this.m_plstStrings.count': 3,
        # GetBossPos() == posBossItem is the walk's stay-condition: the exe
        # reads it as [node.data + 8]. CDisplayString draws as raw dwords
        # ('n0.data.0x0'..), and node labels place at fixed slots
        # (n0 = 0x20030100), so pin both nodes' data cell 0x8 to claim n0
        # as boss and the walk stays linked past n0 into n1.
        'this.m_plstStrings.n0.data.0x8': 0x20030100,
        'this.m_plstStrings.n1.data.0x8': 0x20030100,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

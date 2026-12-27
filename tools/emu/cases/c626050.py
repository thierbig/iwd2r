"""0x626050 CScreenInventory::GetSlotByPosition, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 21 of the 24
basic blocks of the original.
The three new sets pin pure-callee answers (CUIManager::GetPanel /
CUIPanel::GetControl never execute on either side) to NULL, firing the
guard asserts: 0x626064 GetPanel(0x2)==NULL (exe __LINE__ 1151 / ours
CScreenInventory.cpp 721), 0x626095 GetControl(0x65)==NULL on the first
slot region (1158 / 728), 0x6260EB GetControl(0x32)==NULL (1167 / 739).
The three blocks still unreached, 0x626079 / 0x6260AA / 0x626100, are
the `add esp` tails behind the noreturn UtilAssert 0x780C00 - dead by
construction.
"""
import world

CASE = world.case(0x626050, 235, 'CScreenInventory', 'CScreenInventory::GetSlotByPosition')

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 19, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x32).m_nID': 10}},
    'draw-3': {'seed': 19, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x32).m_nID': 48}},
    'panel-null': {'seed': 19, 'set': {'this+0x30.GetPanel(0x2)': 0}},
    'control65-null': {'seed': 19, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x65)': 0}},
    'control50-null': {'seed': 19, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x32)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

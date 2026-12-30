"""0x5BB600 CInfGame::InventoryInfoPersonal, in a made-up world (tools/emu/world.py).

8 sets: 7 found by the search in that module, plus draw-7, which drives the
GetItemType match arm (0x5bb75b/0x5bb75f): slot 43 with m_items[43]==NULL,
a8==TRUE and m_items[44] planted as a named CItem ('&item44:CItem') whose
pure lookup is pinned 'item44.GetItemType()': 47 (GetItemType is PURE in
world.py -- its value is steered under the receiver tag, so a 'GetItemType#N.ret'
set key would be silently ignored) -> the exe takes je 0x5bb75b, reloads the
sprite, sets nSlotNum=10 (ebx=0xa; the trace shows the pItem out as
m_items[10]). They reach 42 of the 42 basic blocks of the original.
"""
import world

CASE = world.case(0x5BB600, 510, 'CInfGame', 'CInfGame::InventoryInfoPersonal', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 15, 'set': {'GetShare#0.out2.m_equipment.m_items[45]': 0}},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 15, 'set': {
        'GetShare#0.out2.m_equipment.m_items[45]': 0,
        'GetShare#0.out2.m_equipment.m_items[46]': 0,
        'arg0': 0,
    }},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 15, 'set': {
        'GetShare#0.out2.m_equipment.m_items[45]': 0,
        'GetShare#0.out2.m_equipment.m_items[46]': 0,
        'arg0': 0,
        'GetShare#0.out2.m_nWeaponSet': 1,
    }},
    'draw-5': {'seed': 34},
    'draw-6': {'seed': 36},
    # slot 43, empty hand, a8==TRUE, offhand planted ('&item44:CItem') whose
    # PURE GetItemType lookup returns 47 (0x2f) -> the exe takes je 0x5bb75b
    # and sets nSlotNum=10 (ebx=0xa). GetItemType is steered under its
    # receiver tag (world.py PURE), not under 'GetItemType#N.ret'.
    'draw-7': {'seed': 15, 'set': {
        'arg1': 43,
        'arg7': 1,
        'GetShare#0.out2.m_equipment.m_items[43]': 0,
        'GetShare#0.out2.m_equipment.m_items[44]': '&item44:CItem',
        'item44.GetItemType()': 47,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x5C7440 CInfGame::PutBackItem, in a made-up world (tools/emu/world.py).

6 sets: five from the search in this module plus a hand-steered
full-equip set; together they reach 46 of the 47 basic blocks of the
original. The one missed block 5c75b2 is the operator-new-returns-NULL
arm after the disposable-item node allocation (new# pins are never
planted NULL: world.NEVER_NULL).
"""
import world

CASE = world.case(0x5C7440, 619, 'CInfGame', 'CInfGame::PutBackItem')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5, 'set': {'GetShare#0.out2.m_equipment.m_items[24]': 0}},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
    # The scan at 5c74aa walks slots m_items[18..33] (out+0x4b20..0x4b5c,
    # esi steps 4, edi = 18..33, cmp esi,0x4b5c jle): a NULL slot writes
    # edi into the slot-id local (5c74bd), a non-NULL slot with
    # GetFlagsFile bit0 CLEAR writes edi into ebp (5c74cc). With every
    # slot non-NULL and bit0 SET, both locals keep their -1 inits, so
    # the test/jl pairs at 5c74de and 5c7510/5c7512 both fall into the
    # message arm at 5c75d2 (5c75da-5c7620: CString msg, 0x7fbe4e,
    # state 3).  The entry call and GetShare need pins too: seed 0's
    # drawn entry answer has bit0 clear (je 5c764d before the scan) and
    # the drawn GetShare ret is a failure (jne 5c7697).
    'full-equip': {'seed': 0, 'set': {
        'arg0.GetFlagsFile()': 1,   # entry call: bit0 set, else je 5c764d before the scan
        'GetShare#0.ret': 0,        # success, else jne 5c7697 releases and exits
        'GetShare#0.out2.m_equipment.m_items[18]': '&it18:CItem',
        'it18.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[19]': '&it19:CItem',
        'it19.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[20]': '&it20:CItem',
        'it20.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[21]': '&it21:CItem',
        'it21.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[22]': '&it22:CItem',
        'it22.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[23]': '&it23:CItem',
        'it23.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[24]': '&it24:CItem',
        'it24.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[25]': '&it25:CItem',
        'it25.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[26]': '&it26:CItem',
        'it26.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[27]': '&it27:CItem',
        'it27.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[28]': '&it28:CItem',
        'it28.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[29]': '&it29:CItem',
        'it29.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[30]': '&it30:CItem',
        'it30.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[31]': '&it31:CItem',
        'it31.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[32]': '&it32:CItem',
        'it32.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[33]': '&it33:CItem',
        'it33.GetFlagsFile()': 1,
        'GetShare#0.out2.m_equipment.m_items[34]': '&it34:CItem',
        'it34.GetFlagsFile()': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x604410 CUIControlButtonConnectionSerialBaudRate::OnLButtonClick, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 22 of the 25
basic blocks of the original.
Missed: 0x604450 and 0x6044DF are dead add esp,0x10 tails behind the two
noreturn UtilAssert calls 0x780C00 (ids 8395/8368). 0x6044F9 is the
popup-stack-empty arm of the inlined GetTopPopup: the original then reads
GetTopPopup()->m_nID with no NULL check, so taking it faults at [NULL+0x20]
on both sides and no pin (raw-cell or member-name through the connection
pointer) reaches it.
"""
import world

CASE = world.case(0x604410, 291, 'CUIControlButtonConnectionSerialBaudRate', 'CUIControlButtonConnectionSerialBaudRate::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 4}},
    'draw-1': {'seed': 2, 'set': {'this.m_nID': 3}},
    'draw-2': {'seed': 3, 'set': {'this.m_nID': 7}},
    'draw-3': {'seed': 6, 'set': {'this.m_nID': 6}},
    'draw-4': {'seed': 8, 'set': {'this.m_nID': 9}},
    'draw-5': {'seed': 12, 'set': {'this.m_nID': 10}},
    'draw-6': {'seed': 23, 'set': {'this.m_nID': 8}},
    'draw-7': {'seed': 31, 'set': {'this.m_nID': 5}},
    'draw-8': {'seed': 5, 'set': {'this.m_nID': 4}},
    # m_pEngineConnection NULL -> UtilAssert 8395 at 0x60443B
    'assert-manager': {'seed': 1, 'set': {'chitin.m_pEngineConnection': 0}},
    # case 11 -> 256000 arm at 0x6044C2
    'baud-256k': {'seed': 1, 'set': {'this.m_nID': 11}},
    'draw-9': {'seed': 7, 'set': {'this.m_nID': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

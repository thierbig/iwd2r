"""0x5C9C90 CInfGame::ChangeStoreMarkup, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 46 of the 47
basic blocks of the original. the CMessageStoreDemand arm (0x5C9DDA..0x5C9E26) = a connected client whose SetResRef stub loaded a store (m_pVersion "STORV9.0", m_bLocalCopy set via the opt-in .loaded stack-store key), not hosting, demand still pending; new-0-null/new-1-null pin new#k.ret: 0 (world.py m_new honours the pin) and drive the operator-new-returns-NULL arms 0x5C9E24 (CMessageStoreDemand) and 0x5C9EBE (CMessageStoreMarkup) on that same client path; only 0x5C9F1C stays unreached, the add-esp after the noreturn UtilAssert 0x780C00 (line 0x5B21, the assert itself covered at 0x5C9F07 by draw-5). on the host arm the exe fetches the game fresh from g_pBaldurChitin+0x1C54 for GetServerStore (0x5C9EEB) while ours uses this — the same object under this case's self pin.
"""
import world

CASE = world.case(0x5C9C90, 823, 'CInfGame', 'CInfGame::ChangeStoreMarkup', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 3, 'set': {'SetResRef#0.loaded': 1}, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {}},
    'draw-2': {'seed': 5, 'fix': {}},
    'draw-3': {'seed': 1, 'fix': {}},
    'draw-4': {'seed': 3, 'fix': {}},
    'draw-5': {'seed': 5, 'set': {'GetServerStore#0.ret': 0}, 'fix': {}},
    'draw-6': {'seed': 3, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-7': {'seed': 18, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'new-0-null': {'seed': 3, 'set': {'SetResRef#0.loaded': 1, 'new#0.ret': 0}, 'fix': {}},
    'new-1-null': {'seed': 3, 'set': {'SetResRef#0.loaded': 1, 'new#1.ret': 0}, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

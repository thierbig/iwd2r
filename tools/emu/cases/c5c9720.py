"""0x5C9720 CInfGame::GetNumberOfItemsInBag, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 53 of the 66
basic blocks of the original.  No set reaches the 13 missed ones:

  5c97a4 (the inlined memcmp of m_pVersion against "STORV9.0") and
  5c989e..5c9919 (the `new CMessageStoreDemand` else-path) need a network
  CLIENT (GetSessionHosting false, the 0x1033 byte) whose local CStore came
  back from the stubbed CStore::SetResRef with m_bLocalCopy set and a valid
  version.  SetResRef is stubbed here -- the store-file read that decides
  m_bLocalCopy lives behind the stub boundary -- so m_bLocalCopy stays 0 and
  the client-demand arm (already covered) is the only client state reached.

  5c9973 and 5c9a35 are the `xor esi,esi` arms of the two operator-new
  results (new never returns NULL in the model); 5c9a7f continues the fired
  line-23072 assert, which is noreturn in the model.
"""
import world

CASE = world.case(0x5C9720, 920, 'CInfGame', 'CInfGame::GetNumberOfItemsInBag', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 36},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 38},
    'draw-5': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

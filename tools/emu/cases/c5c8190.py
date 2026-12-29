"""0x5C8190 CInfGame::FindItemInStore, in a made-up world (tools/emu/world.py).

10 sets; they reach all 63 basic blocks of the original.

draw-8 pins SetResRef#0.loaded (world.py writes "STORV9.0" at CStore+0x124
and m_bLocalCopy=1 at +0x12c for a store of the function's own, both sides;
the gate 0x5c81ff reads what the FIRST SetResRef 0x5c81fa wrote):
the client arm 0x5c81ff then falls through to the version compare
0x5c8208 (repz cmpsd against the literal at 0x8a8748) which matches, so the
demand is skipped and bStoreDemanded stays 0 - the client-without-demand
tail, which no plain client set reaches (they all demand and send
CMessageStoreRelease).

draw-9 pins new#0.ret: 0 (world.py m_new honours the pin): the
CMessageStoreRelease allocation 0x5c83a7 returns NULL, so the je at 0x5c83b7
takes the failed-new block 0x5c83f0 (xor esi,esi) and AddMessage receives
a NULL message on both sides.  Without the pin no set reaches 0x5c83f0.
"""
import world

CASE = world.case(0x5C8190, 882, 'CInfGame', 'CInfGame::FindItemInStore', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 36},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 4, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 1}},
    'draw-6': {'seed': 38},
    'draw-7': {'seed': 18},
    'draw-8': {'seed': 3, 'set': {'SetResRef#0.loaded': 1}},
    'draw-9': {'seed': 3, 'set': {'new#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

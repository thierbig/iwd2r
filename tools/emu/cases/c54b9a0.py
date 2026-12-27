"""0x54B9A0 CStore::Marshal, in a made-up world (tools/emu/world.py).

9 sets: the 7 original search sets plus 2 steered ones (draw-5 and
draw-6); they reach 39 of the 59 basic blocks, all EQUAL
(assert-terminated EQUALs included).

Steered: nData = 240 + 28*inventory + 4*m_nBuyTypes + 20*m_nDrinks +
12*m_nSpells is consistent by construction (every section copies
exactly what the formula counted), so the per-section size asserts can
only fire with negative counts. m_nBuyTypes=-59 makes nData=4, under
the 8-byte version tag's own bound (assert 0x54BA75, exe line 346);
m_nBuyTypes=-1 makes nData=236, under the 240-byte header copy (assert
0x54BAA8, exe line 350) — in both only the malloc'd buffer overflows
by a few bytes before the check, and the machine stops at the assert.
Unreachable here: 0x54ba34/0x54ba49 (operator new never returns NULL);
0x54ba8b/0x54babe are the tails behind noreturn UtilAssert 0x780C00;
asserts 359 (0x54bb21) and 366/372 (0x54bbac/0x54bc0f) fire only after
their own copies already wrote past the buffer, and cnt stays <= nData
whenever the item loop walks at most count nodes, which the planted
chain always does; the final offset check 378 (0x54bc58) needs the
loop to stop before count items, but list_head() plants exactly count
linked nodes, so GetNext ends where GetCount says; 0x54bc76 is only
entered via the jmp behind that assert; 0x54bc7e needs the post-loop
temp CString to be the same object as the member (stub ctors never
alias); 0x54bc91/0x54bc9f/0x54bca3 test [esp+0x30], which only the
prologue ever writes (zeroed at 0x54b9dc), so with a zero-init stack
the je at 0x54bc8f always takes the skip.
"""
import world

CASE = world.case(0x54B9A0, 1043, 'CStore', 'CStore::Marshal', clean=True)

SETS = {
    'draw-0': {'seed': 3, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {}},
    'draw-2': {'seed': 4, 'fix': {}},
    'draw-3': {'seed': 7, 'fix': {}},
    'draw-4': {'seed': 4, 'set': {'this.m_nBuyTypes': 3}, 'fix': {}},
    'draw-5': {'seed': 0, 'set': {
        'this.m_nBuyTypes': -59,
        'this.m_nDrinks': 0,
        'this.m_nSpells': 0,
    }, 'fix': {}},
    'draw-6': {'seed': 0, 'set': {
        'this.m_nBuyTypes': -1,
        'this.m_nDrinks': 0,
        'this.m_nSpells': 0,
    }, 'fix': {}},
    'draw-7': {'seed': 3, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-8': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

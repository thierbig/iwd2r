"""0x661F40 CScreenSinglePlayer::CheckCharacterButtons, in a made-up world (tools/emu/world.py).

9 search sets plus 3 steered sets; they reach 46 of the 51 basic blocks
of the original, all EQUAL (assert-terminated EQUALs included).
Steered: pgame-null pins arg0=3 and chitin.m_pObjectGame=0 to fire the
pGame assert 0x661F86 (exe line 1759, ours CScreenSinglePlayer.cpp:1079);
case1-local pins field_45C=1 with CHARSTATUS_CHARACTER statuses, a valid
GetCharacterSlot id, GetPlayerID == m_idLocalPlayer == 1,
FindPlayerLocationByID != -1 and m_bArbitrationLockAllowInput=1, so the
case-1 tail 0x662106/0x662110 (reads [pSettings+0x91] and answers TRUE)
and the join 0x662119 run; case2-noexist pins field_45C=2 with
FindPlayerLocationByID == -1 (bPlayerExists false) for 0x6620cb.
Missed by construction: 0x661f6e/0x661f9b/0x661fbd/0x6620ac are the
add-esp,0x10 tails behind noreturn UtilAssert 0x780C00 calls; 0x661fa8
(the pSettings assert, line 1761) tests a lea -- ebx = [pGame+0x1bb2]
computed by lea and never zero, so the exe's own check cannot fire.
"""
import world

CASE = world.case(0x661F40, 552, 'CScreenSinglePlayer', 'CScreenSinglePlayer::CheckCharacterButtons')

SETS = {
    'draw-0': {'seed': 2, 'fix': {}},
    'draw-1': {'seed': 34, 'set': {'FindPlayerLocationByID#0.ret': 4294967295}, 'fix': {}},
    'draw-2': {'seed': 38, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {}},
    'draw-4': {'seed': 9, 'fix': {}},
    'draw-5': {'seed': 12, 'fix': {}},
    'draw-6': {'seed': 17, 'fix': {}},
    'draw-7': {'seed': 2, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-8': {'seed': 9, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'pgame-null': {'seed': 1, 'set': {'chitin.m_pObjectGame': 0, 'arg0': 3}, 'fix': {}},
    'case1-local': {'seed': 3, 'set': {
        'this.field_45C': 1,
        'GetCharacterSlot#0.ret': 0,
        'GetCharacterStatus#0.ret': 1,
        'GetCharacterStatus#1.ret': 1,
        'GetCharacterStatus#2.ret': 1,
        'GetCharacterStatus#3.ret': 1,
        'chitin.m_pObjectGame.m_multiplayerSettings.m_bArbitrationLockAllowInput': 1,
        'chitin.cNetwork.m_idLocalPlayer': 1,
        'GetPlayerID#0.ret': 1,
        'FindPlayerLocationByID#0.ret': 0,
    }, 'fix': {}},
    'case2-noexist': {'seed': 3, 'set': {
        'this.field_45C': 2,
        'FindPlayerLocationByID#0.ret': 4294967295,
    }, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

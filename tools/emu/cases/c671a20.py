"""0x671A20 CScreenStore::EngineActivated, in a made-up world (tools/emu/world.py).

7 sets (5 search draws + 2 assert sets); they reach 49 of the 55
basic blocks of the original, all EQUAL (2 EQUAL(assert)).
btnbar-null fires 0x671A89 (assert 364, m_pButtonBar NULL) and ctl-null
fires 0x671B3D (assert 386, first-loop GetControl NULL), both EQUAL(assert).
6 misses dead: 0x671A9F/0x671B52 are add-esp tails behind the now-fired
noreturn UtilAssert 0x780C00; 0x671BE6 (+tail 0x671BFB) is a second
m_pButtonBar->GetControl(n+1) site reached only after the first loop's
identical call returned non-NULL (with the pin on, the first loop asserts
first); 0x671C07 (+tail 0x671C1D) is bounds assert 8251 on the loop
counter, which the loop caps at [0, CSCREENSTORE_NUM_BOTTOMBUTTONS).
"""
import world

CASE = world.case(0x671A20, 660, 'CScreenStore', 'CScreenStore::EngineActivated')

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'draw-1': {'seed': 2, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'draw-2': {'seed': 0, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'chitin.m_pEngineWorld.m_bPaused': 1,
    }},
    'draw-3': {'seed': 24, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'draw-4': {'seed': 6, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'btnbar-null': {'seed': 6, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'chitin.m_pEngineWorld.m_bPaused': 0,
        'this.m_pButtonBar': 0,
    }},
    'ctl-null': {'seed': 6, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'chitin.m_pEngineWorld.m_bPaused': 0,
        'this.m_pButtonBar.GetControl(0x1)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

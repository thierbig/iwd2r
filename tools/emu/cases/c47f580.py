"""0x47F580 CGameContainer::Render, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 103 of the 112
basic blocks of the original.
"""
import world

CASE = world.case(0x47F580, 2180, 'CGameContainer', 'CGameContainer::Render', real=('CGameObject::GetPos', 'CGameObject::GetAIType', 'CAIObjectType::SetRadius'), clean=True, range={'\\.nArea[XY]$': (0, 5, 320, 640, 1200, 5120), '\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_id': 2,
        'chitin.cVideo.m_bIs3dAccelerated': 1,
        'this.m_containerType': 4,
        'this.m_nPileVidCell': 1,
        'FXLock#0.ret': 1,
        'chitin.pActiveEngine': '&chitin.m_pEngineWorld',
        'this.m_pArea.m_cInfinity.rViewPort.12': 480,
        'GetCurrentCenterPoint#0.out0.0': 9,
        'GetCurrentFrameSize#0.out0.4': 16,
    }, 'fix': {}},
    'draw-1': {'seed': 22, 'set': {
        'this.m_id': 2,
        'this.m_pArea.m_iPicked': 2,
        'chitin.m_pObjectGame.m_nState': 2,
        'chitin.m_pObjectGame.m_iconIndex': 36,
        'IsTileExplored#0.ret': 1,
    }, 'fix': {}},
    'draw-2': {'seed': 24, 'set': {
        'this.m_id': 2,
        'this.m_pArea.m_iPicked': 2,
        'this.m_dwFlags': 1,
        'chitin.m_pObjectGame.m_nState': 2,
        'chitin.m_pObjectGame.m_iconIndex': 12,
    }, 'fix': {}},
    'draw-3': {'seed': 10, 'set': {
        'this.m_id': 2,
        'this.m_pArea.m_iPicked': 2,
        'chitin.m_pObjectGame.m_nState': 0,
        'this.m_drawPoly': 3,
        'chitin.cVideo.m_bIs3dAccelerated': 0,
        'IsTileExplored#0.ret': 1,
    }, 'fix': {}},
    'draw-4': {'seed': 1, 'set': {
        'this.m_id': 2,
        'chitin.pActiveEngine': '&chitin.m_pEngineWorld',
    }, 'fix': {}},
    'draw-5': {'seed': 2, 'set': {
        'this.m_id': 2,
        'this.m_pArea.m_iPicked': 2,
        'this.m_dwFlags': 0,
        'chitin.m_pObjectGame.m_nState': 2,
        'chitin.m_pObjectGame.m_iconIndex': 36,
        'this.m_drawPoly': 3,
        'this.m_trapDetected': 0,
        'IsTileExplored#0.ret': 1,
    }, 'fix': {}},
    'draw-6': {'seed': 0, 'set': {'this.m_id': 2, 'arg1': 0}, 'fix': {}},
    'draw-7': {'seed': 26, 'set': {
        'this.m_id': 2,
        'this.m_pArea.m_iPicked': 2,
        'chitin.m_pObjectGame.m_group.m_memberList.count': 1,
        'this.m_drawPoly': 3,
    }, 'fix': {}},
    'draw-8': {'seed': 19, 'set': {
        'this.m_id': 2,
        'this.m_pArea.m_iPicked': 2,
        'chitin.m_pObjectGame.m_nState': 2,
        'chitin.m_pObjectGame.m_iconIndex': 36,
        'this.m_drawPoly': 3,
    }, 'fix': {}},
    'draw-9': {'seed': 0, 'set': {
        'this.m_id': 2,
        'this.m_pArea.m_iPicked': 2,
        'chitin.m_pObjectGame.m_nState': 2,
        'chitin.m_pObjectGame.m_iconIndex': 12,
        'chitin.cVideo.m_bIs3dAccelerated': 1,
    }, 'fix': {}},
    'draw-10': {'seed': 0, 'set': {
        'this.m_id': 2,
        'this.m_containerType': 4,
        'this.m_nPileVidCell': 3,
        'FXLock#0.ret': 1,
        'chitin.pActiveEngine': '&chitin.m_pEngineWorld',
        'this.m_pArea.m_cInfinity.rViewPort.12': 480,
        'GetCurrentCenterPoint#2.out0.0': 5,
        'GetCurrentCenterPoint#2.out0.4': 3,
        'GetCurrentFrameSize#2.out0.4': 26,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-11': {'seed': 28, 'set': {
        'this.m_id': 2,
        'chitin.cVideo.m_bIs3dAccelerated': 0,
        'CScreenWorld->GetMenuKey#0.ret': 1,
        'this.m_containerType': 4,
        'IsTileVisible#0.ret': 0,
        'FXLock#0.ret': 1,
        'chitin.pActiveEngine': '&chitin.m_pEngineWorld',
        'this.m_pArea.m_cInfinity.nCurrentX': 0,
        'this.m_pArea.m_cInfinity.nCurrentY': 0,
        'this.m_pArea.m_cInfinity.rViewPort.8': 640,
        'this.m_pArea.m_cInfinity.rViewPort.12': 480,
        'GetCurrentCenterPoint#0.out0.0': 9,
        'GetCurrentCenterPoint#0.out0.4': 5,
        'GetCurrentFrameSize#0.out0.4': 16,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # Pile loop round 2 (jne 0x47f913 back-edge) with all three shadowOn gates
    # true (picked 0x47f91d, memberList.count 0x47f929 -> byte [game+0x3896],
    # m_nState 0 0x47f92f): shadowOn=TRUE store 0x47f937 -> jmp 0x47f93b ->
    # menu-key block 0x47f941 (pActiveEngine == m_pEngineWorld 0x47f947,
    # GetMenuKey == 1 0x47f95b -> store al).
    'draw-12': {'seed': 0, 'set': {
        'this.m_id': 2,
        'this.m_pArea.m_iPicked': 2,
        'this.m_containerType': 4,
        'this.m_nPileVidCell': 2,
        'chitin.m_pObjectGame.m_nState': 0,
        'chitin.m_pObjectGame.m_group.m_memberList.count': 1,
        'chitin.cVideo.m_bIs3dAccelerated': 0,
        'CScreenWorld->GetMenuKey#0.ret': 1,
        'IsTileVisible#0.ret': 1,
        'FXLock#0.ret': 1,
        'chitin.pActiveEngine': '&chitin.m_pEngineWorld',
        'this.m_pArea.m_cInfinity.nCurrentX': 0,
        'this.m_pArea.m_cInfinity.nCurrentY': 0,
        'this.m_pArea.m_cInfinity.rViewPort.8': 640,
        'this.m_pArea.m_cInfinity.rViewPort.12': 480,
        'GetCurrentCenterPoint#0.out0.0': 9,
        'GetCurrentCenterPoint#0.out0.4': 5,
        'GetCurrentFrameSize#0.out0.4': 16,
    }, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

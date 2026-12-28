"""0x5B7850 CInfGame::SwapItemGround, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 114 of the 123
basic blocks of the original.  Full side-by-side 0x5b7850..0x5b7fed vs
src/CInfGame.cpp:14338 read instruction-by-instruction with zero divergence:
GetDeny 0x599c70 (id,0,&pContainer,-1) fail -> FALSE 0x5b789c; partial-stack
take 0x5b7955 (GetMaxStackable 0x4e9eb0 jbe / wCount<GetUsageCount 0x4e84b0
jae, UtilAssert 0x780c00 id 0x2ff4 = __LINE__ 12276, SetUsageCount 0x4e8760
usage-wCount, new CItem 0xee bytes 0x7fc95b + CItem::CItem(CResRef,...)
0x4e7e90 + SetUsageCount(0,wCount), m_flags merge xor/and/xor 0x5b7a11);
add-to-stack 0x5b7a29 (cResRef equal, flags xor test dl,1, UtilAssert id
0x2ffe = 12286, nSpace min via jge picks 0x5b7a8e..0x5b7b02, wCount>=nSpace
re-clamp, SetUsageCount(0,usage+wCount), pItem-usage==wCount ->
inlined AddDisposableItem (CSingleLock 0x7e6cbb/0x7e6ce2/0x7e6cf7 on
[pGame+0x4a04], list add 0x7fbe4e on [pGame+0x4a24]) + pItem=NULL 0x5b7bf0
else SetUsageCount(0,usage-wCount)); pick-up arm 0x5b7c21 (SetItem 0x480300
(slot,NULL), new CMessageContainerAddItem 0xfe bytes = CItem at +0xc
(0xee) + nSlotNum WORD +0xfa + bAddToParty byte +0xfc, vtables 0x847b40 /
0x848f60, message item = CItem() via temp + operator= 0x464130, AddMessage
0x4f7500 on [chitin+0x4980], jmp 0x5b7fa8 pItem = pGroundItem); gold arm
0x5b7cf4 fork (test pGroundItem, CResRef::operator==(const char*)
0x78abb0 vs "MISC07" 0x8abc7c, je 0x5b7e76 put-down): AddPartyGold 0x5bf610
(GetUsageCount(0) zero-extended) on pGame [chitin+0x1c54], AddDisposableItem
inlined on pGroundItem, SetItem(slot,NULL), message from CItem() (SetResRef
0x4e8350 + zero word copies), AddMessage, jmp 0x5b7fab SKIPPING the pItem
write; put-down arm 0x5b7e76: message item copy-ctor of *pItem inlined as
CItem() + SetResRef(&pItem->cResRef,1) + WORD copies +0x18..+0x1e and dword
+0x20, AddMessage, AddDisposableItem(pItem) inlined, 0x5b7fa8 pItem =
pGroundItem; tail 0x5b7fab ReleaseDeny 0x59a010 (id,0,-1), errorCode& =
-1, return TRUE, ret 0x18.  The 6 missed blocks are all benign: 4
failed-new arms (0x5b79f7 new CItem, 0x5b7cbe/0x5b7e41/0x5b7f24 message
news; operator new never returns NULL in the emu) and 2 dead
`add esp,0x10` behind the noreturn UtilAssert calls (0x5b79a4 after id
0x2ff4, 0x5b7a8b after id 0x2ffe).  Search (--start case 60x400) also
fires 19 DIFFs, all one class: unpinned cNetwork bytes make the exe enter
the removed multiplayer client-send window 0x5b78a7..0x5b7936 (GetShare on
the container, send 0x431560, ReleaseDeny + return FALSE) while ours does
the local flow - multiplayer-only code removed per ADR 0002, named not
chased; the case's own sets all pin the network state and stay EQUAL.
"""
import world

CASE = world.case(0x5B7850, 1949, 'CInfGame', 'CInfGame::SwapItemGround', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable', 'CItem::operator='), skip=('CItem::GetUsageCount',), self='chitin.m_pObjectGame', clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'GetItem#0.ret.cResRef': b'MISC07',
        'chitin.cNetwork.m_idLocalPlayer': 1,
    }, 'fix': {}},
    'draw-1': {'seed': 4, 'set': {
        'GetItem#0.ret.cResRef': b'',
        'GetItem#0.ret.m_flags': 1,
        'arg4': 1,
        'GetUsageCount#2.ret': 1,
    }, 'fix': {}},
    'draw-2': {'seed': 4, 'set': {'arg2.0x0': 0, 'arg4': 1}, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}, 'fix': {}},
    'draw-4': {'seed': 4, 'set': {'arg2.0x0': 0, 'arg4': 1, 'GetUsageCount#0.ret': 2}, 'fix': {}},
    'draw-5': {'seed': 4, 'set': {
        'GetItem#0.ret.cResRef': b'',
        'GetItem#0.ret.m_flags': 1,
        'arg4': 1,
        'GetUsageCount#4.ret': 65537,
    }, 'fix': {}},
    'draw-6': {'seed': 4, 'set': {
        'GetItem#0.ret.cResRef': b'',
        'GetItem#0.ret.m_flags': 1,
        'arg4': 1,
        'GetUsageCount#0.ret': 4294967293,
    }, 'fix': {}},
    'draw-7': {'seed': 1, 'fix': {}},
    'draw-8': {'seed': 4, 'set': {
        'GetItem#0.ret.cResRef': b'',
        'GetItem#0.ret.m_flags': 1,
        'arg4': 1,
        'GetUsageCount#2.ret': 1,
        'GetUsageCount#4.ret': 2,
    }, 'fix': {}},
    'draw-9': {'seed': 4, 'set': {'arg2.0x0': 0}, 'fix': {}},
    'draw-10': {'seed': 4, 'set': {'GetItem#0.ret.cResRef': b'', 'GetItem#0.ret.m_flags': 1}, 'fix': {}},
    'draw-11': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetItem#0.ret.cResRef': b'MISC07',
        'chitin.cNetwork.m_bIsHost': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-12': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetItem#0.ret.cResRef': b'MISC07',
        'chitin.cNetwork.m_bIsHost': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

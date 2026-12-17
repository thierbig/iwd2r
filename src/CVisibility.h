#ifndef CVISIBILITY_H_
#define CVISIBILITY_H_

#include "CInfinity.h"
#include "CVidMode.h"

class CGameArea;

// pack(2): the exe keeps odd offsets exact (WORDs +0xE/+0x10, BYTEs +0x1A/
// +0x1B) and sizeof == 0x5C with no tail pad (CGameArea builds m_visibility
// at +0x860, next member +0x8BC).
#pragma pack(push, 2)
class CVisibilityMap {
public:
    static const BYTE EXPLORED_RANGE_0;
    static const BYTE EXPLORED_RANGE_1;
    static const BYTE EXPLORED_RANGE_2;
    static const BYTE EXPLORED_RANGE_3;
    static const BYTE EXPLORED_RANGE_4;
    static const BYTE EXPLORED_RANGE_5;
    static const BYTE EXPLORED_RANGE_6;

    static const BYTE SQUARE_SIZEX;
    static const BYTE SQUARE_SIZEY;

    static const BYTE SEARCH_TO_VIS_Y[8];
    static const BYTE VIS_TO_SEARCH_Y[3];

    static const BYTE EXPLORED;
    static const TILE_CODE EXPLORED_FULL;

    static const BYTE EXPLORED_FLAG;
    static const BYTE VISIBILITY_MASK;
    static const BYTE UNEXPLORED;

    static const BYTE UNEXPLORED_N;
    static const BYTE UNEXPLORED_NE;
    static const BYTE UNEXPLORED_E;
    static const BYTE UNEXPLORED_SE;
    static const BYTE UNEXPLORED_S;
    static const BYTE UNEXPLORED_SW;
    static const BYTE UNEXPLORED_W;
    static const BYTE UNEXPLORED_NW;
    static const TILE_CODE UNEXPLORED_FULL;

    static const BYTE FOGOWAR_EXPLORED_MASK;
    static const BYTE FOGOWAR_EXPLORED_SHIFT;
    static const BYTE FOGOWAR_MASK;
    static const BYTE FOGOWAR_SHIFT;

    static POLYCOLOR FOGOWARSHADE;
    static POLYCOLOR EXPLORESHADE;
    static POLYCOLOR CLEARSHADE;

    CVisibilityMap();
    ~CVisibilityMap();
    BOOL AddCharacter(const CPoint& pos, LONG charId, const BYTE* pVisibleTerrainTable);
    void sub_5518A0();
    void ClimbWall(const CPoint& ptStart, const CPoint& ptEnd, BYTE charId, const BYTE* pVisibileTerrainTable, SHORT nHighest);
    static void BltDitherPattern(LPDIRECTDRAWSURFACE pSurface, const TILE_CODE& tileCode);
    static void BltFogOWar(LPDIRECTDRAWSURFACE pSurface, const TILE_CODE& tileCode);
    BOOL IsCharacterIdOnMap(LONG charId);
    BYTE GetSubTileCode(LONG nTile);
    void GetTileCode(SHORT n64x64Tile, TILE_CODE& tileCode);
    void Init(CGameArea* pArea);
    void Marshal(BYTE** pData, DWORD* pnData);
    void Unmarshal(BYTE* pData, DWORD nData);
    void MarkTileLine(const CPoint& ptView, const CPoint& ptSearchMapView, LONG nDestX, LONG nDestY, const CPoint& ptOffset, BYTE charId, const BYTE* pVisibleTerrainTable, BOOLEAN bLookingUp);
    void PrivateAddCharacter(const CPoint& ptPos, BYTE visId, const BYTE* pVisibleTerrainTable);
    void RemoveCharacter(const CPoint& pos, LONG charId, const BYTE* pVisibleTerrainTable);
    void sub_553440(const CPoint& pt, BYTE charId);
    void sub_5535D0(const CPoint& pt, BYTE charId);
    void SetAreaExplored();
    void SetAreaUnexplored();
    void sub_553800(const CPoint& ptView, const CPoint& ptOffset, const CPoint& ptSearchMapView, BYTE charId, const BYTE* pVisibleTerrainTable);
    void sub_553990(const CPoint& ptView, const CPoint& ptOffset, const CPoint& ptSearchMapView, BYTE charId, const BYTE* pVisibleTerrainTable);
    void Uninit();
    void UpDate(const CPoint& ptOldPos, const CPoint& ptNewPos, LONG charId, const BYTE* pVisibleTerrainTable);
    BOOLEAN IsTileExplored(LONG nIndex);
    BOOLEAN IsTileVisible(LONG nIndex);
    void SetAreaVisible(BOOLEAN bVisible);

    static void BltFogOWar3d(INT x, INT y, const CRect& rDest, const TILE_CODE& tileCode);
    static void BltExploration3d(BYTE code, const CRect& rDest);
    static void BltVisibility3d(BYTE code, const CRect& rDest);

    SHORT PointToTile(const CPoint& pos);
    LONG GetBossTile(LONG n64x64Tile);
    BYTE GetCharacterPos(LONG charId);
    void SetTileExplored(LONG nIndex);
    void SetTileUnexplored(LONG nIndex);
    void SetTileVisible(LONG nIndex, BYTE charId);
    void DecrementVisibility(LONG nIndex, BYTE charId);

    /* 0000 */ BYTE* m_pMap;
    /* 0004 */ BYTE field_4;
    /* 0006 */ SHORT m_nWidth;
    /* 0008 */ SHORT m_nHeight;
    /* 000A */ LONG m_nMapSize;
    /* 000E */ short field_E;
    /* 0010 */ short field_10;
    /* 0012 */ BYTE* field_12;
    /* 0016 */ BYTE* field_16;
    /* 001A */ BYTE field_1A;
    /* 001B */ BOOLEAN m_bOutDoor;
    /* 001C */ CCriticalSection m_critSect;
    /* 003C */ CSearchBitmap* m_pSearchMap;
    /* 0040 */ LONG m_aCharacterIds[6];
    /* 0058 */ BYTE* m_pDynamicHeight;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
// CVisibilityMap::CVisibilityMap (0x551770) stores WORDs +0xE/+0x10
// (0x5517D7, 0x5517DD), pointers +0x12/+0x16 (0x5517D1, 0x5517D4), BYTEs
// +0x1A/+0x1B (0x5517B9, 0x5517EC), the critical section at +0x1C
// (lea at 0x55178B), +0x3C (0x5517CE), the id array lea [esi+0x40]
// (0x5517C1); Init (0x5527E0) stores width*height to +0xA (0x552847).
// CGameArea zeroes m_pDynamicHeight at +0x8B8 (0x469EA0) and builds
// m_visibility at +0x860 (0x469C15), next member +0x8BC (0x469C25):
// sizeof 0x5C. Our CCriticalSection is 0x20 on 32-bit builds, the same
// size the binary uses.
static_assert(sizeof(void*) != 4 || offsetof(CVisibilityMap, m_nMapSize) == 0xA,
    "m_nMapSize sits at CVisibilityMap+0xA in the exe (store at 0x552847)");
static_assert(sizeof(void*) != 4 || offsetof(CVisibilityMap, field_E) == 0xE,
    "field_E sits at CVisibilityMap+0xE in the exe (word store at 0x5517D7)");
static_assert(sizeof(void*) != 4 || offsetof(CVisibilityMap, field_12) == 0x12,
    "field_12 sits at CVisibilityMap+0x12 in the exe (store at 0x5517D1)");
static_assert(sizeof(void*) != 4 || offsetof(CVisibilityMap, field_16) == 0x16,
    "field_16 sits at CVisibilityMap+0x16 in the exe (store at 0x5517D4)");
static_assert(sizeof(void*) != 4 || offsetof(CVisibilityMap, field_1A) == 0x1A,
    "field_1A sits at CVisibilityMap+0x1A in the exe (byte store at 0x5517B9)");
static_assert(sizeof(void*) != 4 || offsetof(CVisibilityMap, m_critSect) == 0x1C,
    "m_critSect sits at CVisibilityMap+0x1C in the exe (lea at 0x55178B)");
static_assert(sizeof(void*) != 4 || offsetof(CVisibilityMap, m_pSearchMap) == 0x3C,
    "m_pSearchMap sits at CVisibilityMap+0x3C in the exe (store at 0x5517CE)");
static_assert(sizeof(void*) != 4 || offsetof(CVisibilityMap, m_aCharacterIds) == 0x40,
    "m_aCharacterIds sits at CVisibilityMap+0x40 in the exe (lea at 0x5517C1)");
static_assert(sizeof(void*) != 4 || offsetof(CVisibilityMap, m_pDynamicHeight) == 0x58,
    "m_pDynamicHeight sits at CVisibilityMap+0x58 in the exe (CGameArea zeroes +0x8B8)");
static_assert(sizeof(void*) != 4 || sizeof(CVisibilityMap) == 0x5C,
    "CVisibilityMap must span 0x5C on 32-bit builds (CGameArea m_visibility 0x860..0x8BC)");
#pragma pack(pop)

#endif /* CVISIBILITY_H_ */

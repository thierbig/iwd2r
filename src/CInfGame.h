#ifndef CINFGAME_H_
#define CINFGAME_H_

#include "mfc.h"

#include <vector>

#include "CAIGroup.h"
#include "CAIIdList.h"
#include "CGameJournal.h"
#include "CGameObjectArray.h"
#include "CGameOptions.h"
#include "CGameRemoteObjectArray.h"
#include "CGameSave.h"
#include "CInfButtonArray.h"
#include "CInfinity.h"
#include "CMemINI.h"
#include "CMoveList.h"
#include "CMultiplayerSettings.h"
#include "CResGame.h"
#include "CRuleTables.h"
#include "CStrRes.h"
#include "CTimerWorld.h"
#include "CVariableHash.h"
#include "CVidBitmap.h"
#include "CVidPalette.h"
#include "CWorldMap.h"

// Seen in `CRuleTables::GetStartPoint` assertion.
#define CINFGAME_MAXCHARACTERS 6

// Seen in `CScreenOptions::OnKeyDown` assertion.
#define CINFGAME_KEYMAP_SIZE 372

#define CINFGAME_SPECIAL_SYMBOLS 12

// Seen in `CScreenSinglePlayer::UpdateModifyCharacterPanel` assertion.
#define CINFGAME_MAXCHARACTERS 6

// Seen in `CInfGame::GetArea` assertion.
#define CINFGAME_MAX_AREAS 12

class CGameArea;
class CItem;
class CPathNode;
class CPathSearch;
class CSearchRequest;
class CStore;

// NOTE: The following spell-list related classes are new in IWD2, there are
// alsmost no hints about their names or structure. They were declared/defined
// in `InfGame.h` and `InfGame.cpp` respectively, but should ideally moved
// somewhere else.

class CSpellResRefList {
public:
    CSpellResRefList();
    ~CSpellResRefList();
    void Load(const C2DArray& Table, const INT& nResRefColumn);
    bool Find(const CResRef& resRef, UINT& nID);
    const CResRef& Get636(UINT nIndex);
    const CResRef& Get(UINT& nIndex);

    /* 0000 */ CResRef* m_pList;
    /* 0004 */ UINT m_nCount;
};

class CSpellListEntry {
public:
    /* 0000 */ UINT m_nID;
    /* 0004 */ UINT m_nLevel;
};

class CSpellList {
public:
    CSpellList();
    ~CSpellList();
    void Load(const std::vector<CSpellListEntry>& spells);
    bool GetSpellLevel(const UINT& nID, UINT& nLevel);

    UINT Get(UINT nIndex);

    /* 0000 */ CSpellListEntry* m_pList;
    /* 0004 */ UINT m_nCount;
};

class CGroupedSpellList {
public:
    CGroupedSpellList();
    ~CGroupedSpellList();
    void Load(const C2DArray& Table, const INT& nClassColumn, const INT& nResRefColumn, CSpellResRefList* pSpells);

    /* 0000 */ CSpellList m_lists[CSPELLLIST_MAX_LEVELS];
    /* 0048 */ UINT m_nHighestLevel;
};

// 0x5A3DB0
// NOTE: __fastcall in the exe (plain ret): ECX = ppCreature, EDX = plSize —
// exactly two register parameters, no stack args. The "CRE V2.0" ->
// "CRE V2.1" counterpart of UpgradeCreatureFileV21ToV22: the V2.0 image is
// read from *ppCreature and the converted V2.1 image is written back over
// the same buffer (the "CRE V2.0" arm of CGameSprite::Unmarshal pre-grew it
// by 0xCA bytes). *plSize is read-only (allocation and copy-out).
BOOL UpgradeCreatureFileV20ToV21(BYTE** ppCreature, LONG* plSize);

// 0x5A5060
// NOTE: __fastcall in the exe (ret 8): ECX = ppCreature, EDX = plSize, the
// stack carries pOldCreature and a fourth word the caller fills with
// &oldSize but the function never reads (ported as pUnused). `*plSize` is
// read-only here: the caller (the "CRE V2.1" arm of CGameSprite::Unmarshal)
// allocates the new buffer and stores the size before the call, and this
// function only reads it back (allocation, the final size assert and the
// copy-out memcpy). pOldCreature may be NULL, in which case *ppCreature is
// the source (the caller's no-realloc path).
BOOL UpgradeCreatureFileV21ToV22(BYTE** ppCreature, LONG* plSize, BYTE* pOldCreature, void* pUnused);

// 0x5A69B0
// NOTE: __thiscall CInfGame method in the exe (ret 4): ECX = the CInfGame
// (the caller loads it from the global at 0x8CF6DC + 0x1C54), one stack
// argument = the old creature buffer. Ported as a free function like the
// sibling converters — the only game state it touches is the singleton's
// spell tables. The V2.1 sizing helper: it walks the V2.1 spell lists the
// same way UpgradeCreatureFileV21ToV22 rebuilds them and returns the byte
// delta between the V2.2 spell data and the old spell data, which the
// "CRE V2.1" arm of CGameSprite::Unmarshal adds to 0x240 to size the new
// buffer before calling the converter. The version gate accepts "CRE V2.0"
// (defensively — that caller always arrives with V2.1, the V2.0 arm routes
// through UpgradeCreatureFileV20ToV21 first) and "CRE V2.1"; anything else
// asserts with a literal FALSE and returns 0.
LONG ComputeCreatureFileV21ToV22Delta(BYTE* pOldCreature);

// 0x5A7740
// NOTE: __thiscall CInfGame method in the exe (ret 8): ECX = the CInfGame
// (the caller loads it from the global at 0x8CF6DC + 0x1C54), two stack
// arguments; `this` is never read — ported as a free function like the
// sibling converters. The "bring it to V2.1" half of CGameSprite::Unmarshal's
// upgrade dispatch: a "CRE V2.1" buffer passes through untouched; a
// "CRE V9.2" buffer is first normalized in place onto the V2.0 layout (the
// legacy class byte shift, the XP-derived tier byte, the two 20-minus stat
// flips) and re-labeled "CRE V2.0"; any "CRE V2.0" image (native or
// normalized) is handed to UpgradeCreatureFileV20ToV21. Anything else
// asserts and leaves the buffer unconverted.
void UpgradeCreatureFileToV21(BYTE** ppCreature, LONG* plSize);

// 0x5A7940
// NOTE: __thiscall CInfGame method in the exe (ret 0x10): ECX = the CInfGame
// (the caller loads it from the global at 0x8CF6DC + 0x1C54), four stack
// arguments; `this` is never read — ported as a free function like the
// sibling converters. The "bring it to V2.2" half of CGameSprite::Unmarshal's
// upgrade dispatch: the caller has already sized and allocated the new
// buffer (old size + 0x240 + ComputeCreatureFileV21ToV22Delta) and passes
// both sides in. A "CRE V2.2" old buffer passes through untouched; a
// "CRE V2.1" old buffer is handed to UpgradeCreatureFileV21ToV22 (whose
// unused fourth word is this function's plOldSize); anything else —
// including a NULL old buffer — asserts and returns without converting.
void UpgradeCreatureFileToV22(BYTE** ppCreature, LONG* plSize, BYTE* pOldCreature, LONG* plOldSize);

// NOTE: The entries of `CInfGame::field_4BDC`, an IWD2 addition with no name
// in the original: an area and an adjustment of the party level the area's
// spawns use (`CGameArea::Unmarshal`). The game file stores each one as a
// record (`CInfGame::Marshal`, `CInfGame::Unmarshal`).
class CInfGameAreaLevel {
public:
    CInfGameAreaLevel();
    CInfGameAreaLevel(const CString& sArea);

    /* 0000 */ CString m_sArea;
    /* 0004 */ DWORD m_dwFlags;
    /* 0008 */ BYTE m_nLevel;
    /* 0009 */ BYTE field_9[15];
};

// The exe compiles CInfGame under pack(2): the ctor 0x59CC30 pins the
// 2-aligned members (m_bGameLoaded at +0x1B7E after the 6-byte CTimerWorld,
// field_1B86 at +0x1B86, m_multiplayerSettings at +0x1BB2, m_cButtonArray at
// +0x1C78, m_cVRamPool at +0x3662, m_rgbMasterBitmap at +0x3672,
// m_cObjectArray at +0x372C, m_cRemoteObjectArray at +0x375A, m_visibleArea
// at +0x37E0, m_gameSave at +0x422C, m_cOptions at +0x43EA, m_saveObjectList
// at +0x4A4A) and spans 0x50DE. Unpacked here it spans 0x50C0.
#pragma pack(push, 2)
class CInfGame {
public:
    static const SHORT KILL_INNOCENT;
    static const SHORT INJURE_INNOCENT;
    static const SHORT STEAL;
    static const SHORT KILL_FIST;
    static const SHORT MONEY_CHURCH;
    static const SHORT MONEY_BEGGAR;
    static const SHORT MAGIC_CHURCH;
    static const SHORT KILL_EVIL;
    static const SHORT BASE_CHURCH;
    static const SHORT REPUTATION_MULTIPLIER;

    static const DWORD PROGRESSBAR_AREA_ADDITIONAL;
    static const DWORD PROGRESSBAR_GAME_ADDITIONAL;
    static const DWORD PROGRESSBAR_REQUESTS_ADDITIONAL;
    static const DWORD PROGRESSBAR_CACHING_ADDITIONAL;

    static const SHORT FEEDBACK_GOLD;
    static const SHORT FEEDBACK_EXPERIENCE;
    static const SHORT FEEDBACK_ITEMGAINED;
    static const SHORT FEEDBACK_ITEMLOST;
    static const SHORT FEEDBACK_REPUTATION;
    static const SHORT FEEDBACK_TIMEPASSEDJOURNEY;
    static const SHORT FEEDBACK_TIMEPASSEDREST;
    static const SHORT FEEDBACK_INVENTORYFULL_ITEMDROPPED;
    static const SHORT FEEDBACK_JOURNAL_UPDATE;
    static const SHORT FEEDBACK_WORLDMAP_UPDATE;

    CInfGame();
    ~CInfGame();
    void StartSearchThread();
    void InitGame(BOOLEAN bProgressBarRequired, BOOLEAN bProgressBarInPlace);
    void BeginListManipulation(CGameArea* pArea);
    INT EndListManipulation(CGameArea* pArea);
    void sub_59FA00(BOOL a1);
    void DestroyGame(BOOLEAN bProgressBarRequired, BOOLEAN bProgressBarInPlace);
    void sub_5A0160();
    LONG CachingRequirements(const CString& areaName);
    void CacheResFileWithResource(const CString& areaName);
    LONG ImportCharacter(const CString& sFileName, INT nIndex);
    CString GetDirSounds();
    void CharacterExport(LONG nCharacterId, CString sFileName);
    CGameArea* LoadArea(CString areaName, BYTE nTravelScreenImageToUse, BOOLEAN bProgressBarRequired, BOOLEAN bProgressBarInPlace);
    void sub_5C4AD0(LONG nCharacterId, LONG nTriggerId, CString sAreaName);
    void LeaveAreaLUA(LONG nCharacterId, LONG nX, LONG nY, SHORT nDirection, CString sAreaName, CString sParchment);
    void Marshal(BYTE** pGame, DWORD* nGame, BOOLEAN bProgressBarInPlace);
    BOOLEAN CanSaveGame(STRREF& strError, BOOLEAN bInRestGame, BOOLEAN bInStore);
    BOOL BackupQuickSave();
    BOOL SaveGame(BOOLEAN bProgressBarRequired, BOOLEAN bProgressBarInPlace, BOOLEAN bSaveScreen);
    void Unmarshal(BYTE* pGame, LONG nGame, BOOLEAN bProgressBarInPlace);
    void ProgressBarCallback(DWORD dwSize, BOOLEAN bInitialize);
    char sub_5A9780(BYTE nKey);
    BYTE sub_5A97D0(char ch);
    BYTE sub_5A9830(int index);
    void LoadKeymap();
    void LoadKey(const CString& sKey, SHORT index);
    void SetKey(INT nIndex, BYTE nKey, BYTE nKeyFlag);
    void LoadOptions();
    void SaveOptions();
    void LoadMultiPlayerPermissions();
    void SaveMultiPlayerPermissions();
    void LoadGame(BOOLEAN bProgressBarRequired, BOOLEAN bProgressBarInPlace);
    void NewGame(BOOLEAN bProgressBarRequired, BOOLEAN bProgressBarInPlace);
    BOOLEAN sub_5AC0A0(CGameArea* pArea);
    void sub_5AC0D0();
    void SelectAll(BOOLEAN bPlaySound);
    void UnselectAll();
    BOOL SelectCharacter(LONG characterId, BOOLEAN bPlaySelectSound);
    void SelectToolbar();
    void DemandServerStore(const CResRef& store, BOOL bSaveToDisk);
    void ReleaseServerStore(const CResRef& store);
    CStore* GetServerStore(const CResRef& store);
    INT ChangeStoreMarkup(const CResRef& store, LONG nBuyMarkUp, LONG nSellMarkDown, LONG nAdditionalMarkDown);
    void SwapCharacters(DWORD pos1, DWORD pos2);
    void UpdatePortrait(SHORT nPortrait, DWORD dwPanelId);
    void sub_5AF420(SHORT nPortrait, DWORD dwPanelId);
    SHORT GetCharacterPortraitNum(LONG nCharacterId);
    SHORT GetFixedOrderCharacterPortraitNum(LONG nCharacterId);
    void TakeFamiliarResRef(BYTE nLevel, BYTE nAlignment, CString& sResult);
    void RemoveFamiliarResRef(const CResRef& resRef, BYTE nAlignment, BYTE nLevel);
    void RenderPortrait(DWORD portraitId, const CPoint& cpRenderPosition, const CSize& szControl, BOOL bPressed, BOOL reorderHighlight, BOOL selectFromMarker, const CRect& rClip, BOOL bDoubleSize);
    void WorldEngineActivated(CVidMode* pVidMode);
    BOOL SwapPendingVRamPool();
    void WorldEngineDeactivated();
    void OnPortraitLClick(DWORD id);
    void OnPortraitLDblClick(DWORD id);
    void EnablePortrait(BYTE nControlId, BOOL bEnable);
    BOOLEAN ExtendedDayNightAreaActive();
    void UpdatePortraitToolTip(DWORD dwControlId, STRREF dwStrId);
    void StepAnimation(BYTE direction);
    CGameArea* GetArea(CString sName);
    CGameArea* GetArea(SHORT nArea);
    LONG GetGroundPile(LONG iSprite);
    SHORT GetNumGroundSlots(LONG nContainerId);
    void InventoryInfoGround(LONG nContainerId, SHORT nSlotNum, CItem*& pItem, STRREF& description, CResRef& cResIcon, CResRef& cResItem, WORD& wCount);
    WORD GetContainerType(LONG nContainerId);
    void CompressContainer(LONG nContainerId);
    INT CheckItemUsable(CGameSprite* pSprite, CItem* pItem);
    SHORT GetNumQuickWeaponSlots(SHORT nPortrait);
    BOOL SwapItemPersonalInventory(SHORT nPortraitNum, CItem*& pNewItem, SHORT nSlotNum, STRREF& errorCode, WORD wCount, BOOLEAN bFromServer, BOOL bAutoStacking);
    BOOLEAN SwapItemGround(LONG nContainerId, SHORT nSlotNum, CItem*& pItem, STRREF& errorCode, WORD wCount, BOOLEAN bFromServer);
    BOOL SwapItemPersonal(SHORT nPortrait, SHORT nSlotNum, CItem*& pItem, STRREF& errorCode, WORD wCount, BOOLEAN bFromServer);
    SHORT FindEmptyItemPersonalInventory(SHORT nPortrait);
    BOOL CheckItemForClassAndKitUsability(DWORD nClassMask, DWORD nSpecialization, CItem* pItem);
    BOOL CheckIfPlayerInPortraitSlotCanUseItem(SHORT nPortrait, CItem* pItem, STRREF* pError, BOOL bAsynch);
    BOOL CheckIfSpriteCanUseItem(CGameSprite* pSprite, CItem* pItem, STRREF* pError, BOOL bAsynch);
    BOOL CanEquipInSlot(CGameSprite* pSprite, SHORT nSlot, CItem** ppItem, STRREF* pError);
    BOOL CanPortraitEquipInSlot(SHORT nPortrait, SHORT nSlot, CItem** ppItem, STRREF* pError);
    BOOL CanTakeContainerItem(LONG nContainerId, SHORT nSlotNum, CGameSprite* pLooter, SHORT nPortrait);
    void InventoryInfoPersonal(SHORT nPortraitNum, SHORT nSlotNum, CItem*& pItem, STRREF& description, CResRef& cResIcon, CResRef& cResItem, WORD& wCount, BOOL a8);
    BOOL Is3DSound(int nSoundChannel);
    float GetSoundReverbMix(int nSoundChannel, int nReverb);
    CResRef GetAnimationBam(SHORT nPortrait, BYTE range);
    BYTE GetFrameRate();
    void SynchronousUpdate();
    BOOL DeleteSaveGame(const CString& sFileName);
    BOOL SaveGameExists(const CString& sSaveGame);
    void ApplyVolumeSliders(BOOLEAN a2);
    void UseMagicOnGround(CPoint pt);
    void UseMagicOnObject(LONG target);
    BOOL AddCharacterToParty(LONG id, SHORT nPortraitNumber);
    BOOL RemoveCharacterFromParty(LONG id, BOOL& overflow);
    BOOL ApplyPartyRoster(LONG* pDesiredPartyIds, SHORT nDesiredOverflowCount, LONG* pDesiredOverflowIds);
    BOOL SetCharacterSlot(INT nCharacterSlot, LONG nCharacterId);
    BOOL ClearCharacterSlot(INT nCharacterSlot);
    LONG GetCharacterSlot(INT nCharacterSlot);
    INT GetCharacterSlotFromId(LONG nCharacterId);
    void UpdateCharacterSlots();
    BOOL AddCharacterToAllies(LONG nCharacterId);
    BOOL RemoveCharacterFromAllies(LONG nCharacterId);
    BOOL AddCharacterToFamiliars(LONG nCharacterId);
    BOOL RemoveCharacterFromFamiliars(LONG nCharacterId);
    DWORD GetScrollSpeed();
    void sub_5BDBA0(int a1, BOOL a2);
    void ReputationAdjustment(SHORT reputationAdjustment, BOOL set);
    void ChangeReputation(SHORT eventCode);
    void AddDisposableItem(CItem* pItem);
    void PutBackItem(CItem* pItem, LONG nLooterId);
    void DestroyDisposableItems();
    void AddPartyGold(LONG dwAddPartyGold);
    void SetupCharacters(BOOLEAN bProgressBarInPlace);
    LONG GetProtagonist();
    void SetProtagonist(LONG nId);
    BOOLEAN FindAreaID(DWORD nAreaId);
    CStringList* GetSaveGames();
    CString GetDirSaveRoot();
    CString GetDirSave();
    CString sub_5C0B30();
    BOOL CanEnterStore(STRREF& strError);
    BOOL AddCharacterToOverflow(LONG id);
    CStringList* GetScripts();
    CString GetDirScripts();
    static void StartCharacterTerminationSequence();
    void ReadyCharacterTerminationSequence(int a1, int a2);
    void FeedBack(SHORT feedBackId, LONG value, BOOLEAN a3);
    LONG AddExperienceParty(DWORD nExperience, BOOLEAN a2, BOOLEAN bChallengeRating);
    CString GetDirPortraits();
    CString GetDirCharacters();
    BYTE GetCharactersControlled();
    INT AddItemToBag(const CResRef& cResBag, CItem* pItem, STRREF& strError);
    BOOLEAN RestParty(INT nHP, BOOLEAN bRenting);
    BOOLEAN RestPartyPrivate(INT nHP, BOOLEAN bRenting);
    BOOL CanRestParty(STRREF& strError, unsigned char bInStore, unsigned char a3, unsigned char a4);
    CStringList* GetPortraits();
    CStringList* GetImportCharacters();
    CStringList* GetSounds();
    STRREF sub_5C3770(CString a1);
    void ChangeBiography(BYTE nFixedPartyId, CString szBiography);
    BOOLEAN GetGameSpyCharacterInformation(INT nCharacterSlot, CString& sName, CString& sRace, CString& sClass, CString& sLevel);
    void MultiplayerSetCharacterCreationLocation();
    BOOL IsItemExclusive(CGameSprite* pSprite, INT slotNum, CItem* pItem, STRREF& strError);
    CWorldMap* GetWorldMap(CString sArea);
    BOOL sub_5C79C0(CString sArea);
    DWORD FindItemInStore(const CResRef& cResStore, const CResRef& cResItem, BOOL checkForIdentified);
    SHORT TakeItemFromStore(const CResRef& cResStore, const CResRef& cResItem, LONG number);
    CItem* RemoveItemFromBag(const CResRef& cResBag, const CResRef& cResItem);
    INT sub_5C93E0();
    void ResetMultiPlayerPermissions();
    INT GetNumberOfItemsInBag(const CResRef& storeResRef, CString a2);
    LONG GetAveragePartyLevel();

    UINT GetSpellcasterIndex(const BYTE& nClass);
    BYTE GetSpellcasterClass(const UINT& nIndex);
    DWORD GetSpellcasterClassMask(const UINT& nIndex);
    UINT GetSpellcasterDomainIndex(const DWORD& dwMask);
    DWORD GetClassMask(const BYTE& nClass);
    BYTE GetSpellType(const CResRef& resRef);
    INT GetSpellLevel(const CResRef& resRef, BYTE nClass, DWORD nSpecialization);
    void sub_5CADF0();

    INT GetCurrentChapter();
    void SetCurrentChapter(INT nChapter);
    CInfButtonArray* GetButtonArray();
    LONG GetCharacterId(SHORT nPortrait);
    LONG sub_45B610(SHORT nPlayer);
    LONG sub_5BDFE0(SHORT nType);
    CTimerWorld* GetWorldTimer();
    SHORT GetNumCharacters();
    CGameObjectArray* GetObjectArray();
    CGameArea* GetVisibleArea();
    CGameSave* GetGameSave();
    CMultiplayerSettings* GetMultiplayerSettings();
    CGameJournal* GetJournal();
    CAIGroup* GetGroup();
    CVariableHash* GetVariables();
    CVidBitmap* GetMasterBitmap();
    CNamedCreatureVariableHash* GetNamedCreatures();
    void SetTempCursor(BYTE tempCursor);
    CGameOptions* GetOptions();
    SHORT GetReputation();
    CTypedPtrArray<CPtrArray, int*>& GetCharacterOverflow();
    SHORT GetState();
    void SetState(SHORT nState);
    BYTE GetIconIndex();
    void SetIconIndex(BYTE iconIndex);
    CSpellResRefList& GetMasterSongLookup();
    CSpellResRefList* GetInnateSpells();
    CSpellResRefList* GetShapeshifts();
    CString GetSaveGame();
    void SetLastTarget(LONG id);
    void SetLastClick(const CPoint& pt);

    const CRuleTables& GetRuleTables() { return m_ruleTables; }

    // NOTE: Remote cousin of `GetObjectArray`.
    CGameRemoteObjectArray* GetRemoteObjectArray() { return &m_cRemoteObjectArray; }

    LONG GetFixedOrderCharacterId(SHORT nSlot);

    BYTE GetKeymap(SHORT index);
    BYTE GetKeymapFlag(SHORT index);
    void SetQuickFormation(SHORT buttonNum, SHORT formation);
    void SetFormationToQuickFormation(SHORT buttonNum);
    void SetFormation(SHORT formation);
    BOOL IsFamiliar(LONG id);
    BOOL IsAlly(LONG id);

    static const CString FOGOWAR_RESREF;
    static const CString SAVE_OBJECT_LIST_NAME;
    static const CString CHAPTER_GLOBAL;
    static const CString TOKEN_CURRENT_CHAPTER;
    static const CString TOKEN_CHARACTER;
    static const CString TOKEN_GABBER;
    static const CString TOKEN_SIRMAAM;
    static const CString TOKEN_GIRLBOY;
    static const CString TOKEN_BROTHERSISTER;
    static const CString TOKEN_LADYLORD;
    static const CString TOKEN_MALEFEMALE;
    static const CString TOKEN_HESHE;
    static const CString TOKEN_HISHER;
    static const CString TOKEN_RACE;
    static const CString TOKEN_HIMHER;
    static const CString TOKEN_MANWOMAN;
    static const CString TOKEN_GABBER_SIRMAAM;
    static const CString TOKEN_GABBER_GIRLBOY;
    static const CString TOKEN_GABBER_BROTHERSISTER;
    static const CString TOKEN_GABBER_LADYLORD;
    static const CString TOKEN_GABBER_MALEFEMALE;
    static const CString TOKEN_GABBER_HESHE;
    static const CString TOKEN_GABBER_HISHER;
    static const CString TOKEN_GABBER_RACE;
    static const CString TOKEN_GABBER_HIMHER;
    static const CString TOKEN_GABBER_MANWOMAN;
    static const CString TOKEN_PLAYER1;
    static const CString TOKEN_PLAYER2;
    static const CString TOKEN_PLAYER3;
    static const CString TOKEN_PLAYER4;
    static const CString TOKEN_PLAYER5;
    static const CString TOKEN_PLAYER6;
    static const CString TOKEN_SURFACE_UNDERDARK;
    static const CString AUTO_SAVE_NAME;
    static const CString QUICK_SAVE_NAME;
    static const CString QUICK_SAVE_BACKUP_NAME;
    static const CString SILHOUETTE_PORTRAIT_SM;
    static const CString SILHOUETTE_PORTRAIT_LG;

    static BOOL m_bHealPartyOnRest;
    static BOOLEAN byte_8E7528;
    static int dword_8E752C;

    // NOTE: Probably does not belong here.
    static int dword_8E52EC;
    static int dword_8E52F0;

    /* 0000 */ CRuleTables m_ruleTables;
    /* 1B58 */ CCriticalSection field_1B58;
    /* 1B78 */ CTimerWorld m_worldTime;
    /* 1B7E */ BOOL m_bGameLoaded;
    /* 1B82 */ BOOLEAN m_bInLoadGame;
    /* 1B83 */ BOOLEAN m_bInLoadArea;
    /* 1B84 */ unsigned char field_1B84;
    /* 1B86 */ CString field_1B86;
    /* 1B8A */ DWORD m_nUniqueAreaID;
    /* 1B8E */ DWORD m_nAreaFirstObject;
    /* 1B92 */ BOOLEAN m_bFromNewGame;
    /* 1B93 */ BOOLEAN m_bInDestroyGame;
    /* 1B94 */ BOOLEAN m_bAnotherPlayerJoinedGame;
    /* 1B95 */ BOOLEAN m_bInAreaTransition;
    /* 1B96 */ SHORT m_nState;
    /* 1B98 */ BYTE m_iconIndex;
    /* 1B99 */ CResRef m_iconResRef;
    /* 1BA1 */ unsigned char m_tempCursor;
    /* 1BA2 */ LONG m_iContainer;
    /* 1BA6 */ LONG m_iContainerSprite;
    /* 1BAA */ CGamePermission m_singlePlayerPermissions;
    /* 1BB2 */ CMultiplayerSettings m_multiplayerSettings;
    /* 1C78 */ CInfButtonArray m_cButtonArray;
    /* 3662 */ CVRamPool m_cVRamPool;
    /* 366E */ int field_366E;
    /* 3672 */ CVidBitmap m_rgbMasterBitmap;
    /* 372C */ CGameObjectArray m_cObjectArray;
    /* 375A */ CGameRemoteObjectArray m_cRemoteObjectArray;
    /* 37E0 */ BYTE m_visibleArea;
    /* 37E1 */ BOOLEAN m_bPlayerScriptStyle;
    /* 37E2 */ CGameArea* m_gameAreas[CINFGAME_MAX_AREAS];
    /* 3812 */ CGameArea* m_pGameAreaMaster;
    /* 3816 */ LONG m_characters[6];
    /* 382E */ LONG m_characterPortraits[6];
    /* 3846 */ SHORT m_nCharacters;
    /* 3848 */ CTypedPtrList<CPtrList, int*> m_lstGlobalCreatures; // NOTE: Stores actual ints disguised as pointers.
    /* 3864 */ CTypedPtrArray<CPtrArray, int*> m_characterOverflow;
    /* 3878 */ SHORT m_nCharacterOverflowCount;
    /* 387A */ SHORT m_nReputation;
    /* 387C */ CPathSearch* m_pathSearch;
    /* 3880 */ CPathNode** m_listGrid;
    /* 3884 */ CAIGroup m_group;
    /* 38A6 */ unsigned char field_38A6;
    /* 38A8 */ CTypedPtrList<CPtrList, int*> m_allies; // NOTE: Stores actual ints disguised as pointers.
    /* 38C4 */ CTypedPtrList<CPtrList, int*> m_familiars; // NOTES: Stores actual ints disguised as pointers.
    /* 38E0 */ RESREF m_defaultFamiliarResRefs[9];
    /* 3928 */ CTypedPtrList<CPtrList, CResRef*> m_familiarResRefs[9][9];
    /* 4204 */ int field_4204;
    /* 4208 */ CString m_sTempDir;
    /* 420C */ CString m_sTempSaveDir;
    /* 4210 */ CString m_sScriptsDir;
    /* 4214 */ CString m_sSoundsDir;
    /* 4218 */ CString m_sPortraitsDir;
    /* 421C */ CString m_sCharactersDir;
    /* 4220 */ CString m_sSaveGame;
    /* 4224 */ CString m_sSaveDir;
    /* 4228 */ CString m_sMultiplayerSaveDir;
    /* 422C */ CGameSave m_gameSave;
    /* 43EA */ CGameOptions m_cOptions; // #guess
    /* 44C8 */ CGameJournal m_cJournal;
    /* 44DC */ CWorldMap m_cWorldMap;
    /* 44F8 */ CWorldMap m_cOtherWorldMap;
    /* 4514 */ BYTE m_pKeymap[CINFGAME_KEYMAP_SIZE];
    /* 4688 */ BOOLEAN m_pKeymapFlags[CINFGAME_KEYMAP_SIZE];
    /* 47FC */ CVariableHash m_variables;
    /* 4808 */ CNamedCreatureVariableHash m_namedCreatures;
    /* 4814 */ STR_RES field_4814;
    /* 487C */ STR_RES field_487C;
    /* 48E4 */ BOOLEAN m_bForceDither;
    /* 48E6 */ CVidCell m_vcLocator;
    /* 49C0 */ CTypedPtrList<CPtrList, CSearchRequest*> m_searchRequests;
    /* 49DC */ CTypedPtrList<CPtrList, CSearchRequest*> m_searchRequestsBack;
    /* 49F8 */ BOOL m_searchRequestListEmpty;
    /* 49FC */ BOOL m_searchShutdown;
    /* 4A00 */ HANDLE m_hSearchThread;
    /* 4A04 */ CCriticalSection m_disposableItemsCritSect;
    /* 4A24 */ CTypedPtrList<CPtrList, CItem*> m_lDisposableItems;
    /* 4A40 */ SHORT m_currArmor;
    /* 4A42 */ short field_4A42;
    /* 4A44 */ short field_4A44;
    /* 4A46 */ short field_4A46;
    /* 4A48 */ SHORT m_currAnimation;
    /* 4A4A */ CAIIdList m_saveObjectList;
    /* 4A8A */ LONG m_nProtagonistId;
    /* 4A8E */ BOOLEAN m_bPartyAI;
    /* 4A8F */ BOOLEAN m_bShowAreaNotes;
    /* 4A90 */ BYTE m_nTravelScreenImageToUse;
    /* 4A91 */ CResRef m_cTravelScreenArea;
    /* 4A9A */ DWORD m_dwLastProgressRenderTickCount;
    /* 4A9E */ DWORD m_dwLastProgressMsgTickCount;
    /* 4AA2 */ ULONG m_nLastSaveTime;
    /* 4AA6 */ CPoint m_lastClick;
    /* 4AAE */ LONG m_lastTarget;
    /* 4AB2 */ unsigned char field_4AB2;
    /* 4AB4 */ CVidPalette m_entanglePalette;
    /* 4AD8 */ CVidPalette m_webHoldPalette;
    /* 4AFC */ LONG m_nCharacterTerminationSequenceDelay;
    /* 4B00 */ CMoveList m_cMoveList;
    /* 4B1C */ CMoveList m_cLimboList;
    /* 4B38 */ int field_4B38;
    /* 4B3C */ LONG m_nAIIndex;
    /* 4B40 */ LONG m_nTimeStop;
    /* 4B44 */ LONG m_nTimeStopCaster;
    /* 4B48 */ CStore* m_aServerStore[12];
    /* 4B78 */ BYTE m_nServerStoreDemands[12];
    /* 4B84 */ CString m_appearanceWeapon;
    /* 4B88 */ CString m_appearanceBody;
    /* 4B8C */ CString m_appearanceShield;
    /* 4B90 */ CString m_appearanceHelmet;
    /* 4B94 */ BYTE m_appearanceColorsWeapon[7];
    /* 4B9B */ BYTE m_appearanceColorsBody[7];
    /* 4BA2 */ BYTE m_appearanceColorsShield[7];
    /* 4BA9 */ BYTE m_appearanceColorsHelmet[7];
    /* 4BB0 */ CMemINI m_INISounds;
    /* 4BD4 */ unsigned char field_4BD4;
    /* 4BD5 */ BOOLEAN m_bExpansion; // NOTE: Can also be BYTE indicating number of expansion pack.
    /* 4BD6 */ BOOLEAN field_4BD6;
    /* 4BD8 */ DWORD m_nDifficultyLevel;
    /* 4BDC */ CTypedPtrList<CPtrList, CInfGameAreaLevel*> field_4BDC;
    /* 4BF8 */ CSpellResRefList m_spells;
    /* 4C00 */ CSpellResRefList m_innateSpells;
    /* 4C08 */ CSpellResRefList m_songs;
    /* 4C10 */ CSpellResRefList m_shapeshifts;
    /* 4C18 */ CGroupedSpellList m_spellsByClass[7];
    /* 4E2C */ CGroupedSpellList m_spellsByDomain[9];
    /* 50D8 */ BOOL field_50D8;
    /* 50DC */ unsigned char field_50DC;
};
#pragma pack(pop)

// Layout pins (32-bit builds only): every member sits at the exe's offset
// and the whole object spans 0x50DE. The boundary offsets below are all
// confirmed by the CInfGame ctor 0x59CC30 or the named accessor/use.
static_assert(sizeof(void*) != 4 || sizeof(CInfGame) == 0x50DE, "CInfGame must span 0x50de on 32-bit builds");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, field_1B58) == 0x1B58, "0x59CC5F");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_worldTime) == 0x1B78, "0x59CC84");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_bGameLoaded) == 0x1B7E, "0x4F7331");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, field_1B86) == 0x1B86, "0x59CC9C");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_multiplayerSettings) == 0x1BB2, "0x59CCC0 / GetMultiplayerSettings 0x453060");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_cButtonArray) == 0x1C78, "0x59CCD3 / GetButtonArray 0x452FD0");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_cVRamPool) == 0x3662, "0x59CCE6");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_rgbMasterBitmap) == 0x3672, "0x59CD17 / GetMasterBitmap 0x6E4E80");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_cObjectArray) == 0x372C, "0x59CD26 / GetObjectArray 0x453030");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_cRemoteObjectArray) == 0x375A, "0x59CD3B");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_visibleArea) == 0x37E0, "GetVisibleArea 0x453040");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_gameAreas) == 0x37E2, "GetVisibleArea 0x453040");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_characterPortraits) == 0x382E, "GetCharacterId 0x452FE0");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_nCharacters) == 0x3846, "GetNumCharacters 0x453020");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_group) == 0x3884, "GetGroup 0x475DB0");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_sSaveGame) == 0x4220, "0x59CE60");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_gameSave) == 0x422C, "0x59CE7D / GetGameSave 0x453050");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_cOptions) == 0x43EA, "0x59CEB6 / GetOptions 0x45B630");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_cJournal) == 0x44C8, "0x59CEE0 / GetJournal 0x439A70");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_variables) == 0x47FC, "0x59CF16 / GetVariables 0x4286A0");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_namedCreatures) == 0x4808, "0x59CF2E / GetNamedCreatures 0x40CAE0");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_disposableItemsCritSect) == 0x4A04, "0x59CFD2");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_lDisposableItems) == 0x4A24, "0x59CFFA");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_saveObjectList) == 0x4A4A, "0x59D00D");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_cTravelScreenArea) == 0x4A91, "0x59D020");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_dwLastProgressRenderTickCount) == 0x4A9A, "");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_nLastSaveTime) == 0x4AA2, "");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_nCharacterTerminationSequenceDelay) == 0x4AFC, "");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_nDifficultyLevel) == 0x4BD8, "0x5AA091/0x5AA7DA");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_nAIIndex) == 0x4B3C, "");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_nTimeStop) == 0x4B40, "");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, m_aServerStore) == 0x4B48, "");
static_assert(sizeof(void*) != 4 || offsetof(CInfGame, field_50DC) == 0x50DC, "");

class CGameFile : public CResHelper<CResGame, 1013> {
public:
    BYTE* GetData();
    DWORD GetDataSize();
    void ReleaseData()
    {
        if (pRes != NULL) {
            pRes->Release();
        }
    }
};

// 0x8B4F84: the keymap's spell resrefs, entries 53 to 371 of the original's
// table at 0x8B4EB0 (Keymap.ini's Priest Spells, then Wizard Spells); the
// last two are NULL. CInfGame::LoadKeymap reads it, and
// CInfButtonArray::UpdateButtons finds a spell's hot key in it.
extern const char* off_8B4F84[CINFGAME_KEYMAP_SIZE - 53];

#endif /* CINFGAME_H_ */

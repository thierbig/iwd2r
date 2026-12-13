#ifndef CITEM_H_
#define CITEM_H_

#include "CResItem.h"
#include "CSound.h"
#include "FileFormat.h"

class CGameEffect;
class CGameObject;
class CGameSprite;
class CUIControlTextDisplay;
class CWeaponIdentification;

// The original's CItem has a vtable at 0 (its constructor 0x4E7840 stores
// 0x84CED0 there), so its CResHelper base starts at 0x0004 and cResRef is
// at 0x000C (0x4E785C: lea ebx, [esi+0xC] before CResRef::CResRef).
// tools/gen_fields.py reads the base comment.
//
// Ours had no vptr -- CResHelper is non-polymorphic on both sides (the exe
// C2DArray ctor 0x402B10 constructs its cResRef at +8 with no vtable
// store) and CItem declared no virtual -- so every direct member sat four
// bytes low and, compiled 4-aligned, the object spanned 0xEC against the
// exe's 0xEE (operator new(0xEE) at 0x4EC9DF and 70+ sites; the ctor's own
// stores: bLoading/pRes at +4/+8 via [esi+4]/[esi+8], cResRef via the lea,
// m_nAbilities at +0x14, the two CSounds constructed at +0x24 with size
// 0x64 pushed, m_numSounds as a word at +0xEC). The virtual dtor puts the
// vptr at 0 where the exe's is; the pack(2) region is what ends the object
// on the exe's 2-boundary (0xEE, and with it CMessageAddItem 0xFA /
// CMessageContainerAddItem 0xFE). The exe's vtable 0x84CED0 slot 1 (the
// dword 0x435342, mid-instruction in FUN_004352a0) stays unidentified; the
// emu cases normalize the vptr writes, and nothing calls through it.
#pragma pack(push, 2)
class CItem : public CResHelper<CResItem, 1005> /* base 0x0004 */ {
public:
    static const CString VALUE;

    CItem();
    CItem(const CItem& item);
    CItem(const CCreatureFileItem& item);
    CItem(CResRef id, WORD useCount1, WORD useCount2, WORD useCount3, int wear, DWORD flags);
    virtual ~CItem();

    CCreatureFileItem GetItemFile();
    BOOL Demand();
    BOOL Release();
    BOOL ReleaseAll();
    void SetResRef(const CResRef& cNewResRef, BOOL bSetAutoRequest);
    INT GetAbilityCount();
    WORD GetUsageCount(INT nAbility);
    WORD GetMaxUsageCount(INT nAbility);
    void SetUsageCount(INT nAbility, WORD nUseCount);
    void Equip(CGameSprite* pSprite, LONG slotNum, BOOL animationOnly);
    void Unequip(CGameSprite* pSprite, LONG slotNum, BOOL recalculateEffects, BOOL animationOnly);
    WORD GetAnimationType();
    BYTE sub_4E9250(CString& sAnimation, CGameSprite* pSprite);
    ITEM_ABILITY* GetAbility(INT nAbility);
    CGameEffect* GetAbilityEffect(LONG abilityNum, LONG effectNum, CGameObject* pObject);
    INT GetMaxEffectSpellLevel();
    WORD GetItemType();
    SHORT sub_4E9840(const ITEM_ABILITY* ability);
    DWORD GetCriticalHitMultiplier();
    DWORD GetWeight();
    CResRef GetUsedUpItemId();
    STRREF GetGenericName();
    STRREF GetIdentifiedName();
    DWORD GetFlagsFile();
    DWORD GetNotUsableBy();
    DWORD GetNotUsableBy2();
    CResRef GetGroundIcon();
    CResRef GetItemIcon();
    WORD GetMaxStackable();
    DWORD GetBaseValue();
    WORD GetLoreValue();
    STRREF GetDescription();
    CResRef GetDescriptionPicture();
    void LoadWeaponIdentification(CWeaponIdentification& weaponId);
    BYTE GetMinLevelRequired();
    BYTE GetMinSTRRequired();
    BYTE GetMinINTRequired();
    BYTE GetMinDEXRequired();
    BYTE GetMinWISRequired();
    BYTE GetMinCONRequired();
    BYTE GetMinCHRRequired();
    void sub_4EA4A0(CString& sResRef);
    void sub_4EA580(CUIControlTextDisplay* pText, COLORREF rgbColor);
    void sub_4EA750(CUIControlTextDisplay* pText, COLORREF rgbColor);

    CItem& operator=(const CItem& other);
    bool operator==(const CItem& other);

    /* 0014 */ INT m_nAbilities;
    /* 0018 */ WORD m_useCount1;
    /* 001A */ WORD m_useCount2;
    /* 001C */ WORD m_useCount3;
    /* 001E */ WORD m_wear;
    /* 0020 */ DWORD m_flags;
    /* 0024 */ CSound m_useSound[2];
    /* 00EC */ SHORT m_numSounds;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || sizeof(CItem) == 0xEE,
    "CItem must span 0xEE on 32-bit builds (the exe allocates it at 0x4EC9DF and 70+ other sites)");
static_assert(sizeof(void*) != 4 || offsetof(CItem, m_nAbilities) == 0x14,
    "m_nAbilities sits at CItem+0x14 in the exe (the ctor's store at 0x4e78ab)");
static_assert(sizeof(void*) != 4 || offsetof(CItem, m_useSound) == 0x24,
    "m_useSound sits at CItem+0x24 in the exe (the ctor constructs it at 0x4e7892, size 0x64)");
static_assert(sizeof(void*) != 4 || offsetof(CItem, m_numSounds) == 0xEC,
    "m_numSounds sits at CItem+0xEC in the exe (the ctor's word store at 0x4e78ae)");
#pragma pack(pop)

#endif /* CITEM_H_ */

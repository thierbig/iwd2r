#ifndef CGAMEEFFECTLIST_H_
#define CGAMEEFFECTLIST_H_

#include "mfc.h"

#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#endif

class CGameEffect;
class CGameSprite;

class CGameEffectList : public CTypedPtrList<CPtrList, CGameEffect*> {
public:
    CGameEffectList();
    ~CGameEffectList() override;

    POSITION GetPosCurrent();
    BOOL sub_4C0830(CGameEffect* pEffect);
    void RemoveAllOfType(CGameSprite* pSprite, WORD effectID, POSITION posLeave, LONG effectAmount);
    void RemoveAllEffectsIgnoreMoreThenPermanent(POSITION posLeave, BOOL checkDispellable, BOOL useLevelDiff, BYTE prob, BYTE dispelLevel);
    ULONG Marshal(BYTE** ptrPtr, BYTE version, BOOL moreThenPermanentOnly);
    void Unmarshal(BYTE* data, ULONG nSize, CGameSprite* pSprite, BYTE version);
    BOOL HandleList(CGameSprite* pSprite);
    BOOL CheckEffects();
    BOOL IsTypeOnList(WORD effectID);
    BOOL ModifyAllOfType(WORD effectID, LONG newEffectAmount, BOOL increment);

    // DEVIATION: The original leaves HandleList's next position on a node
    // that an effect takes out behind itself (a spell that ends another
    // one's effects 0x563A20, a hit that uses up the stoneskin next to it, a
    // Restoration before what it cures) and reads on from freed memory.
    void RemoveAt(POSITION pos)
    {
#ifdef IWD2R_IWD2EE
        // IWD2EE's Lua walks the list and has effects removed as it does.
        if (::iwd2ee::g_iwd2eeActive) {
            ::iwd2ee::OnRemoveEffect(pos);
        }
#endif
        if (pos == m_posNext) {
            GetNext(m_posNext);
        }
        CTypedPtrList<CPtrList, CGameEffect*>::RemoveAt(pos);
    }

    /* 001C */ POSITION m_posNext;
    /* 0020 */ POSITION m_posCurrent;
    /* 0024 */ BOOL m_newEffect;
    /* 0028 */ BOOL m_retry;
};

#endif /* CGAMEEFFECTLIST_H_ */

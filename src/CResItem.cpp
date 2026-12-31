#include "CResItem.h"

#include <string.h>

#include "CUtil.h"

// 0x401560
CResItem::CResItem()
{
    m_bParsed = FALSE;
    m_pAbilities = 0;
    m_pEffects = 0;
    m_pHeader = NULL;
}

// 0x4015A0
CResItem::~CResItem()
{
}

// 0x4015B0
void* CResItem::Demand()
{
    void* pData = CRes::Demand();
    if (!m_bParsed || GetDemands() <= 1) {
        Parse(pData);

        if (!m_bParsed) {
            return NULL;
        }
    }

    return pData;
}

// 0x4015F0
ITEM_ABILITY* CResItem::GetAbility(int nAbility)
{
    if (m_bParsed) {
        if (nAbility >= 0 && nAbility < m_pHeader->abilityCount) {
            return &(m_pAbilities[nAbility]);
        }
    }

    return NULL;
}

// 0x401630
ITEM_EFFECT* CResItem::GetAbilityEffect(int nAbility, int nEffect)
{
    if (m_bParsed) {
        if (nAbility >= 0 && nAbility < m_pHeader->abilityCount) {
            if (nEffect >= 0 && nEffect < m_pAbilities[nAbility].effectCount) {
                return &(m_pEffects[m_pAbilities[nAbility].startingEffect + nEffect]);
            }
        }
    }

    return NULL;
}

// 0x401690
int CResItem::GetAbilityEffectNo(int nAbility)
{
    if (m_bParsed) {
        if (nAbility >= 0 && nAbility < m_pHeader->abilityCount) {
            return m_pAbilities[nAbility].effectCount;
        }
    }

    return 0;
}

// 0x4016D0
int CResItem::GetEquipedEffectNo()
{
    if (m_bParsed) {
        return m_pHeader->equipedEffectCount;
    }

    return -1;
}

// 0x4016F0
BOOL CResItem::Parse(void* pData)
{
    if (pData == NULL) {
        return m_bParsed;
    }

    m_pHeader = reinterpret_cast<ITEM_HEADER*>(pData);

    // DEVIATION: the exe stops the game at a file that is no "ITM V2.0"
    // (0x4017D1 and, for the version, 0x401918), as mods made for the older
    // games bring them. Ours takes it as an item that does nothing.
    if (memcmp(&(m_pHeader->nFileType), "ITM ", 4) != 0
        || memcmp(&(m_pHeader->nFileVersion), "V2.0", 4) != 0) {
        static ITEM_HEADER emptyItem;

        CString sResRef(reinterpret_cast<const char*>(m_pDimmKeyTableEntry->resRef.GetResRef()), RESREF_SIZE);
        CString sLine;
        sLine.Format("%s.ITM is no \"ITM V2.0\" file, the item does nothing", static_cast<LPCTSTR>(sResRef));
        CUtil::LogOnce(sLine);

        emptyItem.genericName = -1;
        emptyItem.identifiedName = -1;
        emptyItem.genericDescription = -1;
        emptyItem.identifiedDescription = -1;
        emptyItem.maxStackable = 1;

        m_pHeader = &emptyItem;
        m_pAbilities = NULL;
        m_pEffects = NULL;
        m_bParsed = TRUE;
        return m_bParsed;
    }

    m_pEffects = reinterpret_cast<ITEM_EFFECT*>(reinterpret_cast<unsigned char*>(pData) + m_pHeader->effectsOffset);
    m_pAbilities = reinterpret_cast<ITEM_ABILITY*>(reinterpret_cast<unsigned char*>(pData) + m_pHeader->abilityOffset);

    m_bParsed = TRUE;

    return m_bParsed;
}

// 0x401B60
ITEM_EFFECT* CResItem::GetEquipedEffect(int nEffect)
{
    if (m_bParsed) {
        if (nEffect >= 0 && nEffect < m_pHeader->equipedEffectCount) {
            return &(m_pEffects[nEffect]);
        }
    }

    return NULL;
}

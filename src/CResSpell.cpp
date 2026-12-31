#include "CResSpell.h"

#include <string.h>

#include "CUtil.h"

// 0x4019E0
CResSpell::CResSpell()
{
    m_bParsed = FALSE;
    m_pAbilities = NULL;
    m_pEffects = NULL;
    m_pHeader = NULL;
}

// 0x401A30
void* CResSpell::Demand()
{
    void* pData = CRes::Demand();

    // DEVIATION: the exe parses and clears without a lock. The other thread's
    // Release could clear the pointers between our parse and our use of them.
    CSingleLock lock(&field_20, FALSE);
    lock.Lock(INFINITE);

    if (!m_bParsed || GetDemands() <= 1) {
        Parse(pData);

        if (!m_bParsed) {
            return NULL;
        }
    }

    return pData;
}

// 0x401A70
SPELL_ABILITY* CResSpell::GetAbility(int nAbility)
{
    if (m_bParsed) {
        if (nAbility >= 0 && nAbility < m_pHeader->abilityCount) {
            return &(m_pAbilities[nAbility]);
        }
    }

    return NULL;
}

// 0x401AA0
ITEM_EFFECT* CResSpell::GetAbilityEffect(int nAbility, int nEffect, int a4)
{
    if (m_bParsed) {
        if (nAbility >= 0 && nAbility < m_pHeader->abilityCount) {
            if (nEffect >= 0 && nEffect < m_pAbilities[nAbility].effectCount) {
                ITEM_EFFECT* pEffect = &(m_pEffects[m_pAbilities[nAbility].startingEffect + nEffect]);
                if ((m_pHeader->itemFlags & 0x4000) != 0) {
                    pEffect->duration = 7 * (m_pHeader->field_73 + a4 * m_pHeader->field_72);
                }
                return pEffect;
            }
        }
    }

    return NULL;
}

// 0x401B20
int CResSpell::GetAbilityEffectNo(int nAbility)
{
    if (m_bParsed) {
        if (nAbility >= 0 && nAbility < m_pHeader->abilityCount) {
            return m_pAbilities[nAbility].effectCount;
        }
    }

    return 0;
}

// 0x401B60
ITEM_EFFECT* CResSpell::GetCastingEffect(int nEffect)
{
    if (m_bParsed) {
        if (nEffect >= 0 && nEffect < m_pHeader->castingEffectCount) {
            return &(m_pEffects[nEffect]);
        }
    }

    return NULL;
}

// 0x4016D0
int CResSpell::GetCastingEffectNo()
{
    if (m_bParsed) {
        return m_pHeader->castingEffectCount;
    }

    return -1;
}

// 0x401BA0
int CResSpell::Release()
{
    int rc = CRes::Release();

    // DEVIATION: see Demand. A Demand that comes in after this test parses again.
    CSingleLock lock(&field_20, FALSE);
    lock.Lock(INFINITE);

    if (GetDemands() <= 0) {
        m_bParsed = FALSE;
        m_pAbilities = NULL;
        m_pEffects = NULL;
        m_pHeader = NULL;
    }
    return rc;
}

// 0x401BD0
BOOL CResSpell::Parse(void* pData)
{
    if (pData == NULL) {
        return m_bParsed;
    }

    m_pHeader = reinterpret_cast<SPELL_HEADER*>(pData);

    // DEVIATION: the exe stops the game at a file that is no "SPL V2.0"
    // (0x401CB1 and, for the version, 0x401DF8), as mods made for the older
    // games bring them. Ours takes it as a spell that does nothing.
    if (memcmp(&(m_pHeader->nFileType), "SPL ", 4) != 0
        || memcmp(&(m_pHeader->nFileVersion), "V2.0", 4) != 0) {
        static SPELL_HEADER emptySpell;

        CString sResRef(reinterpret_cast<const char*>(m_pDimmKeyTableEntry->resRef.GetResRef()), RESREF_SIZE);
        CString sLine;
        sLine.Format("%s.SPL is no \"SPL V2.0\" file, the spell does nothing", static_cast<LPCTSTR>(sResRef));
        CUtil::LogOnce(sLine);

        emptySpell.genericName = -1;
        emptySpell.identifiedName = -1;
        emptySpell.genericDescription = -1;
        emptySpell.identifiedDescription = -1;

        // A wizard's spell of level 1: an action with a spell of no kind stops
        // the game as well (SetCurrAction 0x7338E0, Spell 0x740270, SpellPoint 0x742840).
        emptySpell.itemType = 1;
        emptySpell.spellLevel = 1;

        m_pHeader = &emptySpell;
        m_pAbilities = NULL;
        m_pEffects = NULL;
        m_bParsed = TRUE;
        return m_bParsed;
    }

    m_pEffects = reinterpret_cast<ITEM_EFFECT*>(reinterpret_cast<unsigned char*>(pData) + m_pHeader->effectsOffset);
    m_pAbilities = reinterpret_cast<SPELL_ABILITY*>(reinterpret_cast<unsigned char*>(pData) + m_pHeader->abilityOffset);

    m_bParsed = TRUE;

    return m_bParsed;
}

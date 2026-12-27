// The Reform Party button of the character record: the character shown leaves
// the party and stays where it stands.
//
// What it does and its place are IEex's (IEex_Key_State.lua:1718-1750,
// IEex_Gui_State.lua:2370-2377, by the IWD2EE team; docs/THIRD_PARTY.md); no
// code is copied. IEex's button does nothing for the first character; here it
// is grey then.
#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenCharacter.h"
#include "CUIControlButton.h"
#include "CUIManager.h"
#include "CUIPanel.h"

namespace iwd2ee {
namespace {

    constexpr DWORD kRecordPanel = 2;
    constexpr DWORD kLevelUpControl = 37;
    constexpr DWORD kReformControl = 38;
    constexpr int kLevelUpY = 361; // from 379, to make room
    constexpr SHORT kLeaveParty = 21;

    // The button's text; -1 without the button.
    STRREF g_strReform = static_cast<STRREF>(-1);

    LONG ShownCharacter()
    {
        return g_pBaldurChitin->GetObjectGame()->GetCharacterId(static_cast<SHORT>(g_pBaldurChitin->m_pEngineCharacter->m_nSelectedCharacter));
    }

    bool MayLeave(LONG id)
    {
        return id != CGameObjectArray::INVALID_INDEX && id != g_pBaldurChitin->GetObjectGame()->GetCharacterSlot(0);
    }

    class ReformButton : public CUIControlButton {
    public:
        ReformButton(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo)
            : CUIControlButton(pPanel, pInfo, LBUTTON, 1)
        {
            SetText(CBaldurEngine::FetchString(g_strReform));
        }

        void OnLButtonClick(CPoint) override
        {
            CGameObjectArray* pObjects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
            const LONG id = ShownCharacter();
            if (!MayLeave(id)) {
                return;
            }
            CGameSprite* pSprite;
            BYTE rc;
            do {
                rc = pObjects->GetShare(id, CGameObjectArray::THREAD_ASYNCH, reinterpret_cast<CGameObject**>(&pSprite), INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
            if (rc == CGameObjectArray::SUCCESS) {
                pSprite->m_curAction.m_actionID = kLeaveParty;
                pObjects->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
            }
        }
    };

} // namespace

void SetReformButton(bool enabled, STRREF strText)
{
    g_strReform = enabled ? strText : static_cast<STRREF>(-1);
}

void AddReformButton(CScreenCharacter* pCharacter)
{
    CUIManager* pManager = pCharacter->GetManager();
    CUIPanel* pPanel = pManager->GetPanel(kRecordPanel);
    CUIControlBase* pLevelUp = pPanel != NULL ? pPanel->GetControl(kLevelUpControl) : NULL;
    if (g_strReform == static_cast<STRREF>(-1) || pLevelUp == NULL || pPanel->GetControl(kReformControl) != NULL) {
        return;
    }
    pLevelUp->m_ptOrigin.y = kLevelUpY * (pManager->m_bDoubleSize ? 2 : 1);

    UI_CONTROL_BUTTON info = {};
    info.base.nID = kReformControl;
    info.base.x = 655;
    info.base.y = 388;
    info.base.nWidth = 117;
    info.base.nHeight = 25;
    CResRef("GBTNSTD").GetResRef(info.refBam);
    info.nNormalFrame = 1;
    info.nPressedFrame = 2;
    info.nDisabledFrame = 3;
    pPanel->m_lControls.AddTail(new ReformButton(pPanel, &info));
}

void UpdateReformButton(CUIPanel* pPanel, LONG id)
{
    if (CUIControlBase* pButton = pPanel->GetControl(kReformControl)) {
        static_cast<CUIControlButton*>(pButton)->SetEnabled(MayLeave(id));
    }
}

} // namespace iwd2ee

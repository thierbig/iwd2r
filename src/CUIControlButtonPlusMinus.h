#ifndef CUICONTROLBUTTONPLUSMINUS_H_
#define CUICONTROLBUTTONPLUSMINUS_H_

#include "CUIControlButton.h"

// The exe packs this base to 2 as well: m_nAUCounter is a DWORD at the
// unaligned +0x666 and the class ends at 0x66A.  Unpacked, the counter
// landed at +0x668.
#pragma pack(push, 2)
class CUIControlButtonPlusMinus : public CUIControlButton {
public:
    CUIControlButtonPlusMinus(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonPlusMinus() override;
    BOOL OnLButtonDblClk(CPoint pt) override;
    void KillFocus() override;
    void TimerAsynchronousUpdate(BOOLEAN bInside) override;
    BOOL OnLButtonDown(CPoint pt) override;
    void OnLButtonUp(CPoint pt) override;
    virtual void AdjustValue() = 0;

    /* 0666 */ DWORD m_nAUCounter;
};
#pragma pack(pop)

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || offsetof(CUIControlButtonPlusMinus, m_nAUCounter) == 0x666,
    "m_nAUCounter sits at CUIControlButtonPlusMinus+0x666 in the exe");
static_assert(sizeof(void*) != 4 || sizeof(CUIControlButtonPlusMinus) == 0x66A,
    "CUIControlButtonPlusMinus must span 0x66A on 32-bit builds");

#endif /* CUICONTROLBUTTONPLUSMINUS_H_ */

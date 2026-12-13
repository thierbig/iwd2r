#ifndef CUICONTROLBUTTON3STATE_H_
#define CUICONTROLBUTTON3STATE_H_

#include "CUIControlButton.h"

// The exe packs the three-state base to 2 as well: its fields sit at the
// unaligned +0x666/+0x668/+0x66A (m_bSelected is a BOOL at 0x66A), and every
// derived class in the tree documents its first member at +0x66E
// (CUIControlButtonGeneralBase, the store/character/options selections,
// CUIControlButtonStoreStoreItem ...).  Unpacked, m_bSelected landed at
// +0x66C and 3State spanned 0x670.
#pragma pack(push, 2)
class CUIControlButton3State : public CUIControlButton {
public:
    CUIControlButton3State(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo, BYTE nMouseButtons, unsigned char a5);
    ~CUIControlButton3State();
    void SetSelected(INT nSelected);
    void OnLButtonClick(CPoint pt) override;
    BOOL Render(BOOL bForce) override;

    /* 0666 */ SHORT m_nSelectedFrame;
    /* 0668 */ SHORT m_nNotSelectedFrame;
    /* 066A */ BOOL m_bSelected;
};
#pragma pack(pop)

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || offsetof(CUIControlButton3State, m_nSelectedFrame) == 0x666,
    "m_nSelectedFrame sits at CUIControlButton3State+0x666 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CUIControlButton3State, m_bSelected) == 0x66A,
    "m_bSelected sits at CUIControlButton3State+0x66A in the exe");
static_assert(sizeof(void*) != 4 || sizeof(CUIControlButton3State) == 0x66E,
    "CUIControlButton3State must span 0x66E on 32-bit builds (derived members start at +0x66E)");

#endif /* CUICONTROLBUTTON3STATE_H_ */

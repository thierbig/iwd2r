#ifndef CGAMETEXT_H_
#define CGAMETEXT_H_

#include "CGameObject.h"
#include "CVidCell.h"
#include "CVidFont.h"

class CGameArea;

// pack(2) in the exe: the ctor 0x4CB340 clears m_szLine at +0x652 and the
// byte m_nLines at +0x656 (0x4CB3D2, 0x4CB3D8); operator new 0x658.
#pragma pack(push, 2)
class CGameText : public CGameObject {
public:
    static const CSize PADDING;

    CGameText(CGameArea* pArea, const CPoint& pt, BYTE nDuration, BYTE nBeginFade, const CString& sText);
    /* 0000 */ ~CGameText() override;
    /* 000C */ virtual void AIUpdate();
    /* 0028 */ BOOLEAN CanSaveGame(STRREF& strError) override;
    /* 0048 */ virtual void RemoveFromArea();
    /* 004C */ void Render(CGameArea* pArea, CVidMode* pVidMode, int a3) override;
    /* 0050 */ virtual BOOLEAN DoAIUpdate(BOOLEAN active, LONG counter);

    void SetText(const CPoint& pt, BYTE nDuration, BYTE nBeginFade, const CString& sText);
    void SetPositionInView(const CPoint& pt);
    BOOL IsOnScreen();

    /* 006E */ CVidCell m_vidCell;
    /* 0148 */ CVidFont m_textFont;
    /* 0648 */ INT m_nDuration;
    /* 064C */ INT m_nBeginFade;
    /* 0650 */ BYTE m_nMaxLines;
    /* 0652 */ CString* m_szLine;
    /* 0656 */ BYTE m_nLines; // every exe access is a byte (0x4CB3D8, 0x4CB65A, 0x4CBB80)
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CGameText, m_vidCell) == 0x6E,
    "the ctor constructs m_vidCell at +0x6E (0x4CB367)");
static_assert(sizeof(void*) != 4 || offsetof(CGameText, m_textFont) == 0x148,
    "the ctor constructs m_textFont at +0x148 (0x4CB377)");
static_assert(sizeof(void*) != 4 || offsetof(CGameText, m_szLine) == 0x652,
    "the ctor clears m_szLine at +0x652 (0x4CB3D2)");
static_assert(sizeof(void*) != 4 || offsetof(CGameText, m_nLines) == 0x656,
    "the ctor clears the byte m_nLines at +0x656 (0x4CB3D8)");
static_assert(sizeof(void*) != 4 || sizeof(CGameText) == 0x658,
    "operator new(0x658) before the CGameText ctor call (0x4C826A)");
#pragma pack(pop)

#endif /* CGAMETEXT_H_ */

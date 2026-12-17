#ifndef CGAMESTATIC_H_
#define CGAMESTATIC_H_

#include "CGameObject.h"
#include "CVidCell.h"
#include "FileFormat.h"

// The exe compiles CGameStatic at pack(2): ctor 0x4CA530 zeroes the 0x4C
// bytes of m_header (rep stosd ecx=0x13 at 0x4CA559, this+0x6E) and
// constructs m_vidCell at this+0xBA (lea ebp,[ebx+0xBA] at 0x4CA563) —
// without pack(2) natural alignment re-pads 0xBA to 0xBC.
#pragma pack(push, 2)
class CGameStatic : public CGameObject {
public:
    CGameStatic(CGameArea* pArea, CAreaFileStaticObject* pStaticObject);
    /* 0000 */ ~CGameStatic() override;
    /* 000C */ void AIUpdate() override;
    /* 0028 */ BOOLEAN CanSaveGame(STRREF& strError) override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
    /* 0048 */ void RemoveFromArea() override;
    /* 004C */ void Render(CGameArea* pArea, CVidMode* pVidMode, INT nSurface) override;
    /* 0050 */ BOOLEAN DoAIUpdate(BOOLEAN active, LONG counter) override;

    void Marshal(CAreaFileStaticObject** pStaticObject);
    CVidCell* GetVidCell();

    /* 006E */ CAreaFileStaticObject m_header;
    /* 00BA */ CVidCell m_vidCell;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || offsetof(CGameStatic, m_header) == 0x6E, "CGameStatic::m_header @0x6E");
static_assert(sizeof(void*) != 4 || offsetof(CGameStatic, m_vidCell) == 0xBA, "CGameStatic::m_vidCell @0xBA (exe ctor 0x4CA530 lea ebp,[ebx+0xBA] at 0x4CA563)");
static_assert(sizeof(void*) != 4 || sizeof(CGameStatic) == 0x194, "sizeof(CGameStatic) == 0x194 (exe newses push 0x194 at 0x474717 before ctor call 0x474738)");

#endif /* CGAMESTATIC_H_ */

#include "CtrlAltDelete.h"

#include "CAIAction.h"
#include "CAIGroup.h"
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CCreatureFile.h"
#include "CGameArea.h"
#include "CGameObject.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CPathSearch.h"
#include "CResRef.h"
#include "CScreenInventory.h"
#include "CScreenWorld.h"
#include "CSpell.h"
#include "CUtil.h"
#include "CVariableHash.h"

// 0x4EC1C0 void CtrlAltDelete_DisplayText(CString sText) — 132 bytes
// (0x4EC1C0-0x4EC243). ecx (the dispatcher's this) is not read.
//
// Prints the command argument as text on the world screen. The original
// builds the name argument from the global empty CString at 0x8C5CF8 and
// loads DisplayText's lMarker from the DWORD at 0x84C960 (-1 at rest); the
// tree's other DisplayText callers spell that marker as the -1 literal
// (CScreenWorld 0x6893E8), so this port does too.
void CtrlAltDelete_DisplayText(CString sText)
{
    g_pBaldurChitin->GetScreenWorld()->DisplayText(CString(""), sText, -1, FALSE);
}

// 0x4EC250 void CtrlAltDelete_MoveToArea(CString sAreaName) — 252 bytes
// (0x4EC250-0x4EC34B). ecx is saved in esi and forwarded to 0x4EC1C0 on the
// error path only, and that function never reads it either.
//
// Moves the party to the named area when the key table has an entry of res
// type 1010 (area, as in CAreaFile's CResHelper<CResArea, 1010>); otherwise
// prints the "Error File <name> does not exist" text.
void CtrlAltDelete_MoveToArea(CString sAreaName)
{
    CResRef cResRef(sAreaName);

    if (g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(cResRef, 1010, TRUE) == NULL) {
        CtrlAltDelete_DisplayText("Error File " + sAreaName + " does not exist\n");
    } else {
        g_pBaldurChitin->GetScreenWorld()->MoveToArea(sAreaName);
    }
}

// 0x4EC390
// void CtrlAltDelete_CreateCreature(CString sName) — 1,243 bytes
// (0x4EC390-0x4EC86A). ecx is saved in esi and forwarded to 0x4EC1C0 on the
// error path only, which never reads it.
//
// Looks the name up as res type 1009 (creature, as in CCreatureFile's
// CResHelper<CResCRE, 1009>) and prints the same "Error File" text as
// MoveToArea when it is missing. Otherwise spawns the creature in the
// visible area at the search square nearest the viewport center, and, when
// the creature file gives a non-blank script name, records it in the area's
// named-creature list under its script name with the sprite id as value.
void CtrlAltDelete_CreateCreature(CString sName)
{
    CResRef cResRef(sName);

    if (g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(cResRef, 1009, TRUE) == NULL) {
        CtrlAltDelete_DisplayText("Error File " + sName + " does not exist\n");
        return;
    }

    // NOTE: The original reads the game and the visible area only here,
    // after the key was found (0x4EC463-0x4EC483), so a missing creature
    // file is reported even when no game is loaded.
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pGame->GetVisibleArea();

    // The search square is the viewport center, in grid coordinates.
    CInfinity* pInfinity = pArea->GetInfinity();
    INT nViewX;
    INT nViewY;
    pInfinity->GetViewPosition(nViewX, nViewY);
    CRect rcView(&pInfinity->rViewPort);
    INT nGridX = (nViewX + (rcView.right - rcView.left) / 2) / CPathSearch::GRID_SQUARE_SIZEX;
    INT nGridY = (nViewY + (rcView.bottom - rcView.top) / 2) / CPathSearch::GRID_SQUARE_SIZEY;

    CCreatureFile cCreatureFile;

    // NOTE: Uninline. The original expands CResHelper::SetResRef here
    // (resref compare, GetResObject, Request); ours calls it.
    cCreatureFile.SetResRef(CResRef(sName), TRUE, TRUE);

    // NOTE: The original evaluates the size first.
    DWORD nSize = cCreatureFile.GetDataSize();
    BYTE* pData = cCreatureFile.GetData();

    CGameSprite* pSprite = new CGameSprite(pData,
        nSize,
        0,
        0,
        -1,
        0,
        0,
        0x7FFFFFFF,
        CPoint(-1, -1),
        0);

    // NOTE: As in `CSpawn::ExecuteSpawn`, the original sets the resref before
    // the NULL check below.
    pSprite->SetResRef(CResRef(cCreatureFile.GetResRef().GetResRefStr()));

    cCreatureFile.ReleaseData();

    if (pSprite != NULL) {
        pSprite->SetResRef(CResRef(sName));

        CVariable cVariable;

        CString sScriptName(pSprite->m_scriptName);
        // NOTE: The original calls CString::TrimLeft (0x7FAF47) here, not
        // CUtil::TrimLeft (0x781470): the MFC trim also drops '\v', '\f'
        // and '\r', so a script name made only of those is "no name".
        sScriptName.TrimLeft();
        // NOTE: The original compares the trimmed name against the global
        // empty CString at 0x8C5CF8 with strcmp; the tree's spelling for
        // that compare is the empty-CString operator (CGameAIBase uses
        // `CString("") == ...` for the same global).
        if (sScriptName != CString("")) {
            cVariable.SetName(pSprite->GetScriptName());
            cVariable.m_intValue = pSprite->m_id;
            pArea->m_namedCreatures.AddKey(cVariable);
        }

        CPoint ptSquare = pArea->m_search.GetNearestOpenSquare(CPoint(nGridX, nGridY),
            CGameObject::DEFAULT_TERRAIN_TABLE,
            pSprite->m_animation.GetPersonalSpace(),
            -1);

        // NOTE: Unlike `CSpawn::ExecuteSpawn`'s spawn point, there is no
        // GRID_SQUARE_SIZEX/2 term here: the original multiplies the square
        // index straight through.
        pSprite->AddToArea(pArea,
            CPoint(ptSquare.x * CPathSearch::GRID_SQUARE_SIZEX,
                ptSquare.y * CPathSearch::GRID_SQUARE_SIZEY),
            0,
            pSprite->m_animation.GetListType());
    }
}

// 0x4EC350 void CtrlAltDelete_EnableCheatKeys(INT nEnable) — 24 bytes
// (0x4EC350-0x4EC367). ecx is not read; the store goes through the global
// screen world. Stores the argument into CScreenWorld+0x156, the flag the
// world screen's OnKeyDown consults for the Ctrl cheat keys.
void CtrlAltDelete_EnableCheatKeys(INT nEnable)
{
    g_pBaldurChitin->GetScreenWorld()->m_bCheatKeysEnabled = nEnable;
}

// 0x4EC370 void CtrlAltDelete_SetCurrentXP(DWORD dwCurrentXP) — 25 bytes
// (0x4EC370-0x4EC388). ecx is not read. Forwards the argument to the world
// screen.
void CtrlAltDelete_SetCurrentXP(DWORD dwCurrentXP)
{
    g_pBaldurChitin->GetScreenWorld()->SetCurrentXP(dwCurrentXP);
}

// 0x4EC870
// void CtrlAltDelete_CreateItem(CString sItem, WORD wUseCount1,
// WORD wUseCount2, WORD wUseCount3) — 517 bytes (0x4EC870-0x4ECA75). The
// CREATEITEM console command. The dispatcher's command-word resolver
// (0x583E60) matches the obfuscated literal at 0x8AF680 — the console
// stores its command words as 2*ch + 0x10, and this one decodes to
// "CREATEITEM" — maps it to id 0x15, whose dispatch arm (0x583B81) calls
// here from four sites (jump table 0x583E50, one per argument count 1-4):
// the parsed item name plus up to three use counts, the missing counts
// zero. ecx (the dispatcher's this) is saved in esi and forwarded to
// 0x4EC1C0 on the error path only, which never reads it.
//
// Same body as CtrlAltDelete_AddItem (0x4ED500), the internal helper the
// FIRSTAID pack handler uses, with one spelling difference: the original
// guards the allocation (0x4EC9F2 `test ebp,ebp / je` stores NULL instead
// of constructing). The listing's INVALID_INDEX arm at 0x4EC954 is
// unreachable (the loop enters only with nIndex < m_nCharacters, and
// 0x4EC93D returns when the count is not positive) and is omitted.
void CtrlAltDelete_CreateItem(CString sItem, WORD wUseCount1, WORD wUseCount2, WORD wUseCount3)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CResRef cResRef(sItem);

    if (g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(cResRef, 1005, TRUE) == NULL) {
        CtrlAltDelete_DisplayText("Error File " + sItem + " does not exist\n");
        return;
    }

    for (SHORT nIndex = 0; nIndex < pGame->m_nCharacters; nIndex++) {
        LONG nCharacterId = pGame->m_characterPortraits[nIndex];
        CGameObject* pObject = NULL;
        BYTE nStatus;

        // The original spins while another thread shares the sprite; GetDeny
        // itself sleeps a millisecond before returning SHARED. Unlike the
        // CInfButtonArray callers it does not retry on DENIED.
        do {
            nStatus = pGame->GetObjectArray()->GetDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (nStatus == CGameObjectArray::SHARED);

        if (nStatus != CGameObjectArray::SUCCESS) {
            continue;
        }

        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);

        SHORT nSlot = 0;
        while (nSlot < CScreenInventory::PERSONAL_INVENTORY_SIZE
            && pSprite->m_equipment.m_items[18 + nSlot] != NULL) {
            nSlot++;
        }

        // No free slot: release the sprite and try the next party member.
        if (nSlot == CScreenInventory::PERSONAL_INVENTORY_SIZE) {
            pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            continue;
        }

        // NOTE: On a failed allocation the original skips the construction
        // and stores NULL in the slot (0x4ECA2A `xor eax,eax`); the handout
        // still stops here.
        pSprite->m_equipment.m_items[18 + nSlot] = new CItem(CResRef(sItem),
            wUseCount1,
            wUseCount2,
            wUseCount3,
            0,
            0);

        pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        // One item is placed per call (0x4ECA37 falls straight into the
        // epilogue).
        return;
    }
}

// 0x4ECAD0
// void CtrlAltDelete_SetGlobal(CString sName, CString sScope,
// DWORD dwValue) — 402 bytes (0x4ECAD0-0x4ECC62). The SETGLOBAL console
// command: the dispatcher's resolver (0x583E60) matches the obfuscated
// literal at 0x8AF6C8, which decodes to "SETGLOBAL", maps it to id 29, and
// the dispatch arm at 0x583D22 calls here from 0x583D79 once exactly three
// arguments are parsed. ecx (the dispatcher's this) is not read.
//
// Upper-cases both text arguments on entry (MakeUpper 0x7FD0F0, scope first
// then name in the listing), then picks the variable hash: scope "GLOBAL"
// (strcmp 0x7E7A54 against 0x8A7FBC) takes the game's hash
// (CInfGame::GetVariables 0x4286A0); any other scope names an area
// (CInfGame::GetArea 0x5B7510, by-value CString) and a miss is a silent
// no-op, unlike the handlers above, which print the "Error File" text.
// Either hash: FindKey(sName) (virtual slot 4) hit stores dwValue into
// m_intValue (+0x28, not the DWORD field at +0x24); miss constructs a local
// CVariable (0x452BD0), SetName(sName) (0x452C60), stores dwValue into
// m_intValue, and AddKey (virtual slot 0).
void CtrlAltDelete_SetGlobal(CString sName, CString sScope, DWORD dwValue)
{
    sScope.MakeUpper();
    sName.MakeUpper();

    CVariableHash* pVariables;

    if (sScope == CString("GLOBAL")) {
        pVariables = g_pBaldurChitin->GetObjectGame()->GetVariables();
    } else {
        CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(sScope);

        if (pArea == NULL) {
            // Missing area: the original falls straight into the epilogue.
            return;
        }

        pVariables = pArea->GetVariables();
    }

    CVariable* pVariable = pVariables->FindKey(sName);

    if (pVariable != NULL) {
        pVariable->m_intValue = dwValue;
    } else {
        CVariable cVariable;

        cVariable.SetName(sName);
        cVariable.m_intValue = dwValue;
        pVariables->AddKey(cVariable);
    }
}

// 0x4ECC70
// void CtrlAltDelete_AddSpell(CString sSpell, DWORD dwCount) — 1447
// bytes (0x4ECC70-0x4ED216; the GetSpellType switch's jump table sits at
// 0x4ED218). ecx (the console) is saved in esi at 0x4ECC8C and forwarded to
// CtrlAltDelete_DisplayText (0x4EC1C0, with the original esi before the
// party walk reuses the register) and to every CtrlAltDelete_AddSpellClass
// call; none of them reads it.
//
// The ADDSPELL cheat. A class name hands dwCount copies of every spell of
// that class to the party through CtrlAltDelete_AddSpellClass: "ALL" walks
// the seven spellcaster indices, and BARD, CLERIC, DRUID, PALADIN, RANGER,
// SORCERER and WIZARD name the classes directly (ids 2, 3, 4, 7, 8, 10,
// 11). Anything else is a spell resref: one missing from the key table
// (type 1006, as in CSpell's CResHelper<CResSpell, 1006>) prints the usual
// "Error File" text; otherwise each party member (m_group.m_memberList
// GetDeny round trip, retrying SHARED and DENIED, skip without release on
// other status) is handed the spell by its game type. Wizard and cleric
// spells (type 1) go through AddKnownSpell, with the caster class taken
// from the spell file — GetCasterType 1 maps to WIZARD, 2 to CLERIC, and 4
// to the sprite's own class — and only levels 0 through 8 (the exe skips
// level 9: `jge` at 0x4ED0A5). Innates (2), songs (3) and shapeshifts (4)
// go through their Add* counterparts; a shapeshift also counts dwCount uses
// (sub_724C40) and tops the sprite's shapeshift list up by dwCount
// (sub_725D30). The guard's `add 0x3884` test at 0x4ECF98 is a dead
// null-game artifact; the live test is the head node at game+0x388E.
void CtrlAltDelete_AddSpell(CString sSpell, DWORD dwCount)
{
    if (strcmp(sSpell, "ALL") == 0) {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        for (UINT nCounter = 0; nCounter < 7; nCounter++) {
            BYTE nClass = pGame->GetSpellcasterClass(nCounter);
            CtrlAltDelete_AddSpellClass(nClass, dwCount);
        }
        return;
    }

    if (strcmp(sSpell, "BARD") == 0) {
        BYTE nClass = 2; // BARD
        CtrlAltDelete_AddSpellClass(nClass, dwCount);
        return;
    }

    if (strcmp(sSpell, "CLERIC") == 0) {
        BYTE nClass = 3; // CLERIC
        CtrlAltDelete_AddSpellClass(nClass, dwCount);
        return;
    }

    if (strcmp(sSpell, "DRUID") == 0) {
        BYTE nClass = 4; // DRUID
        CtrlAltDelete_AddSpellClass(nClass, dwCount);
        return;
    }

    if (strcmp(sSpell, "PALADIN") == 0) {
        BYTE nClass = 7; // PALADIN
        CtrlAltDelete_AddSpellClass(nClass, dwCount);
        return;
    }

    if (strcmp(sSpell, "RANGER") == 0) {
        BYTE nClass = 8; // RANGER
        CtrlAltDelete_AddSpellClass(nClass, dwCount);
        return;
    }

    if (strcmp(sSpell, "SORCERER") == 0) {
        BYTE nClass = 10; // SORCERER
        CtrlAltDelete_AddSpellClass(nClass, dwCount);
        return;
    }

    if (strcmp(sSpell, "WIZARD") == 0) {
        BYTE nClass = 11; // WIZARD
        CtrlAltDelete_AddSpellClass(nClass, dwCount);
        return;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CResRef cResRef(sSpell);

    if (g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(cResRef, 1006, TRUE) == NULL) {
        CtrlAltDelete_DisplayText("Error File " + sSpell + " does not exist\n");
        return;
    }

    // NOTE: Uninline. The original expands CResHelper<CResSpell, 1006>'s
    // construction and SetResRef here (0x78A970, 0x78A960, 0x78AD40,
    // 0x4699F0); ours declares the CSpell and calls SetResRef.
    CSpell cSpellFile;
    cSpellFile.SetResRef(cResRef, TRUE, TRUE);

    if (pGame->m_group.m_memberList.GetHeadPosition() == NULL) {
        return;
    }

    POSITION pos = pGame->m_group.m_memberList.GetHeadPosition();
    while (pos != NULL) {
        LONG nCharacterId = static_cast<LONG>(reinterpret_cast<INT_PTR>(
            pGame->m_group.m_memberList.GetNext(pos)));

        CGameObject* pObject = NULL;
        BYTE nStatus;

        // The original spins while another thread shares or holds the sprite.
        do {
            nStatus = pGame->GetObjectArray()->GetDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (nStatus == CGameObjectArray::SHARED
            || nStatus == CGameObjectArray::DENIED);

        if (nStatus != CGameObjectArray::SUCCESS) {
            continue;
        }

        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);

        BYTE nClass = 0;
        switch (cSpellFile.GetCasterType()) {
        case 1:
            nClass = 11; // WIZARD
            break;
        case 2:
            nClass = 3; // CLERIC
            break;
        case 4:
            // Divine spells for the sprite's own class (druid, paladin,
            // ranger): the caster is whoever is being handed the spell.
            nClass = pSprite->GetAIType().m_nClass;
            break;
        }

        switch (pGame->GetSpellType(cResRef)) {
        case 1: {
            INT nLevel = pGame->GetSpellLevel(cResRef, nClass, 0);
            if (nLevel < 9) {
                pSprite->AddKnownSpell(nClass, nLevel, cResRef, dwCount, dwCount, 0);
            }
            break;
        }
        case 2:
            pSprite->AddInnateSpell(cResRef, dwCount, dwCount, 0);
            break;
        case 3:
            pSprite->AddSong(cResRef, dwCount, dwCount, 0);
            break;
        case 4:
            pSprite->AddShapeshift(cResRef, 0);
            pSprite->sub_724C40(dwCount);
            pSprite->m_shapeshifts.sub_725D30(dwCount, FALSE);
            break;
        }

        pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x4ECA80 void CtrlAltDelete_SetAreaExplored() — 37 bytes
// (0x4ECA80-0x4ECAA4). ecx is not read. Tail-calls SetAreaExplored on the
// visible area's visibility map.
void CtrlAltDelete_SetAreaExplored()
{
    g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_visibility.SetAreaExplored();
}

// 0x4ECAB0 void CtrlAltDelete_AddGold(DWORD dwGold) — 25 bytes
// (0x4ECAB0-0x4ECAC8). ecx is not read. Forwards the argument to the world
// screen.
void CtrlAltDelete_AddGold(DWORD dwGold)
{
    g_pBaldurChitin->GetScreenWorld()->AddGold(dwGold);
}

// 0x4ED230 void CtrlAltDelete_AddGold500() — 22 bytes (0x4ED230-0x4ED245).
// ecx is not read. Adds a fixed 500 gold, the console command that takes no
// argument.
void CtrlAltDelete_AddGold500()
{
    g_pBaldurChitin->GetScreenWorld()->AddGold(500);
}

// 0x4ED250 void CtrlAltDelete_AddItemPack() — 97 bytes (0x4ED250-0x4ED2B0).
// ecx is saved in esi and forwarded as the this of the three 0x4ED500 calls;
// that callee never reads it. Hands the player the cheat item pack: five
// "potn08" (0x8ABD88), five "potn20" (0x8ABD80) and one "scrlpet" (0x8ABD78),
// each via CtrlAltDelete_AddItem(CString by value, count, 0, 0).
void CtrlAltDelete_AddItemPack()
{
    CtrlAltDelete_AddItem(CString("potn08"), 5, 0, 0);
    CtrlAltDelete_AddItem(CString("potn20"), 5, 0, 0);
    CtrlAltDelete_AddItem(CString("scrlpet"), 1, 0, 0);
}

// 0x4ED2C0
// void CtrlAltDelete_Hans() — 570 bytes (0x4ED2C0-0x4ED4F9). The
// HANS console command: the dispatcher's command-word resolver (0x583E60)
// maps the word to id 0xD and the dispatch arm calls here with no
// arguments, handing the handler this+0x40. ecx is not read.
//
// Jumps the party to the mouse pointer: the visible area's infinity engine
// converts the chitin's screen-space pointer position to world coordinates,
// and the party group is given a JUMPTOPOINT action at that point. The
// listing inlines the 0x593D70 constructor (actionID, dest, specificID=0,
// specificID2=-1), including its construct-and-destroy of a temporary
// default CAIAction; the port spells the constructor. The original fetches
// the object game from the global a second time before GetGroup
// (0x4ED45E); the port re-chains it.
void CtrlAltDelete_Hans()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pGame->GetVisibleArea();
    CPoint ptWorld = pArea->GetInfinity()->GetWorldCoordinates(g_pChitin->m_ptPointer);

    CAIAction cAction(CAIAction::JUMPTOPOINT, ptWorld, 0, -1);

    g_pBaldurChitin->GetObjectGame()->GetGroup()->GroupAction(cAction, TRUE, NULL);
}

// 0x4ED500
// void CtrlAltDelete_AddItem(CString sItem, WORD wUseCount1,
// WORD wUseCount2, WORD wUseCount3) — 557 bytes (0x4ED500-0x4ED72D). ecx (the
// dispatcher's this, which the item pack handler forwards) is not read.
//
// Looks the item name up as res type 1005 (item, as in CItem's
// CResHelper<CResItem, 1005>) and prints the same "Error File" text as
// MoveToArea when it is missing. Otherwise walks the party slots and gives the
// item to the first member with a free personal-inventory slot: denies the
// sprite, takes the first NULL of m_items[18..18 + PERSONAL_INVENTORY_SIZE)
// (the pointer array at 0x4B20), news a CItem there with the use counts,
// releases the sprite and stops — one item is placed per call. The listing's
// INVALID_INDEX arm at 0x4ED60C is unreachable (the loop enters only with
// nIndex < m_nCharacters, and 0x4ED5FB returns when the count is not positive)
// and is omitted.
void CtrlAltDelete_AddItem(CString sItem, WORD wUseCount1, WORD wUseCount2, WORD wUseCount3)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CResRef cResRef(sItem);

    if (g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(cResRef, 1005, TRUE) == NULL) {
        // 0x4ED500 inlines the 0x4EC1C0 helper's body here instead of
        // calling it (0x4ed5a4 builds the empty-string name temp from
        // 0x8C5CF8 and 0x4ed5cc calls CScreenWorld::DisplayText 0x692460
        // directly) -- unlike 0x4EC870/0x4EC250, which go through the
        // wrapper. lMarker is the [0x84C960] global (initialized -1) and
        // the flag is ebp = 0 (0x4ed52c), same as the helper passes.
        g_pBaldurChitin->GetScreenWorld()->DisplayText(CString(""),
            "Error File " + sItem + " does not exist\n", -1, FALSE);
        return;
    }

    for (SHORT nIndex = 0; nIndex < pGame->m_nCharacters; nIndex++) {
        LONG nCharacterId = pGame->m_characterPortraits[nIndex];
        CGameObject* pObject = NULL;
        BYTE nStatus;

        // The original spins while another thread shares the sprite; GetDeny
        // itself sleeps a millisecond before returning SHARED. Unlike the
        // CInfButtonArray callers it does not retry on DENIED.
        do {
            nStatus = pGame->GetObjectArray()->GetDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (nStatus == CGameObjectArray::SHARED);

        if (nStatus != CGameObjectArray::SUCCESS) {
            continue;
        }

        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);

        SHORT nSlot = 0;
        while (nSlot < CScreenInventory::PERSONAL_INVENTORY_SIZE
            && pSprite->m_equipment.m_items[18 + nSlot] != NULL) {
            nSlot++;
        }

        // No free slot: release the sprite and try the next party member.
        if (nSlot == CScreenInventory::PERSONAL_INVENTORY_SIZE) {
            pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            continue;
        }

        // NOTE: The original stores operator new's result (0xEE bytes) with no
        // NULL check: a failed allocation stores NULL in the slot and the
        // handout still stops here.
        pSprite->m_equipment.m_items[18 + nSlot] = new CItem(CResRef(sItem),
            wUseCount1,
            wUseCount2,
            wUseCount3,
            0,
            0);

        pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        // The original stops after the first placement (0x4ED702 falls
        // straight into the epilogue); the pack handler's three calls place
        // one item each.
        return;
    }
}

// 0x4ED730
// void CtrlAltDelete_CheckVar(CString sName, CString sScope) —
// 757 bytes (0x4ED730-0x4EDA25), ret 8: two by-value CString arguments.
// The CHECKVAR console command: the resolver (0x583E60) maps the word to
// id 0x12 and the dispatch arm at 0x583B26 calls here from 0x583B77 once
// exactly two arguments are parsed, handing the handler this+0x38. ecx is
// saved in ebp and forwarded to 0x4EC1C0 at the shared print tail; that
// callee never reads it.
//
// Upper-cases both arguments on entry (MakeUpper 0x7FD0F0, scope first
// then name), then picks the variable hash exactly like SetGlobal: scope
// "GLOBAL" (strcmp 0x7E7A54 against 0x8A7FBC) takes the game's hash
// (CInfGame::GetVariables 0x4286A0); any other scope names an area
// (CInfGame::GetArea 0x5B7510, by-value CString). Either hash:
// FindKey(sName) (virtual slot 4). One CString sText is default-inited
// inline before the dispatch (no call); EVERY arm assigns it — literals
// through operator=(LPCTSTR) 0x7FCD57, the area hit's resref prefix
// through operator=(const CString&) 0x7FCD07 — and falls into ONE shared
// print tail at 0x4ED9CB: the tail copy-constructs the by-value
// DisplayText argument from sText (0x7FC98F), calls
// CtrlAltDelete_DisplayText (0x4EC1C0), then destroys sText and the two
// by-value parameters (`ret 8`). sValue lives inside its hit block so
// its ~CString fires before the print; the value is Format-ed ("%d",
// 0x7FAEE8) from m_intValue (+0x28). A hit prints
// "<scope>::<name> = <value>": the GLOBAL branch assigns the literal
// "GLOBAL::" (0x8ABDE0) while the area branch assigns the area's own
// resref (m_resRef +0x1F0, GetResRefStr 0x78AA30). A miss assigns "No
// variable called " and appends the scope prefix resp. resref "::" and
// the name; an unknown area assigns "Need to be in area specified when
// checking local!" (0x8ABD90) and falls into the same tail — unlike
// SetGlobal's silent no-op.
void CtrlAltDelete_CheckVar(CString sName, CString sScope)
{
    sScope.MakeUpper();
    sName.MakeUpper();

    // The original compares with a bare CRT strcmp (0x4ED771-0x4ED78B:
    // mov ecx,[esp+0x34] = sScope.m_pchData; push 0x8A7FBC "GLOBAL"; push
    // ecx; call 0x7E7A54; add esp,8) -- no CString("GLOBAL") temp.  The
    // temp form adds a ctor/dtor call pair the original never makes.
    // One shared CString receives every arm's text: the original
    // default-inits it inline before the dispatch and every arm assigns
    // it, because the print tail at 0x4ED9CB copy-constructs the by-value
    // DisplayText argument from it and destroys it last.  Arm-local
    // CStrings would add ctor+dtor call pairs (and per-arm DisplayText
    // call sites) the original never makes.
    CString sText;

    if (strcmp(sScope, "GLOBAL") == 0) {
        // The original copy-constructs the FindKey argument temp first
        // (0x4ED79C), then evaluates the chain (GetObjectGame 0x4ED7A7 /
        // GetVariables 0x4ED7AE, vcall 0x4ED7B7); the temp is the by-value
        // parameter and dies inside FindKey.  A prvalue argument keeps that
        // single-construction shape; a named local would add a second copy
        // plus a caller-side destructor call the original does not make.
        CVariable* pVariable =
            g_pBaldurChitin->GetObjectGame()->GetVariables()->FindKey(CString(sName));

        if (pVariable != NULL) {
            // sValue is block-scoped: its ~CString fires at the block end,
            // BEFORE the shared print tail's DisplayText call.
            CString sValue;
            sValue.Format("%d", pVariable->m_intValue);

            sText = "GLOBAL::";             // op=(LPCTSTR 0x8ABDE0) @0x4ED7F2
            sText += pVariable->GetName();  // +=(const CString&), temp dies
            sText += " = ";                 // +=(LPCTSTR 0x8ABDDC)
            sText += sValue;
        } else {
            // 0x4ED84E-0x4ED878 assigns the miss text: operator=(LPCTSTR
            // 0x8ABDC8 "No variable called ") + +=(0x8ABDE0 "GLOBAL::") +
            // +=(sName, const CString&) -- the prefix and scope literal are
            // two separate calls, not one combined literal.
            sText = "No variable called ";
            sText += "GLOBAL::";
            sText += sName;
        }
    } else {
        // Argument-temp-first, as in the GLOBAL arm: the copy ctor for the
        // by-value GetArea argument @0x4ED886 runs before GetObjectGame
        // @0x4ED891, and the temp is the by-value parameter (its address is
        // pushed at 0x4ED885) dying inside GetArea @0x4ED898.
        CGameArea* pArea =
            g_pBaldurChitin->GetObjectGame()->GetArea(CString(sScope));

        if (pArea == NULL) {
            // Missing area: the original assigns the message (push
            // 0x8ABD90; call operator=(LPCTSTR) @0x4ED9C1) and falls
            // straight into the shared print tail -- no early return.
            sText = "Need to be in area specified when checking local!";
        } else {
            // arg-temp-first FindKey, as in the GLOBAL arm (copy ctor before
            // GetVariables/vcall @0x4ED8B0-0x4ED8C3); prvalue argument for the
            // single-construction shape.
            CVariable* pVariable =
                pArea->GetVariables()->FindKey(CString(sName));

            if (pVariable != NULL) {
                CString sValue;
                sValue.Format("%d", pVariable->m_intValue);

                // 0x4ED8F5-0x4ED981: operator=(const CString&) 0x7FCD07
                // from the GetResRefStr temp (@0x4ED90F, temp destroyed at
                // the statement end), then "::", the name, " = ", the value.
                sText = pArea->m_resRef.GetResRefStr();
                sText += "::";
                sText += pVariable->GetName();
                sText += " = ";
                sText += sValue;
            } else {
                // 0x4ED983-0x4ED9BB, same assign shape as the GLOBAL miss.
                sText = "No variable called ";
                sText += sScope;
                sText += "::";
                sText += sName;
            }
        }
    }

    // Shared print tail 0x4ED9CB-0x4EDA0B: copy-construct the by-value
    // DisplayText argument from sText (0x7FC98F), call 0x4EC1C0, destroy
    // sText / sName / sScope, `ret 8`.  Single call site: every arm falls
    // through to here.
    CtrlAltDelete_DisplayText(sText);
}

// 0x4EDAB0
// void CtrlAltDelete_SetChapter(INT nChapter) — 492 bytes
// (0x4EDAB0-0x4EDC9B), ret 0x4: one DWORD argument. The SETCHAPTER console
// command: the resolver maps the word to id 0x25 and the dispatch arm calls
// here with -1 when no argument was parsed and the parsed value otherwise,
// handing the handler this+0x38. ecx is not read.
//
// Sets the chapter by action: a default-constructed CAIAction (the listing
// inlines 0x403A40, leaving m_dest untouched) is re-aimed at INCREMENTCHAPTER
// (161, the action id CGameAIBase's action switch routes to IncrementChapter)
// with m_specificID as the chapter argument and m_specificID2 forced to 1 —
// the handler drops m_specificID when m_specificID2 is zero. The action is
// delivered to the protagonist: GetShare the sprite with THREAD_ASYNCH and
// no timeout, call virtual slot 0x74 (CGameAIBase::AddAction) when the share
// succeeded, and ReleaseShare — the original re-reads the game global and
// re-runs GetProtagonist for the release id instead of keeping either
// (0x4EDBF7).
void CtrlAltDelete_SetChapter(INT nChapter)
{
    CAIAction cAction;

    cAction.m_actionID = CAIAction::INCREMENTCHAPTER;
    cAction.m_specificID = nChapter;
    cAction.m_specificID2 = 1;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameObject* pObject = NULL;

    if (pGame->GetObjectArray()->GetShare(pGame->GetProtagonist(),
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE)
        == CGameObjectArray::SUCCESS) {
        static_cast<CGameSprite*>(pObject)->AddAction(cAction);

        pGame = g_pBaldurChitin->GetObjectGame();
        pGame->GetObjectArray()->ReleaseShare(pGame->GetProtagonist(),
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x4EDCA0
// void CtrlAltDelete_AddSpellClass(const BYTE& nClass, DWORD dwCount)
// — 692 bytes (0x4EDCA0-0x4EDF53). ecx (the console) is not read: it is
// overwritten at entry and the game comes from the global. Called only by
// CtrlAltDelete_AddSpell (0x4ECC70), which forwards its own ecx with every
// call; neither reads it.
//
// Gives every party member every spell the game has catalogued for one
// spellcasting class, dwCount copies each. The class's grouped list
// m_spellsByClass[GetSpellcasterIndex(nClass)] holds level buckets of
// CSpellListEntry ids; each id is resolved through the game's master m_spells
// res-ref list and handed to AddKnownSpell with its level. For BARD (2) and
// SORCERER (10), whose casters draw from a per-level count instead of a book
// per spell, the sprite's count is topped up too: GetSpellsAtLevel(nClass,
// nLevel)->field_14 += dwCount, then sub_725D30(dwCount, FALSE). The party
// walk is the m_group.m_memberList GetDeny/ReleaseDeny round trip (as
// CAIGroup::GroupAction 0x404D00), retrying on DENIED as well as SHARED; a
// member whose object cannot be denied is skipped without release. The
// guard's `add 0x3884` test at 0x4EDCE5 is a dead null-game artifact; the
// live test is the head node at game+0x388E.
void CtrlAltDelete_AddSpellClass(const BYTE& nClass, DWORD dwCount)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGroupedSpellList* pGroupedList = &pGame->m_spellsByClass[pGame->GetSpellcasterIndex(nClass)];

    if (pGame->m_group.m_memberList.GetHeadPosition() == NULL) {
        return;
    }

    POSITION pos = pGame->m_group.m_memberList.GetHeadPosition();
    while (pos != NULL) {
        LONG nCharacterId = static_cast<LONG>(reinterpret_cast<INT_PTR>(
            pGame->m_group.m_memberList.GetNext(pos)));

        CGameObject* pObject = NULL;
        BYTE nStatus;

        // The original spins while another thread shares or holds the sprite.
        do {
            nStatus = pGame->GetObjectArray()->GetDeny(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (nStatus == CGameObjectArray::SHARED
            || nStatus == CGameObjectArray::DENIED);

        if (nStatus != CGameObjectArray::SUCCESS) {
            continue;
        }

        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);

        // NOTE: The original inlines CSpellList's and CSpellResRefList's
        // checked accesses here (UTIL_ASSERTs at 0x8A7DCC/0x8AA868/0x8AA844,
        // CSpellList.cpp lines 772/724/725 and 652/653); ours reads the
        // members directly.
        for (UINT nLevel = 0; nLevel < pGroupedList->m_nHighestLevel; nLevel++) {
            for (UINT nIndex = 0; nIndex < pGroupedList->m_lists[nLevel].m_nCount;
                 nIndex++) {
                UINT nID = pGroupedList->m_lists[nLevel].m_pList[nIndex].m_nID;

                pSprite->AddKnownSpell(nClass, nLevel, pGame->m_spells.m_pList[nID],
                    dwCount,
                    dwCount,
                    0);

                // BARD and SORCERER cast from a per-level count rather than a
                // book per spell: top it up and let sub_725D30 do the work.
                // The original calls GetSpellsAtLevel three times, once per
                // access (0x4EDEA8/0x4EDEBD/0x4EDEE2).
                if (nClass == 2 || nClass == 10) {
                    UINT nCastCount
                        = pSprite->GetSpellsAtLevel(nClass, nLevel)->field_14 + dwCount;
                    pSprite->GetSpellsAtLevel(nClass, nLevel)->field_14 = nCastCount;
                    pSprite->GetSpellsAtLevel(nClass, nLevel)->sub_725D30(dwCount, FALSE);
                }
            }
        }

        pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x4EDF60 void CtrlAltDelete_JeffKAttacks() — 31 bytes (0x4EDF60-0x4EDF7E).
// ecx is saved in esi and forwarded to 0x4EC390, which never reads it.
// Spawns the "JeffK" creature.
void CtrlAltDelete_JeffKAttacks()
{
    CtrlAltDelete_CreateCreature(CString("JeffK"));
}

// 0x4EDF80 void CtrlAltDelete_JeffKDefends() — 31 bytes (0x4EDF80-0x4EDF9E).
// ecx is saved in esi and forwarded to 0x4EC390, which never reads it.
// Spawns the "JeffK2" creature.
void CtrlAltDelete_JeffKDefends()
{
    CtrlAltDelete_CreateCreature(CString("JeffK2"));
}

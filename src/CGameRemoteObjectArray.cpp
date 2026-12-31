#include "CGameRemoteObjectArray.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CNetwork.h"
#include "CUtil.h"

// NOTE: Inlined.
CGameRemoteObjectControlChange::CGameRemoteObjectControlChange()
{
    oldPlayerID = 0;
    oldObjectID = CGameObjectArray::INVALID_INDEX;
    newPlayerID = 0;
    newObjectID = CGameObjectArray::INVALID_INDEX;
    localControl = FALSE;
    pNext = NULL;
}

// NOTE: Inlined.
CGameRemoteObjectListEntry::CGameRemoteObjectListEntry()
{
    remotePlayerID = 0;
    remoteObjectID = CGameObjectArray::INVALID_INDEX;
    localObjectID = CGameObjectArray::INVALID_INDEX;
    pNext = NULL;
}

// 0x59ACC0
CGameRemoteObjectArray::CGameRemoteObjectArray(SHORT nArraySize)
{
    SHORT nIndex;

    m_pArray = new CGameRemoteObjectListEntry*[nArraySize];

    if (m_pArray == NULL) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
        // __LINE__: 1187
        UTIL_ASSERT(FALSE);
    }

    m_nArraySize = nArraySize;

    for (nIndex = 0; nIndex < nArraySize; nIndex++) {
        m_pArray[nIndex] = NULL;
    }

    m_nControlsChanged = 0;
    m_pControlsChanged = NULL;
    m_pControlsChangedTail = NULL;
    m_nControlsAreaChanged = 0;

    for (nIndex = 0; nIndex < 6; nIndex++) {
        m_psControlsAreaChangedName[nIndex] = "";
        m_pnControlsAreaChangedPlayerNum[nIndex] = 0;
        m_pnControlsAreaChangedFirstObject[nIndex] = -1;
    }
}

// 0x59ADD0
CGameRemoteObjectArray::~CGameRemoteObjectArray()
{
    // NOTE: Uninline.
    Clean();

    if (m_pArray != NULL) {
        delete[] m_pArray;
        m_pArray = NULL;
    }
}

// The exe's four assert lanes in Add (1289/1313/1320/1356 at 0x59AF54,
// 0x59B01F, 0x59B042 and 0x59B0CE) each clean up (add esp,0x10), zero eax
// and jump to the shared epilogue 0x59B1A3: every one of them CONTINUES
// with a FALSE return, it does not trap.  CUtil::UtilAssert is
// __declspec(noreturn) in CUtil.h - the right contract for its terminal
// call sites - and a direct call under that decl makes MSVC end these arms
// in int3 (ours 0x5D564C, seen as UC_ERR_EXCEPTION in the c59aef0 sets) or
// elide the FALSE return into a NULL deref.  Same escape as
// CProjectile.cpp's CompressTimeAssertContinue: noreturn is not part of the
// function type, so a volatile function pointer keeps the call indirect and
// the continuation alive.
static void AddAssertContinue(int nLineNumber, const char* szFileName,
                              const char* pExp, const char* pText)
{
    void (*volatile pfn)(int, const char*, const char*, const char*) =
        &CUtil::UtilAssert;
    pfn(nLineNumber, szFileName, pExp, pText);
}

// 0x59AEF0
BOOL CGameRemoteObjectArray::Add(PLAYER_ID remotePlayerID, LONG remoteObjectID, LONG localObjectID, BOOLEAN bSetInGame)
{
    SHORT arrayIndex = (remoteObjectID >> 16) & SHORT_MAX;
    if (arrayIndex >= m_nArraySize) {
        SHORT nNewArraySize = arrayIndex + 1;
        CGameRemoteObjectListEntry** pNewArray = new CGameRemoteObjectListEntry*[nNewArraySize];

        if (pNewArray == NULL) {
            // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
            // __LINE__: 1289
            AddAssertContinue(__LINE__, __FILE__, "FALSE",
                "CGameRemoteObjectArray::Add: new failed in expanding array.");
            // 0x59AF5C xor eax,eax / 0x59AF5E jmp 0x59B1A3: return FALSE
            return FALSE;
        }

        for (SHORT cnt = 0; cnt < m_nArraySize; cnt++) {
            pNewArray[cnt] = m_pArray[cnt];
        }

        if (m_nArraySize < nNewArraySize) {
            memset(&(pNewArray[m_nArraySize]), 0, sizeof(CGameRemoteObjectListEntry*) * (nNewArraySize - m_nArraySize));
        }

        delete[] m_pArray;
        m_pArray = pNewArray;
        m_nArraySize = nNewArraySize;
    }

    // NOTE: Uninline. The original's inlined duplicate check
    // (0x59AFB5..0x59B029) buckets by remotePlayerID (0x59AFBB-0x59AFBE) and
    // compares CROSSWISE: entry->remotePlayerID against remoteObjectID and
    // entry->remoteObjectID against remotePlayerID (0x59AFD5/0x59AFD9).
    // Find() buckets by its second argument and compares straight, so
    // Find(remoteObjectID, remotePlayerID, ...) is exactly that walk.
    LONG tempObjectID;
    if (Find(remoteObjectID, remotePlayerID, tempObjectID)) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
        // __LINE__: 1313
        if (!(localObjectID == tempObjectID)) {
            // 0x59B00C je 0x59B027 skips the assert when the IDs match;
            // the call is conditional, and either way the shared tail
            // 0x59B027 xor eax,eax / 0x59B029 jmp 0x59B1A3 returns FALSE
            AddAssertContinue(__LINE__, __FILE__,
                "localObjectID == tempObjectID", NULL);
        }

        return FALSE;
    }

    CGameRemoteObjectListEntry* node = new CGameRemoteObjectListEntry();

    if (node == NULL) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
        // __LINE__: 1320
        AddAssertContinue(__LINE__, __FILE__, "FALSE",
            "CGameRemoteObjectArray::Add: new failed.");
        // 0x59B04A xor eax,eax / 0x59B04C jmp 0x59B1A3: return FALSE
        return FALSE;
    }

    node->pNext = NULL;
    node->remotePlayerID = remotePlayerID;
    node->remoteObjectID = remoteObjectID;
    node->localObjectID = localObjectID;

    if (m_pArray[arrayIndex] != NULL) {
        node->pNext = m_pArray[arrayIndex];
        m_pArray[arrayIndex] = node;
    } else {
        // NOTE: The original stores the new node here too (0x59B071); the
        // ported body assigned NULL, so the first entry of every empty
        // bucket was lost.
        m_pArray[arrayIndex] = node;
    }

    if (bSetInGame == TRUE) {
        CGameObject* pObject;

        BYTE rc;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(localObjectID,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc != CGameObjectArray::SUCCESS) {
            // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
            // __LINE__: 1356
            AddAssertContinue(__LINE__, __FILE__, "FALSE", NULL);
            // 0x59B0D3 add esp,0x10 / 0x59B0D6 xor eax,eax / 0x59B0D8
            // jmp 0x59B1A3 epilogue: return FALSE, no ReleaseDeny
            return FALSE;
        }

        pObject->m_remoteObjectID = remoteObjectID;
        pObject->m_remotePlayerID = remotePlayerID;

        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
            pSprite->m_cLastSpriteUpdate.Initialize(TRUE);
            if (pSprite->InControl()) {
                CMessage* message = new CMessageSpriteUpdate(pSprite,
                    localObjectID,
                    localObjectID);
                g_pBaldurChitin->GetMessageHandler()->AddMessage(message, FALSE);
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(localObjectID,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    return TRUE;
}

// 0x59B1C0
BOOL CGameRemoteObjectArray::CleanControlChanges()
{
    CSingleLock controlsLock(&m_critSect, FALSE);
    controlsLock.Lock(INFINITE);

    CGameRemoteObjectControlChange* node = m_pControlsChanged;
    while (node != NULL) {
        CGameRemoteObjectControlChange* next = node->pNext;
        node->pNext = NULL;
        delete node;
        node = next;
    }

    m_nControlsChanged = 0;
    m_pControlsChanged = NULL;
    m_pControlsChangedTail = NULL;
    m_nControlsAreaChanged = 0;

    controlsLock.Unlock();
    return TRUE;
}

// 0x59B260
BOOL CGameRemoteObjectArray::Delete(LONG localObjectID)
{
    for (SHORT arrayIndex = 0; arrayIndex < m_nArraySize; arrayIndex++) {
        CGameRemoteObjectListEntry* entry = m_pArray[arrayIndex];
        if (entry != NULL) {
            CGameRemoteObjectListEntry* prev = NULL;
            BOOLEAN head = TRUE;

            while (entry != NULL) {
                if (entry->localObjectID == localObjectID) {
                    if (head == TRUE) {
                        m_pArray[arrayIndex] = entry->pNext;
                        delete entry;
                        entry = m_pArray[arrayIndex];
                    } else {
                        prev->pNext = entry->pNext;
                        delete entry;
                        entry = prev->pNext;
                    }
                } else {
                    prev = entry;
                    entry = entry->pNext;
                    head = FALSE;
                }
            }
        }
    }
    return TRUE;
}

// 0x59B300
BOOL CGameRemoteObjectArray::Find(DWORD remotePlayerID, LONG remoteObjectID, LONG& localObjectID)
{
    SHORT arrayIndex = (remoteObjectID >> 16) & SHORT_MAX;
    if (arrayIndex >= m_nArraySize) {
        return FALSE;
    }

    CGameRemoteObjectListEntry* entry = m_pArray[arrayIndex];
    while (entry != NULL) {
        if (entry->remotePlayerID == remotePlayerID
            && entry->remoteObjectID == remoteObjectID) {
            localObjectID = entry->localObjectID;
            return TRUE;
        }
        entry = entry->pNext;
    }

    return FALSE;
}

// 0x59B350
BOOL CGameRemoteObjectArray::ChangeControl(DWORD oldRemotePlayerID, LONG oldRemoteObjectID, DWORD newRemotePlayerID, LONG newRemoteObjectID, BOOLEAN bLocalControl)
{
    CSingleLock controlsLock(&m_critSect, FALSE);

    SHORT arrayIndex = (oldRemoteObjectID >> 16) & SHORT_MAX;
    if (arrayIndex >= m_nArraySize) {
        return FALSE;
    }

    CGameRemoteObjectListEntry* entry = m_pArray[arrayIndex];
    while (entry != NULL) {
        if (entry->remotePlayerID == oldRemotePlayerID
            && entry->remoteObjectID == oldRemoteObjectID) {
            BOOL bResult;
            if (bLocalControl == TRUE) {
                bResult = Add(g_pChitin->cNetwork.m_idLocalPlayer,
                    entry->localObjectID,
                    entry->localObjectID,
                    TRUE);
            } else {
                bResult = Add(newRemotePlayerID,
                    newRemoteObjectID,
                    entry->localObjectID,
                    TRUE);
            }
            if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
                controlsLock.Lock(INFINITE);
                CGameRemoteObjectControlChange* change = new CGameRemoteObjectControlChange();
                change->oldPlayerID = oldRemotePlayerID;
                change->oldObjectID = oldRemoteObjectID;
                change->newPlayerID = newRemotePlayerID;
                change->newObjectID = newRemoteObjectID;
                change->localControl = bLocalControl;
                change->pNext = NULL;
                if (m_pControlsChanged != NULL) {
                    m_nControlsChanged++;
                    m_pControlsChangedTail->pNext = change;
                    m_pControlsChangedTail = change;
                } else {
                    m_nControlsChanged = 1;
                    m_pControlsChanged = change;
                    m_pControlsChangedTail = change;
                }
                controlsLock.Unlock();
            }
            return bResult;
        }
        entry = entry->pNext;
    }

    return FALSE;
}

// 0x59B4D0
BOOL CGameRemoteObjectArray::MarshalControlChanges(BYTE** pData, DWORD* dwSize)
{
    SHORT nIndex;
    DWORD cnt;
    CString sResRef;
    BYTE nResRefLength;
    CSingleLock controlsLock(&m_critSect, FALSE);
    controlsLock.Lock(INFINITE);

    if (m_nControlsChanged == 0) {
        controlsLock.Unlock();
        return FALSE;
    }

    *dwSize = sizeof(SHORT);
    for (nIndex = 0; nIndex < m_nControlsAreaChanged; nIndex++) {
        m_psControlsAreaChangedName[nIndex].CopyToString(sResRef);
        *dwSize += sizeof(BYTE)
            + sizeof(DWORD)
            + sizeof(SHORT)
            + sResRef.GetLength();
    }

    *dwSize += sizeof(SHORT)
        + (sizeof(PLAYER_ID)
              + sizeof(LONG)
              + sizeof(PLAYER_ID)
              + sizeof(LONG)
              + sizeof(BOOLEAN))
            * m_nControlsChanged;

    *pData = new BYTE[*dwSize];

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 1743
    UTIL_ASSERT(*pData != NULL);

    cnt = 0;

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_nControlsAreaChanged;
    cnt += sizeof(SHORT);

    for (nIndex = 0; nIndex < m_nControlsAreaChanged; nIndex++) {
        m_psControlsAreaChangedName[nIndex].CopyToString(sResRef);
        nResRefLength = static_cast<BYTE>(sResRef.GetLength());

        *reinterpret_cast<BYTE*>(*pData + cnt) = nResRefLength;
        cnt += sizeof(BYTE);

        memcpy(*pData + cnt, sResRef.GetBuffer(nResRefLength), nResRefLength);
        cnt += nResRefLength;

        *reinterpret_cast<DWORD*>(*pData + cnt) = m_pnControlsAreaChangedPlayerNum[nIndex];
        cnt += sizeof(DWORD);

        *reinterpret_cast<SHORT*>(*pData + cnt) = m_pnControlsAreaChangedFirstObject[nIndex];
        cnt += sizeof(SHORT);
    }

    *reinterpret_cast<SHORT*>(*pData + cnt) = m_nControlsChanged;
    cnt += sizeof(SHORT);

    for (nIndex = 0; nIndex < m_nControlsChanged; nIndex++) {
        if (m_pControlsChanged == NULL) {
            // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
            // __LINE__: 1796
            UTIL_ASSERT_MSG(FALSE, "CGameRemoteObjectArray::MarshalControlChanges(): Not enough control changes in list!\n");
        }

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = m_pControlsChanged->oldPlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_pControlsChanged->oldObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<PLAYER_ID*>(*pData + cnt) = m_pControlsChanged->newPlayerID;
        cnt += sizeof(PLAYER_ID);

        *reinterpret_cast<LONG*>(*pData + cnt) = m_pControlsChanged->newObjectID;
        cnt += sizeof(LONG);

        *reinterpret_cast<BOOLEAN*>(*pData + cnt) = m_pControlsChanged->localControl;
        cnt += sizeof(BOOLEAN);

        CGameRemoteObjectControlChange* entry = m_pControlsChanged;
        m_pControlsChanged = m_pControlsChanged->pNext;
        delete entry;
    }

    m_nControlsAreaChanged = 0;
    m_nControlsChanged = 0;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 1806
    UTIL_ASSERT(m_pControlsChanged == NULL);

    m_pControlsChangedTail = NULL;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 1809
    UTIL_ASSERT(cnt == *dwSize);

    controlsLock.Unlock();
    return TRUE;
}

// 0x59B7A0
BOOL CGameRemoteObjectArray::UnmarshalControlChanges(BYTE* pData, DWORD dwSize)
{
    CString areas[MAX_AREAS_CHANGED];
    DWORD areasPlayerID[MAX_AREAS_CHANGED];
    SHORT areasObjectStart[MAX_AREAS_CHANGED];
    SHORT nIndex;
    DWORD cnt;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 1859
    UTIL_ASSERT(pData != NULL && dwSize != 0);

    // The control-change block is a player message: its payload starts after
    // the 3-byte spec header (0x85E670, read at 0x59B80D).
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;

    SHORT nControlsAreaChanged = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    for (nIndex = 0; nIndex < nControlsAreaChanged; nIndex++) {
        CHAR szAreaString[8];
        memset(szAreaString, 0, sizeof(szAreaString));

        BYTE szAreaStringLength = *reinterpret_cast<BYTE*>(pData + cnt);
        cnt += sizeof(BYTE);

        memcpy(szAreaString, pData + cnt, szAreaStringLength);
        cnt += szAreaStringLength;

        areas[nIndex] = szAreaString;

        areasPlayerID[nIndex] = *reinterpret_cast<DWORD*>(pData + cnt);
        cnt += sizeof(DWORD);

        areasObjectStart[nIndex] = *reinterpret_cast<SHORT*>(pData + cnt);
        cnt += sizeof(SHORT);
    }

    SHORT nControlsChanged = *reinterpret_cast<SHORT*>(pData + cnt);
    cnt += sizeof(SHORT);

    for (nIndex = 0; nIndex < nControlsChanged; nIndex++) {
        PLAYER_ID oldPlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
        cnt += sizeof(PLAYER_ID);

        LONG oldObjectID = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        PLAYER_ID newPlayerID = *reinterpret_cast<PLAYER_ID*>(pData + cnt);
        cnt += sizeof(PLAYER_ID);

        LONG newObjectID = *reinterpret_cast<LONG*>(pData + cnt);
        cnt += sizeof(LONG);

        BOOLEAN bLocalControl = *reinterpret_cast<BOOLEAN*>(pData + cnt);
        cnt += sizeof(BOOLEAN);

        for (SHORT area = 0; area < nControlsAreaChanged; area++) {
            if (oldPlayerID == areasPlayerID[area]) {
                g_pBaldurChitin->GetObjectGame()->LoadArea(areas[area],
                    -1,
                    FALSE,
                    FALSE);

                // NOTE: Why 7?
                for (SHORT otherArea = 0; otherArea < 7; otherArea++) {
                    CGameArea* pArea = g_pBaldurChitin->GetObjectGame()->GetArea(otherArea);
                    if (pArea != NULL && pArea->m_resRef == areas[area]) {
                        SHORT objectID = static_cast<SHORT>(pArea->m_nFirstObject + oldObjectID - areasObjectStart[area]);
                        LONG localObjectID = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->FindObjectId(objectID);

                        CGameObject* pObject;

                        BYTE rc;
                        do {
                            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(localObjectID,
                                CGameObjectArray::THREAD_ASYNCH,
                                &pObject,
                                INFINITE);
                        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                        if (rc == CGameObjectArray::SUCCESS) {
                            oldObjectID = pObject->m_remoteObjectID;
                            oldPlayerID = pObject->m_remotePlayerID;
                            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(localObjectID,
                                CGameObjectArray::THREAD_ASYNCH,
                                INFINITE);
                        }
                    }
                }
            }
        }

        ChangeControl(oldPlayerID,
            oldObjectID,
            newPlayerID,
            newObjectID,
            bLocalControl);
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 1963
    UTIL_ASSERT(dwSize == cnt);

    return TRUE;
}

// 0x59BB40
BOOL CGameRemoteObjectArray::InitiateControl(PLAYER_ID remotePlayerID, LONG remoteObjectID, LONG localObjectID)
{
    Add(remotePlayerID, remoteObjectID, localObjectID, 0);

    if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
        Add(g_pChitin->cNetwork.m_idLocalPlayer, localObjectID, localObjectID, 0);
    }

    return TRUE;
}

// 0x59BB90
BOOL CGameRemoteObjectArray::RemovePlayer(DWORD removedPlayerID)
{
    for (SHORT arrayIndex = 0; arrayIndex < m_nArraySize; arrayIndex++) {
        CGameRemoteObjectListEntry* entry = m_pArray[arrayIndex];
        while (entry != NULL) {
            if (entry->remotePlayerID == removedPlayerID) {
                CGameObject* pObject;

                BYTE rc;
                do {
                    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(entry->localObjectID,
                        CGameObjectArray::THREAD_ASYNCH,
                        &pObject,
                        INFINITE);
                } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                if (rc != CGameObjectArray::SUCCESS) {
                    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
                    // __LINE__: 2101
                    UTIL_ASSERT_MSG(FALSE, "CGameRemoteObjectArray::RemovePlayer:  Deny not allowed on object.\n");
                }

                PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
                LONG remoteObjectID = pObject->m_remoteObjectID;

                if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE
                    && static_cast<CGameSprite*>(pObject)->field_70F2 == 1) {
                    CMessage* message = new CMessage101(FALSE,
                        pObject->GetId(),
                        pObject->GetId(),
                        TRUE);
                    g_pBaldurChitin->GetMessageHandler()->AddMessage(message, FALSE);
                }

                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(entry->localObjectID,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);

                if (remotePlayerID == removedPlayerID) {
                    ChangeControl(remotePlayerID,
                        remoteObjectID,
                        g_pChitin->cNetwork.m_idLocalPlayer,
                        entry->localObjectID,
                        FALSE);
                }
            }
            entry = entry->pNext;
        }
    }

    return TRUE;
}

// 0x59BD00
BOOL CGameRemoteObjectArray::ChangeControlOnLoadArea(CGameArea* pArea)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 2150
    UTIL_ASSERT(pArea != NULL);

    if (!g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    DWORD initialAreaID = pArea->m_nInitialAreaID;
    SHORT lastObjectID = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->m_nNextObjectId;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 2162
    UTIL_ASSERT(m_nControlsAreaChanged < MAX_AREAS_CHANGED);

    m_psControlsAreaChangedName[m_nControlsAreaChanged] = pArea->m_resRef;
    m_pnControlsAreaChangedPlayerNum[m_nControlsAreaChanged] = pArea->m_nInitialAreaID;
    m_pnControlsAreaChangedFirstObject[m_nControlsAreaChanged] = static_cast<SHORT>(pArea->m_nFirstObject);
    m_nControlsAreaChanged++;

    // NOTE: The exe exits this loop with jne against the saved
    // lastObjectID (0x59BF11 cmp cx,[esp+0x1c] / 0x59BF1A jne) -- a
    // while-(!=) walk that would wrap the 16-bit cursor past
    // lastObjectID if firstObject ever started above it.  That corner
    // is unreachable: m_nAreaFirstObject is only ever 0, -1, or
    // clamped DOWN to m_nNextObjectId-1 when objects are created
    // (CGameObjectArray AddObject), so `<` agrees with the exe on
    // every reachable input and keeps ours clear of a signed-SHORT
    // wrap.
    for (SHORT objectID = static_cast<SHORT>(pArea->m_nFirstObject); objectID < lastObjectID; objectID++) {
        LONG localObjectID = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->FindObjectId(objectID);
        if (localObjectID != -1) {
            CGameObject* pObject;

            BYTE rc;
            do {
                rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(localObjectID,
                    CGameObjectArray::THREAD_ASYNCH,
                    &pObject,
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

            if (rc != CGameObjectArray::SUCCESS) {
                return FALSE;
            }

            PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
            LONG remoteObjectID = pObject->m_remoteObjectID;
            BYTE listType = pObject->GetVertListType();
            BYTE objectType = pObject->GetObjectType();

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(localObjectID,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);

            if (remotePlayerID == initialAreaID) {
                if (objectType == CGameObject::TYPE_SPRITE) {
                    do {
                        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(localObjectID,
                            CGameObjectArray::THREAD_ASYNCH,
                            &pObject,
                            INFINITE);
                    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                    if (rc == CGameObjectArray::SUCCESS) {
                        static_cast<CGameSprite*>(pObject)->m_inControlLastTime = TRUE;
                        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(localObjectID,
                            CGameObjectArray::THREAD_ASYNCH,
                            INFINITE);
                    }
                }

                ChangeControl(remotePlayerID,
                    remoteObjectID,
                    g_pChitin->cNetwork.m_idLocalPlayer,
                    localObjectID,
                    listType == CGameObject::LIST_FLIGHT || objectType == CGameObject::TYPE_OBJECT_MARKER);
            }
        }
    }

    return TRUE;
}

// 0x59BF30
BOOL CGameRemoteObjectArray::ChangeControlOnLoadGame()
{
    if (!g_pChitin->cNetwork.GetSessionHosting()) {
        return FALSE;
    }

    for (SHORT arrayIndex = 0; arrayIndex < m_nArraySize; arrayIndex++) {
        CGameRemoteObjectListEntry* entry = m_pArray[arrayIndex];
        while (entry != NULL) {
            if (entry->remotePlayerID == 0) {
                CGameObject* pObject;

                BYTE rc;
                do {
                    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(entry->localObjectID,
                        CGameObjectArray::THREAD_ASYNCH,
                        &pObject,
                        INFINITE);
                } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                if (rc != CGameObjectArray::SUCCESS) {
                    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
                    // __LINE__: 2341
                    UTIL_ASSERT_MSG(FALSE, "CGameRemoteObjectArray::ChangeControlOnLoadGame:  Share not allowed on object.\n");
                }

                PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
                LONG remoteObjectID = pObject->m_remoteObjectID;
                BYTE listType = pObject->GetVertListType();
                BYTE objectType = pObject->GetObjectType();
                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(entry->localObjectID,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);

                // The original gates the whole tail of this arm on the
                // SHARED object's remote player id: edi = [pObject+0x62]
                // (0x59BFBB), tested at 0x59BFF2 -- test edi,edi /
                // jne 0x59C0AF jumps straight to the next entry, skipping
                // both the sprite deny arm and ChangeControl for objects
                // that still carry a remote controller.
                if (remotePlayerID == 0) {
                    if (objectType == CGameObject::TYPE_SPRITE) {
                        do {
                            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(entry->localObjectID,
                                CGameObjectArray::THREAD_ASYNCH,
                                &pObject,
                                INFINITE);
                        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                        if (rc == CGameObjectArray::SUCCESS) {
                            static_cast<CGameSprite*>(pObject)->m_inControlLastTime = TRUE;
                            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(entry->localObjectID,
                                CGameObjectArray::THREAD_ASYNCH,
                                INFINITE);
                        }
                    }

                    ChangeControl(0,
                        remoteObjectID,
                        g_pChitin->cNetwork.m_idLocalPlayer,
                        entry->localObjectID,
                        listType == CGameObject::LIST_FLIGHT);
                }
            }
            entry = entry->pNext;
        }
    }

    // The original bounds this walk on the live character count, not the
    // CINFGAME_MAXCHARACTERS constant: head test cmp ax, word [esi+0x3846]
    // (m_nCharacters) at 0x59C0DF, same re-read on the increment at
    // 0x59C28F.
    for (SHORT nCharacterSlot = 0;
        nCharacterSlot < g_pBaldurChitin->GetObjectGame()->m_nCharacters;
        nCharacterSlot++) {
        LONG nCharacterId = g_pBaldurChitin->GetObjectGame()->GetCharacterSlot(nCharacterSlot);

        CGameObject* pObject;

        BYTE rc;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            PLAYER_ID remotePlayerID = pObject->m_remotePlayerID;
            LONG remoteObjectID = pObject->m_remoteObjectID;
            BYTE objectType = pObject->GetObjectType();
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);

            if (remotePlayerID == g_pChitin->cNetwork.m_idLocalPlayer) {
                INT playerLocation = g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->GetCharacterControlledByPlayer(nCharacterSlot);

                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
                // __LINE__: 2377
                UTIL_ASSERT(playerLocation >= 0);

                PLAYER_ID idPlayer = g_pChitin->cNetwork.GetPlayerID(playerLocation);
                if (objectType == CGameObject::TYPE_SPRITE) {
                    do {
                        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(nCharacterId,
                            CGameObjectArray::THREAD_ASYNCH,
                            &pObject,
                            INFINITE);
                    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                    if (rc == CGameObjectArray::SUCCESS) {
                        static_cast<CGameSprite*>(pObject)->m_inControlLastTime = remotePlayerID == idPlayer;
                        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(nCharacterId,
                            CGameObjectArray::THREAD_ASYNCH,
                            INFINITE);
                    }
                }

                ChangeControl(remotePlayerID,
                    remoteObjectID,
                    idPlayer,
                    remoteObjectID,
                    FALSE);
            }
        } else {
            if (nCharacterId != -1) {
                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
                // __LINE__: 2403
                UTIL_ASSERT_MSG(FALSE, "CGameRemoteObjectArray::ChangeControlOnLoadGame:  Deny not allowed on object.\n");
            }
        }
    }

    return TRUE;
}

// NOTE: Inlined.
void CGameRemoteObjectArray::Clean()
{
    // The original walks buckets HIGH to LOW: it starts at m_nArraySize-1 and
    // steps down (0x59ADF2 dec ax / 0x59AE3C dec in the destructor's inlined
    // copy at 0x59ADD0; 0x59AAD2 / 0x59AB1F sub ebp,4 / 0x59AB22 dec in the
    // copy inlined into CGameObjectArray::Clean 0x59A9D0), freeing each
    // bucket's chain head-first before clearing the head.
    for (SHORT nIndex = m_nArraySize - 1; nIndex >= 0; nIndex--) {
        CGameRemoteObjectListEntry* node = m_pArray[nIndex];
        while (node != NULL) {
            CGameRemoteObjectListEntry* next = node->pNext;
            node->pNext = NULL;
            delete node;
            node = next;
        }

        // NOTE: The original clears the bucket head after freeing its chain
        // (0x59AE30-0x59AE36 in the destructor's inlined copy at 0x59ADD0),
        // so a second Clean cannot free the same nodes again.
        m_pArray[nIndex] = NULL;
    }

    // NOTE: Uninline.
    CleanControlChanges();
}

#include "CGameObjectArray.h"

#include "CBaldurChitin.h"
#include "CGameContainer.h"
#include "CGameObject.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CUtil.h"
#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#endif

// 0x85186C
const BYTE CGameObjectArray::SUCCESS = 0;

// 0x85186D
const BYTE CGameObjectArray::TIMEOUT = 1;

// 0x85186E
const BYTE CGameObjectArray::DELETED = 2;

// 0x85186F
const BYTE CGameObjectArray::BAD_INDEX = 3;

// 0x851870
const BYTE CGameObjectArray::SHARED = 4;

// 0x851871
const BYTE CGameObjectArray::DENIED = 5;

// 0x851872
const BYTE CGameObjectArray::NO_MEMORY = 6;

// 0x851873
const BYTE CGameObjectArray::THREAD_ASYNCH = 0;

// 0x851874
const BYTE CGameObjectArray::THREAD_1 = 1;

// 0x851875
const BYTE CGameObjectArray::THREAD_SEARCH = 2;

// NOTE: Seen in `CScreenCreateChar::OnDoneButtonClick` assertion.
//
// 0x851878
const LONG CGameObjectArray::INVALID_INDEX = -1;

// The ReleaseShare id-mismatch assert must CONTINUE, not trap: the exe's
// cdecl UtilAssert call site cleans up and falls through into the
// unlock-and-return-DELETED fallback (0x599F60 call; 0x599F68-0x599F84
// Unlock, state = -1, dtor Unlock, mov al,2).  CUtil::UtilAssert is
// __declspec(noreturn) in CUtil.h and a direct call under that decl makes
// MSVC drop this continuation entirely (seen as UC_ERR_EXCEPTION in the
// 0x599E70 case), so this TU routes that one call site through a volatile
// function pointer (CProjectile.cpp CompressTimeAssertContinue
// precedent).
static void ReleaseShareAssertContinue(int nLineNumber, const char* szFileName,
    const char* pExp, const char* pText)
{
    void (*volatile pfn)(int, const char*, const char*, const char*) = &CUtil::UtilAssert;
    pfn(nLineNumber, szFileName, pExp, pText);
}

// 0x59A510
CGameObjectArrayEntry::CGameObjectArrayEntry()
{
    memset(m_shareCounts, 0, sizeof(m_shareCounts));
    memset(m_denyCounts, 0, sizeof(m_denyCounts));
    m_objectId = -1;
    m_objectIntPtr = -1;
}

// 0x599870
CGameObjectArray::CGameObjectArray(SHORT arrayStartSize, SHORT arrayGrowSize)
{
    m_nArrayGrowSize = arrayGrowSize;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 151
    UTIL_ASSERT(arrayStartSize >= 0 && arrayGrowSize > 0);

    m_nArraySize = 0;
    m_nMaxArrayIndex = -1;
    m_nNextObjectId = 0;
    m_deletedListHead = -1;

    // NOTE: Uninline.
    m_pArray = new CGameObjectArrayEntry[arrayStartSize];
    if (m_pArray != NULL) {
        m_nArraySize = arrayStartSize;
    }
}

// 0x599960
CGameObjectArray::~CGameObjectArray()
{
    while (m_nMaxArrayIndex >= 0) {
        if (m_pArray[m_nMaxArrayIndex].m_objectId != -1) {
            if (m_pArray[m_nMaxArrayIndex].m_objectPtr != NULL) {
                delete m_pArray[m_nMaxArrayIndex].m_objectPtr;
            }
            m_pArray[m_nMaxArrayIndex].m_objectIntPtr = -1;
            m_pArray[m_nMaxArrayIndex].m_objectId = -1;
            memset(m_pArray[m_nMaxArrayIndex].m_shareCounts, 0, sizeof(m_pArray[m_nMaxArrayIndex].m_shareCounts));
            memset(m_pArray[m_nMaxArrayIndex].m_denyCounts, 0, sizeof(m_pArray[m_nMaxArrayIndex].m_denyCounts));
        }
        m_nMaxArrayIndex--;
    }

    if (m_pArray != NULL) {
        delete[] m_pArray;
        m_pArray = NULL;
    }
}

// 0x599A50
BYTE CGameObjectArray::GetShare(LONG index, BYTE threadNum, CGameObject** ptr, DWORD dwTimeOut)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 225
    UTIL_ASSERT(ptr != NULL && threadNum < CGAMEOBJECTARRAYENTRY_MAXTHREADS);

    // exe 0x599A9F: unconditional `mov dword ptr [edi], 0` before every
    // branch -- the out-ptr is NULLed on all failure paths, not just
    // assigned on success.
    *ptr = NULL;

    if (index == -1) {
        return BAD_INDEX;
    }

    if (threadNum == THREAD_ASYNCH) {
        SHORT arrayIndex = (index >> 16) & 0x7FFF;

        if (m_nMaxArrayIndex < arrayIndex || (index & 0x8000) != 0 || m_nNextObjectId <= static_cast<SHORT>(index)) {
            return BAD_INDEX;
        }

        if (m_pArray[arrayIndex].m_objectId != static_cast<SHORT>(index)) {
            return DELETED;
        }

        *ptr = m_pArray[arrayIndex].m_objectPtr;
        return SUCCESS;
    }

    CSingleLock lock(&m_cs, FALSE);
    SHORT arrayIndex = (index >> 16) & 0x7FFF;

    if (!lock.Lock(dwTimeOut)) {
        return TIMEOUT;
    }

    if (m_nMaxArrayIndex < arrayIndex || (index & 0x8000) != 0 || m_nNextObjectId <= static_cast<SHORT>(index)) {
        lock.Unlock();
        return BAD_INDEX;
    }

    if (m_pArray[arrayIndex].m_objectId != static_cast<SHORT>(index)) {
        lock.Unlock();
        return DELETED;
    }

    for (BYTE otherThreadNum = 0; otherThreadNum < CGAMEOBJECTARRAYENTRY_MAXTHREADS; otherThreadNum++) {
        if (otherThreadNum != threadNum
            && m_pArray[arrayIndex].m_denyCounts[otherThreadNum] != 0) {
            lock.Unlock();
            return DENIED;
        }
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 297
    UTIL_ASSERT(m_pArray[arrayIndex].m_shareCounts[threadNum] < 255);

    m_pArray[arrayIndex].m_shareCounts[threadNum]++;
    *ptr = m_pArray[arrayIndex].m_objectPtr;

    lock.Unlock();
    return SUCCESS;
}

// 0x599C70
BYTE CGameObjectArray::GetDeny(LONG index, BYTE threadNum, CGameObject** ptr, DWORD dwTimeOut)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 398
    UTIL_ASSERT(threadNum == THREAD_ASYNCH);

    // exe 0x599CDC: unconditional `mov dword ptr [esi], 0` before every
    // branch, same out-ptr NULLing as GetShare (0x599A9F).
    *ptr = NULL;

    if (index == -1) {
        return BAD_INDEX;
    }

    CSingleLock lock(&m_cs, FALSE);
    SHORT arrayIndex = (index >> 16) & 0x7FFF;

    if (!lock.Lock(dwTimeOut)) {
        return TIMEOUT;
    }

    if (m_nMaxArrayIndex < arrayIndex || (index & 0x8000) != 0 || m_nNextObjectId <= static_cast<SHORT>(index)) {
        lock.Unlock();
        return BAD_INDEX;
    }

    if (m_pArray[arrayIndex].m_objectId != static_cast<SHORT>(index)) {
        lock.Unlock();
        return DELETED;
    }

    for (BYTE otherThreadNum = 0; otherThreadNum < CGAMEOBJECTARRAYENTRY_MAXTHREADS; otherThreadNum++) {
        if (otherThreadNum != threadNum
            && m_pArray[arrayIndex].m_shareCounts[otherThreadNum] != 0) {
            lock.Unlock();
            SleepEx(1, FALSE);

            // FIXME: Redundant. There is also a implicit Unlock call in
            // destructor, so this branch calls `Unlock` three times.
            lock.Unlock();

            return SHARED;
        }
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 483
    UTIL_ASSERT(m_pArray[arrayIndex].m_denyCounts[threadNum] < 255);

    m_pArray[arrayIndex].m_denyCounts[threadNum]++;
    *ptr = m_pArray[arrayIndex].m_objectPtr;

    lock.Unlock();
    return SUCCESS;
}

// 0x599E70
BYTE CGameObjectArray::ReleaseShare(LONG index, BYTE threadNum, DWORD dwTimeOut)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 514
    UTIL_ASSERT(threadNum < CGAMEOBJECTARRAYENTRY_MAXTHREADS);

    if (index == -1) {
        return BAD_INDEX;
    }

    if (threadNum == THREAD_ASYNCH) {
        return SUCCESS;
    }

    CSingleLock lock(&m_cs, FALSE);
    SHORT arrayIndex = (index >> 16) & 0x7FFF;

    if (!lock.Lock(dwTimeOut)) {
        return TIMEOUT;
    }

    if (m_nMaxArrayIndex < arrayIndex || (index & 0x8000) != 0 || m_nNextObjectId <= static_cast<SHORT>(index)) {
        lock.Unlock();
        return BAD_INDEX;
    }

    if (m_pArray[arrayIndex].m_objectId != -1 && m_pArray[arrayIndex].m_objectId != static_cast<SHORT>(index)) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
        // __LINE__: 559
        ReleaseShareAssertContinue(__LINE__, __FILE__, "FALSE", NULL);

        // exe 0x599F68-0x599F84: after the failed assert the original
        // unlocks and returns DELETED instead of falling through to the
        // shareCounts decrement (which returned SUCCESS for a slot this
        // thread never shared).
        lock.Unlock();
        return DELETED;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 566
    //
    // The exe's UtilAssert call site at 0x599FA3 also CONTINUES past the
    // assert (0x599FAB-0x599FB8 decrement, unlock, SUCCESS), so this arm
    // goes through the same volatile-ptr helper; a direct UTIL_ASSERT
    // would let MSVC elide the whole decrement tail.
    if (!(m_pArray[arrayIndex].m_shareCounts[threadNum] > 0)) {
        ReleaseShareAssertContinue(__LINE__, __FILE__,
            "m_pArray[arrayIndex].m_shareCounts[threadNum] > 0", NULL);
    }

    m_pArray[arrayIndex].m_shareCounts[threadNum]--;

    lock.Unlock();

    return SUCCESS;
}

// 0x59A010
BYTE CGameObjectArray::ReleaseDeny(LONG index, BYTE threadNum, DWORD dwTimeOut)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 647
    UTIL_ASSERT(threadNum == THREAD_ASYNCH);

    if (index == -1) {
        return BAD_INDEX;
    }

    // DEVIATION: The original takes no lock here, so an Add on another thread
    // can move the array or reuse the slot in the middle of this.
    CSingleLock lock(&m_cs, FALSE);
    if (!lock.Lock(dwTimeOut)) {
        return TIMEOUT;
    }

    SHORT arrayIndex = (index >> 16) & 0x7FFF;

    if (m_nMaxArrayIndex < arrayIndex || (index & 0x8000) != 0 || m_nNextObjectId <= static_cast<SHORT>(index)) {
        return BAD_INDEX;
    }

    if (m_pArray[arrayIndex].m_objectId != -1 && m_pArray[arrayIndex].m_objectId != static_cast<SHORT>(index)) {
        return DELETED;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 691
    if (!(m_pArray[arrayIndex].m_denyCounts[threadNum] > 0)) {
        // The original's UtilAssert returns and execution falls through
        // into the decrement below (0x59A0C4 call; 0x59A0CC-0x59A0DC
        // byte dec, 0 wraps to 0xFF), so keep that tail reachable --
        // same trampoline as ReleaseShare (see CUtil.h).
        ReleaseShareAssertContinue(__LINE__, __FILE__,
            "m_pArray[arrayIndex].m_denyCounts[threadNum] > 0", NULL);
    }

    m_pArray[arrayIndex].m_denyCounts[threadNum]--;

    return SUCCESS;
}

// 0x59A0F0
BYTE CGameObjectArray::Add(LONG* index, CGameObject* ptr, DWORD dwTimeOut)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 559
    UTIL_ASSERT(index != NULL && ptr != NULL);

    CSingleLock lock(&m_cs, FALSE);
    if (!lock.Lock(dwTimeOut)) {
        return TIMEOUT;
    }

    if (m_nNextObjectId == 0x7FFF) {
        lock.Unlock();
        return NO_MEMORY;
    }

    SHORT arrayIndex = m_deletedListHead;
    if (arrayIndex == -1) {
        if (m_nMaxArrayIndex + 1 >= m_nArraySize) {
            if (m_nArraySize + m_nArrayGrowSize >= 0x7FFF) {
                lock.Unlock();
                return NO_MEMORY;
            }

            CGameObjectArrayEntry* pNewArray = new CGameObjectArrayEntry[m_nArraySize + m_nArrayGrowSize];
            if (pNewArray == NULL) {
                lock.Unlock();
                return NO_MEMORY;
            }

            for (SHORT n = 0; n <= m_nMaxArrayIndex; n++) {
                // NOTE: Original code is slightly different, it copies every
                // property one by one. I'm not sure if such `memcpy` is allowed
                // in both old and new C++.
                memcpy(&(pNewArray[n]), &(m_pArray[n]), sizeof(CGameObjectArrayEntry));
            }

            delete[] m_pArray;

            m_nArraySize += m_nArrayGrowSize;
            m_pArray = pNewArray;

            m_nMaxArrayIndex++;
            arrayIndex = m_nMaxArrayIndex;
        } else {
            m_nMaxArrayIndex++;
            arrayIndex = m_nMaxArrayIndex;
        }
    } else {
        // NOTE: See `CGameObjectArray::Delete`.
        m_deletedListHead = m_pArray[arrayIndex].m_nextDeletedArrayIndex;
    }

    *index = m_nNextObjectId | (arrayIndex << 16);

    // DEVIATION: The original keeps the counts of the slot's last object. One
    // that deletes itself in its AI update still has its deny then, and when
    // another thread takes the slot before the AI update releases it,
    // ReleaseDeny finds a different id and leaves the count: the new object
    // stays denied for good and the drawing waits for it forever.
    memset(m_pArray[arrayIndex].m_shareCounts, 0, sizeof(m_pArray[arrayIndex].m_shareCounts));
    memset(m_pArray[arrayIndex].m_denyCounts, 0, sizeof(m_pArray[arrayIndex].m_denyCounts));

    m_pArray[arrayIndex].m_objectId = m_nNextObjectId++;
    m_pArray[arrayIndex].m_objectPtr = ptr;

    CAIObjectType type(ptr->GetAIType());
    type.m_nInstance = *index;
    ptr->SetAIType(type, 0);

    if (g_pChitin->cNetwork.GetSessionOpen() == TRUE) {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        if (pGame->m_bInLoadArea == TRUE) {
            pGame->GetRemoteObjectArray()->Add(pGame->m_nUniqueAreaID,
                *index,
                *index,
                FALSE);

            if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
                pGame->GetRemoteObjectArray()->Add(g_pChitin->cNetwork.m_idLocalPlayer,
                    *index,
                    *index,
                    FALSE);
            }

            ptr->m_remotePlayerID = pGame->m_nUniqueAreaID;
            ptr->m_remoteObjectID = *index;

            // NOTE: Unsigned compare.
            if (pGame->m_nAreaFirstObject > static_cast<DWORD>(m_nNextObjectId - 1)) {
                pGame->m_nAreaFirstObject = m_nNextObjectId - 1;
            }
        } else if (pGame->m_bInLoadGame == TRUE) {
            pGame->GetRemoteObjectArray()->Add(0,
                *index,
                *index,
                FALSE);

            if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
                pGame->GetRemoteObjectArray()->Add(g_pChitin->cNetwork.m_idLocalPlayer,
                    *index,
                    *index,
                    FALSE);
            }

            ptr->m_remotePlayerID = 0;
            ptr->m_remoteObjectID = *index;
        } else {
            if (!g_pBaldurChitin->GetBaldurMessage()->m_bInOnObjectAdd) {
                pGame->GetRemoteObjectArray()->Add(g_pChitin->cNetwork.m_idLocalPlayer,
                    *index,
                    *index,
                    FALSE);

                if (g_pChitin->cNetwork.GetSessionHosting() == TRUE) {
                    pGame->GetRemoteObjectArray()->Add(g_pChitin->cNetwork.m_idLocalPlayer,
                        *index,
                        *index,
                        FALSE);
                }

                ptr->m_remotePlayerID = 0;
                ptr->m_remoteObjectID = *index;

                if (ptr->GetObjectType() == CGameObject::TYPE_CONTAINER) {
                    BYTE* pObjectData;
                    DWORD dwObjectDataSize;
                    static_cast<CGameContainer*>(ptr)->MarshalMessage(&pObjectData, &dwObjectDataSize);
                    g_pBaldurChitin->GetBaldurMessage()->ObjectAdd(*index,
                        ptr->GetObjectType(),
                        pObjectData,
                        dwObjectDataSize);
                }
            }
        }
    }

    lock.Unlock();

#ifdef IWD2R_IWD2EE
    IWD2EE_SEAM(0x59A4FE, "IEex_Creature_Patch.lua:19", ::iwd2ee::OnGameObjectAdded(*index));
#endif
    return SUCCESS;
}

// 0x59A530
BYTE CGameObjectArray::Delete(LONG index, BYTE threadNum, CGameObject** ptr, DWORD dwTimeOut)
{
#ifdef IWD2R_IWD2EE
    IWD2EE_SEAM(0x59A530, "IEex_Creature_Patch.lua:57", ::iwd2ee::OnGameObjectBeingDeleted(index));
#endif
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 881
    UTIL_ASSERT(threadNum == THREAD_ASYNCH);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 883
    UTIL_ASSERT(threadNum < CGAMEOBJECTARRAYENTRY_MAXTHREADS);

    if (index == -1) {
        return BAD_INDEX;
    }

    CSingleLock lock(&m_cs, FALSE);

    if (ptr != NULL) {
        *ptr = NULL;
    }

    SHORT arrayIndex = (index >> 16) & 0x7FFF;

    if (!lock.Lock(dwTimeOut)) {
        return TIMEOUT;
    }

    if (m_nMaxArrayIndex < arrayIndex || (index & 0x8000) != 0 || m_nNextObjectId <= static_cast<SHORT>(index)) {
        lock.Unlock();
        return BAD_INDEX;
    }

    if (m_pArray[arrayIndex].m_objectId != static_cast<SHORT>(index)) {
        lock.Unlock();
        return DELETED;
    }

    for (BYTE otherThreadNum = 0; otherThreadNum < CGAMEOBJECTARRAYENTRY_MAXTHREADS; otherThreadNum++) {
        if (otherThreadNum != threadNum
            && m_pArray[arrayIndex].m_shareCounts[otherThreadNum] != 0) {
            lock.Unlock();
            SleepEx(1, FALSE);
            return SHARED;
        }
    }

    // The original tells the other players before it drops the entry, when a
    // session is open and we are not already inside OnObjectDelete
    // (0x59A669-0x59A68E; the byte at 0x4889 is
    // CBaldurMessage::m_bInOnObjectDelete).
    if (g_pChitin->cNetwork.GetSessionOpen() == TRUE
        && g_pBaldurChitin->GetBaldurMessage()->m_bInOnObjectDelete != TRUE) {
        g_pBaldurChitin->GetBaldurMessage()->SendObjectDelete(index);
    }

    if (ptr != NULL) {
        *ptr = m_pArray[arrayIndex].m_objectPtr;
    }

    // NOTE: The entry's share and deny counts are left as they are, as in
    // the original. Its pointer slot takes the deleted list's old head,
    // sign-extended (the original writes a dword there).
    m_pArray[arrayIndex].m_objectId = -1;
    m_pArray[arrayIndex].m_objectPtr = reinterpret_cast<CGameObject*>(static_cast<INT_PTR>(m_deletedListHead));
    m_deletedListHead = arrayIndex;

    g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Delete(index);

    lock.Unlock();

    return SUCCESS;
}

// 0x59A740
BYTE CGameObjectArray::ChangeEntry(LONG index, BYTE threadNum, CGameObject* ptr, DWORD dwTimeOut)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 979
    UTIL_ASSERT(threadNum == THREAD_ASYNCH);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
    // __LINE__: 982
    UTIL_ASSERT(ptr != NULL);

    if (index == -1) {
        return BAD_INDEX;
    }

    CSingleLock lock(&m_cs, FALSE);

    SHORT arrayIndex = (index >> 16) & 0x7FFF;

    if (!lock.Lock(dwTimeOut)) {
        return TIMEOUT;
    }

    if (m_nMaxArrayIndex < arrayIndex || (index & 0x8000) != 0 || m_nNextObjectId <= static_cast<SHORT>(index)) {
        lock.Unlock();
        return BAD_INDEX;
    }

    if (m_pArray[arrayIndex].m_objectId != static_cast<SHORT>(index)) {
        lock.Unlock();
        return DELETED;
    }

    for (BYTE otherThreadNum = 0; otherThreadNum < CGAMEOBJECTARRAYENTRY_MAXTHREADS; otherThreadNum++) {
        if (m_pArray[arrayIndex].m_denyCounts[otherThreadNum] != 0) {
            if (otherThreadNum == THREAD_ASYNCH) {
                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
                // __LINE__: 1012
                UTIL_ASSERT(FALSE);
            }

            lock.Unlock();
            SleepEx(1, FALSE);
            return DENIED;
        }

        if (m_pArray[arrayIndex].m_shareCounts[otherThreadNum] != 0) {
            if (otherThreadNum == THREAD_ASYNCH) {
                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
                // __LINE__: 1024
                UTIL_ASSERT(FALSE);
            }

            lock.Unlock();
            SleepEx(1, FALSE);
            return SHARED;
        }
    }

    delete m_pArray[arrayIndex].m_objectPtr;
    m_pArray[arrayIndex].m_objectPtr = ptr;

    CAIObjectType type(ptr->GetAIType());
    type.SetInstance(index);
    ptr->SetAIType(type, 0);

    // NOTE: No explicit unlock.

    return SUCCESS;
}

// 0x59A9D0
void CGameObjectArray::Clean()
{
#ifdef IWD2R_IWD2EE
    IWD2EE_SEAM(0x59A9D0, "IEex_Creature_Patch.lua:92", ::iwd2ee::OnGameObjectsBeingCleaned());
#endif
    CSingleLock lock(&m_cs, FALSE);

    if (!lock.Lock(INFINITE)) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
        // __LINE__: 1071
        UTIL_ASSERT(FALSE);
    }

    int nWaits = 0;
    while (m_nMaxArrayIndex >= 0) {
        // DEVIATION: the exe deletes the object even while the path search
        // still reads it, or the search map of its area. The search lets go
        // of it soon, without needing anything the caller holds. The wait has a
        // limit, so a share that is never given back cannot hang the game.
        if (m_pArray[m_nMaxArrayIndex].m_shareCounts[THREAD_SEARCH] != 0 && nWaits < 5000) {
            nWaits++;
            lock.Unlock();
            SleepEx(1, FALSE);
            lock.Lock(INFINITE);
            continue;
        }

        if (m_pArray[m_nMaxArrayIndex].m_objectId != -1) {
            if (m_pArray[m_nMaxArrayIndex].m_objectPtr != NULL) {
                delete m_pArray[m_nMaxArrayIndex].m_objectPtr;
            }
        }

        m_pArray[m_nMaxArrayIndex].m_objectPtr = (CGameObject*)-1;
        m_pArray[m_nMaxArrayIndex].m_objectId = -1;
        memset(m_pArray[m_nMaxArrayIndex].m_shareCounts, 0, sizeof(m_pArray[m_nMaxArrayIndex].m_shareCounts));
        memset(m_pArray[m_nMaxArrayIndex].m_denyCounts, 0, sizeof(m_pArray[m_nMaxArrayIndex].m_denyCounts));

        m_nMaxArrayIndex--;
    }

    m_deletedListHead = -1;
    m_nNextObjectId = 0;

    // NOTE: Uninline.
    g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Clean();
}

// 0x59ABD0
LONG CGameObjectArray::FindObjectId(SHORT id)
{
    CSingleLock lock(&m_cs, FALSE);

    if (!lock.Lock(INFINITE)) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfGame.cpp
        // __LINE__: 1130
        UTIL_ASSERT(FALSE);
    }

    SHORT arrayIndex = m_nMaxArrayIndex;
    while (arrayIndex >= 0) {
        if (m_pArray[arrayIndex].m_objectId == id) {
            lock.Unlock();
            return (arrayIndex << 16) | id;
        }
        arrayIndex--;
    }

    lock.Unlock();
    return -1;
}

// 0x5C9300
BOOLEAN CGameObjectArray::AnySpriteIsDiseased()
{
    CSingleLock lock(&m_cs, FALSE);

    lock.Lock(INFINITE);

    // NOTE: The original stops before m_nMaxArrayIndex, so the object in the
    // last used slot is not tested (0x5C933A, 0x5C9379). Kept as it is.
    for (SHORT arrayIndex = 0; arrayIndex < m_nMaxArrayIndex; arrayIndex++) {
        CGameObjectArrayEntry& entry = m_pArray[arrayIndex];

        if (entry.m_objectId == -1 || entry.m_objectIntPtr == -1) {
            continue;
        }

        CGameObject* pObject = entry.m_objectPtr;

        if (pObject->GetObjectType() != CGameObject::TYPE_SPRITE) {
            continue;
        }

        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);

        // 0x5C9361 reads the m_spellStates dword at +0xA10 (states 32 to 63)
        // and tests its bits 14 and 15: SPLSTATE_MOLD_TOUCH and
        // SPLSTATE_SHROUD_OF_FLAME.
        if (pSprite->m_derivedStats.m_spellStates.test(SPLSTATE_MOLD_TOUCH)
            || pSprite->m_derivedStats.m_spellStates.test(SPLSTATE_SHROUD_OF_FLAME)) {
            lock.Unlock();
            return FALSE;
        }
    }

    lock.Unlock();

    return TRUE;
}

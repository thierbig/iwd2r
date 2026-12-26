// The engine's part of a freeze report (platform/hang_watch.h): every object
// in the game's object array that some thread holds a share or a deny on.
// A render pass spinning on DENIED, or an AI update waiting on a lock, shows
// up here as the object it is stuck on and whose counts never came back
// down. Read only, without the array's lock: the stuck thread may hold it.
// Ours-only diagnostics, registered at start-up; no exe counterpart.

#include "mfc.h"

#include "CBaldurChitin.h"
#include "CGameContainer.h"
#include "CGameObject.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "platform/hang_watch.h"

#include <cstdio>

namespace {

const char* TypeName(BYTE type)
{
    if (type == CGameObject::TYPE_SPRITE)
        return "sprite";
    if (type == CGameObject::TYPE_CONTAINER)
        return "container";
    if (type == CGameObject::TYPE_DOOR)
        return "door";
    if (type == CGameObject::TYPE_TRIGGER)
        return "trigger";
    if (type == CGameObject::TYPE_AIBASE)
        return "aibase";
    return "other";
}

void WriteLockedObjects(std::FILE* out)
{
    CBaldurChitin* chitin = g_pBaldurChitin;
    if (chitin == nullptr || chitin->GetObjectGame() == nullptr) {
        std::fprintf(out, "objects: no game yet\n");
        return;
    }
    std::fprintf(out, "AI thread inside AsynchronousUpdate: %d\n",
        static_cast<int>(*static_cast<volatile BOOL*>(&chitin->m_bInAsynchronousUpdate)));

    CGameObjectArray* array = chitin->GetObjectGame()->GetObjectArray();
    const CGameObjectArrayEntry* entries = array->m_pArray;
    if (entries == nullptr) {
        std::fprintf(out, "objects: no array\n");
        return;
    }
    // Counts are per thread: [0] async (AI), [1] render/sync, [2] network.
    std::fprintf(out, "objects with a share or deny held (slot id: share[async,sync,net] deny[...] type name):\n");
    int held = 0;
    for (SHORT slot = 0; slot <= array->m_nMaxArrayIndex; slot++) {
        const CGameObjectArrayEntry& e = entries[slot];
        bool any = false;
        for (int t = 0; t < CGAMEOBJECTARRAYENTRY_MAXTHREADS; t++)
            any = any || e.m_shareCounts[t] != 0 || e.m_denyCounts[t] != 0;
        if (!any)
            continue;
        held++;
        const LONG index = (static_cast<LONG>(slot) << 16) | static_cast<USHORT>(e.m_objectId);
        std::fprintf(out, "  0x%08lX: share[%u,%u,%u] deny[%u,%u,%u]", static_cast<unsigned long>(index),
            e.m_shareCounts[0], e.m_shareCounts[1], e.m_shareCounts[2],
            e.m_denyCounts[0], e.m_denyCounts[1], e.m_denyCounts[2]);
        CGameObject* object = e.m_objectPtr;
        if (object == nullptr) {
            std::fprintf(out, " (no object)\n");
            continue;
        }
        const BYTE type = object->GetObjectType();
        std::fprintf(out, " %s", TypeName(type));
        if (type == CGameObject::TYPE_SPRITE) {
            CGameSprite* sprite = static_cast<CGameSprite*>(object);
            const CString resRef = sprite->m_resRef.GetResRefStr();
            std::fprintf(out, " \"%s\" (%s)", static_cast<LPCTSTR>(sprite->m_sName), static_cast<LPCTSTR>(resRef));
        } else if (type == CGameObject::TYPE_CONTAINER) {
            CGameContainer* container = static_cast<CGameContainer*>(object);
            std::fprintf(out, " \"%.32s\"", container->m_scriptName);
        }
        std::fprintf(out, " at %ld,%ld\n", static_cast<long>(object->m_pos.x), static_cast<long>(object->m_pos.y));
    }
    if (held == 0)
        std::fprintf(out, "  none\n");
}

// Whether the AI thread may stay in one update: while something loads or saves
// (the progress bar), while the main thread keeps the updates off (a switch to
// another window), and in a multiplayer game, where it waits for the others.
bool AiThreadBusy()
{
    CBaldurChitin* chitin = g_pBaldurChitin;
    if (chitin == nullptr || chitin->GetObjectGame() == nullptr)
        return true;
    return chitin->cProgressBar.m_bProgressBarActivated
        || chitin->cDimm.m_bCDSwitchActivated
        || chitin->m_bReInitializing
        || (chitin->cNetwork.GetSessionOpen() && chitin->cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL);
}

struct Registrar {
    Registrar()
    {
        platform::hang_watch::SetReportHook(&WriteLockedObjects);
        platform::hang_watch::SetAiBusyHook(&AiThreadBusy);
    }
};

const Registrar g_registrar;

}

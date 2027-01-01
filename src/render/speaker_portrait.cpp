#define NOMINMAX
#include "render/speaker_portrait.h"

#include <algorithm>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

#include "CBaldurChitin.h"
#include "CGameSprite.h"
#include "CScreenWorld.h"
#include "CUIControlBase.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidBitmap.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "platform/classic_look.h"
#include "platform/ddraw_shim.h"
#include "platform/portraits.h"

namespace render::speaker_portrait {

namespace {

    // The party member's own portrait on the panel (control 11, 42x42); the
    // speaker's stands on the carved column below it.
    const DWORD CONTROL_OWN = 11;
    const int COLUMN_LEFT = -26;
    const int COLUMN_TOP = 58;
    const int COLUMN_WIDTH = 95;
    const int COLUMN_HEIGHT = 151;
    const int EDGE = 2; // a dark line, then a golden one
    const DWORD DARK = 0x14120E;
    const DWORD GOLD = 0xA89A68;
    // No picture is that large by intent.
    const int LARGEST = platform::portraits::kLargestSpeaker;

    struct Picture {
        std::string name;
        std::shared_ptr<const std::vector<uint32_t>> pixels; // NULL for no such file
        platform::portraits::Size size = {};
    };

    std::mutex g_mutex; // the speaker changes on the AI thread
    std::string g_sNames[2]; // the speaker's large portrait, then the small one
    platform::portraits::Speaker g_speaker;
    Picture g_picture; // the main thread's

    bool InWorld() { return g_pBaldurChitin != NULL && g_pChitin->pActiveEngine == g_pBaldurChitin->m_pEngineWorld; }

    // The picture of a bitmap of the game or of a mod, of any size.
    Picture Load(const std::string& name)
    {
        Picture picture;
        picture.name = name;
        CVidBitmap bitmap;
        bitmap.SetResRef(CResRef(name.c_str()), TRUE, FALSE);
        bitmap.m_bDoubleSize = FALSE;
        CResBitmap* const pRes = bitmap.pRes;
        if (pRes == NULL || pRes->Demand() == NULL) {
            return picture;
        }

        const int nBits = pRes->GetBitDepth();
        CSize size;
        pRes->GetImageDimensions(size, FALSE);
        if ((nBits == 8 || nBits == 24) && size.cx > 0 && size.cy > 0 && size.cx <= LARGEST && size.cy <= LARGEST) {
            auto pixels = std::make_shared<std::vector<uint32_t>>();
            pixels->reserve(static_cast<size_t>(size.cx) * static_cast<size_t>(size.cy));
            for (int y = 0; y < size.cy; y++) {
                for (int x = 0; x < size.cx; x++) {
                    RGBQUAD color = {};
                    pRes->GetPixelColor(x, y, color, FALSE);
                    pixels->push_back(static_cast<uint32_t>(color.rgbRed) << 16 | static_cast<uint32_t>(color.rgbGreen) << 8 | color.rgbBlue);
                }
            }
            picture.pixels = pixels;
            picture.size = { static_cast<int>(size.cx), static_cast<int>(size.cy) };
        }
        pRes->Release();
        return picture;
    }

    // The speaker's large portrait, or the small one where only that exists: a
    // mod's choice comes before the HD pack's picture of that creature.
    const Picture& Current()
    {
        std::string names[2];
        std::string file;
        {
            const std::lock_guard<std::mutex> lock(g_mutex);
            names[0] = g_sNames[0];
            names[1] = g_sNames[1];
            // Not in the original's look: the pack's picture isn't the original's.
            if (!platform::classic_look::Drawn()) {
                file = platform::portraits::SpeakerFile(g_speaker);
            }
        }
        const std::string wanted = names[0] + "/" + names[1] + "/" + file;
        if (g_picture.name != wanted) {
            g_picture = Picture();
            for (const std::string& name : names) {
                // The game's creatures name "None", and it has a white NONE.BMP.
                if (name == "NONE") {
                    continue;
                }
                if (!name.empty() && g_picture.pixels == NULL) {
                    g_picture = Load(name);
                }
            }
            if (g_picture.pixels == NULL && !file.empty()) {
                std::vector<uint32_t> pixels;
                if (platform::portraits::ReadAnyBmp(file, LARGEST, &g_picture.size, &pixels)) {
                    g_picture.pixels = std::make_shared<const std::vector<uint32_t>>(std::move(pixels));
                }
            }
            g_picture.name = wanted;
        }
        return g_picture;
    }

}

void Show(CGameSprite* pSpeaker)
{
    std::string names[2];
    platform::portraits::Speaker speaker;
    if (pSpeaker != NULL) {
        names[0] = CResRef(pSpeaker->GetBaseStats()->m_portraitLarge).GetResRefStr();
        names[1] = CResRef(pSpeaker->GetBaseStats()->m_portraitSmall).GetResRefStr();
        speaker.name = pSpeaker->GetBaseStats()->m_name;
        speaker.dialog = pSpeaker->m_dialog.GetResRefStr();
        speaker.animation = static_cast<WORD>(pSpeaker->GetBaseStats()->m_animationType);
        const char* const pName = pSpeaker->m_scriptName;
        speaker.itself.assign(pName, std::find(pName, pName + SCRIPTNAME_SIZE, '\0'));
    }

    {
        const std::lock_guard<std::mutex> lock(g_mutex);
        if (g_sNames[0] == names[0] && g_sNames[1] == names[1] && g_speaker.name == speaker.name && g_speaker.dialog == speaker.dialog
            && g_speaker.animation == speaker.animation && g_speaker.itself == speaker.itself) {
            return;
        }
        g_sNames[0] = names[0];
        g_sNames[1] = names[1];
        g_speaker = speaker;
    }

    CScreenWorld* const pWorld = g_pBaldurChitin->m_pEngineWorld;
    CUIPanel* const pPanel = pWorld->GetManager()->GetPanel(pWorld->GetPanel_21_7());
    if (pPanel != NULL) {
        pPanel->InvalidateRect(NULL);
    }
}

void Draw(CUIPanel* pPanel, const RECT& rDirty)
{
    if (!InWorld() || g_pChitin->cVideo.m_nBpp != 32) {
        return;
    }

    CScreenWorld* const pWorld = g_pBaldurChitin->m_pEngineWorld;
    if (pPanel->m_pManager != pWorld->GetManager() || pPanel->m_nID != pWorld->GetPanel_21_7()) {
        return;
    }

    CUIControlBase* const pOwn = pPanel->GetControl(CONTROL_OWN);
    const Picture& picture = Current();
    if (pOwn == NULL || picture.pixels == NULL) {
        return;
    }

    // As large as the column takes, and no more than twice its own size.
    const int nScale = pPanel->m_pManager->m_bDoubleSize ? 2 : 1;
    const int nRoomX = (COLUMN_WIDTH - 2 * EDGE) * nScale;
    const int nRoomY = (COLUMN_HEIGHT - 2 * EDGE) * nScale;
    const double fit = std::min({ static_cast<double>(nRoomX) / picture.size.width, static_cast<double>(nRoomY) / picture.size.height, 2.0 * nScale });
    const int nWidth = std::max(static_cast<int>(picture.size.width * fit + 0.5), 1);
    const int nHeight = std::max(static_cast<int>(picture.size.height * fit + 0.5), 1);
    const int nLeft = pPanel->m_ptOrigin.x + pOwn->m_ptOrigin.x + (COLUMN_LEFT + EDGE) * nScale + (nRoomX - nWidth) / 2;
    const int nTop = pPanel->m_ptOrigin.y + pOwn->m_ptOrigin.y + (COLUMN_TOP + EDGE) * nScale + (nRoomY - nHeight) / 2;
    const RECT rImage = { nLeft, nTop, nLeft + nWidth, nTop + nHeight };

    IDirectDrawSurface* const pBack = pWorld->pVidMode->pSurfaces[CVIDINF_SURFACE_BACK];
    DDSURFACEDESC ddsd = {};
    ddsd.dwSize = sizeof(ddsd);
    if (pBack == NULL || pBack->Lock(NULL, &ddsd, DDLOCK_WAIT, NULL) != DD_OK) {
        return;
    }

    const int nFrameW = static_cast<int>(ddsd.dwWidth);
    const int nFrameH = static_cast<int>(ddsd.dwHeight);
    const int nEdge = EDGE * nScale;
    CRect rDrawn;
    rDrawn.IntersectRect(CRect(rImage.left - nEdge, rImage.top - nEdge, rImage.right + nEdge, rImage.bottom + nEdge), CRect(rDirty));
    rDrawn.IntersectRect(rDrawn, CRect(0, 0, nFrameW, nFrameH));
    for (LONG y = rDrawn.top; y < rDrawn.bottom; y++) {
        DWORD* const pRow = reinterpret_cast<DWORD*>(static_cast<BYTE*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(y) * ddsd.lPitch);
        for (LONG x = rDrawn.left; x < rDrawn.right; x++) {
            const LONG nOut = std::max({ rImage.left - x, x - rImage.right + 1, rImage.top - y, y - rImage.bottom + 1 });
            if (nOut <= 0) {
                pRow[x] = platform::portraits::Scaled(*picture.pixels, picture.size, { nWidth, nHeight }, x - rImage.left, y - rImage.top, 1.0, 1.0);
            } else {
                pRow[x] = nOut > nScale ? DARK : GOLD;
            }
        }
    }
    if (!rDrawn.IsRectEmpty()) {
        platform::portraits::PutPicture(picture.pixels, picture.size, rImage, rDrawn, static_cast<const uint32_t*>(ddsd.lpSurface), nFrameW,
            nFrameH, static_cast<int>(ddsd.lPitch / 4), &InWorld);
    }
    pBack->Unlock(ddsd.lpSurface);
}

}

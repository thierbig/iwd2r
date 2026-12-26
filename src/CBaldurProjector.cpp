#include "CBaldurProjector.h"

#include <algorithm>

#include "C2DArray.h"
#include "CBaldurChitin.h"
#include "CInfGame.h"
#include "CScreenWorld.h"
#include "CUtil.h"
#include "CVidInf.h"
#include "platform/movie.h"

// 0x8CFF2C
BOOLEAN CBaldurProjector::byte_8CFF2C;

// 0x8CFF30
CProjectorSubtitles* CBaldurProjector::pProjectorSubtitles;

// NOTE: Not sure if it's actually part of class. There is a strange mix of
// `this` vs. instance obtained from global `g_pBaldurChitin`.
//
// 0x43E300
void CBaldurProjector::sub_43E300(HBINK bnk)
{
    LPDIRECTDRAWSURFACE pSurface = g_pChitin->pActiveEngine->pVidMode->pSurfaces[CVIDINF_SURFACE_BACK];

    DDSURFACEDESC surfaceDesc;
    surfaceDesc.dwSize = sizeof(surfaceDesc);

    int nType = m_pfnBinkDDSurfaceType(pSurface);

    // Signed, rounding down (0x43E371 sub / 0x43E373 sar): a movie larger than
    // the screen gives a negative corner and is not drawn. The BINK sizes are
    // unsigned, so without the casts the corner would be a huge positive one.
    int nWidth = static_cast<int>(bnk->width);
    int nDestX = (CVideo::SCREENWIDTH - nWidth) >> 1;
    int nDestY = (CVideo::SCREENHEIGHT - static_cast<int>(bnk->height)) >> 1;

    // 0x43E3AB: the subtitle band sits four font heights above the bottom of
    // the screen.
    int nBandY = CVideo::SCREENHEIGHT - field_14A.GetFontHeight(1) * 4;

    if (nDestX >= 0 && nDestY >= 0) {
        // 0x43E3B5: in widescreen mode (field_4A28) the movie is drawn at
        // twice its native width - the subtitle band follows the widened
        // movie, not the native-width CopyToBuffer position below.
        int nDestXWide = (CVideo::SCREENWIDTH - nWidth * ((g_pBaldurChitin->field_4A28 != 0) ? 2 : 1)) / 2;

        if (field_65A > 0) {
            field_65A--;
            g_pChitin->pActiveEngine->pVidMode->EraseScreen(CVIDINF_SURFACE_BACK, RGB(0, 0, 0));
        }

        // 0x43E3F7: advance the movie-subtitle overlay one frame (the exe's
        // single NULL test at 0x43E3FE also guards the composite below).
        if (pProjectorSubtitles != NULL) {
            // iwd2r: an HD pack movie is timed by its pictures, not by the
            // number of updates (platform/movie.h).
            pProjectorSubtitles->field_4 = platform::movie::SubtitleFrame(pProjectorSubtitles->field_4 + 1);

            if (pProjectorSubtitles->m_pLines != NULL) {
                CProjectorSubtitlesLine* pLine = &pProjectorSubtitles->m_pLines[pProjectorSubtitles->field_C];

                if (pLine->field_0 > 0 && pProjectorSubtitles->field_4 >= pLine->field_0) {
                    pProjectorSubtitles->m_sText = pLine->m_sText;
                    pProjectorSubtitles->field_C++;

                    // Same erase blt as the ctor: clear the band the line
                    // renders into before drawing it (same rect as both the
                    // dest and the src of the fill).
                    CVidMode* pVidMode = g_pChitin->pActiveEngine->pVidMode;

                    DDBLTFX fx;
                    fx.dwSize = sizeof(fx);
                    fx.dwFillColor = pVidMode->ConvertToSurfaceRGB(0);

                    HRESULT hr;
                    do {
                        hr = g_pChitin->cVideo.cVidBlitter.Blt(pVidMode->pSurfaces[8], &pProjectorSubtitles->rcRect, NULL, &pProjectorSubtitles->rcRect, DDBLT_COLORFILL | DDBLT_WAIT, &fx);
                        pVidMode->CheckResults(hr);
                    } while (hr == DDERR_SURFACELOST || hr == DDERR_WASSTILLDRAWING);

                    pProjectorSubtitles->Render();
                }
            }

            // 0x43E4DD: composite the subtitle band onto the movie back
            // buffer every frame - BinkCopyToBuffer below overwrites the
            // surface each frame, so the band has to go on after the movie
            // pixels. The band's y is re-derived from the current font
            // height unless the prologue's value already leaves more than
            // four font heights above it; with the prologue's own math the
            // compare is equal, so the recompute (the second GetFontHeight)
            // is the path that runs.
            int nCompositeFontHeight = field_14A.GetFontHeight(1);

            if (CVideo::SCREENHEIGHT - nBandY <= nCompositeFontHeight * 4) {
                nBandY = CVideo::SCREENHEIGHT - field_14A.GetFontHeight(1) * 4;
            }

            CVidMode* pVidMode = g_pChitin->pActiveEngine->pVidMode;

            pSurface->BltFast(nDestXWide, nBandY, pVidMode->pSurfaces[8], &pProjectorSubtitles->rcRect, DDBLTFAST_WAIT);
            platform::movie::SetBand(nDestXWide, nBandY, pProjectorSubtitles->rcRect.right, pProjectorSubtitles->rcRect.bottom);
        }

        m_pfnBinkDoFrame(bnk);

        // 0x43E5A3: a lost back surface is restored and re-locked in a loop
        // (0x43E5C3 re-Lock, 0x43E5CB je 0x43E5AA) until the lock stops
        // returning DDERR_SURFACELOST; a failed restore (0x43E5B1 test eax,
        // 0x43E5B3 jne 0x43E61A) skips the composite straight to the
        // NextFrame gate below.
        HRESULT hr = pSurface->Lock(NULL, &surfaceDesc, DDLOCK_WAIT, NULL);

        while (hr == DDERR_SURFACELOST) {
            if (pSurface->Restore() != DD_OK) {
                break;
            }

            hr = pSurface->Lock(NULL, &surfaceDesc, DDLOCK_WAIT, NULL);
        }

        if (hr != DDERR_SURFACELOST) {
            m_pfnBinkCopyToBuffer(bnk,
                surfaceDesc.lpSurface,
                surfaceDesc.lPitch,
                bnk->height,
                nDestX,
                nDestY,
                nType | 0xF0000000);

            pSurface->Unlock(surfaceDesc.lpSurface);

            g_pChitin->pActiveEngine->pVidMode->Flip(FALSE);
        }

        if (bnk->frame_num != bnk->frames) {
            m_pfnBinkNextFrame(bnk);
        }
    }
}

// 0x43E640
CBaldurProjector::CBaldurProjector()
{
    field_106 = 0;

    m_pVirtualKeysFlags[0] = 0;
    m_pVirtualKeysFlags[1] = 0;

    SetVideoMode(0);

    m_bDeactivateEngine = FALSE;

    m_pVirtualKeys[0] = CKeyInfo(VK_SPACE, 0, 0);
    m_pVirtualKeys[1] = CKeyInfo(VK_ESCAPE, 0, 0);

    field_10A = 0;
    field_144 = 1;
    field_145 = 0;
    m_bSelectEngine = FALSE;
    field_147 = 0;

    field_14A.SetResRef(CResRef("NORMAL"), g_pChitin->field_2EC, 1);
    field_14A.SetColor(0xFFFFFF, 0, 0);
    field_14A.RegisterFont();
    m_sCurrentMovieFileName = "";

    m_hBink = NULL;
    m_currentMovieResRef = "";
    field_65A = 4;

    m_pfnBinkOpen = NULL;
    m_pfnBinkDDSurfaceType = NULL;
    m_pfnBinkDoFrame = NULL;
    field_66A = 0;
    m_pfnBinkNextFrame = NULL;
    m_pfnBinkClose = NULL;
    m_pfnBinkGetSummary = NULL;
    m_pfnBinkCopyToBuffer = NULL;
    m_pfnBinkOpenDirectSound = NULL;
    m_pfnBinkSetSoundSystem = NULL;
    m_pfnBinkSetSoundOnOff = NULL;
    m_pfnBinkWait = NULL;
    m_pfnBinkGetError = NULL;
    m_pfnBinkSetVolume = NULL;
    m_hBinkDLL = NULL;
    m_bThreadPriorityChanged = FALSE;
    m_nPrevThreadPriority = 1;

    m_hBinkDLL = LoadLibraryA("binkw32");
    if (m_hBinkDLL != NULL) {
        m_pfnBinkOpen = reinterpret_cast<BinkOpen*>(GetProcAddress(m_hBinkDLL, "_BinkOpen@8"));
        m_pfnBinkDDSurfaceType = reinterpret_cast<BinkDDSurfaceType*>(GetProcAddress(m_hBinkDLL, "_BinkDDSurfaceType@4"));
        m_pfnBinkDoFrame = reinterpret_cast<BinkDoFrame*>(GetProcAddress(m_hBinkDLL, "_BinkDoFrame@4"));
        m_pfnBinkCopyToBuffer = reinterpret_cast<BinkCopyToBuffer*>(GetProcAddress(m_hBinkDLL, "_BinkCopyToBuffer@28"));
        m_pfnBinkNextFrame = reinterpret_cast<BinkNextFrame*>(GetProcAddress(m_hBinkDLL, "_BinkNextFrame@4"));
        m_pfnBinkClose = reinterpret_cast<BinkClose*>(GetProcAddress(m_hBinkDLL, "_BinkClose@4"));
        m_pfnBinkGetSummary = reinterpret_cast<BinkGetSummary*>(GetProcAddress(m_hBinkDLL, "_BinkGetSummary@8"));
        m_pfnBinkSetSoundOnOff = reinterpret_cast<BinkSetSoundOnOff*>(GetProcAddress(m_hBinkDLL, "_BinkSetSoundOnOff@8"));
        m_pfnBinkWait = reinterpret_cast<BinkWait*>(GetProcAddress(m_hBinkDLL, "_BinkWait@4"));
        m_pfnBinkGetError = reinterpret_cast<BinkGetError*>(GetProcAddress(m_hBinkDLL, "_BinkGetError@0"));
        m_pfnBinkSetVolume = reinterpret_cast<BinkSetVolume*>(GetProcAddress(m_hBinkDLL, "_BinkSetVolume@12"));
        m_pfnBinkOpenDirectSound = reinterpret_cast<BinkOpenDirectSound*>(GetProcAddress(m_hBinkDLL, "_BinkOpenDirectSound@4"));
        m_pfnBinkSetSoundSystem = reinterpret_cast<BinkSetSoundSystem*>(GetProcAddress(m_hBinkDLL, "_BinkSetSoundSystem@8"));

        if (m_pfnBinkOpen == NULL
            || m_pfnBinkDDSurfaceType == NULL
            || m_pfnBinkDoFrame == NULL
            || m_pfnBinkNextFrame == NULL
            || m_pfnBinkClose == NULL
            || m_pfnBinkGetSummary == NULL
            || m_pfnBinkCopyToBuffer == NULL
            || m_pfnBinkSetSoundOnOff == NULL
            || m_pfnBinkWait == NULL
            || m_pfnBinkGetError == NULL
            || m_pfnBinkOpenDirectSound == NULL
            || m_pfnBinkSetSoundSystem == NULL
            || m_pfnBinkSetVolume == NULL) {
            FreeLibrary(m_hBinkDLL);
            m_hBinkDLL = NULL;
        }
    }
}

// 0x49FC40
BOOL CBaldurProjector::CheckMouseLButton()
{
    return TRUE;
}

// 0x43E9E0
void CBaldurProjector::OnLButtonDown(CPoint pt)
{
    m_bDeactivateEngine = TRUE;
}

// 0x43E9F0
SHORT CBaldurProjector::GetNumVirtualKeys()
{
    return CBALDURPROJECTOR_VIRTUAL_KEYS;
}

// 0x43EA00
CKeyInfo* CBaldurProjector::GetVirtualKeys()
{
    return m_pVirtualKeys;
}

// 0x43EA10
BYTE* CBaldurProjector::GetVirtualKeysFlags()
{
    return m_pVirtualKeysFlags;
}

// 0x43EA20
void CBaldurProjector::OnKeyDown(SHORT a2)
{
    m_bDeactivateEngine = TRUE;
}

// 0x43EA30
void CBaldurProjector::EngineGameInit()
{
    field_144 = 0;
}

// 0x43EA40
void CBaldurProjector::EngineGameUninit()
{
    field_144 = 1;
}

// 0x43EA70
CBaldurProjector::~CBaldurProjector()
{
    while (!m_lMovies.IsEmpty()) {
        CResRef* pResRef = m_lMovies.RemoveHead();
        delete pResRef;
    }

    EnterCriticalSection(&(g_pChitin->field_3AC));

    if (m_hBink != NULL) {
        m_pfnBinkClose(m_hBink);
        m_hBink = NULL;
        field_14A.Unload();
    }

    if (pProjectorSubtitles != NULL) {
        // DEVIATION: when the player quits during a movie, DestroyServices has
        // already freed the video modes. The exe reads the freed one here
        // (0x43EB4C); without one, Unload leaves the surface alone.
        CVidMode* const* pVidModes = g_pChitin->cVideo.m_pVidModes;
        if (g_pChitin->pActiveEngine == this && std::find(pVidModes, pVidModes + 4, pVidMode) == pVidModes + 4) {
            pVidMode = NULL;
        }

        // The exe inlines FUN_0043f900 here (0x43EAFF-0x43EB7D).
        pProjectorSubtitles->Unload();
        ::operator delete(pProjectorSubtitles);
        pProjectorSubtitles = NULL;
    }

    m_sCurrentMovieFileName = "";

    if (m_hBinkDLL != NULL) {
        FreeLibrary(m_hBinkDLL);
        m_hBinkDLL = NULL;
    }

    LeaveCriticalSection(&(g_pChitin->field_3AC));
}

// 0x43EC20
void CBaldurProjector::EngineActivated()
{
    if (m_hBinkDLL == NULL) {
        SelectEngine(pLastEngine);
        return;
    }

    EnterCriticalSection(&(g_pChitin->field_3AC));

    if (CChitin::byte_8FB950) {
        if (g_pChitin->cNetwork.GetSessionOpen() == TRUE
            && g_pChitin->cNetwork.GetSessionHosting() == TRUE
            && g_pChitin->cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL) {
            g_pBaldurChitin->m_pEngineWorld->TogglePauseGame(0, 1, 0);
        }

        if (m_hBink != NULL) {
            // iwd2r: an HD pack movie goes on where it was (platform/movie.h).
            platform::movie::Hold();
            m_pfnBinkClose(m_hBink);
            m_hBink = NULL;
        }
    }

    // 0x43ECDC: reset any overlay left over from a previous movie.
    if (pProjectorSubtitles != NULL) {
        pProjectorSubtitles->field_4 = 0;
        pProjectorSubtitles->field_C = 0;
        pProjectorSubtitles->m_sText = "";
    }

    if (g_pChitin->cVideo.m_bIs3dAccelerated) {
        SelectEngine(pLastEngine);
        LeaveCriticalSection(&(g_pChitin->field_3AC));
        return;
    }

    g_pBaldurChitin->cSoundMixer.StartSong(-1, 5);

    if (m_hBink == NULL) {
        m_pfnBinkSetSoundSystem(m_pfnBinkOpenDirectSound, reinterpret_cast<UINT_PTR>(pSoundMixer->m_pDirectSound));
        m_hBink = m_pfnBinkOpen(m_sCurrentMovieFileName, 0x4000);

        if (m_hBink == NULL) {
            char* error = m_pfnBinkGetError();
            SelectEngine(pLastEngine);
            LeaveCriticalSection(&(g_pChitin->field_3AC));
            return;
        }

        m_pfnBinkSetSoundOnOff(m_hBink, 1);
        m_pfnBinkSetVolume(m_hBink, 0, 32767 * g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nVolumeMovie / 100);

        m_nPrevThreadPriority = GetThreadPriority(GetCurrentThread());
        m_bThreadPriorityChanged = SetThreadPriority(GetCurrentThread(), 15);

        if (g_pBaldurChitin->GetObjectGame()->GetOptions()->m_bDisplayMovieSubtitles) {
            // 0x43EE00: operator_new(0x24) is evaluated before the LoadLines
            // call (MSVC new-expression order), so a failed LoadLines still
            // constructs with a NULL line list.
            int nSubtitlesColor = 0;
            int nWidth = m_hBink->width;
            if (g_pBaldurChitin->field_4A28 != 0) {
                nWidth <<= 1;
            }

            pProjectorSubtitles = new CProjectorSubtitles(
                CProjectorSubtitles::LoadLines(m_currentMovieResRef, &nSubtitlesColor, nWidth), nWidth);
            pProjectorSubtitles->m_rgbColor = nSubtitlesColor;

            // iwd2r: an HD pack movie that goes on where it was starts with
            // the line due there, not with a run through all before it.
            int nFrame = platform::movie::SubtitleFrame(0);
            CProjectorSubtitlesLine* pLines = pProjectorSubtitles->m_pLines;
            if (nFrame > 0 && pLines != NULL) {
                int nLine = 0;
                while (pLines[nLine].field_0 > 0 && pLines[nLine + 1].field_0 > 0 && pLines[nLine + 1].field_0 <= nFrame) {
                    nLine++;
                }
                pProjectorSubtitles->field_C = nLine;
            }
        }
    }

    pDimm->Suspend();
    pVidMode->m_bPointerEnabled = FALSE;
    field_65A = 4;
    g_pChitin->pActiveEngine->pVidMode->EraseScreen(CVIDINF_SURFACE_BACK, RGB(0, 0, 0));

    LeaveCriticalSection(&(g_pChitin->field_3AC));
}

// 0x43EED0
void CBaldurProjector::EngineDeactivated()
{
    if (CChitin::byte_8FB950
        && g_pChitin->cNetwork.GetSessionOpen() == TRUE
        && g_pChitin->cNetwork.GetSessionHosting() == TRUE
        && g_pChitin->cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL) {
        g_pBaldurChitin->m_pEngineWorld->TogglePauseGame(0, 1, 0);
    }

    if (m_bThreadPriorityChanged == TRUE) {
        SetThreadPriority(GetCurrentThread(), m_nPrevThreadPriority);
    }

    if (!g_pChitin->cVideo.m_bIs3dAccelerated) {
        EnterCriticalSection(&(g_pChitin->field_3AC));

        if (m_hBink != NULL) {
            while (m_pfnBinkWait(m_hBink)) {
            }

            // iwd2r: the window lost the focus; an HD pack movie goes on where
            // it was when the focus is back (platform/movie.h).
            if (CChitin::byte_8FB950) {
                platform::movie::Hold();
            }

            m_pfnBinkClose(m_hBink);
            m_hBink = NULL;
        }

        if (pProjectorSubtitles != NULL) {
            pProjectorSubtitles->Unload();
            ::operator delete(pProjectorSubtitles);
            pProjectorSubtitles = NULL;
        }

        if (field_10A != NULL) {
            field_10A->Release();
        }

        pDimm->Resume();
        pVidMode->m_bPointerEnabled = TRUE;

        LeaveCriticalSection(&(g_pChitin->field_3AC));
    }
}

// 0x43F000
void CBaldurProjector::PlayMovie(const CResRef& cResRef)
{
    if (cResRef != "") {
        while (!m_lMovies.IsEmpty()) {
            CResRef* pResRef = m_lMovies.RemoveHead();
            delete pResRef;
        }

        PlayMovieInternal(cResRef, TRUE);
    }
}

// #guess
// 0x43F060
BOOL CBaldurProjector::ResolveMovieFileName(const CResRef& cResRef, CString& sMovieFileName)
{
    BOOL resolved = FALSE;
    CString sBaseName = cResRef.GetResRefStr();
    CString sFileName("");

    sMovieFileName = "";

    if (cResRef != "") {
        do {
            WIN32_FIND_DATAA ffd;
            HANDLE hFindFile;

            sFileName = "hd0:\\override\\";
            sFileName += sBaseName;
            sFileName += ".mve";

            if (g_pChitin->lAliases.ResolveFileName(sFileName, sMovieFileName) == TRUE) {
                hFindFile = FindFirstFileA(sMovieFileName, &ffd);
                if (hFindFile != INVALID_HANDLE_VALUE) {
                    resolved = TRUE;
                    FindClose(hFindFile);
                    break;
                }
            }

            sFileName = "hd0:\\data\\";
            sFileName += sBaseName;
            sFileName += ".mve";

            if (g_pChitin->lAliases.ResolveFileName(sFileName, sMovieFileName) == TRUE) {
                hFindFile = FindFirstFileA(sMovieFileName, &ffd);
                if (hFindFile != INVALID_HANDLE_VALUE) {
                    resolved = TRUE;
                    FindClose(hFindFile);
                    break;
                }
            }

            sFileName = "cd2:\\data\\";
            sFileName += sBaseName;
            sFileName += ".mve";

            if (g_pChitin->lAliases.ResolveFileName(sFileName, sMovieFileName) == TRUE) {
                hFindFile = FindFirstFileA(sMovieFileName, &ffd);
                if (hFindFile != INVALID_HANDLE_VALUE) {
                    resolved = TRUE;
                    FindClose(hFindFile);
                    break;
                }
            }
        } while (0);
    }

    return resolved;
}

// 0x43F230
void CBaldurProjector::PlayMovieInternal(const CResRef& cResRef, BOOL bAsynchThread)
{
    EnterCriticalSection(&(g_pChitin->field_3AC));

    if (cResRef != "") {
        if (m_hBink != NULL) {
            m_pfnBinkClose(m_hBink);
            m_hBink = NULL;
            m_sCurrentMovieFileName = "";
        }

        field_144 = 1;
        field_145 = 0;

        CString sMovieFileName("");
        BOOL resolved = ResolveMovieFileName(cResRef, sMovieFileName);

        m_currentMovieResRef = cResRef;

        if (resolved) {
            m_sCurrentMovieFileName = sMovieFileName;

            if (cResRef == "BISLOGO") {
                g_pBaldurChitin->AddPlayedMovie(cResRef);
                g_pBaldurChitin->AddPlayedMovie(CResRef("WOTC"));
            } else if (cResRef == "INTRO" || cResRef == "MIDDLE" || cResRef == "END") {
                field_144 = 0;

                CString sMovie;
                cResRef.CopyToString(sMovie);

                if (GetPrivateProfileIntA("Movies", sMovie, FALSE, g_pBaldurChitin->GetIniFileName())) {
                    field_145 = 1;
                }

                g_pBaldurChitin->AddPlayedMovie(cResRef);
            } else if (cResRef == "CREDITS" || cResRef == "ECREDIT") {
                field_145 = 1;
            }

            if (g_pChitin->pActiveEngine == this) {
                EngineDeactivated();
                EngineActivated();
            } else {
                SelectEngine(this);
            }
        } else {
            field_145 = 1;
        }
    }

    LeaveCriticalSection(&g_pChitin->field_3AC);
}

// 0x43F460
void CBaldurProjector::PlayMovieNext(const CResRef& cResRef)
{
    CResRef* temp = new CResRef();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CBaldurProjector.cpp
    // __LINE__: 786
    UTIL_ASSERT(temp != NULL);

    *temp = cResRef;

    m_lMovies.AddTail(temp);
}

// 0x43F4C0
void CBaldurProjector::TimerAsynchronousUpdate()
{
    EnterCriticalSection(&(g_pChitin->field_3AC));

    if (m_bSelectEngine) {
        m_bSelectEngine = FALSE;

        if (g_pChitin->cNetwork.GetSessionOpen() == TRUE
            && !g_pChitin->cNetwork.GetSessionHosting()) {
            // A client tells the host its movie is over (0x43F51F).
            g_pBaldurChitin->GetBaldurMessage()->SendSignal(CBaldurMessage::SIGNAL_SERVER,
                CBaldurMessage::SIGNAL_END_MAJOR_EVENT);
        }

        if (g_pChitin->cNetwork.GetSessionHosting() == 1
            && g_pChitin->cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL) {
            // The host lets players join again (0x43F562).
            g_pBaldurChitin->GetObjectGame()->GetMultiplayerSettings()->SetListenToJoinOption(
                g_pBaldurChitin->m_pEngineWorld->m_bEndMajorEventListenToJoin, TRUE);
        }

        SelectEngine(pLastEngine);
    }

    if (g_pChitin->pActiveEngine == this && !m_bSelectEngine) {
        BOOLEAN v1 = byte_8CFF2C && m_bDeactivateEngine;
        BOOLEAN v2 = (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
                         || g_pChitin->cNetwork.GetServiceProvider() == -1)
            && (field_144 || field_145) && m_bDeactivateEngine;

        if (m_hBink != NULL) {
            if (v1 || v2 || m_hBink->frame_num == m_hBink->frames) {
                byte_8CFF2C = FALSE;

                if (m_hBink != NULL) {
                    m_pfnBinkClose(m_hBink);
                    m_hBink = NULL;
                }

                // The subtitles go with their movie (0x43F637).
                if (pProjectorSubtitles != NULL) {
                    pProjectorSubtitles->Unload();
                    ::operator delete(pProjectorSubtitles);
                    pProjectorSubtitles = NULL;
                }

                if (field_145) {
                    field_145 = 0;
                }

                m_bDeactivateEngine = FALSE;

                if (!m_lMovies.IsEmpty()) {
                    do {
                        CResRef* pMovieResRef = m_lMovies.RemoveHead();
                        if (pMovieResRef != NULL) {
                            PlayMovieInternal(*pMovieResRef, FALSE);
                            delete pMovieResRef;
                        }
                    } while (m_hBink == NULL && !m_lMovies.IsEmpty());
                }

                if (m_hBink == NULL) {
                    m_bSelectEngine = TRUE;
                }
            } else {
                if (m_pfnBinkWait(m_hBink) == 0) {
                    sub_43E300(m_hBink);
                }
            }
        }
    }

    LeaveCriticalSection(&(g_pChitin->field_3AC));
}

// 0x43F6D0
CProjectorSubtitles::CProjectorSubtitles(CProjectorSubtitlesLine* pLines, int nWidth)
{
    m_sText = "";
    field_4 = 0;
    m_pLines = pLines;
    field_C = 0;
    m_rgbColor = 0xFFFFFF;

    CVidMode* pVidMode = g_pChitin->pActiveEngine->pVidMode;

    // The pixel format is filled from the back surface, but dwFlags does not
    // name DDSD_PIXELFORMAT, so CreateSurface never reads it - faithful.
    DDSURFACEDESC surfaceDesc = { 0 };
    surfaceDesc.dwSize = sizeof(surfaceDesc);
    surfaceDesc.dwFlags = DDSD_CAPS | DDSD_HEIGHT | DDSD_WIDTH;
    surfaceDesc.dwWidth = nWidth;
    surfaceDesc.dwHeight = g_pBaldurChitin->m_pEngineProjector->field_14A.GetFontHeight(1) * 4;
    surfaceDesc.ddpfPixelFormat.dwSize = sizeof(surfaceDesc.ddpfPixelFormat);
    pVidMode->pSurfaces[CVIDINF_SURFACE_BACK]->GetPixelFormat(&surfaceDesc.ddpfPixelFormat);

    rcRect.left = 0;
    rcRect.top = 0;
    rcRect.right = surfaceDesc.dwWidth;
    rcRect.bottom = surfaceDesc.dwHeight;

    // Capped off the exe's branch shape (byte-verified): when m_nBpp != 0x10
    // the exe jumps straight to the VIDEOMEMORY caps (iwd2.exe 0x43F7BE
    // "jne 0x43F7E8" landing on the 0x4040 store), so the soft-blitter flags
    // only matter in 16-bit modes - SYSTEMMEMORY (0x840) is chosen at
    // 0x43F7DE iff m_nBpp == 0x10 and any soft flag is set.  Non-16-bit
    // software modes therefore still ask for VIDEOMEMORY and rely on the
    // CreateSurface retry below to fall back to SYSTEMMEMORY.
    surfaceDesc.ddsCaps.dwCaps = (g_pChitin->cVideo.m_nBpp == 0x10
                                     && (g_pChitin->cVideo.cVidBlitter.m_bSoftSrcKeyBlt
                                         || g_pChitin->cVideo.cVidBlitter.m_bSoftSrcKeyBltFast
                                         || g_pChitin->cVideo.cVidBlitter.m_bSoftMirrorBlt))
        ? (DDSCAPS_OFFSCREENPLAIN | DDSCAPS_SYSTEMMEMORY)
        : (DDSCAPS_OFFSCREENPLAIN | DDSCAPS_VIDEOMEMORY);

    if (g_pChitin->cVideo.m_pDirectDraw2->CreateSurface(&surfaceDesc, &pVidMode->pSurfaces[8], NULL) != DD_OK) {
        // The retry only rewrites dwCaps; the rest of the descriptor (including
        // the filled pixel format) is reused as-is.
        surfaceDesc.ddsCaps.dwCaps = DDSCAPS_OFFSCREENPLAIN | DDSCAPS_SYSTEMMEMORY;

        if (g_pChitin->cVideo.m_pDirectDraw2->CreateSurface(&surfaceDesc, &pVidMode->pSurfaces[8], NULL) != DD_OK) {
            pVidMode->pSurfaces[8] = NULL;
        }
    }

    // The erase blt runs even when CreateSurface failed (pSurfaces[8] == NULL)
    // - the original passes the null surface straight to Blt. The same rect is
    // passed as both the dest and the src rect of the fill.
    DDBLTFX fx;
    fx.dwSize = sizeof(fx);
    fx.dwFillColor = pVidMode->ConvertToSurfaceRGB(0);

    HRESULT hr;
    do {
        hr = g_pChitin->cVideo.cVidBlitter.Blt(pVidMode->pSurfaces[8], &rcRect, NULL, &rcRect, DDBLT_COLORFILL | DDBLT_WAIT, &fx);
        pVidMode->CheckResults(hr);
    } while (hr == DDERR_SURFACELOST || hr == DDERR_WASSTILLDRAWING);
}

// 0x43F900
void CProjectorSubtitles::Unload()
{
    // The exe destroys the line array with array_destruct/operator_delete
    // (count at p-4, 8-byte elements, the element destructor 0x428F80 destroys
    // the CString at +4), releases the surface at pVidMode->pSurfaces[8]
    // through vtable+8 and nulls the slot, then destroys the text.
    if (m_pLines != NULL) {
        delete[] m_pLines;
        m_pLines = NULL;
    }

    CVidMode* pVidMode = g_pChitin->pActiveEngine->pVidMode;
    if (pVidMode != NULL) {
        IDirectDrawSurface* pSurface = pVidMode->pSurfaces[8];
        if (pSurface != NULL) {
            pSurface->Release();
            pVidMode->pSurfaces[8] = NULL;
        }
    }

    m_sText.~CString();
}

// 0x43F9B0
void CProjectorSubtitles::Render()
{
    if (m_sText.GetLength() <= 0) {
        return;
    }

    CVidFont& cFont = g_pBaldurChitin->m_pEngineProjector->field_14A;

    int nTextWidth = cFont.GetStringLength(m_sText, 1);

    // The original copies the rect twice (0x43FA00 and 0x43FA14) but only this
    // one is ever read - the second copy is dead and not ported.
    CRect rcClip(rcRect);

    int nMaxWidth = rcRect.right - rcRect.left;

    BOOLEAN bFits = 0;
    int nLineCount = 0;
    CString asLines[4];

    if (nTextWidth < nMaxWidth) {
        bFits = 1;
        nLineCount = 1;
    } else {
        CString sText(m_sText);
        CString sBuilding;

        for (int nLine = 0; nLine < 4; nLine++) {
            int nLength = sText.GetLength();
            if (nLength < 0) {
                continue;
            }

            int nIndex = 0;
            while (nIndex != nLength) {
                sBuilding += sText.GetAt(nIndex);

                if (cFont.GetStringLength(sBuilding, 1) > nMaxWidth) {
                    // The line outgrew the band: break it at the last space at
                    // or before the overflowing char.
                    while (nIndex >= 0 && sBuilding.GetAt(nIndex) != ' ') {
                        nIndex--;
                    }

                    if (nIndex < 0) {
                        // No space in the line - it is dropped and the outer
                        // loop retries with the next band.
                        break;
                    }

                    asLines[nLine] = sBuilding.Left(nIndex);
                    sText = sText.Right(sText.GetLength() - nIndex - 1);
                    nLineCount++;
                    sBuilding = "";
                    break;
                }

                nIndex++;
            }

            if (nIndex == nLength) {
                // The rest of the text fits the band - store it whole.
                asLines[nLine] = sText;
                nLineCount++;
                break;
            }
        }
    }

    int nFontHeight = cFont.GetFontHeight(1);

    if (bFits) {
        int nX = (rcClip.right - rcClip.left) / 2 - nTextWidth / 2;
        cFont.SetColor(m_rgbColor, 0, 0);
        cFont.TextOut(m_sText, nX, nFontHeight, rcClip, 8);
        return;
    }

    if (nLineCount <= 0) {
        return;
    }

    CString* pLine = asLines;
    do {
        cFont.SetColor(m_rgbColor, 0, 0);
        cFont.TextOut(*pLine, 0, nFontHeight, rcClip, 8);

        // The original calls GetFontHeight(1) twice per line and discards the
        // first result - only the second feeds the advance.
        nFontHeight += cFont.GetFontHeight(1);

        pLine++;
        nLineCount--;
    } while (nLineCount != 0);
}

// 0x428AD0
CProjectorSubtitlesLine* CProjectorSubtitles::LoadLines(CResRef cMovie, int* pnColor, int nWidth)
{
    C2DArray c2dArray;
    STR_RES strRes;
    CString sError;

    c2dArray.Load(cMovie);
    if (!c2dArray.Demand()) {
        return NULL;
    }
    c2dArray.Release();

    SHORT nRows = c2dArray.GetHeight();

    // new[] with a count word at p-4 and 8-byte elements; MSVC6 new returns
    // NULL on failure, and the exe still writes the packed color first.
    CProjectorSubtitlesLine* pLines = new CProjectorSubtitlesLine[nRows - 2];

    // Column 0 of rows 0-2 packs the subtitle color, low byte of each cell.
    *pnColor = (c2dArray.GetAtLong(CPoint(0, 0)) & 0xFF)
        | ((c2dArray.GetAtLong(CPoint(0, 1)) & 0xFF) << 8)
        | ((c2dArray.GetAtLong(CPoint(0, 2)) & 0xFF) << 16);

    if (pLines == NULL) {
        return NULL;
    }

    CPoint pt(0, 3);
    int i = 0;
    for (; i < nRows - 3; i++, pt.y++) {
        pLines[i].field_0 = c2dArray.GetAtLong(pt);
        LONG nStrRef = c2dArray.GetAtLong(CPoint(1, pt.y));

        if (g_pBaldurChitin->m_cTlkTable.Fetch(nStrRef, strRes)) {
            pLines[i].m_sText = strRes.szText;
        } else {
            // NOTE: the exe never frees this buffer; kept faithful.
            char* pMovieName = new char[9];
            cMovie.CopyToString(pMovieName);
            sError.Format("STR REF %d not found while playing %s movie", nStrRef, pMovieName);
            CUtil::UtilAssert(0x127B, "C:\\Projects\\Icewind2\\src\\Baldur\\CBaldurChitin.cpp", "FALSE", sError);
        }
    }

    // 0x428E67: the element past the last filled one is the {0, ""} stop
    // marker (the per-frame advance gates on field_0 > 0). The exe indexes it
    // by the loop counter, so a table with fewer than four rows still writes
    // element 0.
    pLines[i].field_0 = 0;
    pLines[i].m_sText = "";

    return pLines;
}

// 0x49FC40
BOOL CBaldurProjector::StopMusic()
{
    return TRUE;
}

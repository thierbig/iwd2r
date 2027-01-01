#include "CChitin.h"

#include "CAlias.h"
#include "CKeyInfo.h"
#include "CResBinary.h"
#include "CResBitmap.h"
#include "CResCell.h"
#include "CResCellHeader.h"
#include "CResMosaic.h"
#include "CResPLT.h"
#include "CResTile.h"
#include "CResWave.h"
#include "CUtil.h"
#include "CVidFont.h"
#include "CWarp.h"
#include "msvc_atol.h"
#include "platform/frame_gate.h"
#include "platform/frame_times.h"
#include "platform/hang_watch.h"
#include "platform/test_knobs.h"
#include "platform/window.h"
#include "render/smooth_motion.h"
#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#endif

#include <atomic>

static LRESULT CALLBACK WndProc(HWND hWnd, UINT Msg, WPARAM wParam, LPARAM lParam);
static void MessageThreadMain(void* userInfo);
static void RSThreadMain(void* userInfo);
static void MainAIThread(void* userInfo);
static void WaitForMainAIThread(CChitin* pChitin);
static void WaitForAIUpdate(CChitin* pChitin);
static void StopMusicThread(CChitin* pChitin);
static void MusicThreadMain(void* userInfo);
static void CALLBACK TimerFunction(UINT uTimerID, UINT uMsg, DWORD_PTR dwUser, DWORD_PTR dw1, DWORD_PTR dw2);

// 0x8B9E48
DWORD CChitin::TIMER_UPDATES_PER_SECOND = 30;

// 0x8FB934
const CString CChitin::ICON_RES_ID("");

// 0x8FB938
CString CChitin::m_sBuildNumber;

// 0x8FB93C
const CString CChitin::DEFAULT_PRINTSCREEN_FILE_NAME("Scrn");

// 0x8FB940
CString CChitin::m_sVersionNumber;

// 0x8FB944
CString CChitin::m_sGameName;

// #guess
// 0x8FB948
BOOL CChitin::SCREEN_SAVE_ACTIVE;

// #guess
// 0x8FB94C
BOOL CChitin::SCREEN_SAVE_ACTIVE_LOADED;

// 0x8FB950
BOOLEAN CChitin::byte_8FB950;

// iwd2r: DEVIATION. The window puts wheel turns on m_lMouseWheel and the AI
// thread takes them off. The exe keeps them apart with m_bInMouseWheelQueue
// alone, which both can find clear at once: that breaks the list, and the heap
// with it. Innermost lock: held for the list only, never across a call to an
// engine.
struct MouseWheelLock {
    CRITICAL_SECTION cs;
    MouseWheelLock() { InitializeCriticalSection(&cs); }
};
static MouseWheelLock s_mouseWheelLock;

// 0x78D960
static LRESULT CALLBACK WndProc(HWND hWnd, UINT Msg, WPARAM wParam, LPARAM lParam)
{
    if ((g_pChitin->field_16C && Msg == g_pChitin->field_170)
        || Msg == WM_MOUSEWHEEL) {
        EnterCriticalSection(&(s_mouseWheelLock.cs));
        if (!g_pChitin->m_bInMouseWheelQueue) {
            g_pChitin->m_bInMouseWheelQueue = TRUE;
            g_pChitin->m_lMouseWheel.AddTail(reinterpret_cast<void*>(wParam));
            g_pChitin->m_bInMouseWheelQueue = FALSE;
        }
        LeaveCriticalSection(&(s_mouseWheelLock.cs));
        return 0;
    }

    switch (Msg) {
    case WM_DESTROY:
        if (!g_pChitin->field_F8) {
            g_pChitin->ShutDown(-1, NULL, NULL);
            return 0;
        }
        break;
    case WM_MOVE:
    case WM_SIZE:
        if (g_pChitin->m_bFullscreen) {
            SetRect(&(g_pChitin->field_E8),
                0,
                0,
                GetSystemMetrics(SM_CXSCREEN),
                GetSystemMetrics(SM_CYSCREEN));
        } else {
            GetClientRect(hWnd, &(g_pChitin->field_E8));
            ClientToScreen(hWnd, reinterpret_cast<LPPOINT>(&(g_pChitin->field_E8.left)));
            ClientToScreen(hWnd, reinterpret_cast<LPPOINT>(&(g_pChitin->field_E8.right)));
            g_pChitin->RedrawScreen();

            RECT rect;
            GetClientRect(hWnd, &rect);

            if (rect.right == rect.left && rect.bottom == rect.top) {
                if (CChitin::byte_8FB950 == 0) {
                    g_pChitin->OnAltTab(hWnd, FALSE);
                }
            } else {
                if (CChitin::byte_8FB950 == 1) {
                    g_pChitin->OnAltTab(hWnd, TRUE);
                }
            }
        }
        break;
    case WM_KILLFOCUS:
        SetCursor(LoadCursorA(NULL, IDC_ARROW));
        return 0;
    case WM_PAINT:
        // NOTE: Parity 0x78DBD9..0x78DC05: the original pumps the update
        // region before answering -- GetUpdateRect(hWnd, NULL, FALSE)
        // (0x78DBDF, IAT 0x847484) and, only when it reports a non-empty
        // region, BeginPaint/EndPaint on a stack PAINTSTRUCT (0x78DBEA..
        // 0x78DBFC, IAT 0x847488/0x84748C); either way it returns 1
        // (0x78DC05), including the empty-region case.
        if (GetUpdateRect(hWnd, NULL, FALSE)) {
            PAINTSTRUCT ps;
            BeginPaint(hWnd, &ps);
            EndPaint(hWnd, &ps);
        }

        return 1;
    case WM_CLOSE:
        if (g_pChitin->cDimm.m_bCDSwitchActivated && !g_pChitin->cDimm.field_296) {
            g_pChitin->cDimm.field_2A0 = 1;
            return 0;
        }

        if (g_pChitin->cProgressBar.m_bProgressBarActivated) {
            return 0;
        }

        switch (g_pChitin->AskCloseConfirmation()) {
        case IDOK:
        case IDYES:
            DestroyWindow(g_pChitin->cWnd.GetSafeHwnd());
            break;
        }

        return 0;
    case WM_QUERYENDSESSION:
        if (g_pChitin->cDimm.m_bCDSwitchActivated) {
            return 1;
        }

        if (g_pChitin->cProgressBar.m_bProgressBarActivated) {
            return 0;
        }

        return g_pChitin->AskCloseConfirmation() == IDYES;
    case WM_ERASEBKGND:
        return 1;
    case WM_ACTIVATEAPP:
        if (g_pChitin->field_F8 || g_pChitin->field_1932) {
            return 0;
        }

        SetCursor(NULL);
        g_pChitin->OnAltTab(hWnd, wParam);
        break;
    case WM_SETCURSOR:
        if (g_pChitin->m_bFullscreen || (LOWORD(lParam) == HTCLIENT && GetFocus())) {
            SetCursor(NULL);
            return 1;
        }
        break;
    case WM_DISPLAYCHANGE:
        g_pChitin->OnDisplayChange();
        break;
    case WM_SYSKEYDOWN:
        if (wParam == VK_RETURN) {
            g_pChitin->OnAltEnter(TRUE);
        } else if (wParam == VK_F10) {
            return 0;
        }
        break;
    case WM_IME_STARTCOMPOSITION:
        if (g_pChitin->field_1A4) {
            g_pChitin->cImm.OnStartComposition();
            return 0;
        }
        break;
    case WM_IME_ENDCOMPOSITION:
        if (g_pChitin->field_1A4) {
            g_pChitin->cImm.OnEndComposition();
            return 0;
        }
        break;
    case WM_IME_COMPOSITION:
        if (g_pChitin->field_1A4) {
            g_pChitin->cImm.OnComposition(hWnd, wParam, lParam);
            return 0;
        }
        break;
    case WM_IME_NOTIFY:
        if (g_pChitin->field_1A4) {
            g_pChitin->cImm.OnNotify(hWnd, wParam, lParam);
            return 0;
        }
        break;
    case WM_INPUTLANGCHANGE:
    // Msg 0x51 reaches the same gate as the IME arms: the chain-2 table
    // 0x78E02C[0x35] jumps to 0x78DF3F `cmp [ecx+0x1A4],ebp;
    // je 0x78DAA8 (DefWindowProcA); else return 0`, exactly where
    // 0x281/0x283/0x284 land.
    case WM_IME_SETCONTEXT:
    case WM_IME_CONTROL:
    case WM_IME_COMPOSITIONFULL:
        if (g_pChitin->field_1A4) {
            return 0;
        }
        break;
    case WM_USER + 2:
        // The completion of CGameSpy's WSAAsyncGetHostByName (0x4D0980 posts
        // the 0x402 message): lParam's high word is the error. The original
        // sets the resolved flag for every error except the ones below, where
        // the lookup has already failed.
        switch (HIWORD(lParam)) {
        case WSAEFAULT:
        case WSAEWOULDBLOCK:
        case WSAEINPROGRESS:
        case WSAENETDOWN:
        case WSAENOBUFS:
        case WSANOTINITIALISED:
        case WSAHOST_NOT_FOUND:
        case WSATRY_AGAIN:
        case WSANO_RECOVERY:
        case WSANO_DATA:
            break;
        default:
            g_pChitin->cGameSpy.m_bHostResolved = TRUE;
            break;
        }
        return 0;
    }

    // NOTE: The original's remaining message cases are deliberately not
    // ported because the SDL platform never posts them. platform/window.cpp's
    // Translate synthesises only WM_CLOSE, WM_SIZE, WM_MOVE, WM_ACTIVATEAPP,
    // WM_KILLFOCUS, WM_MOUSEWHEEL, WM_SYSKEYDOWN (left-Alt combinations
    // only), WM_DESTROY and WM_DISPLAYCHANGE; keys and mouse buttons are
    // polled with GetAsyncKeyState, so WM_KEYDOWN (0x100), WM_SYSKEYUP
    // (0x105), WM_SYSCHAR (0x106) and WM_IME_KEYDOWN (0x290) are dead.
    // WM_SYSCOMMAND (0x112, the screen-saver and monitor-power ids) is never
    // sent. WM_USER+3..+6 (0x403-0x406) are the DirectPlay/network messages
    // removed with multiplayer under ADR 0002 (0x404 CNetwork::CreatePlayer,
    // 0x405/0x406 the DirectPlay COM fillers). Exe branches not ported:
    // 0x78DCCC-0x78DD2F, 0x78DD5C-0x78DD7E, 0x78D9CB-0x78D9D7,
    // 0x78DE39-0x78DE5E, 0x78DEBF-0x78DEC8, 0x78DED6-0x78DEE6,
    // 0x78DF57-0x78DF75, 0x78DF9C-0x78DFC0, 0x78DFC0-0x78DFDF.

    if (Msg == g_pChitin->m_nQueryCancelAutoPlayMsgID) {
        // WinMain registers "QueryCancelAutoPlay" and stores the id at
        // chitin+0x17C (0x7926D1 call [0x847464] RegisterWindowMessageA,
        // 0x7926D7 mov [esi+0x17c],eax); the default arm 0x78DF81
        // `cmp esi,[ecx+0x17c]; jne 0x78DAA8` falls into the shared
        // ret-1 at 0x78DF8D without calling DefWindowProcA.
        return 1;
    }
    return DefWindowProcA(hWnd, Msg, wParam, lParam);
}

// KEEP: generated-assembly parity for 0x78E2A0 is still open. Settle once
// every CChitin/CNetwork/CGameSpy member offset is pinned (the header still
// carries #guess fields), then diff the compiler's generated constructor
// against the exe instruction by instruction.
//
// 0x78E2A0
CChitin::CChitin()
{
    m_nTickCount = 0;
    m_nAIPerSec = 0;
    m_nAIElasped = 0;
    m_nRenderTickCount = 0;
    m_nRenderPerSec = 0;
    m_nRenderElasped = 0;
    m_nThreads = 0;
    field_1A28 = 0;
    m_dwThreadIds[m_nThreads] = GetCurrentThreadId();

    HANDLE currentProcess = GetCurrentProcess();
    HANDLE currentThread = GetCurrentThread();
    if (DuplicateHandle(currentProcess, currentThread, currentProcess, &(m_hThreadHandles[m_nThreads]), 0, TRUE, DUPLICATE_SAME_ACCESS)) {
        m_nThreads++;
    }

    InitializeCriticalSection(&field_2FC);
    InitializeCriticalSection(&field_32C);
    InitializeCriticalSection(&field_314);
    InitializeCriticalSection(&field_344);
    InitializeCriticalSection(&field_C4);
    InitializeCriticalSection(&field_35C);
    InitializeCriticalSection(&field_394);
    InitializeCriticalSection(&field_3AC);
    InitializeCriticalSection(&field_1C32);

    InitializeVariables();
    InitVariables3D();

    OSVERSIONINFOA versionInfo;
    memset(&versionInfo, 0, sizeof(OSVERSIONINFOA));
    versionInfo.dwOSVersionInfoSize = sizeof(OSVERSIONINFOA);

#pragma warning(suppress : 4996)
    GetVersionExA(&versionInfo);

    dwPlatformId = versionInfo.dwPlatformId;

    if (versionInfo.dwPlatformId == VER_PLATFORM_WIN32_NT) {
        cDimm.field_D6 = cDimm.dwTotalPhysicalMemory - 0x1000000;
    } else {
        cDimm.field_D6 = cDimm.dwTotalPhysicalMemory - 0x800000;
    }

    field_FE = 0;
    field_1C4C = 0;
    field_1A2A = 0;
    field_1A2E = 0;

    for (int i = 0; i < 16; i++) {
        field_1A32[i] = 1000;
    }

    memset(field_1A72, 0, sizeof(field_1A72));
    memset(field_1AB2, 0, sizeof(field_1AB2));
    memset(field_1AF2, 0, sizeof(field_1AF2));
    memset(field_1B32, 0, sizeof(field_1B32));

    field_110 = 0;
    m_bStartUpConnect = FALSE;
    m_sStartUpAddress = "";
    m_sStartUpPlayer = "";
    field_11C = "";
    field_124 = 0;
    field_128 = 0;
    m_sStartUpSession = "";
    field_131 = 0;
    m_sStartUpGameSpyLocation = "";
    field_130 = 0;
    field_136 = 6;
    memset(CVidFont::byte_8FB974, 0, sizeof(CVidFont::byte_8FB974));
    field_180 = 0;
    field_19C = 0;
    field_1C4A = 1;
    field_2EC = 0;
}

// KEEP: generated-assembly parity for 0x78E930 (615-byte destructor body) is
// still open. Same trigger as the constructor: complete the
// CChitin/CNetwork/CGameSpy layout (the #guess offsets), then diff the
// compiler's generated destructor against the exe.
//
// 0x78E930
CChitin::~CChitin()
{
    if (cVideo.m_bIs3dAccelerated) {
        Shutdown3D();
    }

    m_lMouseWheel.RemoveAll();

    cDimm.DestroyKeyTable();
    cDimm.DumpAll();

    DeleteCriticalSection(&field_2FC);
    DeleteCriticalSection(&field_32C);
    DeleteCriticalSection(&field_314);
    DeleteCriticalSection(&field_344);
    DeleteCriticalSection(&field_C4);
    DeleteCriticalSection(&field_35C);

    if (m_eventTimer != NULL) {
        CloseHandle(m_eventTimer);
    }

    if (field_B4 != NULL) {
        CloseHandle(field_B4);
    }

    DeleteCriticalSection(&field_394);
    DeleteCriticalSection(&field_3AC);
    DeleteCriticalSection(&field_1C32);
}

// BINARY IDENTICAL
// 0x78FDF0
void CChitin::GetGameVersionInfo(HINSTANCE hInstance)
{
    char filename[256] = "Oct 16 2002";
    GetModuleFileNameA(hInstance, filename, 256);

    DWORD handle;
    DWORD size = GetFileVersionInfoSizeA(filename, &handle);
    if (size != 0) {
        BYTE* fileVersionInfo = new BYTE[size];
        GetFileVersionInfoA(filename, handle, size, fileVersionInfo);

        LPVOID buffer;
        UINT len;
        if (VerQueryValueA(fileVersionInfo, "\\StringFileInfo\\040904B0\\PrivateBuild", &buffer, &len)) {
            char buildDate[] = "Oct 16 2002";
            char buildTime[] = "15:36:32";
            char months[] = "JanFebMarAprMayJunJulAugSepOctNovDec";
            buildDate[3] = '\0';

            int month = (strstr(months, buildDate) - months) / 3 + 1;
            m_sBuildNumber.Format("%-2.2i%-2.2i%2.2s",
                month,
                atoi(&(buildDate[4])),
                buildTime);
        } else {
            m_sBuildNumber = "";
        }

        if (VerQueryValueA(fileVersionInfo, "\\StringFileInfo\\040904B0\\ProductVersion", &buffer, &len)) {
            m_sVersionNumber = CString(reinterpret_cast<char*>(buffer));
        } else {
            m_sVersionNumber = "";
        }

        if (VerQueryValueA(fileVersionInfo, "\\StringFileInfo\\040904B0\\ProductName", &buffer, &len)) {
            m_sGameName = CString(reinterpret_cast<char*>(buffer));
        } else {
            m_sGameName = "";
        }

        if (fileVersionInfo != NULL) {
            delete[] fileVersionInfo;
        }
    }
}

// 0x790040
void CChitin::InitResources()
{
    ReadIniFiles();
    if (!cDimm.CreateKeyTable()) {
        UTIL_ASSERT_MSG(FALSE, "Error initializing key table, bad key file");
    }
}

// #binary-identical
// 0x790080
BOOL CChitin::InitInstance()
{
    POSITION pos = lEngines.GetHeadPosition();
    while (pos != NULL) {
        CWarp* pEngine = static_cast<CWarp*>(lEngines.GetNext(pos));
        if (pEngine != NULL) {
            pEngine->EngineInitialized();
        }
    }

    if (m_pStartingEngine != NULL) {
        SelectEngine(m_pStartingEngine);
    } else {
        ShutDown(-1, NULL, NULL);
    }

    // NOTE: test-only knob (IWD2R_RS=null, read in platform/test_knobs.cpp
    // like IWD2R_AUDIO): no resource-server thread, so field_4C keeps its
    // constructor 0 and CInfGame::LoadArea's wait loop (0x5A24D0) cannot
    // grant m_nActionProgress by that thread's timing (docs/followups.md,
    // "Intermittent CProgressBar::AddActionTarget").
    if (!platform::ResourceServerDisabled()) {
        m_hRSThread = reinterpret_cast<HANDLE>(_beginthread(::RSThreadMain, 0, NULL));
        field_4C = 1;
    }
    m_hMessageThread = reinterpret_cast<HANDLE>(_beginthread(::MessageThreadMain, 0, NULL));
    m_hMusicThread = reinterpret_cast<HANDLE>(_beginthread(::MusicThreadMain, 0, NULL));

    TIMER_UPDATES_PER_SECOND = GetPrivateProfileIntA("Program Options",
        "Maximum Frame Rate",
        30,
        GetIniFileName());

    if (TIMER_UPDATES_PER_SECOND < 10 || TIMER_UPDATES_PER_SECOND > 60) {
        TIMER_UPDATES_PER_SECOND = 30;
    }

    TIMECAPS tc;
    timeGetDevCaps(&tc, sizeof(tc));

    field_C0 = min(max(tc.wPeriodMin, 5), tc.wPeriodMax);
    timeBeginPeriod(field_C0);

    SECURITY_ATTRIBUTES attrs;
    attrs.nLength = sizeof(attrs);
    attrs.lpSecurityDescriptor = NULL;
    attrs.bInheritHandle = FALSE;
    m_eventTimer = CreateEventA(&attrs, TRUE, TRUE, "BaldurTimerEvent");

    // __FILE__: C:\Projects\Icewind2\src\chitin\Chitin.cpp
    // __LINE__: 1808
    UTIL_ASSERT(m_eventTimer != NULL);

    field_BC = timeSetEvent(1000 / TIMER_UPDATES_PER_SECOND, 5, ::TimerFunction, 0, 1);

#ifdef IWD2R_IWD2EE
    IWD2EE_SEAM(0x7901FE, "IEex_Core_Patch.lua:134", ::iwd2ee::OnGameThreadCreate());
#endif
    m_hMainAIThread = reinterpret_cast<HANDLE>(_beginthread(::MainAIThread, 0, NULL));

    SCREEN_SAVE_ACTIVE_LOADED = SystemParametersInfoA(SPI_GETSCREENSAVEACTIVE, 0, &SCREEN_SAVE_ACTIVE, 0);
    if (SCREEN_SAVE_ACTIVE_LOADED) {
        SystemParametersInfoA(SPI_SETSCREENSAVEACTIVE, FALSE, NULL, 0);
    }

    return TRUE;
}

// 0x790240
BOOL CChitin::InitializeServices(HWND hWnd)
{
    BOOL initialized;

    if (cVideo.m_bIs3dAccelerated) {
        initialized = cVideo.Initialize3d(hWnd, m_bFullscreen, 0);
    } else {
        initialized = cVideo.Initialize(hWnd, m_bFullscreen);
    }

    if (initialized) {
        cSoundMixer.Initialize(&cWnd, 16, GetNumberSoundChannels());
        field_142 = 1;
    }

    return initialized;
}

// 0x791610
void CChitin::OnDisplayChange()
{
    // The original reads the fullscreen flag through the global chitin
    // (0x8CF6D8) rather than `this`, and returns when it is set (0x79162D).
    if (g_pChitin->m_bFullscreen) {
        return;
    }

    RECT rect;
    GetWindowRect(cWnd.GetSafeHwnd(), &rect);
    m_ptScreen.x = rect.left;
    m_ptScreen.y = rect.top;

    field_F8 = 1;
    m_bReInitializing = TRUE;
    WaitForAIUpdate(this);

    // DEVIATION: see OnAltTab.
    if (pActiveEngine != NULL && !cProgressBar.m_bProgressBarActivated) {
        pActiveEngine->EngineDeactivated();
    }

    INT nCurrentSong = cSoundMixer.m_nCurrentSong;
    cSoundMixer.StopMusic(TRUE);

    CVidMode* pCurrentVidMode = cVideo.m_pCurrentVidMode;
    field_142 = 0;

    cSoundMixer.CleanUp();
    cVideo.CleanUp();

    int nBpp = CUtil::GetCurrentBitsPerPixels();
    if (nBpp != 16 && nBpp != 24 && nBpp != 32) {
        CString s;
        s.LoadStringA(GetIDSInvalidVideoMode());
        MessageBoxA(NULL, s, m_sGameName, 0);
        ShutDown(-1, NULL, NULL);
        return;
    }

    cVideo.m_pCurrentVidMode = pCurrentVidMode;
    if (!InitializeServices(cWnd.GetSafeHwnd())) {
        ShutDown(-1, NULL, NULL);
        return;
    }

    SetSoundVolumes();
    cSoundMixer.StartSong(nCurrentSong, 1);

    if (cDimm.m_bCDSwitchActivated) {
        SetCDSwitchActivateEngine(TRUE);
    } else if (cProgressBar.m_bProgressBarActivated) {
        SetProgressBarActivateEngine(TRUE);
    } else {
        if (pActiveEngine != NULL) {
            pActiveEngine->EngineActivated();
        }
    }

    Resume();
    field_F8 = 0;
}

// 0x7917F0
void CChitin::ParseCommandLine()
{
    // The original copies m_sCommandLine (this+0xDC, 0x79183A) and consumes the
    // copy: each loop trims, takes the next space-delimited word, matches it
    // against the options below (strcmp, so case-sensitive) and finally writes
    // the words it did not recognise back into m_sCommandLine, each with a
    // leading space (0x7925BA-0x79262A). Every option repeats its value step
    // inline, exactly as the original does: a "quoted" value runs to the
    // closing quote, which must exist or the option is dropped (the second
    // quote test at 0x7919C6, 0x791BCC, 0x792108, 0x7922E1, 0x7924CA), and
    // otherwise the value is the next space-delimited word.
    CString sCommandLine(m_sCommandLine);
    CString sUnused;

    while (TRUE) {
        sCommandLine.TrimLeft();
        if (sCommandLine.IsEmpty()) {
            m_sCommandLine = sUnused;
            return;
        }

        CString sOption = sCommandLine.SpanExcluding(" ");
        sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sOption.GetLength());

        if (sOption == "+host") { // 0x8BA1D8
            // The host name goes to field_11C, only when "+connect" did not
            // come first (0x791A08).
            sCommandLine.TrimLeft();

            CString sValue;
            if (sCommandLine[0] == '"') {
                // Drop the opening quote (0x79190F), take the value up to the
                // closing quote (0x79194A), then require it (0x7919C6) and
                // drop it (0x7919D3).
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
                sValue = sCommandLine.SpanExcluding("\"");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
                if (sCommandLine[0] != '"') {
                    continue;
                }
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
            } else {
                // The next word (0x791A35).
                sValue = sCommandLine.SpanExcluding(" ");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
            }

            if (!m_bStartUpConnect) {
                field_110 = 1;
                field_11C = sValue;
            }
        } else if (sOption == "+connect") { // 0x8BA1CC
            // "address:port" is split on ':' (0x791C07): the address goes to
            // m_sStartUpAddress, the port to field_11C; only when "+host" did
            // not come first (0x791C84).
            sCommandLine.TrimLeft();

            CString sValue;
            if (sCommandLine[0] == '"') {
                // Drop the opening quote (0x791B18), take the value up to the
                // closing quote (0x791B49), then require it (0x791BCC) and
                // drop it (0x791BD9).
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
                sValue = sCommandLine.SpanExcluding("\"");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
                if (sCommandLine[0] != '"') {
                    continue;
                }
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
            } else {
                // The next word (0x791CC1).
                sValue = sCommandLine.SpanExcluding(" ");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
            }

            if (field_110 == 0) {
                CString sAddress = sValue.SpanExcluding(":");
                m_bStartUpConnect = TRUE;
                m_sStartUpAddress = sAddress;
                field_11C = sValue.Right(sValue.GetLength() - sAddress.GetLength() - 1);
            }
        } else if (sOption == "+name") { // 0x8BA1C4
            sCommandLine.TrimLeft();

            CString sValue;
            if (sCommandLine[0] == '"') {
                // Drop the opening quote (0x791E27), take the value up to the
                // closing quote (0x791E62), then require it (0x791EE5) and
                // drop it (0x791EF2).
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
                sValue = sCommandLine.SpanExcluding("\"");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
                if (sCommandLine[0] != '"') {
                    continue;
                }
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
            } else {
                // The next word (0x791F35).
                sValue = sCommandLine.SpanExcluding(" ");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
            }

            m_sStartUpPlayer = sValue;
        } else if (sOption == "+newgame") { // 0x8BA1B8
            // "+newgame" and "+loadgame" exclude each other: the first one
            // given wins (0x791FD6/0x792009).
            if (field_128 == 0) {
                field_124 = 1;
            }
        } else if (sOption == "+loadgame") { // 0x8BA1AC
            if (field_124 == 0) {
                field_128 = 1;
            }
        } else if (sOption == "+hostname") { // 0x8BA1A0
            // The session name, only when "+host" came first (0x792143).
            sCommandLine.TrimLeft();

            CString sValue;
            if (sCommandLine[0] == '"') {
                // Drop the opening quote (0x79205D), take the value up to the
                // closing quote (0x79208B), then require it (0x792108) and
                // drop it (0x792115).
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
                sValue = sCommandLine.SpanExcluding("\"");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
                if (sCommandLine[0] != '"') {
                    continue;
                }
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
            } else {
                // The next word (0x792166).
                sValue = sCommandLine.SpanExcluding(" ");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
            }

            if (field_110 != 0) {
                m_sStartUpSession = sValue;
            }
        } else if (sOption == "+location") { // 0x8BA194
            // The GameSpy location; field_131 says one was given (0x792327/
            // 0x7923BE).
            sCommandLine.TrimLeft();

            CString sValue;
            if (sCommandLine[0] == '"') {
                // Drop the opening quote (0x792236), take the value up to the
                // closing quote (0x792268), then require it (0x7922E1) and
                // drop it (0x7922EE).
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
                sValue = sCommandLine.SpanExcluding("\"");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
                if (sCommandLine[0] != '"') {
                    continue;
                }
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
            } else {
                // The next word (0x792338).
                sValue = sCommandLine.SpanExcluding(" ");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
            }

            field_131 = 1;
            m_sStartUpGameSpyLocation = sValue;
        } else if (sOption == "+maxclients") { // 0x8BA188
            // ToNumberWrapper(0x7E7B8E), i.e. VC6 atol (iwd2r_atol); the
            // original stores whatever it returns (0x7925A1-0x7925B5).
            sCommandLine.TrimLeft();

            CString sValue;
            if (sCommandLine[0] == '"') {
                // Drop the opening quote (0x79240D), take the value up to the
                // closing quote (0x792441), then require it (0x7924CA) and
                // drop it (0x7924D3).
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
                sValue = sCommandLine.SpanExcluding("\"");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
                if (sCommandLine[0] != '"') {
                    continue;
                }
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - 1);
            } else {
                // The next word (0x792508).
                sValue = sCommandLine.SpanExcluding(" ");
                sCommandLine = sCommandLine.Right(sCommandLine.GetLength() - sValue.GetLength());
            }

            field_136 = iwd2r_atol(sValue.GetBuffer(0x80));
        } else {
            sUnused += " ";
            sUnused += sOption;
        }
    }
}

// 0x7926B0
int CChitin::WinMain(HINSTANCE hInstance, HINSTANCE hPrevInstance, LPSTR lpCmdLine, int nCmdShow)
{
    m_nQueryCancelAutoPlayMsgID = RegisterWindowMessageA("QueryCancelAutoPlay");

    m_sCommandLine = lpCmdLine;
    ParseCommandLine();

    if (!m_bFullscreen) {
        int nBpp = CUtil::GetCurrentBitsPerPixels();
        if (nBpp != 16 && nBpp != 24 && nBpp != 32) {
            CString s;
            s.LoadStringA(GetIDSInvalidVideoMode());
            MessageBoxA(NULL, s, m_sGameName, 0);
            return 0;
        }
    }

    if (!InitApplication(hInstance, nCmdShow)) {
        field_1932 = 1;
        cWnd.Detach();
        return 0;
    }

    CoInitialize(NULL);

    HANDLE hCopy;
    HANDLE hCurrentThread = GetCurrentThread();
    HANDLE hCurrentProcess = GetCurrentProcess();
    // the exe stores DuplicateHandle's BOOL RETURN in field_B4
    // (0x7927d0 call, 0x7927dc mov [esi+0xb4],eax); the out param hCopy is
    // never consumed.  ours read the out param back instead (0x4a18c5).
    field_B4 = (HANDLE)(SIZE_T)DuplicateHandle(hCurrentProcess, hCurrentThread, hCurrentProcess, &hCopy, 0, FALSE, DUPLICATE_SAME_ACCESS);

    InitInstance();

    MSG msg;
    while (1) {
        // iwd2r: the freeze watchdog's heartbeat (platform/hang_watch.h).
        platform::hang_watch::Beat();
        while (!PeekMessageA(&msg, NULL, 0, 0, 0)) {
            platform::hang_watch::Beat();
            if (field_1932 == 0) {
                // DEVIATION: no frame starts while a save draws its picture
                // on the AI thread (platform/frame_gate.h).
                if (m_bDisplayStale == TRUE && platform::frame_gate::Begin()) {
                    // DEVIATION: the exe clears the request first (0x79283F,
                    // 0x792845). The AI thread waits until there is neither a
                    // request nor a frame, and saw neither in between.
                    m_bInSynchronousUpdate = TRUE;
                    std::atomic_thread_fence(std::memory_order_seq_cst);
                    m_bDisplayStale = FALSE;

                    {
                        // iwd2r: measured with IWD2R_FRAME_TIMES.
                        const platform::frame_times::Scope timed(platform::frame_times::Part::Frame);
                        SynchronousUpdate();
                    }
                    m_bInSynchronousUpdate = FALSE;
                    platform::frame_gate::End();

                    m_bAIStale = TRUE;
                } else {
                    // DEVIATION: Smooth Motion, an extra frame of the world.
                    render::smooth_motion::Between();
                }
            }
        }

        if (!GetMessageA(&msg, NULL, 0, 0)) {
            break;
        }

        TranslateMessage(&msg);
        DispatchMessageA(&msg);
    }

    // iwd2r: shutdown is not a freeze.
    platform::hang_watch::Stop();

    CoUninitialize();

    if (SCREEN_SAVE_ACTIVE_LOADED) {
        SystemParametersInfoA(SPI_SETSCREENSAVEACTIVE, SCREEN_SAVE_ACTIVE, NULL, 0);
    }

    return msg.wParam;
}

// Removes `readonly` file attribute on all files in special directories.
//
// BINARY IDENTICAL
// 0x792940
void CChitin::FixReadonlyPermissions()
{
    CString cache;
    CString mpsave;
    CString mptemp;
    CString save;
    CString temp;
    CString tempsave;

    char cwd[MAX_PATH];
    if (getcwd(cwd, sizeof(cwd)) != NULL) {
        cache = cwd;
        cache += "\\cache";

        mpsave = cwd;
        mpsave += "\\mpsave";

        mptemp = cwd;
        mptemp += "\\mptemp";

        save = cwd;
        save += "\\save";

        temp = cwd;
        temp += "\\temp";

        tempsave = cwd;
        tempsave += "\\tempsave";

        DoFixReadonlyPermissions(cache);
        DoFixReadonlyPermissions(mpsave);
        DoFixReadonlyPermissions(mptemp);
        DoFixReadonlyPermissions(save);
        DoFixReadonlyPermissions(temp);
        DoFixReadonlyPermissions(tempsave);
    }
}

// NOTE: Passing object produces unncessary copies at call sites.
//
// BINARY IDENTICAL
// 0x792B50
void CChitin::DoFixReadonlyPermissions(CString path)
{
    CFileFind fileFind;

    BOOLEAN exists = fileFind.FindFile(path);
    if (exists) {
        DWORD attrs = GetFileAttributes(path);
        attrs &= ~FILE_ATTRIBUTE_READONLY;
        SetFileAttributes(path, attrs);
    }

    path += "\\*.*";

    BOOLEAN working = fileFind.FindFile(path);
    while (working) {
        working = fileFind.FindNextFile();
        if (!fileFind.IsDots()) {
            if (fileFind.IsDirectory()) {
                DoFixReadonlyPermissions(fileFind.GetFilePath());
            }

            DWORD attrs = GetFileAttributes(fileFind.GetFilePath());
            attrs &= ~FILE_ATTRIBUTE_READONLY;
            SetFileAttributes(fileFind.GetFilePath(), attrs);
        }
    }
}

// #binary-identical
// 0x7902C0
void CChitin::InitializeVariables()
{
    m_bInSynchronousUpdate = FALSE;
    field_1A0 = 0;
    field_1A4 = 0;
    field_13A = -1;
    field_13E = 0;
    field_142 = 0;
    m_bReInitializing = FALSE;
    m_bFullscreen = TRUE;
    m_nNextFullscreen = TRUE;
    field_E4 = 0;
    m_ptScreen.x = 0;
    m_ptScreen.y = 0;
    field_F8 = 0;
    m_nScreenWidth = GetSystemMetrics(SM_CXFULLSCREEN);
    m_nScreenHeight = GetSystemMetrics(SM_CYFULLSCREEN);
    field_F9 = 0;
    field_174 = 0;
    m_bMouseLButtonDown = FALSE;
    m_bMouseRButtonDown = FALSE;
    m_bMouseMButtonDown = FALSE;
    m_mouseDblClickTime = GetDoubleClickTime();
    if (m_mouseDblClickTime == 0) {
        m_mouseDblClickTime = 500;
    }

    m_mouseDblClickTime = 10 * m_mouseDblClickTime / (10000 / TIMER_UPDATES_PER_SECOND) + 1;
    m_mouseLDblClickCount = m_mouseDblClickTime;
    m_mouseMDblClickCount = m_mouseDblClickTime;
    m_mouseRDblClickCount = m_mouseDblClickTime;
    m_mouseDblClickSize.cx = GetSystemMetrics(SM_CXDOUBLECLK);
    m_mouseDblClickSize.cy = GetSystemMetrics(SM_CYDOUBLECLK);

    if (!SystemParametersInfo(SPI_GETKEYBOARDDELAY, 0, &m_nKeyboardDelay, 0)) {
        m_nKeyboardDelay = 1;
    }

    m_nKeyboardDelay = 15 * (m_nKeyboardDelay + 1);

    if (!SystemParametersInfo(SPI_GETKEYBOARDSPEED, 0, &m_nKeyboardSpeed, 0)) {
        m_nKeyboardSpeed = 8;
    }

    m_nKeyboardSpeed = TIMER_UPDATES_PER_SECOND / (m_nKeyboardSpeed + 1) + 1;

    if (GetSystemMetrics(SM_SWAPBUTTON)) {
        m_mouseLButton = VK_RBUTTON;
        m_mouseRButton = VK_LBUTTON;
    } else {
        m_mouseLButton = VK_LBUTTON;
        m_mouseRButton = VK_RBUTTON;
    }

    if (!SystemParametersInfo(SPI_GETWHEELSCROLLLINES, 0, &m_nWheelScrollLines, 0)) {
        m_nWheelScrollLines = 3;
    }

    field_16C = 0;
    field_170 = WM_MOUSEWHEEL;

    HWND hWnd = FindWindowA("MouseZ", "Magellan MSWHEEL");
    field_170 = RegisterWindowMessageA("MSWHEEL_ROLLMSG");

    UINT v1 = RegisterWindowMessageA("MSH_WHEELSUPPORT_MSG");
    UINT v2 = RegisterWindowMessageA("MSH_SCROLL_LINES_MSG");
    if (v1 != 0) {
        field_16C = SendMessage(hWnd, v1, 0, 0);
    } else {
        field_16C = 0;
    }

    int scrollLines;
    if (v2 != 0) {
        scrollLines = SendMessage(hWnd, v2, 0, 0);
    } else {
        scrollLines = 3;
    }

    if (hWnd != NULL && field_16C != 0) {
        m_nWheelScrollLines = scrollLines;
    }

    m_bInMouseWheelQueue = FALSE;
    field_1932 = 0;
    m_bAIStale = TRUE;
    m_bDisplayStale = FALSE;
    m_bPointerUpdated = FALSE;
    m_bEngineActive = FALSE;
    m_bInAsynchronousUpdate = FALSE;
    field_4C = 0;
    m_bExitRSThread = FALSE;
    m_bExitMainAIThread = FALSE;
    field_50 = 0;
    m_bExitMessageThread = FALSE;
    m_ptPointer.x = 0;
    m_ptPointer.y = 0;
    m_eventTimer = NULL;
    field_B4 = 0;
    m_hRSThread = NULL;
    m_hMusicThread = NULL;
    m_bExitMusicThread = FALSE;
    nAUCounter = 0;
    field_70 = 0;
    field_BC = 0;
    field_C0 = 0;
    pActiveEngine = NULL;
    m_pStartingEngine = NULL;

    srand(static_cast<unsigned int>(time(NULL)));
    rand();
}

// 0x790860
void CChitin::SelectEngine(CWarp* pNewEngine)
{
    CVidMode* pPrevVidMode = NULL;
    if (pNewEngine != NULL) {
        EnterCriticalSection(&field_3AC);

        m_bEngineActive = FALSE;
        if (pActiveEngine != NULL) {
            pActiveEngine->EngineDeactivated();

            if (pActiveEngine->pVidMode != NULL) {
                pPrevVidMode = pActiveEngine->pVidMode;
                pActiveEngine->pVidMode->DeactivateVideoMode(pNewEngine->pVidMode);
            }

            EnterCriticalSection(&(s_mouseWheelLock.cs));
            if (!m_bInMouseWheelQueue) {
                m_bInMouseWheelQueue = TRUE;
                m_lMouseWheel.RemoveAll();
                m_bInMouseWheelQueue = FALSE;
            }
            LeaveCriticalSection(&(s_mouseWheelLock.cs));

            m_mouseLDblClickCount = m_mouseDblClickTime;
            GetAsyncKeyState(m_mouseLButton);

            m_mouseRDblClickCount = m_mouseDblClickTime;
            GetAsyncKeyState(m_mouseRButton);

            m_mouseMDblClickCount = m_mouseDblClickTime;
            GetAsyncKeyState(VK_MBUTTON);

            SHORT nKeys = pNewEngine->GetNumVirtualKeys();
            if (nKeys > 0) {
                CKeyInfo* keys = pNewEngine->GetVirtualKeys();
                for (SHORT nKey = 0; nKey < nKeys; nKey++) {
                    keys[nKey].m_repeatCount = GetAsyncKeyState(keys[nKey].m_keyCode) != 0;
                }
            }
        }

        pNewEngine->pLastEngine = pActiveEngine;
        pActiveEngine = pNewEngine;
        pActiveEngine->pVidMode->ActivateVideoMode(pPrevVidMode, cWnd.GetSafeHwnd(), m_bFullscreen);
        cVideo.cVidBlitter.Init();
        pActiveEngine->EngineActivated();

        m_bEngineActive = TRUE;
        LeaveCriticalSection(&field_3AC);
    }
}

// 0x790E10
void CChitin::TranslateType(int nType, CString& sRes)
{
    switch (nType) {
    case 1:
        sRes = "BMP";
        break;
    case 4:
        sRes = "WAV";
        break;
    case 5:
        sRes = "WFX";
        break;
    case 6:
        sRes = "PLT";
        break;
    case 1000:
        sRes = "BAM";
        break;
    case 1003:
        sRes = "TIS";
        break;
    case 1004:
        sRes = "MOS";
        break;
    case 1100:
        sRes = "BAH";
        break;
    default:
        sRes = "RES";
        break;
    }
}

// 0x790EF0
int CChitin::TranslateType(const CString& sRes)
{
    if (sRes.CompareNoCase("TIS") == 0)
        return 1003;
    if (sRes.CompareNoCase("BAM") == 0)
        return 1000;
    if (sRes.CompareNoCase("BAH") == 0)
        return 1100;
    if (sRes.CompareNoCase("BMP") == 0)
        return 1;
    if (sRes.CompareNoCase("MOS") == 0)
        return 1004;
    if (sRes.CompareNoCase("WAV") == 0)
        return 4;
    if (sRes.CompareNoCase("WFX") == 0)
        return 5;
    if (sRes.CompareNoCase("PLT") == 0)
        return 6;

    // miss path: exe 0x790FD0 neg eax / 0x790FD2 sbb eax,eax (compare!=0
    // sets CF via neg -> sbb yields -1) / 0x790FD5 and al,0xfa ->
    // 0xFFFFFFFA / 0x790FD7 add eax,6 wraps to 0 (the same tail yields 6
    // on the PLT hit, where neg clears CF and sbb yields 0)
    return 0;
}

// 0x790FE0
int CChitin::InitApplication(HINSTANCE hInstance, int nCmdShow)
{
    CString sIcon = GetIconRes();

    WNDCLASSEXA wc = { 0 };
    wc.cbSize = sizeof(wc);
    wc.style = WS_EX_TOPMOST;
    wc.lpfnWndProc = WndProc;
    wc.hInstance = hInstance;
    if (sIcon.Compare("") != 0) {
        wc.hIcon = LoadIconA(hInstance, sIcon);
    }
    wc.hCursor = LoadCursorA(NULL, IDC_ARROW);
    wc.hbrBackground = reinterpret_cast<HBRUSH>(GetStockObject(4));
    wc.lpszClassName = "ChitinClass";

    if (!RegisterClassExA(&wc)) {
        return 0;
    }

    m_hInstance = hInstance;

    if (cVideo.m_bIs3dAccelerated) {
        if (!Init3d()) {
            // iwd2r: the 3D mode is refused and the 2D path taken (spec 4.3).
            cVideo.m_bIs3dAccelerated = FALSE;
        }
    }

    int rc = InitGraphics();
    if (rc != 0) {
        LoadOptions();
    }

    return rc;
}

// 0x791150
BOOL CChitin::InitGraphics()
{
    if (m_ptScreen.x < 0 || m_ptScreen.x >= GetSystemMetrics(SM_CXFULLSCREEN) - CVideo::SCREENWIDTH) {
        m_ptScreen.x = (GetSystemMetrics(SM_CXFULLSCREEN) - CVideo::SCREENWIDTH) / 2;
    }

    if (m_ptScreen.y < 0 || m_ptScreen.y >= GetSystemMetrics(SM_CYFULLSCREEN) - CVideo::SCREENHEIGHT) {
        m_ptScreen.y = (GetSystemMetrics(SM_CYFULLSCREEN) - CVideo::SCREENHEIGHT) / 2;
    }

    HWND hWnd = CreateWindowExA(WS_EX_TOPMOST,
        "ChitinClass",
        m_sGameName,
        WS_POPUP | WS_VISIBLE | WS_CLIPSIBLINGS | WS_CLIPCHILDREN | WS_SYSMENU,
        m_ptScreen.x,
        m_ptScreen.y,
        GetSystemMetrics(SM_CXSCREEN),
        GetSystemMetrics(SM_CYSCREEN),
        NULL,
        NULL,
        m_hInstance,
        NULL);
    if (dwPlatformId == VER_PLATFORM_WIN32_NT) {
        HMODULE hKernel32 = GetModuleHandleA("Kernel32");
        if (hKernel32 != NULL) {
            typedef BOOL(__stdcall SetProcessAffinityMaskFunc)(HANDLE, DWORD);

            SetProcessAffinityMaskFunc* pfnSetProcessAffinityMask = reinterpret_cast<SetProcessAffinityMaskFunc*>(GetProcAddress(hKernel32, "SetProcessAffinityMask"));
            if (pfnSetProcessAffinityMask != NULL) {
                // exe 0x79124a pushes 0x1F0FFF -- the old-SDK
                // PROCESS_ALL_ACCESS value; modern SDK headers widen the
                // macro to 0x1FFFFF, so pin the literal to keep the access
                // mask identical to the exe.
                HANDLE hProcess = OpenProcess(0x1F0FFF, FALSE, GetCurrentProcessId());
                pfnSetProcessAffinityMask(hProcess, 1);
                CloseHandle(hProcess);
            }
        }
    }

    if (hWnd == NULL) {
        return FALSE;
    }

    cWnd.Attach(hWnd);

    if (!InitializeServices(hWnd)) {
        return FALSE;
    }

    UpdateWindow(hWnd);
    SetCursor(NULL);

    return TRUE;
}

// 0x7912B0
void CChitin::EnginesGameInit()
{
    POSITION pos = lEngines.GetHeadPosition();
    while (pos != NULL) {
        CWarp* pEngine = static_cast<CWarp*>(lEngines.GetNext(pos));
        if (pEngine != NULL) {
            pEngine->EngineGameInit();
        }
    }
}

// 0x7912D0
void CChitin::EnginesGameUninit()
{
    POSITION pos = lEngines.GetHeadPosition();
    while (pos != NULL) {
        CWarp* pEngine = static_cast<CWarp*>(lEngines.GetNext(pos));
        if (pEngine != NULL) {
            pEngine->EngineGameUninit();
        }
    }
}

// 0x7912F0
BOOLEAN CChitin::OnAltEnter(BOOLEAN bSave)
{
    if (m_bFullscreen) {
        if (field_E4) {
            return TRUE;
        }
    } else {
        RECT rect;
        GetWindowRect(cWnd.GetSafeHwnd(), &rect);
        m_ptScreen.x = rect.left;
        m_ptScreen.y = rect.top;
    }

    field_F8 = 1;
    m_bReInitializing = TRUE;
    WaitForAIUpdate(this);

    // DEVIATION: see OnAltTab.
    if (pActiveEngine != NULL && !cProgressBar.m_bProgressBarActivated) {
        pActiveEngine->EngineDeactivated();
    }

    INT nCurrentSong = cSoundMixer.m_nCurrentSong;
    cSoundMixer.StopMusic(TRUE);

    CVidMode* pCurrentVidMode = cVideo.m_pCurrentVidMode;
    field_142 = 0;

    cSoundMixer.CleanUp();
    cVideo.CleanUp();

    HWND hWnd = cWnd.Detach();
    DestroyWindow(hWnd);

    int nBpp = CUtil::GetCurrentBitsPerPixels();
    if (nBpp != 16 && nBpp != 24 && nBpp != 32) {
        CString s;
        s.LoadStringA(GetIDSInvalidVideoMode());
        MessageBoxA(NULL, s, m_sGameName, 0);
        ShutDown(-1, NULL, NULL);
        return FALSE;
    }

    FlipFullScreenMode(bSave);

    cVideo.m_pCurrentVidMode = pCurrentVidMode;
    if (!InitGraphics()) {
        ShutDown(-1, NULL, NULL);
        return FALSE;
    }

    SetSoundVolumes();
    cSoundMixer.StartSong(nCurrentSong, 1);

    if (cDimm.m_bCDSwitchActivated) {
        SetCDSwitchActivateEngine(TRUE);
    } else if (cProgressBar.m_bProgressBarActivated) {
        SetProgressBarActivateEngine(TRUE);
    } else {
        if (pActiveEngine != NULL) {
            pActiveEngine->EngineActivated();
        }
    }

    Resume();
    field_F8 = 0;

    return TRUE;
}

// 0x7914D0
void CChitin::OnAltTab(HWND hWnd, BOOL a2)
{
    if (a2 == 1) {
        field_1C4A = 1;
        if (pActiveEngine != NULL) {
            CVidMode* pVidMode = pActiveEngine->pVidMode;
            if (pVidMode != NULL) {
                field_F8 = 1;
                if (cVideo.m_bIs3dAccelerated) {
                    if (m_bFullscreen) {
                        cVideo.m_pCurrentVidMode = pVidMode;
                        cVideo.Initialize3d(hWnd, TRUE, 1);
                    }
                } else {
                    pVidMode->RestoreSurfaces();
                }
                field_F8 = 0;

                if (cDimm.m_bCDSwitchActivated) {
                    SetCDSwitchActivateEngine(TRUE);
                    Resume();
                    byte_8FB950 = 0;
                } else if (cProgressBar.m_bProgressBarActivated) {
                    SetProgressBarActivateEngine(TRUE);
                    Resume();
                    byte_8FB950 = 0;
                } else {
                    if (pActiveEngine != NULL) {
                        pActiveEngine->EngineActivated();
                    }
                    Resume();
                    byte_8FB950 = 0;
                }
            }
        }
    } else {
        byte_8FB950 = 1;
        field_1C4A = 0;
        m_bReInitializing = TRUE;
        WaitForAIUpdate(this);

        // DEVIATION: the exe deactivates the screen also while something
        // loads, and never activates it again for that (above). The world
        // screen then uses an area the AI thread is still making or deleting.
        if (pActiveEngine != NULL && !cProgressBar.m_bProgressBarActivated) {
            pActiveEngine->EngineDeactivated();
        }

        if (cVideo.m_bIs3dAccelerated) {
            if (m_bFullscreen) {
                cVideo.CleanUp();
                CloseWindow(hWnd);
            }
        }
    }
}

// 0x78EBA0
void CChitin::RegisterThread()
{
    // __FILE__: C:\Projects\Icewind2\src\chitin\Chitin.cpp
    // __LINE__: 670
    UTIL_ASSERT(m_nThreads < CHITIN_MAX_THREADS);

    m_dwThreadIds[m_nThreads] = GetCurrentThreadId();

    HANDLE hProcess = GetCurrentProcess();
    HANDLE hThread = GetCurrentThread();
    if (DuplicateHandle(hProcess, hThread, hProcess, &(m_hThreadHandles[m_nThreads]), 0, TRUE, DUPLICATE_SAME_ACCESS)) {
        m_nThreads++;
    }
}

// 0x78EC20
void CChitin::SuspendThreads()
{
    DWORD currentThreadId = GetCurrentThreadId();
    for (USHORT k = 0; k < m_nThreads; k++) {
        if (m_dwThreadIds[k] != currentThreadId) {
            SuspendThread(m_hThreadHandles[k]);
        }
    }

#ifndef _WIN32
    // DEVIATION: here SuspendThread cannot stop another thread
    // (platform/threads.cpp), and UtilAssert, the only caller, frees the
    // video next. An assertion on the AI thread crashed the frame under way
    // before its message was written. That frame is waited for, and none
    // starts any more: the process ends.
    static const platform::frame_gate::Hold* const pHold = new platform::frame_gate::Hold();
    pHold->WaitForFrame(2000);
#endif
}

// 0x78EC70
void CChitin::AddEngine(CWarp* pNewEngine)
{
    if (pNewEngine != NULL) {
        lEngines.AddTail(pNewEngine);
    }
}

// 0x78EC90
CRes* CChitin::AllocResObject(int nType)
{
    switch (nType) {
    case 1:
        return new CResBitmap();
    case 4:
        return new CResWave();
    case 5:
        return new CResBinary();
    case 6:
        return new CResPLT();
    case 1000:
        return new CResCell();
    case 1004:
        return new CResMosaic();
    case 1100:
        return new CResCellHeader();
    case 1003:
        return new CResTile();
    default:
        return new CRes();
    }
}

// DEVIATION: closing the window closes the game. 0x78EF57 and 0x78EFE1 always
// ask first; Program Options/Close Question=on does it too. What is no
// question, a full disk's message, is shown either way.
static int CloseAnswer(const CString& sText, const char* sCaption, DWORD dwFlags)
{
    if (!platform::window::g_closeQuestion && (dwFlags & 0xF) == MB_YESNO) {
        return IDYES;
    }

    return MessageBoxA(NULL, sText, sCaption, dwFlags);
}

// 0x78EEF0
int CChitin::AskCloseConfirmation()
{
    CString sCloseConfirmation;
    GetCloseConfirmationStr(sCloseConfirmation);

    DWORD dwFlags = GetCloseConfirmationFlags();

    int iResult;
    if (m_bFullscreen) {
        field_F8 = 1;
        m_bReInitializing = TRUE;
        WaitForAIUpdate(this);

        // DEVIATION: see OnAltTab.
        if (pActiveEngine != NULL && !cProgressBar.m_bProgressBarActivated) {
            pActiveEngine->EngineDeactivated();
        }

        INT nSong = cSoundMixer.m_nCurrentSong;
        cSoundMixer.StopMusic(TRUE);

        CVidMode* pVidMode = cVideo.m_pCurrentVidMode;
        field_142 = 0;

        cSoundMixer.CleanUp();
        cVideo.CleanUp();

        DestroyWindow(cWnd.Detach());

        iResult = CloseAnswer(sCloseConfirmation, m_sGameName, dwFlags);
        if (iResult == IDNO || iResult == IDCANCEL) {
            cVideo.m_pCurrentVidMode = pVidMode;

            if (!InitGraphics()) {
                ShutDown(-1, NULL, NULL);
                return IDYES;
            }

            SetSoundVolumes();
            cSoundMixer.StartSong(nSong, 0x1);

            if (cDimm.m_bCDSwitchActivated) {
                SetCDSwitchActivateEngine(TRUE);
            } else if (cProgressBar.m_bProgressBarActivated) {
                SetProgressBarActivateEngine(TRUE);
            } else {
                if (pActiveEngine != NULL) {
                    pActiveEngine->EngineActivated();
                }
            }

            Resume();
            field_F8 = 0;
        } else {
            ShutDown(-1, NULL, NULL);
        }
    } else {
        m_bReInitializing = TRUE;
        iResult = CloseAnswer(sCloseConfirmation, m_sGameName, dwFlags);
        Resume();
    }

    return iResult;
}

// 0x78FC90
void CChitin::DestroyServices()
{
    DWORD dwSuspendCount;

    // NOTE: Uninline.
    cImm.CleanUp();

    m_bExitRSThread = TRUE;
    if (m_hRSThread != NULL) {
        do {
            dwSuspendCount = ResumeThread(m_hRSThread);
            if (dwSuspendCount == -1) {
                GetLastError();
                break;
            }
        } while (dwSuspendCount > 1);
    }

    m_bExitMessageThread = TRUE;
    if (m_hMessageThread != NULL) {
        do {
            dwSuspendCount = ResumeThread(m_hMessageThread);
            if (dwSuspendCount == -1) {
                GetLastError();
                break;
            }
        } while (dwSuspendCount > 1);
    }

    m_bExitMainAIThread = TRUE;
    if (m_hMainAIThread != NULL) {
        do {
            dwSuspendCount = ResumeThread(m_hMainAIThread);
            if (dwSuspendCount == -1) {
                GetLastError();
                break;
            }
        } while (dwSuspendCount > 1);
    }

    // DEVIATION: see StopMusicThread. The exe sets the flag here and goes on.
    StopMusicThread(this);

    field_142 = 0;
    cSoundMixer.CleanUp();
    cVideo.CleanUp();

    // NOTE: Ugly, probably `CVideo` has additional `CleanUp`-like method
    // inlined into destructor.
    //
    // iwd2r: was `cVideo.~CVideo();`, which ~CChitin repeats: undefined
    // behaviour that freed the double-size buffer twice on exit at 1600x1200
    // and 2048x1536.
    cVideo.ReleaseResources();

    for (USHORT nIndex = 0; nIndex < m_nThreads; nIndex++) {
        CloseHandle(m_hThreadHandles[nIndex]);
    }
}

// 0x78F0E0
void CChitin::AsynchronousUpdate(UINT nTimerID, UINT uMsg, DWORD dwUser, DWORD dw1, DWORD dw2)
{
    LONG nTicks = 0;
    CSingleLock positionLock(&m_csPointerPosition, FALSE);

    if (!m_bReInitializing) {
        nAUCounter++;

        if (field_4C && !m_bExitRSThread) {
            cDimm.ResumeServicing();
        }

        m_nAIElasped++;

        DWORD nTickCount = GetTickCount();
        if (nTickCount - m_nTickCount > 1000) {
            m_nAIPerSec = m_nAIElasped;
            m_nAIElasped = 0;
            m_nTickCount = nTickCount;
        }

        if (m_bEngineActive && pActiveEngine != NULL) {
            EnterCriticalSection(&(s_mouseWheelLock.cs));
            if (!m_bInMouseWheelQueue) {
                m_bInMouseWheelQueue = TRUE;

                WPARAM wParam;
                LONG nDelta = 0;

                if (!m_lMouseWheel.IsEmpty()) {
                    do {
                        wParam = reinterpret_cast<WPARAM>(m_lMouseWheel.RemoveHead());
                        nDelta += static_cast<SHORT>(wParam >> 16);
                    } while (!m_lMouseWheel.IsEmpty());
                } else {
                    wParam = 0;
                }

                BOOL bForward;
                LONG nRemainder;
                if (nDelta < 0) {
                    bForward = FALSE;
                    nTicks = -nDelta / WHEEL_DELTA;
                    nRemainder = -(-nDelta % WHEEL_DELTA);
                } else {
                    bForward = TRUE;
                    nTicks = nDelta / WHEEL_DELTA;
                    nRemainder = nDelta % WHEEL_DELTA;
                }

                if (nRemainder != 0) {
                    m_lMouseWheel.AddTail(reinterpret_cast<void*>(MAKEWPARAM(LOWORD(wParam), nRemainder)));
                }

                m_bInMouseWheelQueue = FALSE;
                LeaveCriticalSection(&(s_mouseWheelLock.cs));

                if (nTicks > 0) {
                    if (pActiveEngine->CheckMouseWheel()) {
                        pActiveEngine->OnMouseWheel(bForward,
                            nTicks,
                            m_nWheelScrollLines,
                            wParam);
                    }
                }
            } else {
                LeaveCriticalSection(&(s_mouseWheelLock.cs));
            }

            CVidMode* pVidMode = GetCurrentVideoMode();

            CPoint pt;
            GetCursorPos(&pt);
            if (m_bFullscreen || PtInRect(&field_E8, pt)) {
                ScreenToClient(cWnd, &pt);

                if (!field_F9
                    || m_bFullscreen
                    || (pt.x != 0
                        && pt.x != CVideo::SCREENWIDTH - 1
                        && pt.y != 0
                        && pt.y != CVideo::SCREENHEIGHT - 1)) {
                    if (pVidMode != NULL) {
                        pVidMode->m_bPointerInside = TRUE;
                    }
                } else {
                    pt.x = -1;
                    pt.y = -1;

                    if (pVidMode != NULL) {
                        pVidMode->m_bPointerInside = FALSE;
                    }
                }

                if (pt.x == m_ptPointer.x && pt.y == m_ptPointer.y) {
                    if (nTicks > 0) {
                        if (pActiveEngine->CheckMouseMove()) {
                            pActiveEngine->OnMouseMove(pt);
                        }
                    }
                } else {
                    positionLock.Lock();
                    m_ptPointer = pt;
                    positionLock.Unlock();

                    m_bPointerUpdated = FALSE;

                    if (pActiveEngine->CheckMouseMove()) {
                        pActiveEngine->OnMouseMove(pt);
                    }
                }
            } else {
                if (field_F9 && (pt.x == 0 || pt.x == m_nScreenWidth - 1)) {
                    // 0x78F328: the right edge of the desktop becomes the right
                    // edge of the game screen, which is what scrolls the area.
                    if (pt.x == m_nScreenWidth - 1) {
                        pt.x = CVideo::SCREENWIDTH - 1;
                    }

                    if (pVidMode != NULL) {
                        pVidMode->m_bPointerInside = TRUE;
                    }
                    pt.y = pt.y * (CVideo::SCREENHEIGHT - 1) / (m_nScreenHeight - 1);
                } else if (field_F9 && (pt.y == 0 || pt.y == m_nScreenHeight - 1)) {
                    pt.x = pt.x * (CVideo::SCREENWIDTH - 1) / (m_nScreenWidth - 1);
                    if (pt.y == m_nScreenHeight - 1) {
                        pt.y = CVideo::SCREENHEIGHT - 1;
                    }

                    if (pVidMode != NULL) {
                        pVidMode->m_bPointerInside = TRUE;
                    }
                } else {
                    pt.x = -1;
                    pt.y = -1;

                    if (pVidMode != NULL) {
                        pVidMode->m_bPointerInside = FALSE;
                    }
                }

                if (pt.x == m_ptPointer.x && pt.y == m_ptPointer.y) {
                    if (nTicks > 0) {
                        if (pActiveEngine->CheckMouseMove()) {
                            pActiveEngine->OnMouseMove(pt);
                        }
                    }
                } else {
                    positionLock.Lock();
                    m_ptPointer = pt;
                    positionLock.Unlock();

                    // 0x78F3D3: outside the window m_bPointerUpdated stays as it is.

                    if (pActiveEngine->CheckMouseMove()) {
                        pActiveEngine->OnMouseMove(pt);
                    }
                }
            }

            if (pActiveEngine->CheckSystemKeyCtrl()) {
                if (GetAsyncKeyState(VK_CONTROL)) {
                    pActiveEngine->SetSystemKeyCtrl(TRUE);
                } else {
                    pActiveEngine->SetSystemKeyCtrl(FALSE);
                }
            }

            if (pActiveEngine->CheckSystemKeyShift()) {
                if (GetAsyncKeyState(VK_SHIFT)) {
                    pActiveEngine->SetSystemKeyShift(TRUE);
                } else {
                    pActiveEngine->SetSystemKeyShift(FALSE);
                }
            }

            SHORT nMenuState = GetAsyncKeyState(VK_MENU);
            if (pActiveEngine->CheckSystemKeyMenu()) {
                if (nMenuState) {
                    pActiveEngine->SetSystemKeyMenu(TRUE);
                } else {
                    pActiveEngine->SetSystemKeyMenu(FALSE);
                }
            }

            if (pActiveEngine->CheckSystemKeyCapsLock()) {
                if ((field_FE & 1) != 0) {
                    pActiveEngine->SetSystemKeyCapsLock(TRUE);
                } else {
                    pActiveEngine->SetSystemKeyCapsLock(FALSE);
                }
            }

            if (pActiveEngine->CheckSystemKeyMenu() || nMenuState == 0) {
                if (m_ptPointer.x != -1) {
                    if (pActiveEngine->CheckMouseLButton()) {
                        SHORT nLButtonState = GetAsyncKeyState(m_mouseLButton);
                        m_mouseLDblClickCount++;

                        if (m_bMouseLButtonDown) {
                            if (nLButtonState >= 0) {
                                m_bMouseLButtonDown = FALSE;
                                pActiveEngine->OnLButtonUp(m_ptPointer);
                            }
                        } else {
                            if (nLButtonState >= 0) {
                                if ((nLButtonState & 1) != 0) {
                                    if (m_mouseLDblClickCount >= m_mouseDblClickTime
                                        || abs(m_ptPointer.x - m_mouseLDblClickPoint.x) > m_mouseDblClickSize.cx / 2
                                        || abs(m_ptPointer.y - m_mouseLDblClickPoint.y) > m_mouseDblClickSize.cy / 2) {
                                        pActiveEngine->OnLButtonDown(m_ptPointer);
                                        m_mouseLDblClickPoint = m_ptPointer;
                                        m_mouseLDblClickCount = 0;
                                    } else {
                                        pActiveEngine->OnLButtonDblClk(m_ptPointer);
                                        m_mouseLDblClickCount = m_mouseDblClickTime;
                                    }

                                    pActiveEngine->OnLButtonUp(m_ptPointer);
                                }
                            } else {
                                m_bMouseLButtonDown = TRUE;
                                if (m_mouseLDblClickCount >= m_mouseDblClickTime
                                    || abs(m_ptPointer.x - m_mouseLDblClickPoint.x) > m_mouseDblClickSize.cx / 2
                                    || abs(m_ptPointer.y - m_mouseLDblClickPoint.y) > m_mouseDblClickSize.cy / 2) {
                                    pActiveEngine->OnLButtonDown(m_ptPointer);
                                    m_mouseLDblClickPoint = m_ptPointer;
                                    m_mouseLDblClickCount = 0;
                                } else {
                                    pActiveEngine->OnLButtonDblClk(m_ptPointer);
                                    m_mouseLDblClickCount = m_mouseDblClickTime;
                                }
                            }
                        }
                    }

                    if (pActiveEngine->CheckMouseRButton()) {
                        SHORT nRButtonState = GetAsyncKeyState(m_mouseRButton);
                        m_mouseRDblClickCount++;

                        if (m_bMouseRButtonDown) {
                            if (nRButtonState >= 0) {
                                m_bMouseRButtonDown = FALSE;
                                pActiveEngine->OnRButtonUp(m_ptPointer);
                            }
                        } else {
                            if (nRButtonState >= 0) {
                                if ((nRButtonState & 1) != 0) {
                                    if (m_mouseRDblClickCount >= m_mouseDblClickTime
                                        || abs(m_ptPointer.x - m_mouseRDblClickPoint.x) > m_mouseDblClickSize.cx / 2
                                        || abs(m_ptPointer.y - m_mouseRDblClickPoint.y) > m_mouseDblClickSize.cy / 2) {
                                        pActiveEngine->OnRButtonDown(m_ptPointer);
                                        m_mouseRDblClickPoint = m_ptPointer;
                                        m_mouseRDblClickCount = 0;
                                    } else {
                                        pActiveEngine->OnRButtonDblClk(m_ptPointer);
                                        m_mouseRDblClickCount = m_mouseDblClickTime;
                                    }

                                    pActiveEngine->OnRButtonUp(m_ptPointer);
                                }
                            } else {
                                m_bMouseRButtonDown = TRUE;
                                if (m_mouseRDblClickCount >= m_mouseDblClickTime
                                    || abs(m_ptPointer.x - m_mouseRDblClickPoint.x) > m_mouseDblClickSize.cx / 2
                                    || abs(m_ptPointer.y - m_mouseRDblClickPoint.y) > m_mouseDblClickSize.cy / 2) {
                                    pActiveEngine->OnRButtonDown(m_ptPointer);
                                    m_mouseRDblClickPoint = m_ptPointer;
                                    m_mouseRDblClickCount = 0;
                                } else {
                                    pActiveEngine->OnRButtonDblClk(m_ptPointer);
                                    m_mouseRDblClickCount = m_mouseDblClickTime;
                                }
                            }
                        }
                    }

                    if (pActiveEngine->CheckMouseMButton()) {
                        SHORT nMButtonState = GetAsyncKeyState(VK_MBUTTON);
                        m_mouseMDblClickCount++;

                        if (m_bMouseMButtonDown) {
                            if (nMButtonState >= 0) {
                                m_bMouseMButtonDown = FALSE;
                                pActiveEngine->OnMButtonUp(m_ptPointer);
                            }
                        } else {
                            if (nMButtonState >= 0) {
                                if ((nMButtonState & 1) != 0) {
                                    if (m_mouseMDblClickCount >= m_mouseDblClickTime
                                        || abs(m_ptPointer.x - m_mouseMDblClickPoint.x) > m_mouseDblClickSize.cx / 2
                                        || abs(m_ptPointer.y - m_mouseMDblClickPoint.y) > m_mouseDblClickSize.cy / 2) {
                                        pActiveEngine->OnMButtonDown(m_ptPointer);
                                        m_mouseMDblClickPoint = m_ptPointer;
                                        m_mouseMDblClickCount = 0;
                                    } else {
                                        pActiveEngine->OnMButtonDblClk(m_ptPointer);
                                        m_mouseMDblClickCount = m_mouseDblClickTime;
                                    }

                                    pActiveEngine->OnMButtonUp(m_ptPointer);
                                }
                            } else {
                                m_bMouseMButtonDown = TRUE;
                                if (m_mouseMDblClickCount >= m_mouseDblClickTime
                                    || abs(m_ptPointer.x - m_mouseMDblClickPoint.x) > m_mouseDblClickSize.cx / 2
                                    || abs(m_ptPointer.y - m_mouseMDblClickPoint.y) > m_mouseDblClickSize.cy / 2) {
                                    pActiveEngine->OnMButtonDown(m_ptPointer);
                                    m_mouseMDblClickPoint = m_ptPointer;
                                    m_mouseMDblClickCount = 0;
                                } else {
                                    pActiveEngine->OnMButtonDblClk(m_ptPointer);
                                    m_mouseMDblClickCount = m_mouseDblClickTime;
                                }
                            }
                        }
                    }
                }

                // 0x78F5F4: Alt held on an engine without the Alt key skips the
                // virtual keys as well as the mouse buttons.
                SHORT nKeys = pActiveEngine->GetNumVirtualKeys();
                SHORT nKeysFlags = 0;
                if (nKeys > 0) {
                    CKeyInfo* pKeys = pActiveEngine->GetVirtualKeys();
                    BYTE* pKeysFlags = pActiveEngine->GetVirtualKeysFlags();

                    for (SHORT nKey = 0; nKey < nKeys; nKey++) {
                        SHORT nState = GetAsyncKeyState(pKeys[nKey].m_keyCode);
                        if (nState == 0) {
                            pKeys[nKey].m_repeatCount = 0;
                        } else if (nState == SHRT_MIN) {
                            pKeys[nKey].m_repeatCount++;
                        } else {
                            BOOL bFirstPress = pKeys[nKey].m_repeatCount == 0;
                            pKeys[nKey].m_repeatCount++;
                            if (bFirstPress) {
                                pKeysFlags[nKeysFlags++] = pKeys[nKey].m_keyCode;
                            } else {
                                if (pKeys[nKey].m_repeatCount >= pKeys[nKey].m_repeatDelay
                                    && ((pKeys[nKey].m_repeatCount - pKeys[nKey].m_repeatDelay) % pKeys[nKey].m_repeatRate) == 0) {
                                    pKeysFlags[nKeysFlags++] = pKeys[nKey].m_keyCode;
                                }
                            }

                            if ((nState & 0x8000) == 0) {
                                pKeys[nKey].m_repeatCount = 0;
                            }
                        }
                    }

                    if (nKeysFlags != 0) {
                        pActiveEngine->OnKeyDown(nKeysFlags);
                    }
                }
            }

            pActiveEngine->TimerUpdate();
            pActiveEngine->TimerAsynchronousUpdate();
        }
    }
}

// #guess
// 0x78FDE0
CWnd* CChitin::GetWnd()
{
    return &cWnd;
}

// 0x790570
void CChitin::Resume()
{
    m_mouseLDblClickCount = m_mouseDblClickTime;
    GetAsyncKeyState(m_mouseLButton);

    m_mouseRDblClickCount = m_mouseDblClickTime;
    GetAsyncKeyState(m_mouseRButton);

    m_mouseMDblClickCount = m_mouseDblClickTime;
    GetAsyncKeyState(VK_MBUTTON);

    if (pActiveEngine != NULL) {
        SHORT nKeys = pActiveEngine->GetNumVirtualKeys();
        if (nKeys > 0) {
            CKeyInfo* keys = pActiveEngine->GetVirtualKeys();
            for (SHORT nKey = 0; nKey < nKeys; nKey++) {
                keys[nKey].m_repeatCount = GetAsyncKeyState(keys[nKey].m_keyCode) != 0;
            }
        }
    }

    m_bReInitializing = FALSE;
}

// #not-binary-identical
// 0x790600
void CChitin::ReadIniFiles()
{
    CString temp;
    char buffer[256];

    if (field_4C == 0) {
        GetPrivateProfileStringA("Alias", "HD0:", "", buffer, sizeof(buffer), GetIniFileName());
        if (strlen(buffer) == 0) {
            temp = "path:=.\\";

            CAlias* alias = new CAlias(temp);
            if (!lAliases.AddAlias(alias)) {
                delete alias;
            }
        } else {
            temp = "HD0:=";
            temp += buffer;
            temp.MakeLower();

            CAlias* alias = new CAlias(temp);
            if (!lAliases.AddAlias(alias)) {
                delete alias;
            }

            for (unsigned char cd = 1;; cd++) {
                temp.Format("CD%d:", cd);

                memset(buffer, 0, sizeof(buffer));
                GetPrivateProfileStringA("Alias", temp, "", buffer, sizeof(buffer), GetIniFileName());
                if (strlen(buffer) == 0) {
                    break;
                }

                temp += "=";
                temp += buffer;
                temp.MakeLower();

                CAlias* alias = new CAlias(temp);
                if (!lAliases.AddAlias(alias)) {
                    delete alias;
                }
            }
        }
    }
}

// 0x78E6E0
DWORD CChitin::GetIDSInvalidVideoMode()
{
    return 0;
}

// 0x78E6E0
DWORD CChitin::GetIDSOpenGLDll()
{
    return 0;
}

// 0x78E6E0
DWORD CChitin::GetIDSExclusiveMode()
{
    return 0;
}

// 0x78E6E0
DWORD CChitin::GetIDSChoosePixelFormat()
{
    return 0;
}

// 0x78E6E0
DWORD CChitin::GetIDSSetPixelFormat()
{
    return 0;
}

// 0x78E6E0
DWORD CChitin::GetIDSSetGameResolution()
{
    return 0;
}

// 0x78E6E0
DWORD CChitin::GetIDSSetGameBitDepth()
{
    return 0;
}

// 0x78E6E0
DWORD CChitin::GetIDSBadDeskTopBitDepth()
{
    return 0;
}

// 0x78E6E0
DWORD CChitin::GetIDSWindowsFonts()
{
    return 0;
}

// 0x78E6F0
const CString& CChitin::GetIconRes()
{
    return ICON_RES_ID;
}

// 0x78E700
void CChitin::GetScreenShotFilePrefix(CString& szGameFileName)
{
    szGameFileName = DEFAULT_PRINTSCREEN_FILE_NAME;
}

// 0x78E720
void CChitin::SetProgressBar(BOOLEAN bEnabled, LONG nProgressBarCaption, INT nBytesCopied, INT nTotalBytes, BOOLEAN bTravel, LONG nParchmentCaption, BOOLEAN bWaiting, LONG nWaitingReason, BOOLEAN bDisplayMinibars, BOOLEAN bTimeoutCounter, DWORD nSecondsToTimeout)
{
}

// 0x78E6E0
BOOL CChitin::FontRectOutline()
{
    return FALSE;
}

// 0x799E60
void CChitin::SetProgressBarActivateEngine(BOOL bValue)
{
}

// 0x78E730
void CChitin::BroadcastMultiplayerProgressBarInfo()
{
}

// 0x78E740
void CChitin::SetCDSwitchStatus(BOOLEAN a1, BOOLEAN a2, BYTE a3, const CString& a4, BOOLEAN a5, BOOLEAN a6, BOOLEAN a7)
{
}

// 0x799E60
void CChitin::SetCDSwitchActivateEngine(BOOL bValue)
{
}

// 0x78E750
void CChitin::OnMultiplayerSessionOpen(CString& sJoinedGame, CString& sDroppedGame, CString& sLeftGame)
{
}

// 0x78E730
void CChitin::OnMultiplayerSessionToClose()
{
}

// 0x78E730
void CChitin::OnMultiplayerSessionClose()
{
}

// 0x778900
void CChitin::OnMultiplayerPlayerJoin(PLAYER_ID playerID, const CString& sPlayerName)
{
}

// 0x799E60
void CChitin::OnMultiplayerPlayerVisible(PLAYER_ID playerID)
{
}

// 0x778900
void CChitin::OnMultiplayerPlayerLeave(PLAYER_ID playerID, const CString& sPlayerName)
{
}

// 0x4051C0
BOOL CChitin::MessageCallback(BYTE* pData, DWORD dwSize)
{
    return FALSE;
}

// 0x78E760
BOOLEAN CChitin::GetGameSpyResponse(BYTE type, BYTE** pData, DWORD* dwSize)
{
    return FALSE;
}

// 0x78E770
BOOLEAN CChitin::FlipFullScreenMode(BOOLEAN bSave)
{
    BOOLEAN bNewFullscreen = !m_bFullscreen;
    m_bFullscreen = bNewFullscreen;
    m_nNextFullscreen = bNewFullscreen;
    return bNewFullscreen;
}

// 0x78E790
const char* CChitin::GetIniFileName()
{
    return "Chitin.ini";
}

// 0x78E7A0
const char* CChitin::GetKeyFileName()
{
    return "Chitin.key";
}

// 0x78E7B0
const char* CChitin::GetLogFileName()
{
    return "Chitin.log";
}

// 0x78E7C0
const char* CChitin::GetErrFileName()
{
    return "Chitin.err";
}

// 0x799E60
void CChitin::SaveBitsPerPixel(USHORT nBpp)
{
}

// 0x78E7D0
UINT CChitin::GetSavedBitsPerPixel()
{
    return GetPrivateProfileIntA("Program Options", "BitsPerPixel", CVideo::word_85DE2C, GetIniFileName());
}

// 0x78E800
BYTE CChitin::GetNumberSoundChannels()
{
    return 16;
}

// 0x78E810
void CChitin::UnloadFonts()
{
    CVidFont::UnloadAllFonts();
}

// 0x78E830
DWORD CChitin::GetCloseConfirmationFlags()
{
    return 0x24;
}

// 0x78E840
void CChitin::GetCloseConfirmationStr(CString& sString)
{
    sString = "";
}

// 0x78E840
void CChitin::GetGameSpyGameName(CString& sGameSpyName)
{
    sGameSpyName = "";
}

// 0x78E840
void CChitin::GetGameSpyCode(CString& sGameSpyCode)
{
    sGameSpyCode = "";
}

// 0x78E860
void CChitin::GetPanicCDStrings(CString& sMediaRemoved, CString& sPlaceCD, CString& sInDrive)
{
    sMediaRemoved = "";
    sPlaceCD = "";
    sInDrive = "";
}

// 0x78E730
void CChitin::OnMixerInitialize()
{
}

// 0x799E20
BOOL CChitin::Is3DSound(int nSoundChannel)
{
    return FALSE;
}

// 0x78E890
float CChitin::GetSoundReverbMix(int nSoundChannel, int nReverb)
{
    return 0.0;
}

// 0x78E6E0
LONG CChitin::GetMovieVolume()
{
    return 0;
}

// 0x78E6E0
BOOL CChitin::GetEAXActive()
{
    return FALSE;
}

// 0x4051C0
int CChitin::GetSoundEnvironment(EAXPRESET& preset, int environment)
{
    return EAX_ENVIRONMENT_GENERIC;
}

// 0x78E730
void CChitin::RedrawScreen()
{
}

// 0x78E820
WORD CChitin::GetMultiplayerGameSpyPort()
{
    return 0;
}

// 0x78E820
WORD CChitin::GetMultiplayerDirectPlayPort()
{
    return 0;
}

// 0x799E60
void CChitin::SetRenderCount(BYTE nCount)
{
}

// 0x78E730
void CChitin::LoadOptions()
{
}

// 0x78E730
void CChitin::PreLoadFonts()
{
}

// 0x78E730
void CChitin::SetSoundVolumes()
{
}

// 0x7909C0
void CChitin::ShutDown(int nLineNumber, const char* szFileName, const char* text)
{
    CString sString;

    if (!field_1932) {
        field_1932 = TRUE;

        m_bReInitializing = TRUE;
        if (field_BC != 0) {
            field_BC = timeKillEvent(field_BC);
        }
        timeEndPeriod(field_C0);

        // DEVIATION: wait for the AI thread before the engines go (see
        // WaitForMainAIThread).
        WaitForMainAIThread(this);

        POSITION pos = lEngines.GetHeadPosition();
        while (pos != NULL) {
            CWarp* pEngine = static_cast<CWarp*>(lEngines.GetAt(pos));
            if (pEngine != NULL) {
                pEngine->EngineDestroyed();
            }

            lEngines.RemoveAt(pos);
            pos = lEngines.GetHeadPosition();
        }

        DestroyServices();

        if (nLineNumber != -1) {
            const char* szFileNameOnly = szFileName;
            if (strrchr(szFileName, '\\') != NULL) {
                szFileNameOnly = strrchr(szFileName, '\\') + 1;
            }

            if (text != NULL) {
                sString.Format("An Assertion failed in %s at line number %d \n Programmer says: %s",
                    szFileNameOnly,
                    nLineNumber,
                    text);
            } else {
                sString.Format("An Assertion failed in %s at line number %d",
                    szFileNameOnly,
                    nLineNumber);
            }

            if (m_sGameName.Compare("") != 0) {
                MessageBoxA(NULL, sString, m_sGameName, MB_SYSTEMMODAL | MB_ICONERROR);
            } else {
                MessageBoxA(NULL, sString, "Assertion", MB_SYSTEMMODAL | MB_ICONERROR);
            }
        }

        RECT windowRect;
        GetWindowRect(cWnd.GetSafeHwnd(), &windowRect);
        m_ptScreen.x = windowRect.left;
        m_ptScreen.y = windowRect.top;

        HWND hWnd = cWnd.Detach();
        if (hWnd != NULL) {
            DestroyWindow(hWnd);
        }

        PostQuitMessage(0);
    }
}

// 0x790B70
void CChitin::SynchronousUpdate()
{
    if (!cVideo.Is3dAccelerated()) {
        if (m_nNextFullscreen != m_bFullscreen) {
            if (cVideo.m_nNextBpp != cVideo.m_nBpp) {
                SaveBitsPerPixel(cVideo.m_nNextBpp);
            }

            OnAltEnter(TRUE);
        } else {
            if (cVideo.m_nNextBpp != cVideo.m_nBpp) {
                cVideo.ChangeBppValue();
            } else {
                if (cVideo.cVidBlitter.field_E6) {
                    cVideo.cVidBlitter.Reset();
                }
            }
        }
    } else {
        if (m_nNextFullscreen != m_bFullscreen) {
            OnAltEnter(TRUE);
        }
    }

    if (m_bEngineActive && pActiveEngine != NULL && !m_bReInitializing) {
        if (cDimm.m_bCDSwitchActivated == TRUE) {
            SetCDSwitchStatus(TRUE,
                TRUE,
                cDimm.field_297,
                cDimm.GetCDSwitchDriveLetter(),
                cDimm.field_296,
                cDimm.field_295,
                cDimm.field_2A4);
        } else if (cProgressBar.m_bProgressBarActivated == 1) {
            BOOLEAN bDisplayMinibars = FALSE;
            if (cProgressBar.m_nActionProgress == cProgressBar.m_nActionTarget
                && cNetwork.GetSessionOpen() == TRUE
                && !cProgressBar.m_bDisableMinibars
                && cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL) {
                bDisplayMinibars = TRUE;
            }

            if (cProgressBar.m_nActionProgress != 0 || cProgressBar.m_nActionTarget != 0) {
                SetProgressBar(TRUE,
                    cProgressBar.m_nProgressBarCaption,
                    cProgressBar.m_nActionProgress,
                    cProgressBar.m_nActionTarget,
                    cProgressBar.m_bTravelActive,
                    cProgressBar.m_nParchmentCaption,
                    cProgressBar.m_bWaiting,
                    cProgressBar.m_nWaitingReason,
                    bDisplayMinibars,
                    cProgressBar.m_bTimeoutVisible,
                    cProgressBar.m_nSecondsToTimeout);
            }
        } else {
            m_nRenderElasped++;

            DWORD nTickCount = GetTickCount();
            if (nTickCount - m_nRenderTickCount > 1000) {
                m_nRenderPerSec = m_nRenderElasped;
                m_nRenderElasped = 0;
                m_nRenderTickCount = nTickCount;
            }

            pActiveEngine->TimerSynchronousUpdate();
        }
    }
}

// NOTE: Inlined in many places.
//
// 0x597E00
CVidMode* CChitin::GetCurrentVideoMode()
{
    if (pActiveEngine != NULL) {
        return pActiveEngine->pVidMode;
    }
    return NULL;
}

// 0x793540
CString CChitin::GetFontName()
{
    return m_sFontName;
}

// 0x5FBEC0
CString CChitin::GetStartUpGameSpyLocation()
{
    return m_sStartUpGameSpyLocation;
}

// 0x601AB0
CString CChitin::GetStartUpAddress()
{
    return m_sStartUpAddress;
}

// 0x600440
CString CChitin::GetStartUpSession()
{
    return m_sStartUpSession;
}

// 0x601760
CString CChitin::GetStartUpPlayer()
{
    return m_sStartUpPlayer;
}

// 0x7928A0
static void MessageThreadMain(void* userInfo)
{
    g_pChitin->MessageThreadMain(userInfo);
}

// 0x7928C0
static void RSThreadMain(void* userInfo)
{
    g_pChitin->RSThreadMain(userInfo);
}

// iwd2r: the AI thread's id (0 before it starts), for ShutDown's wait.
static std::atomic<DWORD> g_mainAIThreadId { 0 };

// 0x7928E0
static void MainAIThread(void* userInfo)
{
    // iwd2r: noted for CChitin::ShutDown's wait (see WaitForMainAIThread).
    g_mainAIThreadId = GetCurrentThreadId();
#ifdef IWD2R_IWD2EE
    IWD2EE_SEAM(0x7928E0, "IEex_Core_Patch.lua:171", ::iwd2ee::OnGameThreadStart());
#endif
    g_pChitin->MainAIThread(userInfo);
}

// iwd2r: DEVIATION. ShutDown waits for the AI thread to leave its loop
// before anything it uses is destroyed. The original does not: its process
// ends with ExitProcess, which kills the thread before destructors matter;
// ours returns from WinMain into C++ destructors (main.cpp's CBaldurChitin,
// its game and areas) while an AI update could still run. The thread parks
// itself with SuspendThread when it sees the exit flag at the end of an
// update, so it is resumed while it is waited for. Bounded (10 s), and not
// from the AI thread itself (an assertion's ShutDown there).
static void WaitForMainAIThread(CChitin* pChitin)
{
    if (pChitin->m_hMainAIThread == NULL || GetCurrentThreadId() == g_mainAIThreadId.load()) {
        return;
    }

    pChitin->m_bExitMainAIThread = TRUE;
    // NOTE: Under MSVC the handle comes from _beginthread, whose CRT closes
    // it when the thread exits: once the thread is gone the wait sees
    // WAIT_FAILED rather than WAIT_OBJECT_0, and the loop runs out its tries
    // at once without waiting (harmless: the thread has left). The handle
    // value could in principle be reused by then.
    for (int nTry = 0; nTry < 200; nTry++) {
        // An update that loads waits for its frame to be drawn (sub_59FA00
        // 0x59FA00). No frame comes any more: this thread is here.
        pChitin->m_bDisplayStale = FALSE;
        pChitin->m_bInSynchronousUpdate = FALSE;

        ResumeThread(pChitin->m_hMainAIThread);
        if (WaitForSingleObject(pChitin->m_hMainAIThread, 50) == WAIT_OBJECT_0) {
            return;
        }
    }
}

// iwd2r: DEVIATION. The window procedure stops the updates with
// m_bReInitializing and at once deactivates the active screen, on the main
// thread. The original does not wait for the update already running, which uses
// that screen (its mouse capture, its area) and the video and the sound that
// are closed next. Bounded, and not while something loads: that one update
// lasts until the load ends, and waits for this thread to draw the progress.
static void WaitForAIUpdate(CChitin* pChitin)
{
    for (int nTry = 0; nTry < 250; nTry++) {
        SleepEx(1, FALSE);
        if (!pChitin->m_bInAsynchronousUpdate || pChitin->cProgressBar.m_bProgressBarActivated) {
            return;
        }
    }
}

// iwd2r: DEVIATION. The flag that ends the music thread also turns the sound
// mixer's lock off (CSoundMixer::Lock 0x7AC970), so the original closes the
// music while the thread may still be mixing it. Its process ends at once; ours
// crashed now and then. The flag is set while nobody holds the lock, and the
// thread is waited for before DestroyServices closes the sound. Both waits are
// bounded.
static void StopMusicThread(CChitin* pChitin)
{
    BOOL bLocked = FALSE;
    for (int nTry = 0; nTry < 200 && !bLocked; nTry++) {
        bLocked = TryEnterCriticalSection(&(pChitin->field_394));
        if (!bLocked) {
            SleepEx(5, FALSE);
        }
    }

    pChitin->m_bExitMusicThread = TRUE;

    if (bLocked) {
        LeaveCriticalSection(&(pChitin->field_394));
    }

    if (pChitin->m_hMusicThread != NULL) {
        DWORD dwSuspendCount;
        do {
            dwSuspendCount = ResumeThread(pChitin->m_hMusicThread);
            if (dwSuspendCount == -1) {
                GetLastError();
                break;
            }
        } while (dwSuspendCount > 1);

        WaitForSingleObject(pChitin->m_hMusicThread, 1000);
    }
}

// 0x792900
static void MusicThreadMain(void* userInfo)
{
    g_pChitin->MusicThreadMain(userInfo);
}

// 0x792920
static void CALLBACK TimerFunction(UINT uTimerID, UINT uMsg, DWORD_PTR dwUser, DWORD_PTR dw1, DWORD_PTR dw2)
{
    SetEvent(g_pChitin->m_eventTimer);
}

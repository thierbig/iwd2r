#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurEngine.h"
#include "CRes.h"
#include "CScreenMap.h"
#include "compat/mfc.h"

#include <cstring>
#include <ctime>
#include <string>

namespace {

// The raw vtable index of a virtual function under the Itanium ABI: the
// first word of a virtual member-function pointer is the byte offset of its
// entry from the vtable's address point. The exe (MSVC) counts every
// CObject-based class one slot lower: MFC's CObject has a single destructor
// entry (CScreenMap's vftable 0x85638C: +0x00 the GetRuntimeClass thunk,
// +0x04 the scalar deleting dtor, +0x08 the empty Serialize, the derived
// class's first own virtual at +0x0C), while an Itanium vtable carries the
// D1/D0 destructor pair. So everywhere below, exe offset / 4 == index - 1.
template <class Mfp>
long RawIndex(Mfp fn)
{
    static_assert(sizeof(Mfp) == 2 * sizeof(void*),
        "unexpected pointer-to-member-function representation");
    long rep[2];
    std::memcpy(rep, &fn, sizeof(fn));
    return rep[0] / static_cast<long>(sizeof(void*));
}

} // namespace

TEST_CASE("misc mfc: CObject carries the exe's three-slot vtable prefix", "[misc][vtable]")
{
#if defined(_MSC_VER)
    SKIP("[iwd2r-skip] the MSVC pointer-to-member representation carries no vtable offset");
#else
    // The prefix: GetRuntimeClass, the dtor pair, Serialize.
    CHECK(RawIndex(&CObject::GetRuntimeClass) == 0);
    CHECK(RawIndex(&CObject::Serialize) == 3);
    // The first own virtuals land right behind it: CWarp's
    // InvalidateCursorRect at exe +0x0C, and CRes::OnResourceFreed at exe
    // +0x0C (CRes.h's annotations), each +1 here for the D1/D0 pair.
    CHECK(RawIndex(&CWarp::InvalidateCursorRect) == 4);
    CHECK(RawIndex(&CRes::OnResourceFreed) == 4);
    // The whole CWarp block keeps its exe order and length: TimerUpdate is
    // CWarp's 48th own virtual (exe +0xC8), and CBaldurEngine::GetManager
    // follows it at exe +0xCC -- the slot the exe's GetManager call sites
    // (0x47BCD1, 0x47BD25) call through, which used to find +0xC4 instead.
    CHECK(RawIndex(&CWarp::TimerUpdate) == RawIndex(&CWarp::InvalidateCursorRect) + 47);
    CHECK(RawIndex(&CBaldurEngine::GetManager) == RawIndex(&CWarp::TimerUpdate) + 1);
    CHECK(RawIndex(&CBaldurEngine::GetSelectedCharacter) == RawIndex(&CBaldurEngine::GetManager) + 1);
    // CScreenMap's overrides keep their exe slots too: EngineActivated at
    // exe +0x14 and CancelEngine at exe +0x104.
    CHECK(RawIndex(&CScreenMap::EngineActivated) == 6);
    CHECK(RawIndex(&CScreenMap::CancelEngine) == 66);
#endif
}

TEST_CASE("misc CTime current time is close to time()", "[misc]")
{
    CTime t = CTime::GetCurrentTime();
    time_t now = time(nullptr);
    long long diff = static_cast<long long>(now) - static_cast<long long>(t.GetTime());
    REQUIRE(diff >= -5);
    REQUIRE(diff <= 5);
}

TEST_CASE("misc CTime GetTickCount is the current time", "[misc]")
{
    CTime t = CTime::GetTickCount();
    long long diff = static_cast<long long>(time(nullptr)) - static_cast<long long>(t.GetTime());
    REQUIRE(diff >= -5);
    REQUIRE(diff <= 5);
}

TEST_CASE("misc CTime hour matches localtime", "[misc]")
{
    time_t value = 86400 * 365;
    struct tm local;
#ifdef _WIN32
    localtime_s(&local, &value);
#else
    localtime_r(&value, &local);
#endif
    CTime t(value);
    REQUIRE(t.GetHour() == local.tm_hour);
}

TEST_CASE("misc CWnd attach and detach", "[misc]")
{
    CWnd w;
    REQUIRE(w.GetSafeHwnd() == NULL);
    HWND h = reinterpret_cast<HWND>(0x10);
    REQUIRE(w.Attach(h));
    REQUIRE(w.GetSafeHwnd() == h);
    REQUIRE(w.m_hWnd == h);
    REQUIRE(w.Detach() == h);
    REQUIRE(w.GetSafeHwnd() == NULL);
}

TEST_CASE("misc LoadStringA truncates and reports", "[misc]")
{
    char buf[16];
    memset(buf, 'x', sizeof(buf));
    REQUIRE(LoadStringA(NULL, IDS_ENGLISH, buf, 8) == 7);
    REQUIRE(std::string(buf) == "This ve");
    REQUIRE(buf[7] == '\0');

    char big[256];
    int n = LoadStringA(NULL, IDS_SET_PIXEL_FORMAT, big, sizeof(big));
    REQUIRE(n == 22);
    REQUIRE(std::string(big) == "SetPixelFormat failed.");

    memset(buf, 'x', sizeof(buf));
    REQUIRE(LoadStringA(NULL, 9999, buf, 8) == 0);
    REQUIRE(buf[0] == '\0');
    REQUIRE(LoadStringA(NULL, IDS_ENGLISH, buf, 0) == 0);
    REQUIRE(iwd2r_ResourceString(9999) == NULL);
    REQUIRE(iwd2r_ResourceString(0) == NULL);
}

TEST_CASE("misc resource strings are exact", "[misc]")
{
    REQUIRE(std::string(iwd2r_ResourceString(IDS_EXSLUSIVE_MODE))
        == "This program needs to run in \nDirect Draw Exclusive Mode\n\nPlease restart after closing other \nDirect Draw programs.");
    REQUIRE(std::string(iwd2r_ResourceString(IDS_WINDOWS_FONTS)) == "Window's fonts do not work with 3d, running 2d instead.");
    for (UINT id = 1; id <= 12; ++id)
        REQUIRE(iwd2r_ResourceString(id) != NULL);
}

TEST_CASE("misc aggregator header exposes the shims", "[misc]")
{
    CString s("abc");
    CPtrList list;
    list.AddTail(&s);
    CRect r(0, 0, 10, 20);
    CFile file;
    CCriticalSection cs;
    CSingleLock lock(&cs, TRUE);
    REQUIRE(lock.IsLocked());
    REQUIRE(list.GetCount() == 1);
    REQUIRE(r.Width() == 10);
    REQUIRE(s.GetLength() == 3);
}

TEST_CASE("misc CWnd converts to its HWND", "[misc]")
{
    CWnd w;
    HWND none = w;
    CHECK(none == NULL);
    w.Attach(reinterpret_cast<HWND>(0x10));
    HWND h = w;
    CHECK(h == reinterpret_cast<HWND>(0x10));
    w.Detach();
}

TEST_CASE("misc CTime formats local time", "[misc]")
{
    const CTime t(static_cast<time_t>(86400 * 365));
    tm local = {};
    char expected[64];
    const time_t raw = t.GetTime();
#ifdef _WIN32
    localtime_s(&local, &raw);
#else
    localtime_r(&raw, &local);
#endif
    std::strftime(expected, sizeof(expected), "%a, %b %d, %Y - %I:%M %p", &local);
    CHECK(t.Format("%a, %b %d, %Y - %I:%M %p") == expected);
    CHECK(t.Format("%Y") == CString(std::to_string(t.GetYear()).c_str()));
}

TEST_CASE("misc AfxIsValidAddress accepts any non-null address", "[misc]")
{
    int value = 0;
    CHECK(AfxIsValidAddress(&value, sizeof(value), 1) == TRUE);
    CHECK(AfxIsValidAddress(nullptr, 4) == FALSE);
}

TEST_CASE("misc inert character, pointer and socket helpers", "[misc]")
{
    CHECK(IsCharAlphaNumericA('a') == TRUE);
    CHECK(IsCharAlphaNumericA('7') == TRUE);
    CHECK(IsCharAlphaNumericA(' ') == FALSE);
    CHECK(IsCharAlphaNumericA('.') == FALSE);
    int value = 0;
    CHECK(IsBadReadPtr(&value, sizeof(value)) == FALSE);
    CHECK(IsBadReadPtr(nullptr, 4) == TRUE);
    CHECK(IsBadReadPtr(nullptr, 0) == FALSE);
    CHECK(WSACleanup() == 0);
}

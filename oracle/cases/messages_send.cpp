// The two static-buffer CBaldurMessage senders, the original's against ours:
// CBaldurMessage::ResourceSuggestLoad (0x42AA10) and
// CBaldurMessage::SendMapWorldAnnounceStatus (0x4354E0).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Both bodies read only g_pChitin's network block and post one
// packet into CNetwork::STATIC_MESSAGE_BUFFER; neither reads `this`.
//
// Original: a zeroed chitin block (0x2000 bytes) from the original's operator
// new, linked into both g_pChitin (0x8CF6D8) and g_pBaldurChitin (0x8CF6DC).
// The CNetwork fields live at chitin + 0x96E (m_nServiceProvider, cNetwork
// +0x952 + 0x1C), + 0x1032 (m_bConnectionEstablished, +0x6E0) and + 0x1033
// (m_bIsHost, +0x6E1). ResourceSuggestLoad also reads the multiplayer screen
// at g_pBaldurChitin + 0x1C90 and its startup flag at + 0x488; the fixture
// points + 0x1C90 at a zeroed 0x500-byte block so the flag is 0 (not 1).
// Ours has no such guard (ADR 0002 removed the screen), so the flag-1 state is
// not compared. The original's static message buffer is 0x8FB9D4; ours is
// CNetwork::STATIC_MESSAGE_BUFFER.
//
// Ours: zeroed CBaldurChitin storage with the same named CNetwork fields set
// and both engine globals pointing at it.
//
// Both sides' static message buffers are poisoned with 0xCD over 64 bytes
// before each call; the return and those 64 bytes are compared, so a guard's
// untouched buffer and the exact packet length both show. For the concatenated
// senders the buffer is the only wire evidence: their DirectPlay path is dead
// (SendMessage_ returns FALSE once the network's first dword is null).
//
// Calling convention (objdump of the vanilla exe): __thiscall, `ret 0xc` on
// both; `this` in ecx is never read, the three arguments are on the stack.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CMessage.h"
#include "CNetwork.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;
using OriginalCStringDtorFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kOriginalCStringDtor = 0x7FCC1A;

constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr uintptr_t kOriginalStaticMessageBuffer = 0x8FB9D4;
constexpr uintptr_t kResourceSuggestLoad = 0x42AA10;
constexpr uintptr_t kSendMapWorldAnnounceStatus = 0x4354E0;

constexpr size_t kOriginalChitinSize = 0x2000;
constexpr size_t kNetworkProvider = 0x96E;
constexpr size_t kNetworkSessionOpen = 0x1032;
constexpr size_t kNetworkHosting = 0x1033;
constexpr size_t kMultiplayerScreen = 0x1C90;
constexpr size_t kMultiplayerStartupFlag = 0x488;
constexpr size_t kMultiplayerScreenSize = 0x500;

constexpr size_t kCompareSize = 64;
constexpr uint8_t kPoison = 0xCD;

using ResourceSuggestLoadFn = uint8_t(__fastcall*)(void* self, void* edx, const void* resName, uint32_t nType,
    uint32_t dwFlags);
using SendMapWorldAnnounceStatusFn = uint8_t(__fastcall*)(void* self, void* edx, uint32_t bActive,
    uint32_t idController, uint32_t nLeavingEdge);

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Ptr32(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

template <class T>
void Put(uint8_t* at, size_t offset, T value)
{
    std::memcpy(at + offset, &value, sizeof(T));
}

void SetOriginalPointer(uintptr_t global, const void* value)
{
    Put<uint32_t>(reinterpret_cast<uint8_t*>(global), 0, Ptr32(value));
}

void OriginalCString(void* at, const std::string& text)
{
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at, nullptr, text.c_str());
}

void OriginalCStringDestroy(void* at)
{
    reinterpret_cast<OriginalCStringDtorFn>(kOriginalCStringDtor)(at, nullptr);
}

std::string ReadBytes(const uint8_t* at, size_t count)
{
    return std::string(reinterpret_cast<const char*>(at), count);
}

std::string HexBytes(const std::string& bytes)
{
    static const char* kDigits = "0123456789ABCDEF";
    std::string out;
    for (char c : bytes) {
        out += kDigits[static_cast<unsigned char>(c) >> 4];
        out += kDigits[static_cast<unsigned char>(c) & 0xF];
    }
    return out;
}

struct OurGlobalsReset {
    ~OurGlobalsReset()
    {
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
};

// The shared input fields: the three CNetwork fields the guards and the send
// read, plus a name for the SetInputs line.
struct NetworkState {
    int provider;
    bool sessionOpen;
    bool sessionHosting;
};

void InstallOriginalChitin(const NetworkState& state)
{
    uint8_t* chitin = OriginalBlock(kOriginalChitinSize);
    uint8_t* screen = OriginalBlock(kMultiplayerScreenSize);
    Put<uint32_t>(chitin, kMultiplayerScreen, Ptr32(screen));
    Put<uint8_t>(screen, kMultiplayerStartupFlag, 0);
    Put<int32_t>(chitin, kNetworkProvider, state.provider);
    Put<uint8_t>(chitin, kNetworkSessionOpen, state.sessionOpen ? 1 : 0);
    Put<uint8_t>(chitin, kNetworkHosting, state.sessionHosting ? 1 : 0);
    SetOriginalPointer(kOriginalChitin, chitin);
    SetOriginalPointer(kOriginalBaldurChitin, chitin);
}

std::vector<uint8_t> ourChitinStorage;
CBaldurChitin* InstallOurChitin(const NetworkState& state)
{
    ourChitinStorage.assign(sizeof(CBaldurChitin), 0);
    auto* chitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage.data());
    chitin->cNetwork.m_nServiceProvider = state.provider;
    chitin->cNetwork.m_bConnectionEstablished = state.sessionOpen ? 1 : 0;
    chitin->cNetwork.m_bIsHost = state.sessionHosting ? 1 : 0;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    g_pBaldurChitin = chitin;
    return chitin;
}

// ---------------------------------------------------------------------------
// 0x42AA10 CBaldurMessage::ResourceSuggestLoad

struct ResourceSuggestInput {
    const char* name;
    NetworkState network;
    const char* resName;
    uint32_t nType;
    uint32_t dwFlags;
};

const ResourceSuggestInput kResourceSuggestInputs[] = {
    { "null-provider", { 0, true, false }, "ARE1000", 1010, 0x0201 },
    { "closed-session", { 8, false, false }, "ARE1000", 1010, 0x0201 },
    { "open-session-tcp", { 8, true, false }, "ARE1000", 1010, 0x0201 },
    { "open-session-ipx", { 1, true, false }, "ARE1000", 1010, 0x0201 },
    { "open-session-modem", { 4, true, false }, "ARE1000", 1010, 0x0201 },
    { "empty-resref", { 8, true, false }, "", 0, 0 },
    { "empty-resref-type-only", { 8, true, false }, "", 0xFFFFFFFF, 0xFFFFFFFF },
    { "short-resref", { 8, true, false }, "A", 0xFFFFFFFF, 0xFFFFFFFF },
    { "eight-char-resref", { 8, true, false }, "ABC12345", 1010, 0x0201 },
    { "lowercase-resref", { 8, true, false }, "are1000", 1010, 0x0201 },
};

void ResourceSuggestLoadCase(CaseContext& ctx)
{
    OurGlobalsReset reset;
    for (const ResourceSuggestInput& in : kResourceSuggestInputs) {
        ctx.SetInputs(std::string(in.name) + " provider=" + std::to_string(in.network.provider)
            + " session=" + (in.network.sessionOpen ? "open" : "closed") + " resref=\"" + in.resName
            + "\" type=" + std::to_string(in.nType) + " flags=" + std::to_string(in.dwFlags));

        uint8_t originalReturned = 0;
        std::string originalBuffer;
        ctx.CallOriginal([&] {
            InstallOriginalChitin(in.network);
            uint8_t* resName = OriginalBlock(4);
            OriginalCString(resName, in.resName);
            auto* buffer = reinterpret_cast<uint8_t*>(kOriginalStaticMessageBuffer);
            std::memset(buffer, kPoison, kCompareSize);
            originalReturned = reinterpret_cast<ResourceSuggestLoadFn>(kResourceSuggestLoad)(
                nullptr, nullptr, resName, in.nType, in.dwFlags);
            originalBuffer = ReadBytes(buffer, kCompareSize);
            OriginalCStringDestroy(resName);
        });

        InstallOurChitin(in.network);
        std::memset(CNetwork::STATIC_MESSAGE_BUFFER, kPoison, kCompareSize);
        alignas(CBaldurMessage) uint8_t messageStorage[sizeof(CBaldurMessage)] = { };
        auto* message = reinterpret_cast<CBaldurMessage*>(messageStorage);
        const uint8_t oursReturned = static_cast<uint8_t>(
            message->CBaldurMessage::ResourceSuggestLoad(CString(in.resName), in.nType, in.dwFlags));
        const std::string oursBuffer = ReadBytes(CNetwork::STATIC_MESSAGE_BUFFER, kCompareSize);
        g_pChitin = nullptr;
        g_pBaldurChitin = nullptr;

        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int>(originalReturned), static_cast<int>(oursReturned));
        oracle::Compare(ctx, HexBytes(originalBuffer), HexBytes(oursBuffer));
    }
}

// ---------------------------------------------------------------------------
// 0x4354E0 CBaldurMessage::SendMapWorldAnnounceStatus

struct MapWorldInput {
    const char* name;
    NetworkState network;
    uint32_t bActive;
    uint32_t idController;
    uint32_t nLeavingEdge;
};

const MapWorldInput kMapWorldInputs[] = {
    { "closed-session-client", { 8, false, false }, 1, 7, 0xFFFFFFFDu },
    { "closed-session-host", { 8, false, true }, 1, 7, 0xFFFFFFFDu },
    { "open-session-client", { 8, true, false }, 1, 7, 0xFFFFFFFDu },
    { "host-null-provider", { 0, true, true }, 1, 7, 0xFFFFFFFDu },
    { "host-announce", { 8, true, true }, 1, 7, 0xFFFFFFFDu },
    { "host-zero", { 8, true, true }, 0, 0, 0 },
    { "host-other", { 1, true, true }, 2, 0x12345678u, 0x80000000u },
};

void SendMapWorldAnnounceStatusCase(CaseContext& ctx)
{
    OurGlobalsReset reset;
    for (const MapWorldInput& in : kMapWorldInputs) {
        ctx.SetInputs(std::string(in.name) + " provider=" + std::to_string(in.network.provider)
            + " session=" + (in.network.sessionOpen ? "open" : "closed")
            + " hosting=" + (in.network.sessionHosting ? "yes" : "no")
            + " active=" + std::to_string(in.bActive) + " controller=" + std::to_string(in.idController)
            + " edge=" + std::to_string(static_cast<int32_t>(in.nLeavingEdge)));

        uint8_t originalReturned = 0;
        std::string originalBuffer;
        ctx.CallOriginal([&] {
            InstallOriginalChitin(in.network);
            auto* buffer = reinterpret_cast<uint8_t*>(kOriginalStaticMessageBuffer);
            std::memset(buffer, kPoison, kCompareSize);
            originalReturned = reinterpret_cast<SendMapWorldAnnounceStatusFn>(kSendMapWorldAnnounceStatus)(
                nullptr, nullptr, in.bActive, in.idController, in.nLeavingEdge);
            originalBuffer = ReadBytes(buffer, kCompareSize);
        });

        InstallOurChitin(in.network);
        std::memset(CNetwork::STATIC_MESSAGE_BUFFER, kPoison, kCompareSize);
        alignas(CBaldurMessage) uint8_t messageStorage[sizeof(CBaldurMessage)] = { };
        auto* message = reinterpret_cast<CBaldurMessage*>(messageStorage);
        const uint8_t oursReturned = static_cast<uint8_t>(message->CBaldurMessage::SendMapWorldAnnounceStatus(
            static_cast<BOOLEAN>(in.bActive), static_cast<PLAYER_ID>(in.idController),
            static_cast<LONG>(in.nLeavingEdge)));
        const std::string oursBuffer = ReadBytes(CNetwork::STATIC_MESSAGE_BUFFER, kCompareSize);
        g_pChitin = nullptr;
        g_pBaldurChitin = nullptr;

        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int>(originalReturned), static_cast<int>(oursReturned));
        oracle::Compare(ctx, HexBytes(originalBuffer), HexBytes(oursBuffer));
    }
}

} // namespace

ORACLE_CASE("messages/resource_suggest_load", ResourceSuggestLoadCase);
ORACLE_CASE("messages/mapworld_announce_status", SendMapWorldAnnounceStatusCase);

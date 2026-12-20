// Issue #338 batch 14: CSoundChannel::~CSoundChannel (0x7AACA0), the
// original's against ours.
//
// The fixture plants a raw 0x40-byte CSoundChannel with m_lQueue (CObList at
// +0x10) holding 0, 1 or 3 nodes and compares the list state (head, tail and
// count) plus the untouched scalar members after the destructor walk. The
// original's nodes come from its operator new (0x7FC95B); ours from
// ::operator new with the compat CList node layout. RemoveAt itself runs real
// code on both sides: the original recycles a node onto its free list, ours
// deletes it, so the free pointer is not compared.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CSoundChannel.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kDestroyChannel = 0x7AACA0;

constexpr size_t kNodeSize = 0x10;
constexpr size_t kListNodeNext = 0x0;
constexpr size_t kListNodePrev = 0x4;
constexpr size_t kListNodeData = 0x8;
constexpr size_t kListHead = 0x4;
constexpr size_t kListTail = 0x8;
constexpr size_t kListCount = 0xC;

constexpr size_t kChannelList = 0x10;
constexpr size_t kChannelType = 0x04;
constexpr size_t kChannelVolume = 0x08;
constexpr size_t kChannelVolumeInit = 0x0C;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Ptr32(const void* at)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(at));
}

template <class T>
void Put(uint8_t* at, size_t offset, T value)
{
    std::memcpy(at + offset, &value, sizeof(T));
}

template <class T>
T Get(const uint8_t* at, size_t offset)
{
    T value;
    std::memcpy(&value, at + offset, sizeof(T));
    return value;
}

std::string DescribeOriginal(const uint8_t* channel)
{
    const uint8_t* list = channel + kChannelList;
    char buffer[256];
    std::snprintf(buffer, sizeof(buffer),
        "type=%ld volume=%ld volumeInit=%ld count=%lu head=%s tail=%s",
        static_cast<long>(Get<int32_t>(channel, kChannelType)),
        static_cast<long>(Get<int32_t>(channel, kChannelVolume)),
        static_cast<long>(Get<int32_t>(channel, kChannelVolumeInit)),
        static_cast<unsigned long>(Get<uint32_t>(list, kListCount)),
        Get<uint32_t>(list, kListHead) == 0 ? "null" : "set",
        Get<uint32_t>(list, kListTail) == 0 ? "null" : "set");
    return buffer;
}

std::string DescribeOurs(const CSoundChannel* channel)
{
    const int count = channel->m_lQueue.GetCount();
    const void* head = channel->m_lQueue.GetHeadPosition();
    const void* tail = channel->m_lQueue.GetTailPosition();
    char buffer[256];
    std::snprintf(buffer, sizeof(buffer),
        "type=%ld volume=%ld volumeInit=%ld count=%d head=%s tail=%s",
        static_cast<long>(channel->m_nType), static_cast<long>(channel->m_nVolume),
        static_cast<long>(channel->m_nVolumeInit), count, head == nullptr ? "null" : "set",
        tail == nullptr ? "null" : "set");
    return buffer;
}

void RunCase(CaseContext& ctx)
{
    const int nodeCounts[] = { 0, 1, 3 };
    int id = 0;
    for (int count : nodeCounts) {
        char name[64];
        std::snprintf(name, sizeof(name), "queue nodes %d", count);
        ctx.SetInputs(name);
        std::string originalState;
        ctx.CallOriginal([&] {
            uint8_t* channel = OriginalBlock(0x40);
            Put<int32_t>(channel, kChannelType, 2);
            Put<int32_t>(channel, kChannelVolume, 55 + id);
            Put<int32_t>(channel, kChannelVolumeInit, 77 + id);
            uint8_t* list = channel + kChannelList;
            uint8_t* previous = nullptr;
            for (int i = 0; i < count; ++i) {
                uint8_t* node = OriginalBlock(kNodeSize);
                Put<uint32_t>(node, kListNodeNext, 0);
                Put<uint32_t>(node, kListNodePrev, Ptr32(previous));
                Put<uint32_t>(node, kListNodeData, 0x100u + static_cast<uint32_t>(i));
                if (previous != nullptr) {
                    Put<uint32_t>(previous, kListNodeNext, Ptr32(node));
                } else {
                    Put<uint32_t>(list, kListHead, Ptr32(node));
                }
                previous = node;
            }
            if (previous != nullptr) {
                Put<uint32_t>(list, kListTail, Ptr32(previous));
            }
            Put<uint32_t>(list, kListCount, static_cast<uint32_t>(count));
            Put<uint32_t>(list, 0x18, 10);
            reinterpret_cast<void(__fastcall*)(void*, void*)>(kDestroyChannel)(channel, nullptr);
            originalState = DescribeOriginal(channel);
        });

        void* storage = ::operator new(sizeof(CSoundChannel));
        auto* channel = new (storage) CSoundChannel();
        channel->m_nType = 2;
        channel->m_nVolume = 55 + id;
        channel->m_nVolumeInit = 77 + id;
        for (int i = 0; i < count; ++i) {
            channel->m_lQueue.AddTail(reinterpret_cast<CObject*>(static_cast<uintptr_t>(0x100u + i)));
        }
        channel->~CSoundChannel();
        const std::string ourState = DescribeOurs(channel);
        ::operator delete(storage);

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalState, ourState);
        id++;
    }
}

} // namespace

ORACLE_CASE("sound_channel/dtor_queue", RunCase);

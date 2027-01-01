// 0x7C2BD0 CImm::ParseCandidateList — the IME candidate-list formatter, the
// original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and the fixed address
// 0x7C2BD0.
//
// The original takes an LPCANDIDATELIST (its CANDIDATELIST layout, shared
// with ours: dwSize +0x00, dwStyle +0x04, dwCount +0x08, dwSelection +0x0C,
// dwPageStart +0x10, dwPageSize +0x14, dwOffset[] +0x18) and returns a
// CString by value (hidden sret stack argument, ret 8):
//
//   sString = "";
//   dwPageSize = list->dwPageSize; if (0) dwPageSize = 5;
//   dwEnd = min(pageStart + dwPageSize, dwCount);
//   for (i = pageStart; i < dwEnd; ++i) {
//       candidate = (char*)list + list->dwOffset[i];
//       buffer[lstrlenA(candidate)] = 0;
//       sprintf(buffer, "%d:%s  ", nNum++, candidate);   // buffer[52]
//       sString += buffer;
//   }
//   return sString;
//
// The sweep covers: an empty list (count 0), the default page size of 5
// with dwPageSize == 0, a window clipped by dwCount, a page size covering
// the whole list, dwPageStart == dwCount and beyond (empty result), a
// non-zero page start (numbering restarts at 1), several candidates
// including an empty string and spaces, and names of 44, 45, 46 and 47
// characters. The original's buffer[52] plus sprintf("%d:%s  ") (and its
// `buffer[strlen] = 0` write) overflow past 47 characters for a one-digit
// counter; that documented defect is not driven here because both sides
// would corrupt their stack frames and crash the runner.

#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CImm.h"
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

constexpr uintptr_t kParseCandidateList = 0x7C2BD0;

// void __thiscall(CString& sret, LPCANDIDATELIST list), ret 8.
using ParseCandidateListFn = void*(__fastcall*)(void* self, void* edx, void* sret, const void* list);

template <class T>
void Put(uint8_t* at, size_t offset, T value)
{
    std::memcpy(at + offset, &value, sizeof(value));
}

struct ListInput {
    const char* name;
    uint32_t pageStart;
    uint32_t pageSize;
    std::vector<std::string> candidates;
};

std::vector<uint8_t> BuildList(const ListInput& in)
{
    const uint32_t count = static_cast<uint32_t>(in.candidates.size());
    size_t dataStart = 0x18 + 4 * count;
    dataStart = (dataStart + 3) & ~static_cast<size_t>(3);
    std::vector<uint8_t> buffer(dataStart, 0);
    size_t cursor = dataStart;
    std::vector<uint32_t> offsets;
    for (const std::string& candidate : in.candidates) {
        offsets.push_back(static_cast<uint32_t>(cursor));
        const size_t length = candidate.size() + 1;
        buffer.resize(cursor + length, 0);
        std::memcpy(buffer.data() + cursor, candidate.c_str(), length);
        cursor += length;
    }
    Put<uint32_t>(buffer.data(), 0x00, static_cast<uint32_t>(buffer.size())); // dwSize
    Put<uint32_t>(buffer.data(), 0x04, 0); // dwStyle
    Put<uint32_t>(buffer.data(), 0x08, count); // dwCount
    Put<uint32_t>(buffer.data(), 0x0C, 0); // dwSelection
    Put<uint32_t>(buffer.data(), 0x10, in.pageStart); // dwPageStart
    Put<uint32_t>(buffer.data(), 0x14, in.pageSize); // dwPageSize
    for (uint32_t i = 0; i < count; ++i) {
        Put<uint32_t>(buffer.data(), 0x18 + 4 * i, offsets[i]);
    }
    return buffer;
}

void CheckList(CaseContext& ctx, const ListInput& in)
{
    const std::vector<uint8_t> buffer = BuildList(in);

    std::string originalText;
    ctx.SetInputs(std::string(in.name) + ": building the original's result");
    ctx.CallOriginal([&] {
        uint32_t self = 0;
        uint32_t out[4] = {};
        reinterpret_cast<ParseCandidateListFn>(kParseCandidateList)(
            &self, nullptr, out, buffer.data());
        const char* text = *reinterpret_cast<const char* const*>(out);
        originalText = text != nullptr ? text : "";
    });

    alignas(CImm) unsigned char immStorage[sizeof(CImm)] = {};
    auto* oursImm = reinterpret_cast<CImm*>(immStorage);
    const CString oursResult = oursImm->ParseCandidateList(
        reinterpret_cast<LPCANDIDATELIST>(const_cast<uint8_t*>(buffer.data())));
    const std::string oursText = static_cast<const char*>(oursResult);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalText, oursText);
}

void ParseCandidateListCase(CaseContext& ctx)
{
    const std::string long44(44, 'a');
    const std::string long45(45, 'b');
    const std::string long46(46, 'c');
    const std::string long47(47, 'd');
    const std::vector<ListInput> inputs = {
        { "empty list", 0, 0, {} },
        { "default page size 5 of 10", 0, 0,
            { "a", "bb", "ccc", "dddd", "eeeee", "f", "g", "h", "i", "j" } },
        { "page size 2 of 6", 0, 2, { "a", "b", "c", "d", "e", "f" } },
        { "page clipped by count", 2, 5, { "a", "b", "c", "d" } },
        { "page size covers all", 0, 99, { "one", "two", "three" } },
        { "page start at count", 3, 5, { "a", "b", "c" } },
        { "page start past count", 5, 5, { "a" } },
        { "single page element", 1, 1, { "a", "b", "c", "d" } },
        { "several candidates with spaces and empty", 0, 8,
            { "New York", "", "Los Angeles", "x", "hello world", " Tokyo ", "q", "last" } },
        { "44-char candidate", 0, 0, { long44 } },
        { "45-char candidate", 0, 5, { long45 } },
        { "46-char candidate", 0, 5, { long46 } },
        { "47-char candidate", 0, 5, { long47 } },
    };
    for (const ListInput& in : inputs) {
        CheckList(ctx, in);
    }
}

} // namespace

ORACLE_CASE("imm/parse_candidate_list", ParseCandidateListCase);

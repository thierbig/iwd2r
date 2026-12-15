// The sprite-update checksum, the original's against ours.
//
// 0x4E7000 ComputeSpriteUpdateChecksum (src/CGameSprite.cpp:17072) is a
// __thiscall-style helper over a block pointer in ecx: it pre-increments the
// pointer before its first read, so it hashes the nine DWORDs at p[1..9]
// with weights 1, 2, 4, ..., 256 and 32-bit wrap, leaving p[0] unread. The
// caller's block is CGameSprite+0xAFC, so the hashed values are +0xB00..+0xB20.
// Ours takes the pointer directly at p[1] (nine values) and never reads the
// DWORD after them. The case builds an 11-DWORD block by hand on both sides -
// no engine objects - and compares the returned checksum over the zeroed
// block, a per-field sweep of all eleven DWORDs (the skipped head, the nine
// hashed values and the trailing DWORD) at edge values, fixed patterns, and
// seeded random blocks.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CGameSprite.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>

namespace {

// The original: ecx = block[0] (the skipped head), no stack arguments, plain
// ret (`int __fastcall(const void* block, void* unusedEdx)`).
using ChecksumFn = int32_t(__fastcall*)(const void* block, void* edx);
constexpr uintptr_t kOriginalChecksum = 0x4E7000;

// block[0] is the exe's skipped head at +0xAFC, block[1..9] the nine hashed
// values at +0xB00..+0xB20, block[10] the unread DWORD after the nine.
constexpr int kBlockDwords = 11;

int32_t OriginalChecksum(const uint32_t* block)
{
    return reinterpret_cast<ChecksumFn>(kOriginalChecksum)(block, nullptr);
}

int32_t OursChecksum(const uint32_t* block)
{
    return ComputeSpriteUpdateChecksum(reinterpret_cast<const DWORD*>(&block[1]));
}

std::string BlockText(const std::string& prefix, const uint32_t* block)
{
    std::string text = prefix + " [";
    for (int i = 0; i < kBlockDwords; ++i) {
        char hex[16];
        std::snprintf(hex, sizeof(hex), "%08X", block[i]);
        text += (i ? " " : "") + std::string(hex);
    }
    return text + "]";
}

void CompareBlock(CaseContext& ctx, const std::string& prefix, const uint32_t* block)
{
    ctx.SetInputs(BlockText(prefix, block));
    int32_t original = 0;
    ctx.CallOriginal([&] { original = OriginalChecksum(block); });
    const int32_t ours = OursChecksum(block);
    ctx.CountInputs(1);
    oracle::Compare(ctx, original, ours);
}

void SpriteUpdateChecksumCase(CaseContext& ctx)
{
    uint32_t block[kBlockDwords] = {};
    CompareBlock(ctx, "zeroed block", block);

    // The head (0) and the DWORD after the nine (10) must not move the sum;
    // each hashed field (1..9) must contribute its power-of-two weight,
    // including products and sums that wrap the 32-bit signed range.
    static const uint32_t kFieldValues[] = {
        1u, 2u, 3u, 0x7Fu, 0x80u, 0xFFu, 0x100u, 0x10000u, 0x7FFFFFFFu,
        0x80000000u, 0xFFFFFFFEu, 0xFFFFFFFFu, 0x12345678u, 0xDEADBEEFu
    };
    for (int field = 0; field < kBlockDwords; ++field) {
        for (const uint32_t value : kFieldValues) {
            std::memset(block, 0, sizeof(block));
            block[field] = value;
            CompareBlock(ctx, "field " + std::to_string(field), block);
        }
    }

    // All hashed slots at once, plus the skipped head and the trailing DWORD
    // populated to keep them out of the sum on both sides.
    for (int i = 0; i < kBlockDwords; ++i) {
        block[i] = 0xA5A50000u + static_cast<uint32_t>(i);
    }
    CompareBlock(ctx, "all fields populated", block);

    static const uint32_t kAscending[kBlockDwords] = {
        0x11111111u, 1u, 2u, 3u, 4u, 5u, 6u, 7u, 8u, 9u, 0x22222222u
    };
    CompareBlock(ctx, "ascending 1..9", kAscending);

    static const uint32_t kDescending[kBlockDwords] = {
        0x33333333u, 0x80000000u, 0x7FFFFFFFu, 0xFFFFFFFFu, 2u, 0u, 0x100u,
        0x12345678u, 0xDEADBEEFu, 0xCAFEBABEu, 0x44444444u
    };
    CompareBlock(ctx, "descending", kDescending);

    uint64_t state = ctx.seed ^ 0x5370726974655500ull; // "SpriteU", apart from other cases
    auto gen = oracle::Random<uint32_t>(oracle::SplitMix64(&state));
    for (int i = 0; i < ctx.iterations; ++i) {
        for (uint32_t& dword : block) {
            dword = *gen.Next();
        }
        CompareBlock(ctx, "random " + std::to_string(i), block);
    }
}

} // namespace

ORACLE_CASE("sprite_update/checksum", SpriteUpdateChecksumCase);

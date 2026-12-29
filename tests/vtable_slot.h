#pragma once

#include <catch2/catch_test_macros.hpp>

#include <cstddef>
#include <cstring>

#if !defined(_MSC_VER)
// Map a virtual member to the original exe's 4-byte slots. The Itanium
// ABI has two destructor entries (D1, D0) where the exe has one.
template <typename MemberFunction>
std::ptrdiff_t MsvcSlot(MemberFunction fn)
{
    static_assert(sizeof(MemberFunction) == 2 * sizeof(std::ptrdiff_t),
        "unexpected pointer-to-member-function representation");
    std::ptrdiff_t representation[2];
    std::memcpy(representation, &fn, sizeof(fn));
#if defined(__arm__) || defined(__aarch64__)
    // ARM puts the virtual bit in the adjustment, leaving the offset intact.
    REQUIRE((representation[1] & 1) != 0);
    const auto offset = representation[0];
#else
    REQUIRE((representation[0] & 1) != 0);
    const auto offset = representation[0] - 1;
#endif
    return 4 * (offset / static_cast<std::ptrdiff_t>(sizeof(void*)) - 1);
}
#endif

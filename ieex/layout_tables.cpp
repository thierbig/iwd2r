// IEex prototype (IWD2R_IWD2EE): the generated layout tables, expanded with
// this build's offsetof/sizeof/decltype (see layout.h).
#include "ieex/layout.h"

#include <algorithm>
#include <unordered_map>
#include <vector>

// offsetof on classes with virtual functions is conditionally supported;
// GCC and Clang support it for non-virtual-base members, which is all the
// generator emits.
#if defined(__GNUC__)
#pragma GCC diagnostic ignored "-Winvalid-offsetof"
#endif

#include "ieex/generated/layout_headers.inc"

namespace iwd2r::ieex {

namespace {

    // clang-format off
#define IEEX_CLASS(C, W32SIZE) const MemberInfo k_members_##C[] = {
#define IEEX_FLAT_CLASS(C, W32SIZE) IEEX_CLASS(C, W32SIZE)
#define IEEX_MEMBER(C, M, PATH, W32OFF, W32SIZE) \
    { PATH, W32OFF, W32SIZE, static_cast<std::uint32_t>(offsetof(C, M)), type_desc<decltype(C::M)>() },
#define IEEX_OWN(C, M, W32OFF, W32SIZE) \
    { #M, W32OFF, W32SIZE, static_cast<std::uint32_t>(offsetof(C, M)), type_desc<decltype(C::M)>() },
#define IEEX_CLASS_END(C) };
#include "ieex/generated/layout_members.inc"
#undef IEEX_CLASS
#undef IEEX_FLAT_CLASS
#undef IEEX_MEMBER
#undef IEEX_OWN
#undef IEEX_CLASS_END

#define IEEX_CLASS(C, W32SIZE) { #C, &TypeKey<C>::id, W32SIZE, sizeof(C), k_members_##C, \
    static_cast<std::uint32_t>(sizeof(k_members_##C) / sizeof(MemberInfo)), false },
#define IEEX_FLAT_CLASS(C, W32SIZE) { #C, &TypeKey<C>::id, W32SIZE, sizeof(C), k_members_##C, \
    static_cast<std::uint32_t>(sizeof(k_members_##C) / sizeof(MemberInfo)), sizeof(C) == (W32SIZE) },
#define IEEX_MEMBER(C, M, PATH, W32OFF, W32SIZE)
#define IEEX_OWN(C, M, W32OFF, W32SIZE)
#define IEEX_CLASS_END(C)
const ClassInfo k_classes[] = {
#include "ieex/generated/layout_members.inc"
};
#undef IEEX_CLASS
#undef IEEX_FLAT_CLASS
#undef IEEX_MEMBER
#undef IEEX_OWN
#undef IEEX_CLASS_END
    // clang-format on

    struct Index {
        std::unordered_map<const void*, const ClassInfo*> by_key;
        std::unordered_map<std::string, const ClassInfo*> by_name;
        Index()
        {
            for (const ClassInfo& c : k_classes) {
                by_key[c.key] = &c;
                by_name[c.name] = &c;
            }
        }
    };

    const Index& index()
    {
        static const Index i;
        return i;
    }

} // namespace

const ClassInfo* find_class(const void* key)
{
    auto it = index().by_key.find(key);
    return it == index().by_key.end() ? nullptr : it->second;
}

const ClassInfo* find_class_named(const std::string& name)
{
    auto it = index().by_name.find(name);
    return it == index().by_name.end() ? nullptr : it->second;
}

std::size_t class_count() { return sizeof(k_classes) / sizeof(k_classes[0]); }

const ClassInfo* class_at(std::size_t i) { return i < class_count() ? &k_classes[i] : nullptr; }

const MemberInfo* member_at(const ClassInfo* c, std::uint32_t w32_off)
{
    if (!c || !c->member_count)
        return nullptr;
    // members are sorted by w32_off; the last one starting at or before the
    // offset is the candidate (members never overlap except unions, where
    // the first declared wins, like the exe's own field use)
    const MemberInfo* begin = c->members;
    const MemberInfo* end = c->members + c->member_count;
    const MemberInfo* it = std::upper_bound(begin, end, w32_off,
        [](std::uint32_t off, const MemberInfo& m) { return off < m.w32_off; });
    while (it != begin) {
        --it;
        if (w32_off < it->w32_off + std::max<std::uint32_t>(it->w32_size, 1))
            return it;
        if (it->w32_off + it->w32_size <= w32_off && (it == begin || (it - 1)->w32_off != it->w32_off))
            break;
    }
    return nullptr;
}

} // namespace iwd2r::ieex

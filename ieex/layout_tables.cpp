// IEex prototype (IWD2R_IWD2EE): the generated layout tables, expanded with
// this build's offsetof/sizeof/decltype (see layout.h).
#include "ieex/layout.h"

#include <algorithm>
#include <set>
#include <typeindex>
#include <unordered_map>
#include <utility>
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

    template <class C>
    const TypeDesc* base_list_desc()
    {
        if constexpr (ListElem<C>::is_list) {
            static const TypeDesc d { Kind::PtrList, false, sizeof(CPtrList), nullptr,
                list_data_desc<typename ListElem<C>::type>(), 0, false, false, false, nullptr };
            return &d;
        } else {
            return nullptr;
        }
    }

    // clang-format off
#define IEEX_CLASS(C, W32SIZE) const MemberInfo k_members_##C[] = {
#define IEEX_FLAT_CLASS(C, W32SIZE) IEEX_CLASS(C, W32SIZE)
#define IEEX_MEMBER(C, M, PATH, W32OFF, W32SIZE) \
    { PATH, W32OFF, W32SIZE, static_cast<std::uint32_t>(offsetof(C, M)), type_desc<decltype(C::M)>() },
#define IEEX_OWN(C, M, W32OFF, W32SIZE) \
    { #M, W32OFF, W32SIZE, static_cast<std::uint32_t>(offsetof(C, M)), type_desc<decltype(C::M)>() },
// The last row matches no offset: some classes list no member, and MSVC has
// no empty arrays.
#define IEEX_CLASS_END(C) { "", 0xFFFFFFFFu, 0, 0, nullptr } };
#include "ieex/generated/layout_members.inc"
#undef IEEX_CLASS
#undef IEEX_FLAT_CLASS
#undef IEEX_MEMBER
#undef IEEX_OWN
#undef IEEX_CLASS_END

#define IEEX_TYPE_FIELDS(C) &typeid(C), std::is_polymorphic_v<C>, base_list_desc<C>()
#define IEEX_CLASS(C, W32SIZE) { #C, &TypeKey<C>::id, W32SIZE, sizeof(C), k_members_##C, \
    static_cast<std::uint32_t>(sizeof(k_members_##C) / sizeof(MemberInfo) - 1), false, IEEX_TYPE_FIELDS(C) },
#define IEEX_FLAT_CLASS(C, W32SIZE) { #C, &TypeKey<C>::id, W32SIZE, sizeof(C), k_members_##C, \
    static_cast<std::uint32_t>(sizeof(k_members_##C) / sizeof(MemberInfo) - 1), sizeof(C) == (W32SIZE), IEEX_TYPE_FIELDS(C) },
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

    // Row C, column B: C derives from B, and B sits at C's start.
    template <class... T>
    struct TypeList { };
    template <class C, class B>
    bool base_at_start()
    {
        if constexpr (std::is_base_of_v<B, C>) {
            // Not a virtual base: static_cast down compiles.
            alignas(16) static const char room[16] = {};
            const C* c = reinterpret_cast<const C*>(room);
            return static_cast<const void*>(static_cast<const B*>(c)) == room;
        } else {
            return false;
        }
    }
    struct End { };
    using AllClasses = TypeList<
#define IEEX_CLASS(C, W32SIZE) C,
#define IEEX_FLAT_CLASS(C, W32SIZE) C,
#define IEEX_MEMBER(C, M, PATH, W32OFF, W32SIZE)
#define IEEX_OWN(C, M, W32OFF, W32SIZE)
#define IEEX_CLASS_END(C)
#include "ieex/generated/layout_members.inc"
#undef IEEX_CLASS
#undef IEEX_FLAT_CLASS
#undef IEEX_MEMBER
#undef IEEX_OWN
#undef IEEX_CLASS_END
        End>;
    using KeyPair = std::pair<const void*, const void*>;
    template <class C, class... B>
    void add_bases(std::set<KeyPair>& out, TypeList<B...>)
    {
        ((base_at_start<C, B>() ? void(out.emplace(&TypeKey<C>::id, &TypeKey<B>::id)) : void()), ...);
    }
    template <class... C>
    std::set<KeyPair> all_bases(TypeList<C...> all)
    {
        std::set<KeyPair> out;
        (add_bases<C>(out, all), ...);
        return out;
    }

    // C2DArray's own members are protected and its base is a template, so
    // the generator lists none; the Lua reads all of them (IEex_2DAGetAt...).
    struct C2DArrayLayout : C2DArray {
        static ClassInfo info()
        {
#define IEEX_ROW(M, W32OFF, W32SIZE)                                                                                           \
    {                                                                                                                          \
        #M, W32OFF, W32SIZE, static_cast<std::uint32_t>(offsetof(C2DArrayLayout, M)), type_desc<decltype(C2DArrayLayout::M)>() \
    }
            static const MemberInfo members[] = {
                IEEX_ROW(bLoading, 0x0, 4),
                IEEX_ROW(pRes, 0x4, 4),
                IEEX_ROW(cResRef, 0x8, 8),
                IEEX_ROW(m_pNamesX, 0x10, 4),
                IEEX_ROW(m_pNamesY, 0x14, 4),
                IEEX_ROW(m_pArray, 0x18, 4),
                IEEX_ROW(m_default, 0x1C, 4),
                IEEX_ROW(m_nSizeX, 0x20, 2),
                IEEX_ROW(m_nSizeY, 0x22, 2),
            };
#undef IEEX_ROW
            return { "C2DArray", &TypeKey<C2DArray>::id, 0x24, sizeof(C2DArray), members,
                static_cast<std::uint32_t>(sizeof(members) / sizeof(MemberInfo)), false, IEEX_TYPE_FIELDS(C2DArray) };
        }
    };

    struct Index {
        ClassInfo c2darray = C2DArrayLayout::info();
        std::unordered_map<const void*, const ClassInfo*> by_key;
        std::unordered_map<std::string, const ClassInfo*> by_name;
        std::unordered_map<std::type_index, const ClassInfo*> by_type;
        Index()
        {
            add(c2darray); // first: emplace keeps it over the empty generated row
            for (const ClassInfo& c : k_classes)
                add(c);
        }
        void add(const ClassInfo& c)
        {
            by_key.emplace(c.key, &c);
            by_name.emplace(c.name, &c);
            by_type.emplace(std::type_index(*c.type), &c);
        }
    };

    const Index& index()
    {
        // never destroyed: the game thread may still use it at the end
        static const Index& i = *new Index;
        return i;
    }

} // namespace

std::uint32_t exe_vtable(const std::type_info& t)
{
    static const auto& tables = *new std::unordered_map<std::type_index, std::uint32_t> {
        { typeid(CGameObject84D624), 0x84D624 },
        { typeid(CGameObject84F0DC), 0x84F0DC },
        { typeid(CGameObject84F14C), 0x84F14C },
        { typeid(CGameChunk), 0x85BF10 },
        { typeid(CGameObject85BF7C), 0x85BF7C },
        { typeid(CGameObject85BFE8), 0x85BFE8 },
        { typeid(CProjectile850F9C), 0x850F9C },
    };
    auto it = tables.find(t);
    return it == tables.end() ? 0 : it->second;
}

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

const ClassInfo* find_class_type(const std::type_info& t)
{
    auto it = index().by_type.find(std::type_index(t));
    return it == index().by_type.end() ? nullptr : it->second;
}

bool class_is_a(const void* derived, const void* base)
{
    static const auto& bases = *new std::set<KeyPair>(all_bases(AllClasses {}));
    return derived == base || bases.count({ derived, base }) != 0;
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

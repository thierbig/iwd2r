// IEex prototype (IWD2R_IWD2EE): the offset translation tables.
//
// IEex's Lua addresses engine objects as `object + exe offset`. A class's
// table lists every member with its offset in the original exe's layout
// (the Win32 build's PDB offsets, which the layout work pins to the exe) and
// its offset in THIS build, computed by the compiler (offsetof/sizeof). On
// the Win32 build the two agree wherever our layout matches the exe; on a
// 64-bit build every member after the first pointer moves, and the tables
// are what lets a `creature + 0x4AD8` from the Lua land on m_equipment.
//
// The member lists are generated (tools/ieex/gen_layout.py) into
// ieex/generated/layout_members.inc; the types come from decltype, so a
// member's kind (scalar, pointer, embedded class, array) and its pointee are
// the compiler's, not the generator's.
#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <type_traits>

namespace iwd2r::ieex {

// One address per type, valid for incomplete types too (pointees).
template <class T>
struct TypeKey {
    static const char id;
};
template <class T>
const char TypeKey<T>::id = 0;

enum class Kind : std::uint8_t {
    Scalar, // integers, enums, floats: little-endian bytes, maybe resized
    Pointer, // 4 bytes in the exe layout, sizeof(void*) here
    Class, // an embedded struct/class/union: recurse into its table
    Array, // elem * count
    Opaque, // member function pointers and the like: never translated
};

struct TypeDesc {
    Kind kind;
    bool is_signed;
    std::uint32_t host_size;
    const void* key; // Class: the class; Pointer: the pointee
    const TypeDesc* elem; // Array element; Pointer: the pointee if scalar
    std::uint32_t count; // Array extent
    bool pointee_char; // Pointer: to char (a C string: extent strlen + 1)
    bool is_bool; // Scalar: bool (writes store 0 or 1 only)
};

// sizeof(T), or 0 for void and incomplete types.
template <class T, class = void>
struct SizeOrZero {
    static constexpr std::uint32_t value = 0;
};
template <class T>
struct SizeOrZero<T, std::void_t<decltype(sizeof(T))>> {
    static constexpr std::uint32_t value = std::is_void_v<T> ? 0 : static_cast<std::uint32_t>(sizeof(T));
};

template <class T>
const TypeDesc* type_desc()
{
    using U = std::remove_cv_t<T>;
    if constexpr (std::is_array_v<U>) {
        static const TypeDesc d { Kind::Array, false, sizeof(U), nullptr,
            type_desc<std::remove_extent_t<U>>(), static_cast<std::uint32_t>(std::extent_v<U>), false, false };
        return &d;
    } else if constexpr (std::is_pointer_v<U>) {
        using P = std::remove_cv_t<std::remove_pointer_t<U>>;
        const TypeDesc* elem = nullptr;
        if constexpr (std::is_arithmetic_v<P> || std::is_enum_v<P>)
            elem = type_desc<P>();
        static const TypeDesc d { Kind::Pointer, false, sizeof(U), &TypeKey<P>::id, elem, 0,
            std::is_same_v<P, char>, false };
        return &d;
    } else if constexpr (std::is_class_v<U> || std::is_union_v<U>) {
        static const TypeDesc d { Kind::Class, false, sizeof(U), &TypeKey<U>::id, nullptr, 0, false, false };
        return &d;
    } else if constexpr (std::is_enum_v<U>) {
        static const TypeDesc d { Kind::Scalar, std::is_signed_v<std::underlying_type_t<U>>, sizeof(U),
            nullptr, nullptr, 0, false, false };
        return &d;
    } else if constexpr (std::is_arithmetic_v<U>) {
        static const TypeDesc d { Kind::Scalar, std::is_signed_v<U>, sizeof(U), nullptr, nullptr, 0, false,
            std::is_same_v<U, bool> };
        return &d;
    } else {
        static const TypeDesc d { Kind::Opaque, false, sizeof(U), nullptr, nullptr, 0, false, false };
        return &d;
    }
}

struct MemberInfo {
    const char* name; // Base::member for inherited members
    std::uint32_t w32_off; // the exe layout (our Win32 PDB)
    std::uint32_t w32_size; // its size there
    std::uint32_t host_off; // offsetof in this build
    const TypeDesc* type; // decltype in this build
};

struct ClassInfo {
    const char* name;
    const void* key;
    std::uint32_t w32_size;
    std::uint32_t host_size;
    const MemberInfo* members; // sorted by w32_off
    std::uint32_t member_count;
    // No pointer, vfptr or vbptr in the exe layout and the same sizeof
    // here: the bytes are the exe's bytes, so offsets the member table does
    // not cover (non-public members such as CResRef::m_resRef) read flat.
    bool flat;
};

// The generated registry.
const ClassInfo* find_class(const void* key);
const ClassInfo* find_class_named(const std::string& name);
std::size_t class_count();
const ClassInfo* class_at(std::size_t i);

// The member of `c` whose exe-layout bytes cover `w32_off`, or nullptr
// (padding, or a member the generator could not name).
const MemberInfo* member_at(const ClassInfo* c, std::uint32_t w32_off);

} // namespace iwd2r::ieex

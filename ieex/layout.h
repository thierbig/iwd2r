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

#include <bitset>
#include <cstddef>
#include <cstdint>
#include <string>
#include <type_traits>
#include <typeinfo>
#include <vector>

// The two compat (MFC) types whose exe layout the host translates itself:
// a CString is one pointer to its text; a CPtrList is seven fields and
// nodes of { next, prev, data } (compat/mfc_list.h).
class CString;
class CPtrList;
template <class BASE_CLASS, class TYPE>
class CTypedPtrList;

namespace iwd2r::ieex {

// One address per type, valid for incomplete types too (pointees). Not
// const: MSVC's linker may fold equal read-only data into one (/OPT:ICF), and
// every class would then have the same key.
template <class T>
struct TypeKey {
    static char id;
};
template <class T>
char TypeKey<T>::id = 0;

enum class Kind : std::uint8_t {
    Scalar, // integers, enums, floats: little-endian bytes, maybe resized
    Pointer, // 4 bytes in the exe layout, sizeof(void*) here
    Class, // an embedded struct/class/union: recurse into its table
    Array, // elem * count
    Opaque, // member function pointers and the like: never translated
    PtrList, // a CPtrList (0x1C bytes in the exe); elem: what the data is
    Vector, // a std::vector (VC6: allocator, first, last, end); elem: its element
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
    bool is_cstring; // Pointer: a CString (one pointer to its text; read-only)
    // Pointer to a polymorphic class: the object's dynamic type.
    const std::type_info& (*dynamic)(const void*);
    // Vector: its elements here.
    void (*elements)(const void* vector, const void** first, std::uint32_t* count) = nullptr;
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

// The TYPE of the CTypedPtrList<CPtrList, TYPE> a class is or derives from;
// void when it is no such list.
template <class T>
T typed_list_elem(const CTypedPtrList<CPtrList, T>*);
void typed_list_elem(...);
template <class T, class = void>
struct ListElem {
    static constexpr bool is_list = false;
    using type = void;
};
template <class T>
struct ListElem<T, std::enable_if_t<(sizeof(T) > 0) && std::is_base_of_v<CPtrList, T>>> {
    static constexpr bool is_list = true;
    using type = decltype(typed_list_elem(static_cast<const T*>(nullptr)));
};

// Exactly a CTypedPtrList (not a class derived from one, which has its own
// layout table).
template <class T>
struct is_typed_list : std::false_type { };
template <class T>
struct is_typed_list<CTypedPtrList<CPtrList, T>> : std::true_type { };

// std::is_polymorphic, false for incomplete types.
template <class T, class = void>
struct IsPolymorphic : std::false_type { };
template <class T>
struct IsPolymorphic<T, std::enable_if_t<(sizeof(T) > 0) && std::is_class_v<T>>> : std::is_polymorphic<T> { };

template <class T>
inline constexpr bool small_bitset = false;
template <std::size_t N>
inline constexpr bool small_bitset<std::bitset<N>> = N <= 32;

template <class T>
struct is_vector : std::false_type { };
template <class T>
struct is_vector<std::vector<T>> : std::negation<std::is_same<T, bool>> { };

template <class V>
void vector_elements(const void* vector, const void** first, std::uint32_t* count)
{
    const V* v = static_cast<const V*>(vector);
    *first = v->data();
    *count = static_cast<std::uint32_t>(v->size());
}

template <class T>
const std::type_info& dynamic_type(const void* p)
{
    return typeid(*static_cast<const T*>(p));
}

template <class T>
const TypeDesc* type_desc();

// What a list's data dword holds: a pointer to a class, or a plain number
// (the engine keeps object ids in CTypedPtrList<CPtrList, LONG*>).
template <class E>
const TypeDesc* list_data_desc()
{
    if constexpr (std::is_pointer_v<E>) {
        using P = std::remove_cv_t<std::remove_pointer_t<E>>;
        if constexpr (std::is_class_v<P>)
            return type_desc<E>();
    }
    return nullptr;
}

template <class T>
const TypeDesc* type_desc()
{
    using U = std::remove_cv_t<T>;
    if constexpr (std::is_array_v<U>) {
        static const TypeDesc d { Kind::Array, false, sizeof(U), nullptr,
            type_desc<std::remove_extent_t<U>>(), static_cast<std::uint32_t>(std::extent_v<U>), false, false, false, nullptr };
        return &d;
    } else if constexpr (std::is_pointer_v<U>) {
        using P = std::remove_cv_t<std::remove_pointer_t<U>>;
        const TypeDesc* elem = nullptr;
        if constexpr (std::is_arithmetic_v<P> || std::is_enum_v<P> || std::is_pointer_v<P>
            || std::is_same_v<P, CString>)
            elem = type_desc<P>();
        const std::type_info& (*dynamic)(const void*) = nullptr;
        if constexpr (IsPolymorphic<P>::value)
            dynamic = &dynamic_type<P>;
        static const TypeDesc d { Kind::Pointer, false, sizeof(U), &TypeKey<P>::id, elem, 0,
            std::is_same_v<P, char>, false, false, dynamic };
        return &d;
    } else if constexpr (std::is_same_v<U, CString>) {
        static const TypeDesc d { Kind::Pointer, false, sizeof(void*), &TypeKey<char>::id, type_desc<char>(), 0,
            true, false, true, nullptr };
        return &d;
    } else if constexpr (std::is_same_v<U, CPtrList> || is_typed_list<U>::value) {
        static const TypeDesc d { Kind::PtrList, false, sizeof(U), nullptr,
            list_data_desc<typename ListElem<U>::type>(), 0, false, false, false, nullptr };
        return &d;
    } else if constexpr (is_vector<U>::value) {
        static const TypeDesc d { Kind::Vector, false, sizeof(U), nullptr, type_desc<typename U::value_type>(), 0, false,
            false, false, nullptr, &vector_elements<U> };
        return &d;
    } else if constexpr (small_bitset<U>) {
        // One dword in the exe; here one word of the host's size, lowest
        // byte first on every machine iwd2r runs on.
        static const TypeDesc d { Kind::Scalar, false, sizeof(U), nullptr, nullptr, 0, false, false, false, nullptr };
        return &d;
    } else if constexpr (std::is_class_v<U> || std::is_union_v<U>) {
        static const TypeDesc d { Kind::Class, false, sizeof(U), &TypeKey<U>::id, nullptr, 0, false, false, false, nullptr };
        return &d;
    } else if constexpr (std::is_enum_v<U>) {
        static const TypeDesc d { Kind::Scalar, std::is_signed_v<std::underlying_type_t<U>>, sizeof(U),
            nullptr, nullptr, 0, false, false, false, nullptr };
        return &d;
    } else if constexpr (std::is_arithmetic_v<U>) {
        static const TypeDesc d { Kind::Scalar, std::is_signed_v<U>, sizeof(U), nullptr, nullptr, 0, false,
            std::is_same_v<U, bool>, false, nullptr };
        return &d;
    } else {
        static const TypeDesc d { Kind::Opaque, false, sizeof(U), nullptr, nullptr, 0, false, false, false, nullptr };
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
    const std::type_info* type;
    bool polymorphic;
    // A class derived from CPtrList: the list at its start (elem as in
    // TypeDesc PtrList), for the bytes 0..0x1C no member covers.
    const TypeDesc* list;
};

// The exe address of the vtable of the few classes the Lua tells apart by it
// (IEex_IterateProjectiles and its like); 0 for the others.
std::uint32_t exe_vtable(const std::type_info& t);

// The generated registry.
const ClassInfo* find_class(const void* key);
const ClassInfo* find_class_named(const std::string& name);
const ClassInfo* find_class_type(const std::type_info& t);
std::size_t class_count();
// Whether the class `derived` is, or has as a base at its start, the class
// `base` (keys as in ClassInfo; an unknown class is only itself).
bool class_is_a(const void* derived, const void* base);
const ClassInfo* class_at(std::size_t i);

// The member of `c` whose exe-layout bytes cover `w32_off`, or nullptr
// (padding, or a member the generator could not name).
const MemberInfo* member_at(const ClassInfo* c, std::uint32_t w32_off);

} // namespace iwd2r::ieex

// IEex prototype (IWD2R_IWD2EE): the 32-bit address space the Lua sees.
//
// IEex's Lua holds every engine pointer as a 32-bit number and does
// arithmetic on it (`share + 0x4AD8`, `effect - 0x4`). Here those numbers
// are addresses in a virtual space that never aliases host memory:
//
//   exe image  0x400000..0xA21000   the original exe's bytes when a copy is
//                                   given (IEex reads code before patching
//                                   it), else zeros; every write is a patch
//                                   and goes to the journal, never to code
//   synthetic  0x10000000 and up    IEex_Malloc blocks, code pages it
//                                   assembles into (kept, never executed),
//                                   native-label stubs, and views of live
//                                   engine objects
//
// An object view maps exe-layout offsets to this build's members through
// the layout tables (layout.h): byte by byte, so a dword that straddles two
// members works, and pointer members read as the view address of their
// pointee (registered on first sight). A 64-bit build therefore runs the
// same Lua unchanged; so does a Win32 build whose layout drifted from the
// exe, as far as the table's offsets are the exe's.
#pragma once

#include <cstdint>
#include <functional>
#include <map>
#include <memory>
#include <string>
#include <unordered_map>
#include <vector>

#include "ieex/layout.h"

namespace iwd2r::ieex {

using Addr = std::uint32_t;

constexpr Addr kExeBase = 0x400000;
constexpr Addr kExeEnd = 0xA21000;
constexpr Addr kSyntheticBase = 0x10000000;

class Log;

enum class RegionKind : std::uint8_t { Heap,
    Code,
    Native,
    Object,
    Data };

struct Region {
    Addr base = 0;
    std::uint32_t size = 0;
    RegionKind kind = RegionKind::Heap;
    std::string name;
    std::vector<std::uint8_t> bytes; // Heap / Code / Native / Data backing
    void* host = nullptr; // Object: the live object
    const ClassInfo* cls = nullptr; // Object: its layout (nullptr = flat)
    std::uint32_t count = 1; // Object: elements (a heap array)
    std::uint32_t flat_size = 0; // Object, flat: host bytes that may be read
};

struct PatchByte {
    Addr addr;
    std::uint8_t before;
    std::uint8_t after;
};

class Vas {
public:
    explicit Vas(Log& log);

    // The original exe's mapped image (section bytes at their RVAs). False
    // (and the image stays zero) when the file is not a PE32 for 0x400000.
    bool load_exe_image(const std::string& path);
    bool has_exe_image() const { return exe_loaded_; }

    Addr alloc(std::uint32_t size, RegionKind kind, const std::string& name);
    bool free(Addr a);
    // A view of a live object of class `cls` (exe size `cls->w32_size`).
    // The same host pointer and class map to the same view.
    // `count` > 1: an array of `count` objects (the view is count *
    // w32_size bytes; element i is host + i * host_size).
    Addr map_object(void* host, const ClassInfo* cls, const std::string& name, std::uint32_t count = 1);
    // `size` bytes of address space nothing is mapped into (reads log
    // read-unmapped): room for views placed with map_object_at.
    Addr reserve(std::uint32_t size);
    // map_object at a chosen address inside a reserved hole (an engine
    // object embedded in one the host does not have: CChitin::cDimm).
    Addr map_object_at(Addr at, void* host, const ClassInfo* cls, const std::string& name);
    // A flat view of `size` host bytes (a C string, a scalar buffer).
    Addr map_flat(void* host, std::uint32_t size, const std::string& name);
    // The view address for a host pointer seen in a pointer member `t`: an
    // existing view or block that contains it, else a new view of the
    // pointee: a class view (of `count` elements), a C string, `count`
    // scalars, or (pointee unknown) an empty view whose accesses are logged
    // and read zero - never host bytes past what the type proves is there.
    Addr to_view(const void* host, const TypeDesc* t, std::uint32_t count = 1);
    // The host pointer a view address stands for (pointer writes).
    void* to_host(Addr a);

    // An exe global (`IEex_ReadDword(0x8CF6DC)` is g_pBaldurChitin): reads
    // and writes of its four bytes go through get/set instead of the image.
    void bind_global(Addr a, const std::string& name, std::function<std::uint32_t()> get,
        std::function<void(std::uint32_t)> set);

    const Region* find(Addr a) const;
    Region* find(Addr a);

    std::uint8_t read8(Addr a);
    void write8(Addr a, std::uint8_t v);
    std::uint32_t read32(Addr a);
    void write32(Addr a, std::uint32_t v);
    std::string read_cstring(Addr a, std::size_t max = 1 << 16);
    void write_bytes(Addr a, const void* p, std::size_t n);

    // Exe-image writes in order (the patch journal).
    const std::vector<PatchByte>& patches() const { return patches_; }
    // Where the Lua was when each patch byte was written (index-aligned).
    std::function<std::string()> site; // set by the runtime

private:
    bool object_byte(Region& r, std::uint32_t off, std::uint8_t* rd, const std::uint8_t* wr);
    bool member_byte(const ClassInfo* c, std::uint8_t* host, std::uint32_t off, std::uint8_t* rd,
        const std::uint8_t* wr, const std::string& path);
    bool typed_byte(const TypeDesc* t, std::uint32_t w32_size, std::uint8_t* host, std::uint32_t off,
        std::uint8_t* rd, const std::uint8_t* wr, const std::string& path);

    std::uint32_t pointer_extent(const ClassInfo* c, const std::uint8_t* host, const char* member);

    Log& log_;
    std::uint32_t extent_hint_ = 0; // the pointer member being read: its array count
    std::vector<std::uint8_t> exe_;
    bool exe_loaded_ = false;
    std::vector<PatchByte> patches_;
    std::map<Addr, std::unique_ptr<Region>> regions_; // by base
    std::unordered_map<const void*, Addr> host_views_; // host object -> view
    Addr next_ = kSyntheticBase;
    // Pointer members are written a byte at a time (IEex_WriteDword is four
    // IEex_WriteByte calls): the bytes collect here until all four are in.
    struct Pending {
        std::uint8_t bytes[4];
        unsigned mask;
    };
    std::unordered_map<const void*, Pending> pending_;
    struct Global {
        std::string name;
        std::function<std::uint32_t()> get;
        std::function<void(std::uint32_t)> set;
        std::uint8_t staged[4];
        unsigned mask;
    };
    std::map<Addr, Global> globals_;
    // host object start -> view base, for pointers into a mapped object
    std::map<std::uintptr_t, Addr> host_index_;
    bool host_offset_to_w32(const ClassInfo* c, std::uint32_t host_off, std::uint32_t* w32);
    bool w32_to_host_offset(const ClassInfo* c, std::uint32_t w32, std::uint32_t* host_off);
};

} // namespace iwd2r::ieex

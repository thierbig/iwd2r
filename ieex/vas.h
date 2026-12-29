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
//
// An object keeps its view address for as long as it is the same object
// (IEex keys its bridges by object address, in both Lua states), but a view
// may be read or written only while it is fresh: its address was handed
// out (read from a pointer, given to a callback or returned by a call)
// during the current outermost entry into Lua. An address the Lua kept from
// an earlier entry may name an object the engine has freed since; using it
// reads zero and is logged as view-stale. Vas::Entry marks an entry.
//
// Both engine threads use one Vas: every public function takes its lock,
// which is never held while engine or Lua code runs.
#pragma once

#include <algorithm>
#include <cstdint>
#include <functional>
#include <iterator>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <unordered_map>
#include <vector>

#include "ieex/layout.h"

namespace iwd2r::ieex {

using Addr = std::uint32_t;

constexpr Addr kExeBase = 0x400000;
constexpr Addr kExeEnd = 0xA21000;
// All below 0x80000000: the Lua reads addresses as signed numbers and tests
// them with `> 0`.
constexpr Addr kSyntheticBase = 0x10000000;
constexpr Addr kViewBase = 0x30000000;
constexpr Addr kViewEnd = 0x7FF00000;
// The view of a class's vtable: slot reads give kVcallBase + slot, which
// Runtime::call dispatches on `this`.
constexpr Addr kVtableBase = 0x0E000000;
constexpr Addr kVcallBase = 0x0F000000;

class Log;
struct LogEntry;
struct Layout;

enum class RegionKind : std::uint8_t { Heap,
    Code,
    Native,
    Object,
    Data };

struct Region {
    // What nearly every read asks for, side by side.
    Addr base = 0;
    std::uint32_t size = 0;
    void* host = nullptr; // Object: the live object
    const ClassInfo* cls = nullptr; // Object: its layout (nullptr = flat)
    Layout* layout = nullptr; // Object: what is where in `cls` (Vas::layout_of)
    const TypeDesc* node = nullptr; // Object: a CPtrList node, and what its data is
    std::uint64_t stamp[2] = { 0, 0 };
    RegionKind kind = RegionKind::Heap;
    bool is_node = false;
    bool lazy_string = false; // Object, flat: measure the C string at first use
    bool pinned = false; // never stale (this space owns the host object)
    bool gone = false; // Object: freed since (Vas::object_gone)
    bool unused = false; // Heap: freed by the Lua, kept for the next block of its size
    bool holds = false; // Heap: an adopted object lies in it
    bool keep = false; // its address is not given to another view (Vas::keep)

    std::vector<std::uint8_t> bytes; // Heap / Code / Native / Data backing; Object that is gone: what it was
    std::uint32_t count = 1; // Object: elements (a heap array)
    std::uint32_t flat_size = 0; // Object, flat: host bytes that may be read
    const std::type_info& (*dynamic)(const void*) = nullptr; // resolve cls at first use
    const ClassInfo* static_cls = nullptr;
    const void* vptr = nullptr; // Object, dynamic: what `cls` was read from
    const TypeDesc* elem = nullptr; // Object: an array of `count` pointers or CStrings
    Region* next_unused = nullptr;
    Addr links[2] = { 0, 0 }; // a node that is gone: its next and previous
    std::string name;
    std::function<void()> dispose; // frees an adopted host object
};

struct PatchByte {
    Addr addr;
    std::uint8_t before;
    std::uint8_t after;
};

class Vas {
public:
    explicit Vas(Log& log);
    ~Vas();

    // One entry of Lua state `state` (0 sync, 1 async) on this thread:
    // the outermost one starts a new freshness epoch for that state.
    class Entry {
    public:
        Entry(Vas& v, int state);
        ~Entry();
        Entry(const Entry&) = delete;
        Entry& operator=(const Entry&) = delete;

    private:
        Vas& vas_;
        int saved_;
        int state_;
    };

    // The original exe's mapped image (section bytes at their RVAs). False
    // (and the image stays zero) when the file is not a PE32 for 0x400000.
    bool load_exe_image(const std::string& path);
    bool has_exe_image() const { return exe_loaded_; }

    // The view at `base` keeps its address when the space runs out, for an
    // address the Lua holds on to between entries. It still goes stale.
    void keep(Addr base);

    // The engine is about to free an object, or to take a node out of a list,
    // that the Lua may have in hand: the object reads zero from now on, the
    // node's links stay, so that a loop goes on from it. `what`: the class
    // the engine knows it by, nullptr for a list's node. A view at `host` of
    // anything else is of an object freed earlier, whose memory this one got.
    void object_gone(const void* host, const ClassInfo* what);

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
    // An engine object made by an adapter inside a block the Lua allocated
    // (its exe-sized bytes cannot hold ours): the exe-sized part of the block
    // from `at` on becomes a view of `host`, never stale; the block's free()
    // or release_adopted(at) runs `dispose`. An empty `dispose`: the engine
    // owns the object, and the view goes stale as any other. False when `at`
    // is in no heap block, or the object does not fit.
    bool adopt(Addr at, void* host, const ClassInfo* cls, std::function<void()> dispose);
    bool adopt_typed(Addr at, void* host, const TypeDesc* elem, std::function<void()> dispose);
    // Ends an adoption (the Lua ran the object's destructor): the address
    // is a plain zeroed block again.
    bool release_adopted(Addr at);
    // An object known by class name; its dynamic class when it has one.
    template <class T>
    Addr view_of(const T* host)
    {
        return to_view(host, type_desc<T*>());
    }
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
    // The live object at `a` when it is a T: the viewed object itself, one of
    // its members, or an array element. nullptr for anything else, another
    // class's object included.
    template <class T>
    T* object_at(Addr a)
    {
        const TypeDesc* t = type_desc<T>();
        return static_cast<T*>(object_of(a, t->key, t->is_cstring));
    }

    // An exe global (`IEex_ReadDword(0x8CF6DC)` is g_pBaldurChitin): reads
    // and writes of its four bytes go through get/set instead of the image.
    void bind_global(Addr a, const std::string& name, std::function<std::uint32_t()> get,
        std::function<void(std::uint32_t)> set);

    const Region* find(Addr a) const;
    const Region* look(Addr a) const;
    Region* find(Addr a);
    Region* look(Addr a);

    std::uint8_t read8(Addr a);
    void write8(Addr a, std::uint8_t v);
    std::uint32_t read32(Addr a);
    void write32(Addr a, std::uint32_t v);
    // Up to `max` bytes, ending before the first zero.
    std::string read_cstring(Addr a, std::size_t max = 1 << 16);
    void write_bytes(Addr a, const void* p, std::size_t n);

    // In the engine no exe image exists: a read of one that has no binding
    // logs exe-read, a write exe-write, and neither has an effect.
    void set_engine_mode() { refuse_exe_writes_ = true; }

    // Exe-image writes in order (the patch journal).
    const std::vector<PatchByte>& patches() const { return patches_; }
    // Where the Lua was when each patch byte was written (index-aligned).
    std::function<std::string()> site; // set by the runtime

private:
    // Where in an object a byte is, put into words only for the log.
    struct Path {
        const Path* outer;
        const char* name;
        const char* after = "";
        std::string text() const { return (outer ? outer->text() + "." : std::string()) + name + after; }
    };

    void* object_of(Addr a, const void* key, bool cstring);
    bool adopt_region(Addr at, std::uint32_t size, std::unique_ptr<Region> r);
    bool object_byte(Region& r, std::uint32_t off, std::uint8_t* rd, const std::uint8_t* wr);
    bool member_byte(const ClassInfo* c, std::uint8_t* host, std::uint32_t off, std::uint8_t* rd,
        const std::uint8_t* wr, const Path& path);
    bool typed_byte(const TypeDesc* t, std::uint32_t w32_size, std::uint8_t* host, std::uint32_t off,
        std::uint8_t* rd, const std::uint8_t* wr, const Path& path);

    std::uint32_t pointer_extent(const ClassInfo* c, const std::uint8_t* host, const char* member);
    // The 32-bit value at `off` when the class's layout says what it is; false
    // sends the read byte by byte, which also logs what there is to log.
    bool fast_read32(Region& r, std::uint32_t off, std::uint32_t* v);
    // The host byte at `off` when that is all there is to it.
    const std::uint8_t* plain_byte(Region& r, std::uint32_t off);
    // Reads a byte no member covers, for its log entry.
    void read_hole(Region& r, Layout& l, std::uint32_t off);
    LogEntry* hole_ = nullptr; // member_byte's last
    Layout& layout_of(Region& r);
    Addr list_field(const TypeDesc* elem, const std::uint8_t* host, std::uint32_t field);
    bool list_byte(const TypeDesc* t, std::uint8_t* host, std::uint32_t o, std::uint8_t* rd, const std::uint8_t* wr);
    Addr node_view(const void* node, const TypeDesc* data);
    // A class by its key, and the room a view of it keeps when only its
    // dynamic type says how large it is.
    struct Known {
        const void* key = nullptr;
        const ClassInfo* cls = nullptr;
        std::uint32_t reserve = 0;
    };
    const Known& known(const void* key);
    void resolve(Region& r);
    bool usable(Region& r);
    Addr view_for(const void* host, const TypeDesc* t, std::uint32_t count = 1);
    void touch(Region& r);
    bool fresh(const Region& r) const;
    Region& new_view(const void* host, std::uint32_t reserve);
    void drop(Addr base);
    void collect_stale();

    Log& log_;
    std::uint32_t extent_hint_ = 0; // the pointer member being read: its array count
    std::vector<std::uint8_t> exe_;
    bool exe_loaded_ = false;
    bool refuse_exe_writes_ = false;
    std::vector<PatchByte> patches_;
    std::map<Addr, std::unique_ptr<Region>> regions_; // by base
    std::map<Addr, std::unique_ptr<Region>> adopted_; // inside heap blocks, by base
    // find() without a search. Views lie a page apart from each other
    // (kGap): the one in each page of their range. Heap blocks: the one in each
    // 16 bytes, as far as this table goes.
    std::unique_ptr<Region*[]> view_pages_;
    std::vector<Region*> heap_cells_;
    void index_view(Region& r, bool in);
    // For all others, the regions find() gave last. Emptied when one goes.
    mutable const Region* recent_[4] = {};
    mutable unsigned next_recent_ = 0;
    void forget_recent() { std::fill(std::begin(recent_), std::end(recent_), nullptr); }
    std::unordered_map<const void*, Addr> host_views_; // host object -> view
    // Those asked for last; written with host_views_ by the next three only.
    struct Seen {
        const void* host = nullptr;
        Addr view = 0;
    };
    Seen seen_[4096];
    Seen& seen(const void* host) { return seen_[(reinterpret_cast<std::uintptr_t>(host) >> 4) % std::size(seen_)]; }
    Addr seen_view(const void* host); // 0: none
    void set_view(const void* host, Addr view);
    void forget_view(const void* host);
    Addr next_ = kSyntheticBase;
    Addr next_view_ = kViewBase;
    struct Unused {
        Region* first = nullptr;
        Region* last = nullptr;
    };
    std::unordered_map<std::uint32_t, Unused> free_heap_; // rounded size -> unused blocks, the oldest first
    Unused small_heap_[64]; // the same for those below 1 KB, by 16 bytes
    Unused& unused(std::uint32_t rounded) { return rounded < 0x400 ? small_heap_[rounded >> 4] : free_heap_[rounded]; }
    void put_away(Region& block);
    std::unordered_map<const ClassInfo*, std::unique_ptr<Layout>> layouts_;
    Known known_[256];
    // What object_of found in a class: the way there never changes.
    struct Part {
        const ClassInfo* cls = nullptr;
        const void* key = nullptr;
        std::uint32_t off = 0;
        bool cstring = false;
        std::int64_t host = -1;
    };
    Part parts_[256];
    static std::int64_t find_part(const ClassInfo* c, std::uint32_t off, const void* key, bool cstring);
    std::map<std::uintptr_t, Addr> host_blocks_; // our own blocks' bytes -> address
    std::uint64_t epoch_[2] = { 0, 0 };
    mutable std::recursive_mutex mutex_;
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

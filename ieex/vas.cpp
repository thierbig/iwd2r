#ifndef NOMINMAX
#define NOMINMAX // win_types.h: std::min below
#endif
#include "ieex/vas.h"

#include <algorithm>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>

#include "compat/mfc_list.h"
#include "ieex/log.h"

namespace iwd2r::ieex {

namespace {

    std::string hex(std::uint64_t v)
    {
        char buf[24];
        std::snprintf(buf, sizeof buf, "0x%llX", static_cast<unsigned long long>(v));
        return buf;
    }

    std::uint32_t le32(const std::uint8_t* p)
    {
        return p[0] | (p[1] << 8) | (p[2] << 16) | (static_cast<std::uint32_t>(p[3]) << 24);
    }

    // compat/mfc_list.h's CList and its node, by position (the members are
    // protected). The exe's: vptr, head, tail, count, free nodes, blocks,
    // block size (0x1C bytes); node: next, prev, data.
    struct ListShape {
        void* vptr;
        void* head;
        void* tail;
        int count;
        void* free_nodes;
        void* blocks;
        int block_size;
    };
    struct NodeShape {
        void* next;
        void* prev;
        void* data;
    };
    static_assert(sizeof(ListShape) == sizeof(CPtrList), "compat CPtrList layout changed");

    // The state whose Lua runs on this thread: 0 sync, 1 async, -1 none
    // (tests and the boot probe; then every view is fresh).
    thread_local int t_state = -1;

    // Address space a view keeps past its class's exe size, so that an
    // overrun reads unmapped space (logged) and not the next view.
    constexpr std::uint32_t kGap = 0x1000;

    // Bytes of the longest std::vector there may be (a creature's spells of
    // one level take a few hundred).
    constexpr std::uint32_t kLongestVector = 0x1000000;

    // Exe size to keep for a view of a polymorphic class whose dynamic
    // class is known only at the first use.
    std::uint32_t dynamic_reserve(const ClassInfo* c)
    {
        const std::string n = c->name;
        if (n == "CGameObject" || n == "CGameAIBase")
            return 0xA800; // CGameSprite is 0x9D16
        if (n == "CGameAnimationType")
            return 0x4000; // CGameAnimationTypeCharacterOld is 0x34BC
        // At least what a pointer to the derived class asks for, below: two
        // pointers to one engine are the same address then.
        if (n == "CWarp" || n == "CBaldurEngine")
            return 0x4000; // CScreenCharacter is 0x1856
        return c->w32_size + 0x800;
    }

    // Cells of 16 bytes find() looks heap blocks up in: 32 MB, more than the
    // Lua ever has at once; blocks past it are searched for.
    constexpr std::uint32_t kHeapCells = 0x200000;

} // namespace

// What the Lua finds at each byte of a class, worked out at the first read
// and kept: the walk through members, embedded classes and arrays is the
// same every time.
struct Layout {
    enum What : std::uint8_t {
        Unknown,
        Plain, // a byte here: `host`
        Zero, // past a member that is narrower here
        Pointer, // the first byte of a pointer: infos[info]
        List, // a byte of a CPtrList at `host`: infos[info]
        Hole, // no member's, nothing else's: reads zero, and is counted in the log
        Other, // the long way
    };
    enum Dword : std::uint8_t {
        NotSeen,
        Whole, // four bytes in a row
        Mixed, // of Plain, Zero and Hole bytes
        View, // a pointer, or a list's pointer to a node or its count
        Bytes, // the long way
    };
    struct Slot {
        std::int32_t host = 0;
        What kind = Unknown;
        Dword dword = NotSeen;
        std::uint16_t info = 0;
    };
    struct Info {
        const TypeDesc* type; // of the pointer, or what the list's data is
        const ClassInfo* owner = nullptr; // Pointer: the class it is a member of
        std::int32_t owner_host = 0;
        const char* name = nullptr; // Pointer: its name when it has an extent rule
        std::uint32_t field = 0; // List: the byte of it
    };
    explicit Layout(const ClassInfo* c)
        : cls(c)
        , slots(c->w32_size)
    {
    }
    Slot& at(std::uint32_t off)
    {
        Slot& s = slots[off];
        if (s.kind == Unknown)
            find(s, off);
        return s;
    }
    Dword dword_at(std::uint32_t off);

    const ClassInfo* cls;
    std::vector<Slot> slots;
    std::vector<Info> infos;
    std::unordered_map<std::uint32_t, LogEntry*> holes; // the entry of each one read

private:
    void find(Slot& s, std::uint32_t off);
};

using Guard = std::lock_guard<std::recursive_mutex>;

Vas::Entry::Entry(Vas& v, int state)
    : vas_(v)
    , saved_(t_state)
    , state_(state)
{
    if (t_state != state) {
        Guard lock(v.mutex_);
        ++v.epoch_[state];
    }
    t_state = state;
}

Vas::Entry::~Entry() { t_state = saved_; }

Vas::~Vas()
{
    for (auto& kv : adopted_)
        if (kv.second->dispose)
            kv.second->dispose();
}

Vas::Vas(Log& log)
    : log_(log)
    , exe_(kExeEnd - kExeBase, 0)
    , view_pages_(new Region*[(kViewEnd - kViewBase) >> 12]())
{
}

bool Vas::load_exe_image(const std::string& path)
{
    std::ifstream f(path, std::ios::binary);
    if (!f)
        return false;
    std::vector<std::uint8_t> file((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    if (file.size() < 0x200 || file[0] != 'M' || file[1] != 'Z')
        return false;
    const std::uint32_t pe = le32(&file[0x3C]);
    if (pe + 0xF8 > file.size() || std::memcmp(&file[pe], "PE\0\0", 4) != 0)
        return false;
    const std::uint16_t nsec = file[pe + 6] | (file[pe + 7] << 8);
    const std::uint16_t optsize = file[pe + 20] | (file[pe + 21] << 8);
    const std::uint8_t* opt = &file[pe + 24];
    if ((opt[0] | (opt[1] << 8)) != 0x10B || le32(opt + 28) != kExeBase)
        return false;
    const std::size_t sec0 = pe + 24 + optsize;
    for (std::uint16_t i = 0; i < nsec; ++i) {
        const std::size_t s = sec0 + i * 40u;
        if (s + 40 > file.size())
            return false;
        const std::uint32_t vsize = le32(&file[s + 8]);
        const std::uint32_t rva = le32(&file[s + 12]);
        const std::uint32_t rawsize = le32(&file[s + 16]);
        const std::uint32_t rawptr = le32(&file[s + 20]);
        const std::uint32_t n = std::min(vsize ? vsize : rawsize, rawsize);
        if (rawptr + static_cast<std::size_t>(n) > file.size() || kExeBase + rva + n > kExeEnd)
            continue;
        std::memcpy(&exe_[rva], &file[rawptr], n);
    }
    // The headers too: IEex never reads them, but the image is then whole.
    std::memcpy(&exe_[0], &file[0], std::min<std::size_t>(0x1000, file.size()));
    exe_loaded_ = true;
    return true;
}

Addr Vas::alloc(std::uint32_t size, RegionKind kind, const std::string& name)
{
    Guard lock(mutex_);
    if (size == 0)
        size = 1;
    // The Lua allocates a few bytes hundreds of thousands of times a second:
    // freed blocks of the same rounded size are used again. A gap follows
    // each, so a short overrun reads unmapped space.
    const std::uint32_t rounded = ((size + 0xF) & ~0xFu) + 0x10;
    if (kind == RegionKind::Heap) {
        Unused& u = unused(rounded);
        if (u.first) {
            Region& r = *u.first;
            u.first = r.next_unused;
            r.unused = r.holds = false;
            r.size = size;
            r.name = name;
            const bool away = r.bytes.capacity() == 0;
            if (away)
                r.bytes.reserve(rounded);
            r.bytes.assign(size, 0); // (never moves: it has the room)
            if (away)
                host_blocks_[reinterpret_cast<std::uintptr_t>(r.bytes.data())] = r.base;
            return r.base;
        }
    }
    auto r = std::make_unique<Region>();
    r->size = size;
    r->kind = kind;
    r->name = name;
    if (kind == RegionKind::Heap)
        r->bytes.reserve(rounded);
    r->bytes.assign(r->size, 0);
    if (kind == RegionKind::Heap) {
        r->base = next_;
        next_ += rounded;
        const std::uint32_t cell = (r->base - kSyntheticBase) >> 4;
        const std::uint32_t end = cell + (rounded >> 4);
        if (end <= kHeapCells) {
            if (heap_cells_.size() < end)
                heap_cells_.resize(std::max<std::size_t>(end, heap_cells_.size() * 2));
            std::fill(heap_cells_.begin() + cell, heap_cells_.begin() + end, r.get());
        }
    } else {
        next_ = (next_ + 0xFFF) & ~0xFFFu;
        r->base = next_;
        next_ += ((r->size + 0xFFF) & ~0xFFFu) + 0x1000;
    }
    const Addr base = r->base;
    if (next_ >= kViewBase)
        log_.note("setup", "heap-exhausted", "the Lua's allocations filled their address range", "");
    host_blocks_[reinterpret_cast<std::uintptr_t>(r->bytes.data())] = base;
    regions_[base] = std::move(r);
    return base;
}

void Vas::put_away(Region& block)
{
    Unused& u = unused(((block.size + 0xF) & ~0xFu) + 0x10);
    (u.first ? u.last->next_unused : u.first) = &block;
    u.last = &block;
    block.next_unused = nullptr;
    block.unused = true;
    if (block.size > 0x10000) { // the address stays its own, the memory goes back
        host_blocks_.erase(reinterpret_cast<std::uintptr_t>(block.bytes.data()));
        std::vector<std::uint8_t>().swap(block.bytes);
    }
}

bool Vas::free(Addr a)
{
    std::vector<Addr> inside;
    {
        Guard lock(mutex_);
        const std::uint32_t cell = (a - kSyntheticBase) >> 4;
        if (a >= kSyntheticBase && cell < heap_cells_.size() && heap_cells_[cell] && !heap_cells_[cell]->holds) {
            Region& r = *heap_cells_[cell];
            if (r.base != a || r.unused)
                return false;
            put_away(r);
            return true;
        }
        auto it = regions_.find(a);
        if (it == regions_.end() || it->second->kind != RegionKind::Heap || it->second->unused)
            return false;
        for (auto o = adopted_.lower_bound(a); o != adopted_.end() && o->first < a + it->second->size; ++o)
            inside.push_back(o->first);
    }
    for (Addr o : inside)
        if (!release_adopted(o))
            drop(o); // the engine's object: only the view ends
    Guard lock(mutex_);
    auto it = regions_.find(a);
    put_away(*it->second);
    return true;
}

bool Vas::adopt_region(Addr at, std::uint32_t size, std::unique_ptr<Region> r)
{
    auto it = regions_.upper_bound(at);
    if (it == regions_.begin())
        return false;
    --it;
    Region& block = *it->second;
    if (block.kind != RegionKind::Heap || block.unused || at - it->first >= block.size || at - it->first + size > block.size)
        return false;
    block.holds = true;
    // The Lua constructed over an object it never destroyed.
    std::vector<Addr> old;
    for (auto o = adopted_.begin(); o != adopted_.end() && o->first < at + size; ++o)
        if (o->first + o->second->size > at)
            old.push_back(o->first);
    for (Addr o : old)
        if (!release_adopted(o))
            drop(o);
    r->base = at;
    r->size = size;
    r->kind = RegionKind::Object;
    r->count = 1;
    r->pinned = static_cast<bool>(r->dispose);
    set_view(r->host, at);
    host_index_[reinterpret_cast<std::uintptr_t>(r->host)] = at;
    touch(*r);
    adopted_[at] = std::move(r);
    return true;
}

bool Vas::adopt(Addr at, void* host, const ClassInfo* cls, std::function<void()> dispose)
{
    if (!cls)
        return false;
    Guard lock(mutex_);
    auto r = std::make_unique<Region>();
    r->name = cls->name;
    r->host = host;
    r->cls = r->static_cls = cls;
    r->dispose = std::move(dispose);
    return adopt_region(at, cls->w32_size, std::move(r));
}

bool Vas::adopt_typed(Addr at, void* host, const TypeDesc* elem, std::function<void()> dispose)
{
    if (!elem)
        return false;
    Guard lock(mutex_);
    auto r = std::make_unique<Region>();
    r->host = host;
    r->elem = elem;
    r->dispose = std::move(dispose);
    return adopt_region(at, 4, std::move(r));
}

bool Vas::release_adopted(Addr at)
{
    std::function<void()> dispose;
    {
        Guard lock(mutex_);
        auto it = adopted_.find(at);
        if (it == adopted_.end() || !it->second->dispose)
            return false;
        dispose = std::move(it->second->dispose);
        drop(at);
    }
    dispose();
    return true;
}

bool Vas::fresh(const Region& r) const
{
    if (r.pinned || t_state < 0)
        return true;
    return r.stamp[t_state] == epoch_[t_state];
}

void Vas::touch(Region& r)
{
    if (t_state < 0)
        return;
    if (!fresh(r) && r.stamp[0] != epoch_[0] && r.stamp[1] != epoch_[1] && r.dynamic) {
        // The memory may hold another object of the hierarchy by now.
        r.cls = nullptr;
    }
    r.stamp[t_state] = epoch_[t_state];
}

void Vas::drop(Addr base)
{
    Guard lock(mutex_);
    auto it = adopted_.find(base);
    auto& in = it == adopted_.end() ? regions_ : adopted_;
    if (it == adopted_.end())
        it = regions_.find(base);
    if (it == in.end())
        return;
    const void* host = it->second->host;
    if (seen_view(host) == base)
        forget_view(host);
    auto hi = host_index_.find(reinterpret_cast<std::uintptr_t>(host));
    if (hi != host_index_.end() && hi->second == base)
        host_index_.erase(hi);
    forget_recent();
    index_view(*it->second, false);
    in.erase(it);
}

Addr Vas::seen_view(const void* host)
{
    Seen& s = seen(host);
    if (s.host == host && host)
        return s.view;
    auto it = host_views_.find(host);
    if (it == host_views_.end())
        return 0;
    s = { host, it->second };
    return it->second;
}

void Vas::set_view(const void* host, Addr view)
{
    host_views_[host] = view;
    seen(host) = { host, view };
}

void Vas::forget_view(const void* host)
{
    host_views_.erase(host);
    if (seen(host).host == host)
        seen(host) = {};
}

void Vas::index_view(Region& r, bool in)
{
    if (r.base < kViewBase || r.base + r.size > kViewEnd)
        return;
    for (Addr p = (r.base - kViewBase) >> 12; p <= (r.base + std::max(r.size, 1u) - 1 - kViewBase) >> 12; ++p)
        if (in || view_pages_[p] == &r)
            view_pages_[p] = in ? &r : nullptr;
}

void Vas::object_gone(const void* host, const ClassInfo* what)
{
    Guard lock(mutex_);
    Region* r = find(seen_view(host));
    if (!r || r->host != host)
        return;
    // Seen in the last entry of either state. (fresh() says yes to everything
    // when the engine deletes something while no Lua runs on this thread.)
    const bool seen = r->pinned || r->stamp[0] == epoch_[0] || r->stamp[1] == epoch_[1];
    const bool same = what ? !r->is_node && (r->static_cls == what || r->cls == what) : r->is_node;
    if (!same) {
        // Nothing to keep: the engine does not say when it frees a creature,
        // and what is there now is smaller than one.
    } else if (r->is_node && seen) {
        NodeShape n;
        std::memcpy(&n, host, sizeof n);
        const TypeDesc* data = r->node;
        const Addr next = node_view(n.next, data);
        const Addr prev = node_view(n.prev, data);
        r->links[0] = next;
        r->links[1] = prev;
    } else if (!r->is_node && seen) {
        // The original leaves a freed object's memory as it was until it is
        // used again, and some of the Lua counts on that: it takes its own
        // effect off and goes on reading it. This is what it was.
        Log::Mute quiet;
        resolve(*r);
        if (r->cls && r->count == 1) {
            std::vector<std::uint8_t> last(r->cls->w32_size);
            for (std::uint32_t off = 0; off < last.size(); ++off)
                if (member_at(r->cls, off))
                    object_byte(*r, off, &last[off], nullptr);
            r = find(seen_view(host)); // new views were made
            r->bytes = std::move(last);
        }
    }
    r->gone = true;
    forget_view(host);
    auto hi = host_index_.find(reinterpret_cast<std::uintptr_t>(host));
    if (hi != host_index_.end() && hi->second == r->base)
        host_index_.erase(hi);
}

void Vas::keep(Addr base)
{
    Guard lock(mutex_);
    auto it = regions_.find(base);
    if (it != regions_.end())
        it->second->keep = true;
}

// The view range is full: forget every view neither state may use now.
void Vas::collect_stale()
{
    std::vector<Addr> gone;
    for (auto it = regions_.lower_bound(kViewBase); it != regions_.end(); ++it) {
        const Region& r = *it->second;
        if (!r.pinned && !r.keep && r.kind == RegionKind::Object && r.stamp[0] != epoch_[0] && r.stamp[1] != epoch_[1])
            gone.push_back(it->first);
    }
    for (Addr a : gone)
        drop(a);
    log_.note("setup", "views-collected", "the view addresses ran out; stale ones are used again", "");
}

Region& Vas::new_view(const void* host, std::uint32_t reserve)
{
    const std::uint32_t span = ((reserve + 0xF) & ~0xFu) + kGap;
    for (int pass = 0;; ++pass) {
        // skip views that survived a collection
        while (next_view_ + span < kViewEnd) {
            auto it = regions_.upper_bound(next_view_ + span);
            if (it == regions_.begin())
                break;
            --it;
            if (it->first + it->second->size <= next_view_)
                break;
            next_view_ = ((it->first + it->second->size + 0xF) & ~0xFu) + kGap;
        }
        if (next_view_ + span < kViewEnd || pass)
            break;
        collect_stale();
        next_view_ = kViewBase;
    }
    auto r = std::make_unique<Region>();
    r->base = next_view_;
    r->size = reserve;
    r->kind = RegionKind::Object;
    r->host = const_cast<void*>(host);
    next_view_ += span;
    const Addr base = r->base;
    if (const Addr old = seen_view(host)) {
        const Region* o = find(old);
        if (o && !o->pinned)
            drop(old);
    }
    set_view(host, base);
    host_index_[reinterpret_cast<std::uintptr_t>(host)] = base;
    Region& ref = *r;
    index_view(ref, true);
    regions_[base] = std::move(r);
    touch(ref);
    return ref;
}

Addr Vas::map_object(void* host, const ClassInfo* cls, const std::string& name, std::uint32_t count)
{
    Guard lock(mutex_);
    if (const Addr view = seen_view(host)) {
        Region* r = find(view);
        if (r && r->cls == cls && r->count >= count) {
            touch(*r);
            return view;
        }
    }
    Region& r = new_view(host, cls ? cls->w32_size * count : 0);
    r.name = name.empty() && cls ? cls->name : name;
    r.cls = r.static_cls = cls;
    r.count = count;
    return r.base;
}

Addr Vas::reserve(std::uint32_t size)
{
    Guard lock(mutex_);
    next_ = (next_ + 0xFFF) & ~0xFFFu;
    const Addr base = next_;
    next_ += ((size + 0xFFF) & ~0xFFFu) + 0x1000;
    return base;
}

Addr Vas::map_object_at(Addr at, void* host, const ClassInfo* cls, const std::string& name)
{
    Guard lock(mutex_);
    auto r = std::make_unique<Region>();
    r->base = at;
    r->size = cls->w32_size;
    r->kind = RegionKind::Object;
    r->name = name;
    r->host = host;
    r->cls = r->static_cls = cls;
    r->pinned = true;
    set_view(host, at);
    host_index_[reinterpret_cast<std::uintptr_t>(host)] = at;
    forget_recent();
    regions_[at] = std::move(r);
    return at;
}

Addr Vas::map_flat(void* host, std::uint32_t size, const std::string& name)
{
    Guard lock(mutex_);
    if (const Addr view = seen_view(host)) {
        Region* r = find(view);
        if (r && !r->cls && !r->elem && !r->is_node && !r->lazy_string && r->flat_size >= size) {
            touch(*r);
            return view;
        }
    }
    // Reads just past the end log flat-overrun.
    Region& r = new_view(host, size + 0x40);
    r.name = name;
    r.flat_size = size;
    return r.base;
}

const Region* Vas::find(Addr a) const
{
    Guard lock(mutex_);
    return look(a);
}

// With the lock held.
const Region* Vas::look(Addr a) const
{
    if (a >= kViewBase) {
        const Region* r = a < kViewEnd ? view_pages_[(a - kViewBase) >> 12] : nullptr;
        return r && a - r->base < r->size ? r : nullptr;
    }
    const std::uint32_t cell = (a - kSyntheticBase) >> 4;
    if (a >= kSyntheticBase && cell < heap_cells_.size() && heap_cells_[cell] && !heap_cells_[cell]->holds) {
        const Region* r = heap_cells_[cell];
        return a - r->base < r->size && !r->unused ? r : nullptr;
    }
    for (const Region* r : recent_)
        if (r && a - r->base < r->size)
            return r;
    const Region* r = nullptr;
    auto in = adopted_.upper_bound(a);
    if (in != adopted_.begin() && a - (--in)->first < in->second->size) {
        r = in->second.get();
    } else {
        auto it = regions_.upper_bound(a);
        if (it == regions_.begin())
            return nullptr;
        --it;
        r = it->second.get();
        if (a - r->base >= r->size || r->unused)
            return nullptr;
    }
    if (r->kind != RegionKind::Heap) // (adopted objects lie inside those)
        recent_[next_recent_++ % std::size(recent_)] = r;
    return r;
}

Region* Vas::find(Addr a)
{
    return const_cast<Region*>(static_cast<const Vas*>(this)->find(a));
}

Region* Vas::look(Addr a)
{
    return const_cast<Region*>(static_cast<const Vas*>(this)->look(a));
}

void Vas::bind_global(Addr a, const std::string& name, std::function<std::uint32_t()> get,
    std::function<void(std::uint32_t)> set)
{
    Global g;
    g.name = name;
    g.get = std::move(get);
    g.set = std::move(set);
    g.mask = 0;
    globals_[a] = std::move(g);
}

bool Vas::host_offset_to_w32(const ClassInfo* c, std::uint32_t host_off, std::uint32_t* w32)
{
    if (!c)
        return false;
    for (std::uint32_t i = 0; i < c->member_count; ++i) {
        const MemberInfo& m = c->members[i];
        if (host_off < m.host_off || host_off >= m.host_off + m.type->host_size)
            continue;
        const std::uint32_t inner = host_off - m.host_off;
        if (m.type->kind == Kind::Class) {
            std::uint32_t sub;
            if (host_offset_to_w32(find_class(m.type->key), inner, &sub)) {
                *w32 = m.w32_off + sub;
                return true;
            }
        }
        if (inner == 0) {
            *w32 = m.w32_off;
            return true;
        }
        if (m.type->kind == Kind::Array && m.type->count) {
            const std::uint32_t esz = m.type->elem->host_size;
            const std::uint32_t ew = m.w32_size / m.type->count;
            if (esz && inner % esz == 0) {
                *w32 = m.w32_off + inner / esz * ew;
                return true;
            }
        }
        if (m.type->kind == Kind::Scalar && m.w32_size == m.type->host_size) {
            *w32 = m.w32_off + inner;
            return true;
        }
    }
    return false;
}

bool Vas::w32_to_host_offset(const ClassInfo* c, std::uint32_t w32, std::uint32_t* host_off)
{
    const MemberInfo* m = member_at(c, w32);
    if (!m)
        return false;
    const std::uint32_t inner = w32 - m->w32_off;
    if (m->type->kind == Kind::Class) {
        std::uint32_t sub;
        if (w32_to_host_offset(find_class(m->type->key), inner, &sub)) {
            *host_off = m->host_off + sub;
            return true;
        }
    }
    if (inner == 0) {
        *host_off = m->host_off;
        return true;
    }
    if (m->type->kind == Kind::Array && m->type->count) {
        const std::uint32_t ew = m->w32_size / m->type->count;
        if (ew && inner % ew == 0) {
            *host_off = m->host_off + inner / ew * m->type->elem->host_size;
            return true;
        }
    }
    if (m->type->kind == Kind::Scalar && m->w32_size == m->type->host_size) {
        *host_off = m->host_off + inner;
        return true;
    }
    return false;
}

const Vas::Known& Vas::known(const void* key)
{
    Known& k = known_[reinterpret_cast<std::uintptr_t>(key) % std::size(known_)];
    if (k.key != key) {
        k.key = key;
        k.cls = find_class(key);
        k.reserve = k.cls ? dynamic_reserve(k.cls) : 0;
    }
    return k;
}

Addr Vas::to_view(const void* host, const TypeDesc* t, std::uint32_t count)
{
    Guard lock(mutex_);
    return view_for(host, t, count);
}

// With the lock held.
Addr Vas::view_for(const void* host, const TypeDesc* t, std::uint32_t count)
{
    if (!host)
        return 0;
    const Known k = t && t->key ? known(t->key) : Known();
    const ClassInfo* cls = k.cls;
    if (const Addr view = seen_view(host)) {
        Region* r = look(view);
        if (r && r->count >= count) {
            // One object seen through pointers to its base and to its own
            // class keeps one address.
            const bool family = r->dynamic && t && t->dynamic && cls && k.reserve <= r->size;
            if (family && !fresh(*r))
                r->static_cls = cls;
            const bool same = cls                    ? (family || r->static_cls == cls || r->cls == cls)
                : t && t->pointee_char && count == 1 ? r->lazy_string
                : t && t->elem                       ? r->elem == t->elem || (!r->cls && !r->lazy_string && r->flat_size)
                                                     : fresh(*r);
            if (r->pinned || same) {
                touch(*r);
                if (r->dynamic && r->cls && std::memcmp(&r->vptr, host, sizeof r->vptr) != 0) {
                    r->cls = nullptr; // another object of the hierarchy, made in its place
                    if (cls)
                        r->static_cls = cls;
                }
                if (r->lazy_string)
                    r->flat_size = 0; // its text may have changed: measure again
                return view;
            }
        }
    }
    // Inside a mapped object (an embedded member, an array element)?
    const auto h = reinterpret_cast<std::uintptr_t>(host);
    auto it = host_index_.upper_bound(h);
    if (it != host_index_.begin()) {
        --it;
        Region* r = find(it->second);
        if (r && r->cls && fresh(*r) && h > it->first
            && h - it->first < std::uint64_t(r->cls->host_size) * r->count) {
            const std::uint32_t rel = static_cast<std::uint32_t>(h - it->first);
            const std::uint32_t idx = rel / r->cls->host_size;
            std::uint32_t w32;
            if (host_offset_to_w32(r->cls, rel - idx * r->cls->host_size, &w32)) {
                const Addr at = r->base + idx * r->cls->w32_size + w32;
                // An object deleted since leaves its view behind while the
                // Lua runs on, and the next one may be made where it was: a
                // class's object is part of this one only as such a member.
                if (r->pinned || !cls || !cls->polymorphic || object_of(at, t->key, false))
                    return at;
            }
        }
    }
    // A block this space owns (an IEex_Malloc result stored in the engine)?
    auto b = host_blocks_.upper_bound(h);
    if (b != host_blocks_.begin()) {
        --b;
        Region* r = find(b->second);
        if (r && h - b->first < r->bytes.size())
            return r->base + static_cast<Addr>(h - b->first);
    }
    if (cls) {
        if (cls->polymorphic && t->dynamic && count == 1) {
            // Which class it is, is read off the object at the first use:
            // a pointer the Lua only compares is never followed.
            Region& r = new_view(host, k.reserve);
            r.name = cls->name;
            r.static_cls = cls;
            r.dynamic = t->dynamic;
            return r.base;
        }
        Region& r = new_view(host, cls->w32_size * count);
        r.name = cls->name;
        r.cls = r.static_cls = cls;
        r.count = count;
        return r.base;
    }
    if (t && t->pointee_char && count == 1) {
        Region& r = new_view(host, 0x10000);
        r.name = "C string";
        r.lazy_string = true;
        return r.base;
    }
    if (t && t->elem && t->elem->kind == Kind::Pointer) {
        Region& r = new_view(host, 4 * count);
        r.name = "pointer array";
        r.elem = t->elem;
        r.count = count;
        return r.base;
    }
    if (t && t->elem)
        return map_flat(const_cast<void*>(host), t->elem->host_size * count, "scalar buffer");
    if (count > 1) // raw bytes whose number an extent rule gives
        return map_flat(const_cast<void*>(host), count, "bytes");
    // A pointer the Lua only compares: nothing is logged until it is used.
    Region& r = new_view(host, 0x40);
    r.name = "untyped";
    return r.base;
}

Addr Vas::node_view(const void* node, const TypeDesc* data)
{
    if (!node)
        return 0;
    if (const Addr view = seen_view(node)) {
        Region* r = look(view);
        if (r && r->is_node && r->node == data) {
            touch(*r);
            return view;
        }
    }
    Region& r = new_view(node, 0xC);
    r.name = "CPtrList node";
    r.is_node = true;
    r.node = data;
    return r.base;
}

// A CPtrList's exe bytes (0..0x1C).
bool Vas::list_byte(const TypeDesc* t, std::uint8_t* host, std::uint32_t o, std::uint8_t* rd, const std::uint8_t* wr)
{
    if (wr && o / 4 == 3 && *wr == 0) {
        // MERAISED empties the pile a dead character left by its count alone,
        // after it gave the items back, and has the pile deleted.
        host[offsetof(ListShape, count) + o % 4] = 0;
        return true;
    }
    if (wr) {
        log_.note("list-write", "CPtrList+" + hex(o & ~3u), "the Lua changes lists only through engine calls",
            site ? site() : "");
        return false;
    }
    if (rd)
        *rd = static_cast<std::uint8_t>(list_field(t->elem, host, o / 4) >> (8 * (o % 4)));
    return true;
}

// One of its seven dwords.
Addr Vas::list_field(const TypeDesc* elem, const std::uint8_t* host, std::uint32_t field)
{
    ListShape l;
    std::memcpy(&l, host, sizeof l);
    switch (field) {
    case 1:
        return node_view(l.head, elem);
    case 2:
        return node_view(l.tail, elem);
    case 3:
        return static_cast<std::uint32_t>(l.count);
    case 6:
        return static_cast<std::uint32_t>(l.block_size);
    default: // vtable, free nodes, blocks
        return 0;
    }
}

void Vas::resolve(Region& r)
{
    if (r.lazy_string && !r.flat_size) {
        const char* c = static_cast<const char*>(r.host);
        std::uint32_t n = 0;
        while (n < r.size - 1 && c[n])
            ++n;
        r.flat_size = n + 1;
    }
    if (r.dynamic && !r.cls) {
        const ClassInfo* c = find_class_type(r.dynamic(r.host));
        if (c && c->w32_size > r.size) {
            log_.note("view-too-small", c->name, std::string("seen through ") + r.static_cls->name,
                site ? site() : "");
            c = nullptr;
        }
        r.cls = c ? c : r.static_cls;
        std::memcpy(&r.vptr, r.host, sizeof r.vptr);
        r.name = r.cls->name;
    }
}

bool Vas::usable(Region& r)
{
    if (!fresh(r)) {
        log_.note("view-stale", r.name, "an address kept from an earlier entry into Lua; reads zero",
            site ? site() : "");
        return false;
    }
    if (r.gone) {
        if (!r.bytes.empty())
            log_.note("view-last", r.name, "an object the engine freed while the Lua ran; reads what it was",
                site ? site() : "");
        else if (!r.is_node)
            log_.note("view-gone", r.name, "an object the engine freed while the Lua ran; reads zero",
                site ? site() : "");
        return false;
    }
    resolve(r);
    return true;
}

void* Vas::to_host(Addr a)
{
    Guard lock(mutex_);
    Region* r = find(a);
    if (!r)
        return nullptr;
    const std::uint32_t off = a - r->base;
    if (r->kind == RegionKind::Object) {
        if (!usable(*r))
            return nullptr;
        if (r->is_node)
            return off == 0 ? r->host : nullptr;
        if (r->elem)
            return off % 4 == 0 && off / 4 < r->count
                ? static_cast<std::uint8_t*>(r->host) + std::size_t(off / 4) * r->elem->host_size
                : nullptr;
        if (!r->cls)
            return off <= r->flat_size ? static_cast<std::uint8_t*>(r->host) + off : nullptr;
        const std::uint32_t idx = off / r->cls->w32_size;
        const std::uint32_t rel = off - idx * r->cls->w32_size;
        if (idx >= r->count)
            return nullptr;
        std::uint32_t ho = 0;
        if (rel == 0 || w32_to_host_offset(r->cls, rel, &ho))
            return static_cast<std::uint8_t*>(r->host) + std::size_t(idx) * r->cls->host_size + ho;
        return nullptr;
    }
    return r->bytes.data() + off;
}

void* Vas::object_of(Addr a, const void* key, bool cstring)
{
    Guard lock(mutex_);
    Region* r = find(a);
    if (!r || r->kind != RegionKind::Object || !usable(*r))
        return nullptr;
    std::uint32_t off = a - r->base;
    auto* host = static_cast<std::uint8_t*>(r->host);
    if (r->elem)
        return cstring && r->elem->is_cstring && off % 4 == 0 && off / 4 < r->count
            ? host + std::size_t(off / 4) * r->elem->host_size
            : nullptr;
    if (!r->cls || off / r->cls->w32_size >= r->count)
        return nullptr;
    host += std::size_t(off / r->cls->w32_size) * r->cls->host_size;
    off %= r->cls->w32_size;
    Part& p = parts_[(off * 31 + reinterpret_cast<std::uintptr_t>(key) + (reinterpret_cast<std::uintptr_t>(r->cls) >> 4)) % std::size(parts_)];
    if (p.cls != r->cls || p.key != key || p.off != off || p.cstring != cstring)
        p = Part { r->cls, key, off, cstring, find_part(r->cls, off, key, cstring) };
    return p.host < 0 ? nullptr : host + p.host;
}

// Where in a `c` of this build the object of class `key` (or the CString) is
// that lies at the exe's offset `off`; -1 when there is none.
std::int64_t Vas::find_part(const ClassInfo* c, std::uint32_t off, const void* key, bool cstring)
{
    std::int64_t host = 0;
    while (c) {
        if (off == 0 && !cstring && class_is_a(c->key, key))
            return host;
        const MemberInfo* m = member_at(c, off);
        if (!m)
            return -1;
        const TypeDesc* t = m->type;
        std::uint32_t size = m->w32_size;
        off -= m->w32_off;
        host += m->host_off;
        while (t->kind == Kind::Array) {
            const std::uint32_t each = t->count ? size / t->count : 0;
            if (!each || off / each >= t->count)
                return -1;
            host += std::int64_t(off / each) * t->elem->host_size;
            off %= each;
            size = each;
            t = t->elem;
        }
        if (t->kind != Kind::Class)
            return cstring && t->is_cstring && off == 0 ? host : -1;
        if (off == 0 && !cstring && t->key == key)
            return host;
        c = find_class(t->key);
    }
    return -1;
}

bool Vas::typed_byte(const TypeDesc* t, std::uint32_t w32_size, std::uint8_t* host, std::uint32_t o,
    std::uint8_t* rd, const std::uint8_t* wr, const Path& path)
{
    switch (t->kind) {
    case Kind::Scalar:
        if (o >= t->host_size) {
            if (rd)
                *rd = 0;
            return true;
        }
        if (rd)
            *rd = host[o];
        if (wr) {
            // A bool holds 0 or 1 only: any non-zero exe byte is true.
            host[o] = t->is_bool ? static_cast<std::uint8_t>(*wr != 0) : *wr;
            // A narrower exe field (`long` is 4 bytes there, 8 on LP64):
            // its top byte decides the rest.
            if (w32_size < t->host_size && o + 1 == w32_size) {
                const std::uint8_t fill = (t->is_signed && (*wr & 0x80)) ? 0xFF : 0x00;
                for (std::uint32_t i = w32_size; i < t->host_size; ++i)
                    host[i] = fill;
            }
        }
        return true;
    case Kind::PtrList:
        return list_byte(t, host, o, rd, wr);
    case Kind::Vector: {
        if (wr) {
            log_.note("list-write", path.text(), "the Lua changes lists only through engine calls", site ? site() : "");
            return false;
        }
        // VC6's: an allocator byte, then first, last and the storage's end.
        const void* first = nullptr;
        std::uint32_t count = 0;
        t->elements(host, &first, &count);
        std::uint32_t v = 0;
        const ClassInfo* c = find_class(t->elem->key);
        const std::uint32_t size = c ? c->w32_size : t->elem->host_size;
        // A view of 4 GB would answer for every other address.
        if (std::uint64_t(size) * count > kLongestVector) {
            log_.note("vector-length", path.text(), "no vector: its object is gone; reads empty", site ? site() : "");
            count = 0;
        }
        if (count != 0 && o >= 4 && o < 12) {
            void* p = const_cast<void*>(first);
            v = c ? map_object(p, c, c->name, count) : map_flat(p, size * count, path.text());
            if (o >= 8)
                v += size * count;
        }
        if (rd)
            *rd = static_cast<std::uint8_t>(v >> (8 * (o % 4)));
        return true;
    }
    case Kind::Pointer: {
        if (wr && t->is_cstring) {
            log_.note("string-write", path.text(), "a CString is changed only through engine calls", site ? site() : "");
            return false;
        }
        if (o >= 4) {
            if (rd)
                *rd = 0;
            return true;
        }
        void* cur = nullptr;
        std::memcpy(&cur, host, sizeof cur);
        auto pit = pending_.find(host);
        std::uint8_t bytes[4];
        if (pit != pending_.end()) {
            std::memcpy(bytes, pit->second.bytes, 4);
        } else {
            const Addr v = to_view(cur, t, extent_hint_ ? extent_hint_ : 1);
            for (int i = 0; i < 4; ++i)
                bytes[i] = static_cast<std::uint8_t>(v >> (8 * i));
        }
        if (rd)
            *rd = bytes[o];
        if (wr) {
            Pending& p = pending_[host];
            if (pit == pending_.end()) {
                std::memcpy(p.bytes, bytes, 4);
                p.mask = 0;
            }
            p.bytes[o] = *wr;
            p.mask |= 1u << o;
            if (p.mask == 0xF) {
                const Addr v = le32(p.bytes);
                pending_.erase(host);
                // Into a pointer to a class only that class's objects.
                void* hp = !v ? nullptr : find_class(t->key) ? object_of(v, t->key, false)
                                                             : to_host(v);
                if (v && !hp) {
                    log_.note("pointer-unresolved", path.text(), "a pointer write whose value is not the address of such an object",
                        site ? site() : "");
                    return false;
                }
                std::memcpy(host, &hp, sizeof hp);
            }
        }
        return true;
    }
    case Kind::Class: {
        const ClassInfo* sub = find_class(t->key);
        if (sub)
            return member_byte(sub, host, o, rd, wr, path);
        if (t->host_size == w32_size && o < w32_size) {
            if (rd)
                *rd = host[o];
            if (wr)
                host[o] = *wr;
            return true;
        }
        log_.note("class-untranslated", path.text(), "an embedded type without a layout table whose size differs",
            site ? site() : "");
        if (rd)
            *rd = 0;
        return false;
    }
    case Kind::Array: {
        if (!t->count || !t->elem)
            return false;
        const std::uint32_t ew = w32_size / t->count;
        if (!ew)
            return false;
        const std::uint32_t idx = o / ew;
        if (idx >= t->count) {
            if (rd)
                *rd = 0;
            return false;
        }
        return typed_byte(t->elem, ew, host + idx * t->elem->host_size, o % ew, rd, wr, path);
    }
    case Kind::Opaque:
        if (t->host_size == w32_size && o < w32_size) {
            if (rd)
                *rd = host[o];
            if (wr)
                host[o] = *wr;
            return true;
        }
        log_.note("member-opaque", path.text(), "", site ? site() : "");
        if (rd)
            *rd = 0;
        return false;
    }
    return false;
}

// Pointer members that point at heap arrays, and the member holding the
// element count. IEex walks these as `ptr + i * exe element size`; the view
// is only as long as the count says, so a stale or wrong index reads zero
// and logs instead of reading past the allocation.
namespace {
    struct ExtentRule {
        const char* cls;
        const char* pointer;
        const char* count;
        std::uint32_t bytes = 1; // each, when the layout does not know them
    };
    constexpr ExtentRule kExtents[] = {
        { "CGameTrigger", "m_pPolygon", "m_nPolygon", 8 }, // CPoint, two LONGs
        { "CDimmKeyTable", "m_pEntries", "m_nEntries" },
        { "CDimmKeyTable", "m_pNewEntries", "m_nNewEntries" },
        { "CDimmKeyTable", "m_pResFileNameEntries", "m_nResFiles" },
        { "C2DArray", "m_pNamesX", "m_nSizeX" },
        { "C2DArray", "m_pNamesY", "m_nSizeY" },
        { "CSpellResRefList", "m_pList", "m_nCount" },
        { "CSpellList", "m_pList", "m_nCount" },
    };
} // namespace

// The value of an integer member, by name; 0 when there is none.
static std::int64_t int_member(const ClassInfo* c, const std::uint8_t* host, const char* name)
{
    for (std::uint32_t i = 0; i < c->member_count; ++i) {
        const MemberInfo& m = c->members[i];
        if (std::strcmp(m.name, name) != 0 || m.type->kind != Kind::Scalar || m.type->host_size > 8)
            continue;
        std::int64_t n = 0;
        std::memcpy(&n, host + m.host_off, m.type->host_size);
        if (m.type->is_signed && m.type->host_size < 8 && (n >> (8 * m.type->host_size - 1)) & 1)
            n -= std::int64_t(1) << (8 * m.type->host_size);
        return n;
    }
    return 0;
}

// Whether pointer_extent has a rule for the member at all.
static bool has_extent(const ClassInfo* c, const char* member)
{
    if (std::strcmp(member, "m_pArray") == 0 && std::strcmp(c->name, "C2DArray") == 0)
        return true;
    const char* leaf = std::strrchr(member, ':');
    leaf = leaf ? leaf + 1 : member;
    if (std::strcmp(leaf, "m_pData") == 0 || std::strcmp(leaf, "m_pHeader") == 0)
        return true;
    return std::any_of(std::begin(kExtents), std::end(kExtents), [&](const ExtentRule& e) {
        return std::strcmp(e.cls, c->name) == 0 && std::strcmp(e.pointer, member) == 0;
    });
}

// The same walk as member_byte's and typed_byte's, for a read.
void Layout::find(Slot& s, std::uint32_t off)
{
    const ClassInfo* c = cls;
    std::int32_t host = 0;
    s.kind = Other;
    const auto plain = [&s](std::int32_t at) {
        s.kind = Plain;
        s.host = at;
    };
    const auto list = [&](const TypeDesc* elem, std::int32_t at, std::uint32_t field) {
        if (infos.size() == 0xFFFF)
            return;
        s.kind = List;
        s.host = at;
        s.info = static_cast<std::uint16_t>(infos.size());
        infos.push_back({ elem, nullptr, 0, nullptr, field });
    };
    for (;;) {
        const MemberInfo* m = member_at(c, off);
        if (!m) {
            if (c->flat && off < c->host_size)
                plain(host + static_cast<std::int32_t>(off));
            else if (c->list && off < 0x1C)
                list(c->list->elem, host, off);
            else if (!c->polymorphic || off >= 4) // (a vtable)
                s.kind = Hole;
            return;
        }
        const TypeDesc* t = m->type;
        std::uint32_t size = m->w32_size;
        const std::int32_t owner_host = host;
        host += static_cast<std::int32_t>(m->host_off);
        off -= m->w32_off;
        while (t->kind == Kind::Array) {
            const std::uint32_t each = t->count && t->elem ? size / t->count : 0;
            if (!each || off / each >= t->count)
                return;
            host += static_cast<std::int32_t>(off / each * t->elem->host_size);
            off %= each;
            size = each;
            t = t->elem;
        }
        switch (t->kind) {
        case Kind::Scalar:
            if (off >= t->host_size)
                s.kind = Zero;
            else
                plain(host + static_cast<std::int32_t>(off));
            return;
        case Kind::PtrList:
            if (off < 0x1C)
                list(t->elem, host, off);
            return;
        case Kind::Pointer:
            if (off >= 4) {
                s.kind = Zero;
            } else if (off == 0 && infos.size() < 0xFFFF) {
                s.kind = Pointer;
                s.host = host;
                s.info = static_cast<std::uint16_t>(infos.size());
                // (An array's pointers have no extent: member_byte.)
                const char* name = m->type->kind == Kind::Pointer && has_extent(c, m->name) ? m->name : nullptr;
                infos.push_back({ t, c, owner_host, name, 0 });
            }
            return;
        case Kind::Class: {
            const ClassInfo* sub = find_class(t->key);
            if (!sub) {
                if (t->host_size == size && off < size)
                    plain(host + static_cast<std::int32_t>(off));
                return;
            }
            c = sub;
            continue;
        }
        case Kind::Opaque:
            if (t->host_size == size && off < size)
                plain(host + static_cast<std::int32_t>(off));
            return;
        default: // a vector
            return;
        }
    }
}

Layout::Dword Layout::dword_at(std::uint32_t off)
{
    if (off + 4 > slots.size())
        return Bytes;
    const Dword known = slots[off].dword;
    if (known != NotSeen)
        return known;
    Dword d = Whole;
    const Slot first = at(off);
    if (first.kind == Pointer || (first.kind == List && infos[first.info].field % 4 == 0)) {
        d = View;
    } else {
        for (std::uint32_t i = 0; i < 4 && d != Bytes; ++i) {
            const Slot& s = at(off + i);
            if (s.kind == Zero || s.kind == Hole || (s.kind == Plain && (first.kind != Plain || s.host != first.host + std::int32_t(i))))
                d = Mixed;
            else if (s.kind != Plain)
                d = Bytes;
        }
    }
    slots[off].dword = d;
    return d;
}

std::uint32_t Vas::pointer_extent(const ClassInfo* c, const std::uint8_t* host, const char* member)
{
    if (std::strcmp(member, "m_pArray") == 0 && std::strcmp(c->name, "C2DArray") == 0) {
        const std::int64_t n = int_member(c, host, "m_nSizeX") * int_member(c, host, "m_nSizeY");
        return n > 0 && n < 0x1000000 ? static_cast<std::uint32_t>(n) : 0;
    }
    // A demanded resource's bytes. CRes members are "CRes::..." in the
    // classes derived from it.
    const char* leaf = std::strrchr(member, ':');
    leaf = leaf ? leaf + 1 : member;
    // An item's or a spell's header is the first of its file's bytes.
    const bool header = std::strcmp(member, "m_pHeader") == 0
        && (std::strcmp(c->name, "CResItem") == 0 || std::strcmp(c->name, "CResSpell") == 0);
    if (header || (std::strcmp(leaf, "m_pData") == 0 && std::strncmp(c->name, "CRes", 4) == 0)) {
        std::string prefix = header ? "CRes::" : std::string(member, static_cast<std::size_t>(leaf - member));
        std::int64_t n = int_member(c, host, (prefix + "m_nResSizeActual").c_str());
        if (n <= 0)
            n = int_member(c, host, (prefix + "nSize").c_str());
        return n > 0 && n < 0x10000000 ? static_cast<std::uint32_t>(n) : 0;
    }
    for (const ExtentRule& e : kExtents) {
        if (std::strcmp(e.cls, c->name) != 0 || std::strcmp(e.pointer, member) != 0)
            continue;
        const std::int64_t n = int_member(c, host, e.count) * e.bytes;
        return n > 0 && n < 0x1000000 ? static_cast<std::uint32_t>(n) : 0;
    }
    return 0;
}

bool Vas::member_byte(const ClassInfo* c, std::uint8_t* host, std::uint32_t off, std::uint8_t* rd,
    const std::uint8_t* wr, const Path& path)
{
    const MemberInfo* m = member_at(c, off);
    if (!m && c->flat && off < c->host_size) {
        if (rd)
            *rd = host[off];
        if (wr)
            host[off] = *wr;
        return true;
    }
    if (!m && c->list && off < 0x1C)
        return list_byte(c->list, host, off, rd, wr);
    if (!m && c->polymorphic && off < 4 && rd) {
        // the vtable pointer: slots are called by number (Runtime::call)
        const std::uint32_t exe = exe_vtable(*c->type);
        *rd = static_cast<std::uint8_t>((exe ? exe : kVtableBase) >> (8 * off));
        return true;
    }
    if (!m) {
        char key[160];
        std::snprintf(key, sizeof key, "%s(%s)+0x%X", path.text().c_str(), c->name, off);
        // IEex_ReadByte takes its byte out of a whole dword: the bytes
        // beside a narrow member come along and are dropped.
        bool beside = false;
        for (std::uint32_t o = off & ~3u; rd && !beside && o < (off & ~3u) + 4; ++o)
            beside = member_at(c, o) != nullptr;
        hole_ = log_.entry(beside ? "padding-read" : "field-unmapped", key, "no member covers this exe offset (padding, bitfield, or left out)",
            site ? site() : "");
        if (rd)
            *rd = 0;
        return false;
    }
    extent_hint_ = m->type->kind == Kind::Pointer ? pointer_extent(c, host, m->name) : 0;
    const bool ok
        = typed_byte(m->type, m->w32_size, host + m->host_off, off - m->w32_off, rd, wr, Path { &path, m->name });
    extent_hint_ = 0;
    return ok;
}

bool Vas::object_byte(Region& r, std::uint32_t off, std::uint8_t* rd, const std::uint8_t* wr)
{
    if (!usable(r)) {
        if (r.gone && fresh(r) && off < r.bytes.size()) {
            if (rd)
                *rd = r.bytes[off];
            if (wr)
                r.bytes[off] = *wr;
            return true;
        }
        if (rd)
            *rd = r.gone && fresh(r) && off < 8 ? static_cast<std::uint8_t>(r.links[off / 4] >> (8 * (off % 4))) : 0;
        return false;
    }
    auto* host = static_cast<std::uint8_t*>(r.host);
    if (r.is_node) {
        NodeShape n;
        std::memcpy(&n, host, sizeof n);
        std::uint32_t v = 0;
        if (off < 8)
            v = node_view(off < 4 ? n.next : n.prev, r.node);
        else if (r.node)
            v = to_view(n.data, r.node);
        else // an id the engine keeps as a pointer
            v = static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(n.data));
        if (rd)
            *rd = static_cast<std::uint8_t>(v >> (8 * (off % 4)));
        if (wr)
            log_.note("list-write", "CPtrList node", "", site ? site() : "");
        return !wr;
    }
    if (r.elem) {
        if (off / 4 >= r.count) {
            if (rd)
                *rd = 0;
            return false;
        }
        return typed_byte(r.elem, 4, host + std::size_t(off / 4) * r.elem->host_size, off % 4, rd, wr, Path { nullptr, r.name.c_str() });
    }
    if (!r.cls) {
        if (off >= r.flat_size) {
            // (IEex_ReadByte reads a whole dword and keeps one byte of it: at
            // the last byte of a file the other three are nobody's.)
            if (wr || !r.flat_size || off >= r.flat_size + 3)
                log_.note(r.flat_size ? "flat-overrun" : "pointee-untyped", r.name,
                    "access past the bytes the pointee type proves are there; reads zero", site ? site() : "");
            if (rd)
                *rd = 0;
            return false;
        }
        if (rd)
            *rd = host[off];
        if (wr)
            host[off] = *wr;
        return true;
    }
    const std::uint32_t idx = off / r.cls->w32_size;
    if (idx >= r.count) {
        // the room a view keeps for a derived class
        // (IEex_ReadByte of an object's last byte: the other three of its
        // dword are nobody's.)
        if (wr || off >= std::uint64_t(r.count) * r.cls->w32_size + 3)
            log_.note("object-overrun", r.cls->name, "access past the object's end; reads zero", site ? site() : "");
        if (rd)
            *rd = 0;
        return false;
    }
    return member_byte(r.cls, host + std::size_t(idx) * r.cls->host_size, off - idx * r.cls->w32_size, rd, wr,
        Path { nullptr, r.cls->name, idx ? "[]" : "" });
}

std::uint8_t Vas::read8(Addr a)
{
    Guard lock(mutex_);
    if (a >= kExeBase && a < kExeEnd) {
        auto g = globals_.upper_bound(a);
        if (g != globals_.begin() && a - (--g)->first < 4) {
            const std::uint32_t v = g->second.get();
            return static_cast<std::uint8_t>(v >> (8 * (a - g->first)));
        }
        if (refuse_exe_writes_)
            log_.note("exe-read", hex(a & ~3u), "an exe address with no binding; reads zero", site ? site() : "");
        else if (a >= 0x8A5000)
            log_.note("global-unbound", hex(a & ~3u), "read of an exe .data global with no binding; image bytes returned",
                site ? site() : "");
        return exe_[a - kExeBase];
    }
    if (a >= kVtableBase && a < kVtableBase + 0x1000) {
        const Addr v = kVcallBase + ((a - kVtableBase) & ~3u);
        return static_cast<std::uint8_t>(v >> (8 * (a & 3)));
    }
    Region* r = find(a);
    if (!r) {
        log_.note("read-unmapped", hex(a & ~0xFFFu), "first at " + hex(a), site ? site() : "");
        return 0;
    }
    const std::uint32_t off = a - r->base;
    if (r->kind == RegionKind::Object) {
        std::uint8_t v = 0;
        object_byte(*r, off, &v, nullptr);
        return v;
    }
    return r->bytes[off];
}

void Vas::write8(Addr a, std::uint8_t v)
{
    Guard lock(mutex_);
    if (a >= kExeBase && a < kExeEnd) {
        auto g = globals_.upper_bound(a);
        if (g != globals_.begin() && a - (--g)->first < 4) {
            Global& gl = g->second;
            if (!gl.mask) {
                const std::uint32_t cur = gl.get();
                for (int i = 0; i < 4; ++i)
                    gl.staged[i] = static_cast<std::uint8_t>(cur >> (8 * i));
            }
            gl.staged[a - g->first] = v;
            gl.mask |= 1u << (a - g->first);
            if (gl.mask == 0xF) {
                gl.mask = 0;
                if (gl.set)
                    gl.set(le32(gl.staged));
                else
                    log_.note("global-readonly", gl.name, "", site ? site() : "");
            }
            return;
        }
        if (refuse_exe_writes_) {
            log_.note("exe-write", hex(a & ~3u), "a machine-code patch or an unbound global; ignored",
                site ? site() : "");
            return;
        }
        std::uint8_t& b = exe_[a - kExeBase];
        patches_.push_back({ a, b, v });
        b = v;
        return;
    }
    Region* r = find(a);
    if (!r) {
        log_.note("write-unmapped", hex(a & ~0xFFFu), "first at " + hex(a), site ? site() : "");
        return;
    }
    const std::uint32_t off = a - r->base;
    if (r->kind == RegionKind::Object) {
        object_byte(*r, off, nullptr, &v);
        return;
    }
    r->bytes[off] = v;
}

Layout& Vas::layout_of(Region& r)
{
    if (!r.layout || r.layout->cls != r.cls) {
        auto& l = layouts_[r.cls];
        if (!l)
            l = std::make_unique<Layout>(r.cls);
        r.layout = l.get();
    }
    return *r.layout;
}

// Most reads are one whole dword of one member, or of flat bytes.
bool Vas::fast_read32(Region& r, std::uint32_t off, std::uint32_t* v)
{
    if (r.kind != RegionKind::Object) {
        if (off + 4 > r.bytes.size())
            return false;
        *v = le32(&r.bytes[off]);
        return true;
    }
    if (!usable(r))
        return false;
    auto* host = static_cast<std::uint8_t*>(r.host);
    if (r.is_node) {
        NodeShape n;
        std::memcpy(&n, host, sizeof n);
        if (off == 8)
            *v = r.node ? view_for(n.data, r.node)
                        : static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(n.data));
        else if (off == 0 || off == 4)
            *v = node_view(off ? n.prev : n.next, r.node);
        else
            return false;
        return true;
    }
    if (!r.cls) {
        if (r.elem || off + 4 > r.flat_size)
            return false;
        *v = le32(host + off);
        return true;
    }
    const std::uint32_t each = r.cls->w32_size;
    const std::uint32_t whole = off;
    if (off >= each) {
        if (off / each >= r.count)
            return false;
        host += std::size_t(off / each) * r.cls->host_size;
        off %= each;
    }
    Layout& l = layout_of(r);
    switch (l.dword_at(off)) {
    case Layout::Whole:
        *v = le32(host + l.slots[off].host);
        return true;
    case Layout::Mixed:
        *v = 0;
        for (std::uint32_t i = 0; i < 4; ++i) {
            const Layout::Slot& s = l.slots[off + i];
            if (s.kind == Layout::Plain) {
                *v |= std::uint32_t(host[s.host]) << (8 * i);
            } else if (s.kind == Layout::Hole) {
                if (whole != off)
                    return false; // (an array's element has a name of its own)
                read_hole(r, l, off + i);
            }
        }
        return true;
    case Layout::View: {
        const Layout::Slot s = l.slots[off];
        const Layout::Info i = l.infos[s.info];
        std::uint8_t* const at = host + s.host;
        if (s.kind == Layout::List) {
            *v = list_field(i.type, at, i.field / 4);
            return true;
        }
        if (!pending_.empty() && pending_.count(at))
            return false;
        const void* p = nullptr;
        std::memcpy(&p, at, sizeof p);
        const std::uint32_t n = i.name ? pointer_extent(i.owner, host + i.owner_host, i.name) : 0;
        *v = view_for(p, i.type, n ? n : 1);
        return true;
    }
    default:
        return false;
    }
}

void Vas::read_hole(Region& r, Layout& l, std::uint32_t off)
{
    LogEntry*& e = l.holes[off];
    if (e) {
        log_.again(*e);
        return;
    }
    hole_ = nullptr;
    std::uint8_t v;
    object_byte(r, off, &v, nullptr);
    e = hole_;
}

const std::uint8_t* Vas::plain_byte(Region& r, std::uint32_t off)
{
    if (r.holds)
        return nullptr; // an adopted object may lie here: read8 finds it
    if (r.kind != RegionKind::Object)
        return &r.bytes[off];
    if (r.gone || !fresh(r))
        return nullptr; // the long way logs it
    resolve(r);
    if (!r.cls)
        return !r.is_node && !r.elem && off < r.flat_size ? static_cast<const std::uint8_t*>(r.host) + off : nullptr;
    if (off >= r.cls->w32_size) // (an array's element: the long way)
        return nullptr;
    const Layout::Slot& s = layout_of(r).at(off);
    return s.kind == Layout::Plain ? static_cast<const std::uint8_t*>(r.host) + s.host : nullptr;
}

std::uint32_t Vas::read32(Addr a)
{
    Guard lock(mutex_);
    std::uint32_t v = 0;
    if (a >= kExeEnd) {
        Region* r = look(a);
        if (r && fast_read32(*r, a - r->base, &v))
            return v;
        v = 0;
    } else {
        auto g = globals_.find(a);
        if (g != globals_.end())
            return g->second.get();
    }
    for (int i = 0; i < 4; ++i)
        v |= static_cast<std::uint32_t>(read8(a + i)) << (8 * i);
    return v;
}

void Vas::write32(Addr a, std::uint32_t v)
{
    Guard lock(mutex_);
    if (a >= kSyntheticBase) {
        Region* r = find(a);
        if (r && r->kind != RegionKind::Object && !r->holds && a - r->base + 4 <= r->bytes.size()) {
            for (int i = 0; i < 4; ++i)
                r->bytes[a - r->base + i] = static_cast<std::uint8_t>(v >> (8 * i));
            return;
        }
    }
    for (int i = 0; i < 4; ++i)
        write8(a + i, static_cast<std::uint8_t>(v >> (8 * i)));
}

std::string Vas::read_cstring(Addr a, std::size_t max)
{
    Guard lock(mutex_);
    std::string s;
    Region* r = a >= kSyntheticBase ? find(a) : nullptr;
    for (std::size_t i = 0; i < max; ++i) {
        const std::uint32_t off = r ? a - r->base + static_cast<std::uint32_t>(i) : 0;
        const std::uint8_t* const p = r && off < r->size ? plain_byte(*r, off) : nullptr;
        const std::uint8_t c = p ? *p : read8(a + static_cast<Addr>(i));
        if (!p && r)
            r = find(a); // a view that was made may have taken its place
        if (!c)
            break;
        s.push_back(static_cast<char>(c));
    }
    return s;
}

void Vas::write_bytes(Addr a, const void* p, std::size_t n)
{
    const auto* b = static_cast<const std::uint8_t*>(p);
    for (std::size_t i = 0; i < n; ++i)
        write8(a + static_cast<Addr>(i), b[i]);
}

} // namespace iwd2r::ieex

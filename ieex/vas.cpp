#include "ieex/vas.h"

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <fstream>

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

} // namespace

Vas::Vas(Log& log)
    : log_(log)
    , exe_(kExeEnd - kExeBase, 0)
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
    auto r = std::make_unique<Region>();
    r->base = next_;
    r->size = size ? size : 1;
    r->kind = kind;
    r->name = name;
    r->bytes.assign(r->size, 0);
    // Page-aligned with a guard page, so an overrun reads unmapped space
    // (logged) instead of the next block.
    next_ += ((r->size + 0xFFF) & ~0xFFFu) + 0x1000;
    const Addr base = r->base;
    regions_[base] = std::move(r);
    return base;
}

bool Vas::free(Addr a)
{
    auto it = regions_.find(a);
    if (it == regions_.end() || it->second->kind != RegionKind::Heap)
        return false;
    regions_.erase(it);
    return true;
}

Addr Vas::map_object(void* host, const ClassInfo* cls, const std::string& name, std::uint32_t count)
{
    auto it = host_views_.find(host);
    if (it != host_views_.end()) {
        const Region* r = find(it->second);
        if (r && r->cls == cls && r->count >= count)
            return it->second;
    }
    auto r = std::make_unique<Region>();
    r->base = next_;
    r->size = cls ? cls->w32_size * count : 0;
    r->kind = RegionKind::Object;
    r->name = name.empty() && cls ? cls->name : name;
    r->host = host;
    r->cls = cls;
    r->count = count;
    next_ += ((r->size + 0xFFF) & ~0xFFFu) + 0x1000;
    const Addr base = r->base;
    host_views_[host] = base;
    host_index_[reinterpret_cast<std::uintptr_t>(host)] = base;
    regions_[base] = std::move(r);
    return base;
}

Addr Vas::reserve(std::uint32_t size)
{
    const Addr base = next_;
    next_ += ((size + 0xFFF) & ~0xFFFu) + 0x1000;
    return base;
}

Addr Vas::map_object_at(Addr at, void* host, const ClassInfo* cls, const std::string& name)
{
    auto r = std::make_unique<Region>();
    r->base = at;
    r->size = cls->w32_size;
    r->kind = RegionKind::Object;
    r->name = name;
    r->host = host;
    r->cls = cls;
    host_views_[host] = at;
    host_index_[reinterpret_cast<std::uintptr_t>(host)] = at;
    regions_[at] = std::move(r);
    return at;
}

Addr Vas::map_flat(void* host, std::uint32_t size, const std::string& name)
{
    auto it = host_views_.find(host);
    if (it != host_views_.end()) {
        const Region* r = find(it->second);
        if (r && !r->cls && r->flat_size >= size)
            return it->second;
    }
    auto r = std::make_unique<Region>();
    r->base = next_;
    // The view spans at least a page so reads just past the end log
    // (flat-overrun) instead of landing in the next view.
    r->size = std::max<std::uint32_t>(size, 0x1000);
    r->kind = RegionKind::Object;
    r->name = name;
    r->host = host;
    r->flat_size = size;
    next_ += ((r->size + 0xFFF) & ~0xFFFu) + 0x1000;
    const Addr base = r->base;
    host_views_[host] = base;
    host_index_[reinterpret_cast<std::uintptr_t>(host)] = base;
    regions_[base] = std::move(r);
    return base;
}

const Region* Vas::find(Addr a) const
{
    auto it = regions_.upper_bound(a);
    if (it == regions_.begin())
        return nullptr;
    --it;
    const Region* r = it->second.get();
    return a - r->base < r->size ? r : nullptr;
}

Region* Vas::find(Addr a)
{
    return const_cast<Region*>(static_cast<const Vas*>(this)->find(a));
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

Addr Vas::to_view(const void* host, const TypeDesc* t, std::uint32_t count)
{
    if (!host)
        return 0;
    auto hv = host_views_.find(host);
    if (hv != host_views_.end()) {
        const Region* r = find(hv->second);
        if (!r || r->count >= count)
            return hv->second;
    }
    // Inside a mapped object (an embedded member, an array element)?
    const auto h = reinterpret_cast<std::uintptr_t>(host);
    auto it = host_index_.upper_bound(h);
    if (it != host_index_.begin()) {
        --it;
        Region* r = find(it->second);
        if (r && r->cls && h > it->first && h - it->first < std::uint64_t(r->cls->host_size) * r->count) {
            const std::uint32_t rel = static_cast<std::uint32_t>(h - it->first);
            const std::uint32_t idx = rel / r->cls->host_size;
            std::uint32_t w32;
            if (host_offset_to_w32(r->cls, rel - idx * r->cls->host_size, &w32))
                return r->base + idx * r->cls->w32_size + w32;
        }
    }
    // A block this space owns (an IEex_Malloc result stored in the engine)?
    for (auto& kv : regions_) {
        Region& r = *kv.second;
        if (r.bytes.empty())
            continue;
        const auto b = reinterpret_cast<std::uintptr_t>(r.bytes.data());
        if (h >= b && h < b + r.bytes.size())
            return r.base + static_cast<Addr>(h - b);
    }
    const ClassInfo* cls = t && t->key ? find_class(t->key) : nullptr;
    if (cls)
        return map_object(const_cast<void*>(host), cls, cls->name, count);
    if (t && t->pointee_char) {
        const char* c = static_cast<const char*>(host);
        return map_flat(const_cast<void*>(host), static_cast<std::uint32_t>(std::strlen(c) + 1), "C string");
    }
    if (t && t->elem)
        return map_flat(const_cast<void*>(host), t->elem->host_size * count, "scalar buffer");
    log_.note("pointee-untyped", "", "a pointer member whose pointee has no layout table: its view reads zero",
        site ? site() : "");
    return map_flat(const_cast<void*>(host), 0, "untyped");
}

void* Vas::to_host(Addr a)
{
    Region* r = find(a);
    if (!r)
        return nullptr;
    const std::uint32_t off = a - r->base;
    if (r->kind == RegionKind::Object) {
        if (!r->cls)
            return off <= r->flat_size ? static_cast<std::uint8_t*>(r->host) + off : nullptr;
        const std::uint32_t idx = off / r->cls->w32_size;
        const std::uint32_t rel = off - idx * r->cls->w32_size;
        std::uint32_t ho = 0;
        if (rel == 0 || w32_to_host_offset(r->cls, rel, &ho))
            return static_cast<std::uint8_t*>(r->host) + std::size_t(idx) * r->cls->host_size + ho;
        return nullptr;
    }
    return r->bytes.data() + off;
}

bool Vas::typed_byte(const TypeDesc* t, std::uint32_t w32_size, std::uint8_t* host, std::uint32_t o,
    std::uint8_t* rd, const std::uint8_t* wr, const std::string& path)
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
    case Kind::Pointer: {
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
                void* hp = v ? to_host(v) : nullptr;
                if (v && !hp) {
                    log_.note("pointer-unresolved", path, "a pointer write whose value is no view address",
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
        log_.note("class-untranslated", path, "an embedded type without a layout table whose size differs",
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
        log_.note("member-opaque", path, "", site ? site() : "");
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
    };
    constexpr ExtentRule kExtents[] = {
        { "CDimmKeyTable", "m_pEntries", "m_nEntries" },
        { "CDimmKeyTable", "m_pNewEntries", "m_nNewEntries" },
        { "CDimmKeyTable", "m_pResFileNameEntries", "m_nResFiles" },
    };
} // namespace

std::uint32_t Vas::pointer_extent(const ClassInfo* c, const std::uint8_t* host, const char* member)
{
    for (const ExtentRule& e : kExtents) {
        if (std::strcmp(e.cls, c->name) != 0 || std::strcmp(e.pointer, member) != 0)
            continue;
        for (std::uint32_t i = 0; i < c->member_count; ++i) {
            const MemberInfo& m = c->members[i];
            if (std::strcmp(m.name, e.count) != 0 || m.type->kind != Kind::Scalar || m.type->host_size > 8)
                continue;
            std::int64_t n = 0;
            std::memcpy(&n, host + m.host_off, m.type->host_size);
            if (m.type->is_signed && m.type->host_size < 8 && (n >> (8 * m.type->host_size - 1)) & 1)
                n -= std::int64_t(1) << (8 * m.type->host_size);
            return n > 0 && n < 0x1000000 ? static_cast<std::uint32_t>(n) : 0;
        }
    }
    return 0;
}

bool Vas::member_byte(const ClassInfo* c, std::uint8_t* host, std::uint32_t off, std::uint8_t* rd,
    const std::uint8_t* wr, const std::string& path)
{
    const MemberInfo* m = member_at(c, off);
    if (!m && c->flat && off < c->host_size) {
        if (rd)
            *rd = host[off];
        if (wr)
            host[off] = *wr;
        return true;
    }
    if (!m) {
        char key[160];
        std::snprintf(key, sizeof key, "%s(%s)+0x%X", path.c_str(), c->name, off);
        log_.note("field-unmapped", key, "no member covers this exe offset (padding, bitfield, or left out)",
            site ? site() : "");
        if (rd)
            *rd = 0;
        return false;
    }
    extent_hint_ = m->type->kind == Kind::Pointer ? pointer_extent(c, host, m->name) : 0;
    const bool ok
        = typed_byte(m->type, m->w32_size, host + m->host_off, off - m->w32_off, rd, wr, path + "." + m->name);
    extent_hint_ = 0;
    return ok;
}

bool Vas::object_byte(Region& r, std::uint32_t off, std::uint8_t* rd, const std::uint8_t* wr)
{
    auto* host = static_cast<std::uint8_t*>(r.host);
    if (!r.cls) {
        if (off >= r.flat_size) {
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
    return member_byte(r.cls, host + std::size_t(idx) * r.cls->host_size, off - idx * r.cls->w32_size, rd, wr,
        idx ? std::string(r.cls->name) + "[]" : std::string(r.cls->name));
}

std::uint8_t Vas::read8(Addr a)
{
    if (a >= kExeBase && a < kExeEnd) {
        auto g = globals_.upper_bound(a);
        if (g != globals_.begin() && a - (--g)->first < 4) {
            const std::uint32_t v = g->second.get();
            return static_cast<std::uint8_t>(v >> (8 * (a - g->first)));
        }
        if (a >= 0x8A5000)
            log_.note("global-unbound", hex(a & ~3u), "read of an exe .data global with no binding; image bytes returned",
                site ? site() : "");
        return exe_[a - kExeBase];
    }
    Region* r = find(a);
    if (!r) {
        log_.note("read-unmapped", hex(a & ~0xFFFu), "", site ? site() : "");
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
        std::uint8_t& b = exe_[a - kExeBase];
        patches_.push_back({ a, b, v });
        b = v;
        return;
    }
    Region* r = find(a);
    if (!r) {
        log_.note("write-unmapped", hex(a & ~0xFFFu), "", site ? site() : "");
        return;
    }
    const std::uint32_t off = a - r->base;
    if (r->kind == RegionKind::Object) {
        object_byte(*r, off, nullptr, &v);
        return;
    }
    r->bytes[off] = v;
}

std::uint32_t Vas::read32(Addr a)
{
    std::uint32_t v = 0;
    for (int i = 0; i < 4; ++i)
        v |= static_cast<std::uint32_t>(read8(a + i)) << (8 * i);
    return v;
}

void Vas::write32(Addr a, std::uint32_t v)
{
    for (int i = 0; i < 4; ++i)
        write8(a + i, static_cast<std::uint8_t>(v >> (8 * i)));
}

std::string Vas::read_cstring(Addr a, std::size_t max)
{
    std::string s;
    for (std::size_t i = 0; i < max; ++i) {
        const std::uint8_t c = read8(a + static_cast<Addr>(i));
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

#include "ieex/log.h"

#include <algorithm>
#include <cstdio>

namespace iwd2r::ieex {

static thread_local int t_muted = 0;

Log::Mute::Mute() { ++t_muted; }
Log::Mute::~Mute() { --t_muted; }

bool Log::note(const std::string& kind, const std::string& key, const std::string& detail,
    const std::string& site)
{
    bool fresh = false;
    note(kind, key, detail, site, &fresh);
    return fresh;
}

LogEntry* Log::entry(const std::string& kind, const std::string& key, const std::string& detail,
    const std::string& site)
{
    bool fresh = false;
    return note(kind, key, detail, site, &fresh);
}

void Log::again(LogEntry& e)
{
    if (t_muted)
        return;
    std::lock_guard<std::recursive_mutex> lock(mutex_);
    ++e.count;
}

LogEntry* Log::note(const std::string& kind, const std::string& key, const std::string& detail,
    const std::string& site, bool* first)
{
    if (t_muted)
        return nullptr;
    std::lock_guard<std::recursive_mutex> lock(mutex_);
    auto [it, fresh] = map_.try_emplace({ kind, key });
    LogEntry& e = it->second;
    if (fresh) {
        e.kind = kind;
        e.key = key;
        e.detail = detail;
        e.site = site;
        e.order = next_++;
    }
    ++e.count;
    if (fresh && on_first)
        on_first(e);
    *first = fresh;
    return &e;
}

void Log::info(const std::string& line)
{
    // The boot's output is what is looked at; a game session must not grow
    // this for ever.
    std::lock_guard<std::recursive_mutex> lock(mutex_);
    if (lines_.size() < 20000)
        lines_.push_back(line);
}

std::vector<const LogEntry*> Log::entries() const
{
    std::lock_guard<std::recursive_mutex> lock(mutex_);
    std::vector<const LogEntry*> out;
    out.reserve(map_.size());
    for (const auto& kv : map_)
        out.push_back(&kv.second);
    std::sort(out.begin(), out.end(), [](const LogEntry* a, const LogEntry* b) { return a->order < b->order; });
    return out;
}

std::uint64_t Log::count(const std::string& kind) const
{
    std::lock_guard<std::recursive_mutex> lock(mutex_);
    std::uint64_t n = 0;
    for (const auto& kv : map_)
        if (kv.first.first == kind)
            ++n;
    return n;
}

std::string json_escape(const std::string& s)
{
    std::string o;
    o.reserve(s.size() + 2);
    for (unsigned char c : s) {
        switch (c) {
        case '"':
            o += "\\\"";
            break;
        case '\\':
            o += "\\\\";
            break;
        case '\n':
            o += "\\n";
            break;
        case '\r':
            o += "\\r";
            break;
        case '\t':
            o += "\\t";
            break;
        default:
            if (c < 0x20) {
                char buf[8];
                std::snprintf(buf, sizeof buf, "\\u%04x", c);
                o += buf;
            } else {
                o += static_cast<char>(c);
            }
        }
    }
    return o;
}

void Log::write_jsonl(std::ostream& out) const
{
    std::lock_guard<std::recursive_mutex> lock(mutex_);
    for (const LogEntry* e : entries()) {
        out << "{\"kind\":\"" << json_escape(e->kind) << "\",\"key\":\"" << json_escape(e->key)
            << "\",\"count\":" << e->count << ",\"order\":" << e->order << ",\"site\":\""
            << json_escape(e->site) << "\",\"detail\":\"" << json_escape(e->detail) << "\"}\n";
    }
}

} // namespace iwd2r::ieex

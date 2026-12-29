// IEex prototype (IWD2R_IWD2EE): the structured failure list.
//
// Every gap the Lua runs into is one entry, keyed by kind and subject and
// counted, with the Lua location of its first occurrence, so a boot run
// yields a ranked "what is missing" list instead of stopping at the first
// hole. Written as JSON lines (one object per entry) for tools/ieex/
// boot_report.py.
#pragma once

#include <cstdint>
#include <functional>
#include <map>
#include <mutex>
#include <ostream>
#include <string>
#include <utility>
#include <vector>

namespace iwd2r::ieex {

struct LogEntry {
    std::string kind; // native-missing, call-unbound, dll-unbound, ...
    std::string key; // the native name / address / class+offset
    std::string detail; // free text (args, the exe function name)
    std::string site; // file:line of the first occurrence
    std::uint64_t count = 0;
    std::uint64_t order = 0; // first-occurrence order
};

class Log {
public:
    // Returns true the first time (kind, key) is seen.
    bool note(const std::string& kind, const std::string& key, const std::string& detail,
        const std::string& site);
    // note()'s entry, for again(); none while muted. It stays where it is.
    LogEntry* entry(const std::string& kind, const std::string& key, const std::string& detail,
        const std::string& site);
    // The same once more, without the texts.
    void again(LogEntry& e);
    // Safe from both engine threads, like note() and count().
    void info(const std::string& line);

    // While one lives, this thread's notes are dropped: for iwd2r's own reading
    // of an object, which no Lua asked for.
    struct Mute {
        Mute();
        ~Mute();
    };

    // Called for each entry's first occurrence.
    std::function<void(const LogEntry&)> on_first;

    const std::vector<std::string>& lines() const { return lines_; }
    std::vector<const LogEntry*> entries() const; // first-occurrence order
    std::uint64_t count(const std::string& kind) const;
    void write_jsonl(std::ostream& out) const;

private:
    LogEntry* note(const std::string& kind, const std::string& key, const std::string& detail,
        const std::string& site, bool* fresh);

    std::map<std::pair<std::string, std::string>, LogEntry> map_;
    std::vector<std::string> lines_;
    std::uint64_t next_ = 0;
    mutable std::recursive_mutex mutex_;
};

std::string json_escape(const std::string& s);

} // namespace iwd2r::ieex

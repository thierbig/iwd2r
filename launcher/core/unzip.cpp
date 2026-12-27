#include "launcher/core/unzip.h"

#include <zlib.h>

#include <algorithm>
#include <cerrno>
#include <cstring>
#include <set>
#include <vector>

namespace launcher {

namespace {

    struct Entry {
        std::string name;
        uint32_t offset = 0; // of its local header
        uint32_t packed = 0;
        uint32_t size = 0;
        uint32_t crc = 0;
        uint32_t method = 0;
        bool folder = false;
    };

    // Little-endian numbers; the caller checks the length first.
    uint32_t Get16(const std::string& data, size_t at)
    {
        return static_cast<uint32_t>(static_cast<unsigned char>(data[at])) | static_cast<uint32_t>(static_cast<unsigned char>(data[at + 1])) << 8;
    }

    uint32_t Get32(const std::string& data, size_t at)
    {
        return Get16(data, at) | Get16(data, at + 2) << 16;
    }

    constexpr uint64_t kLargestArchive = 1000u * 1000u * 1000u;
    constexpr uint32_t kLargestFile = 256u * 1024u * 1024u;

    bool ReadAt(std::FILE* file, uint64_t at, size_t size, std::string& data)
    {
        data.resize(size);
        return std::fseek(file, static_cast<long>(at), SEEK_SET) == 0 && std::fread(data.data(), 1, size, file) == size;
    }

    // Empty when the list is right; the reason otherwise.
    std::string ReadList(std::FILE* file, uint64_t fileSize, std::vector<Entry>& entries)
    {
        // The end record, with a comment of up to 64 KB behind it.
        constexpr size_t kEnd = 22;
        if (fileSize < kEnd || fileSize > kLargestArchive)
            return "it isn't a ZIP file";
        const size_t tail = static_cast<size_t>(std::min<uint64_t>(fileSize, kEnd + 65535));
        std::string data;
        if (!ReadAt(file, fileSize - tail, tail, data))
            return "it can't be read";
        size_t end = data.size() - kEnd;
        while (data.compare(end, 4, "PK\5\6", 4) != 0 || end + kEnd + Get16(data, end + 20) != data.size()) {
            if (end == 0)
                return "it isn't a ZIP file";
            --end;
        }
        const uint32_t count = Get16(data, end + 10);
        const uint32_t listSize = Get32(data, end + 12);
        const uint32_t listAt = Get32(data, end + 16);
        if (Get16(data, end + 4) != 0 || Get16(data, end + 6) != 0 || Get16(data, end + 8) != count || count == 0xFFFF || uint64_t(listAt) + listSize > fileSize)
            return "it is of a kind this launcher can't read";
        if (!ReadAt(file, listAt, listSize, data))
            return "it can't be read";

        std::set<std::string> names;
        size_t at = 0;
        for (uint32_t i = 0; i < count; ++i) {
            constexpr size_t kHeader = 46;
            if (data.size() - at < kHeader || data.compare(at, 4, "PK\1\2", 4) != 0)
                return "its list is damaged";
            Entry entry;
            const uint32_t madeBy = Get16(data, at + 4) >> 8;
            const uint32_t flags = Get16(data, at + 8);
            entry.method = Get16(data, at + 10);
            entry.crc = Get32(data, at + 16);
            entry.packed = Get32(data, at + 20);
            entry.size = Get32(data, at + 24);
            const size_t nameSize = Get16(data, at + 28);
            const size_t rest = Get16(data, at + 30) + Get16(data, at + 32);
            const uint32_t mode = Get32(data, at + 38) >> 16;
            entry.offset = Get32(data, at + 42);
            if (data.size() - at - kHeader < nameSize + rest)
                return "its list is damaged";
            entry.name = data.substr(at + kHeader, nameSize);
            at += kHeader + nameSize + rest;

            entry.folder = !entry.name.empty() && entry.name.back() == '/';
            const std::string plain = entry.folder ? entry.name.substr(0, entry.name.size() - 1) : entry.name;
            if (!SafeEntryName(plain))
                return "it holds a file with a forbidden name";
            // Unix keeps the kind of file in the upper bits; anything but a
            // plain file or a folder is a link or worse.
            constexpr uint32_t kKind = 0170000;
            if ((madeBy == 3 || (mode & kKind) != 0) && (mode & kKind) != 0 && (mode & kKind) != 0100000 && (mode & kKind) != 0040000)
                return "it holds a link";
            if ((flags & 1) != 0 || (entry.method != 0 && entry.method != 8) || entry.size > kLargestFile || entry.size == 0xFFFFFFFFu)
                return "it is of a kind this launcher can't read";
            if (!entry.folder && !names.insert(LowerAscii(entry.name)).second)
                return "it holds a file twice";
            entries.push_back(std::move(entry));
        }
        return {};
    }

    bool ReadEntry(std::FILE* file, uint64_t fileSize, const Entry& entry, std::string& data)
    {
        constexpr size_t kHeader = 30;
        std::string head;
        if (uint64_t(entry.offset) + kHeader > fileSize || !ReadAt(file, entry.offset, kHeader, head) || head.compare(0, 4, "PK\3\4", 4) != 0)
            return false;
        const uint64_t at = uint64_t(entry.offset) + kHeader + Get16(head, 26) + Get16(head, 28);
        std::string packed;
        if (at + entry.packed > fileSize || !ReadAt(file, at, entry.packed, packed))
            return false;
        if (entry.method == 0) {
            if (entry.packed != entry.size)
                return false;
            data = std::move(packed);
        } else {
            data.assign(entry.size, '\0');
            z_stream stream = {};
            if (inflateInit2(&stream, -MAX_WBITS) != Z_OK)
                return false;
            stream.next_in = reinterpret_cast<Bytef*>(packed.data());
            stream.avail_in = static_cast<uInt>(packed.size());
            // A content longer than the list says doesn't fit, and fails.
            char over = 0;
            stream.next_out = data.empty() ? reinterpret_cast<Bytef*>(&over) : reinterpret_cast<Bytef*>(data.data());
            stream.avail_out = data.empty() ? 1u : static_cast<uInt>(data.size());
            const int result = inflate(&stream, Z_FINISH);
            const bool whole = result == Z_STREAM_END && stream.total_out == entry.size;
            inflateEnd(&stream);
            if (!whole)
                return false;
        }
        return crc32(0, reinterpret_cast<const Bytef*>(data.data()), static_cast<uInt>(data.size())) == entry.crc;
    }

}

bool SafeEntryName(const std::string& name)
{
    if (name.empty() || name.size() > 200)
        return false;
    for (const char c : name) {
        if (static_cast<unsigned char>(c) < 32 || std::strchr("\\:*?\"<>|\x7F", c) != nullptr)
            return false;
    }
    size_t pos = 0;
    while (pos <= name.size()) {
        const size_t end = std::min(name.find('/', pos), name.size());
        const std::string part = name.substr(pos, end - pos);
        pos = end + 1;
        // Windows drops a dot or a space at the end, and takes these names
        // for devices, with any extension.
        if (part.empty() || part.back() == '.' || part.back() == ' ')
            return false;
        const std::string stem = LowerAscii(part.substr(0, part.find('.')));
        for (const char* device : { "con", "prn", "aux", "nul" }) {
            if (stem == device)
                return false;
        }
        if (stem.size() == 4 && (stem.compare(0, 3, "com") == 0 || stem.compare(0, 3, "lpt") == 0) && stem[3] >= '0' && stem[3] <= '9')
            return false;
    }
    return true;
}

Result ReadZip(const UnpackRequest& request, const std::string& doing, Job& job, const std::function<Result(const std::string&, std::string&)>& visit)
{
    job.Begin(doing, 0);
    const std::string name = ToUtf8(request.archive.filename());
    std::error_code ec;
    const uint64_t fileSize = stdfs::file_size(request.archive, ec);
    const FilePtr file = OpenFile(request.archive, "rb");
    if (ec || !file)
        return { Code::ReadFailed, "Can't read " + ToUtf8(request.archive) + "." };
    std::vector<Entry> all;
    if (const std::string wrong = ReadList(file.get(), fileSize, all); !wrong.empty())
        return { Code::Refused, name + " can't be unpacked: " + wrong + "." };

    std::vector<Entry> entries;
    uint64_t total = 0;
    for (Entry& entry : all) {
        if (entry.folder)
            continue;
        std::string target = request.choose ? request.choose(entry.name) : entry.name;
        if (target.empty())
            continue;
        if (!SafeEntryName(target))
            return { Code::Refused, name + " can't be unpacked: it holds a file with a forbidden name." };
        total += entry.size;
        entries.push_back(std::move(entry));
        entries.back().name = std::move(target);
    }
    job.Begin(doing, total);
    std::string data;
    for (const Entry& entry : entries) {
        if (job.Stopping())
            return { Code::Stopped, "Stopped." };
        job.At(entry.name);
        if (!ReadEntry(file.get(), fileSize, entry, data))
            return { Code::Refused, name + " can't be unpacked: " + entry.name + " in it is damaged." };
        if (const Result result = visit(entry.name, data); !result.Good())
            return result;
        job.Add(entry.size);
    }
    return {};
}

Result Unpack(const UnpackRequest& request, const std::string& doing, Job& job)
{
    return ReadZip(request, doing, job, [&](const std::string& name, std::string& data) -> Result {
        if (request.change)
            request.change(name, data);
        const stdfs::path target = request.folder / FromUtf8(name);
        std::error_code ec;
        stdfs::create_directories(target.parent_path(), ec);
        errno = 0;
        const FilePtr out = OpenFile(target, "wb");
        if (!out || std::fwrite(data.data(), 1, data.size(), out.get()) != data.size() || std::fflush(out.get()) != 0) {
            if (errno == ENOSPC)
                return { Code::NoSpace, "The disk is full. Make some room and start again." };
            return { Code::WriteFailed, "Can't write " + ToUtf8(target) + "." };
        }
        return {};
    });
}

}

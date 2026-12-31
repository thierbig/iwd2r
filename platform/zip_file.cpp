#include "platform/zip_file.h"

#include <zlib.h>

#include <ctime>

namespace platform {

namespace {

    void Put(std::string& out, uint32_t value, int bytes)
    {
        for (int i = 0; i < bytes; i++)
            out += static_cast<char>((value >> (8 * i)) & 255);
    }

    // Raw deflate; empty when it fails.
    std::string Deflate(const std::string& data)
    {
        z_stream stream = {};
        if (deflateInit2(&stream, 6, Z_DEFLATED, -MAX_WBITS, 8, Z_DEFAULT_STRATEGY) != Z_OK)
            return {};
        std::string out(deflateBound(&stream, static_cast<uLong>(data.size())), '\0');
        // zlib does not write to next_in; its type only lacks the const.
        std::string in = data;
        stream.next_in = reinterpret_cast<Bytef*>(in.data());
        stream.avail_in = static_cast<uInt>(in.size());
        stream.next_out = reinterpret_cast<Bytef*>(out.data());
        stream.avail_out = static_cast<uInt>(out.size());
        const bool done = deflate(&stream, Z_FINISH) == Z_STREAM_END;
        out.resize(done ? stream.total_out : 0);
        deflateEnd(&stream);
        return out;
    }

    // MS-DOS time and date, as zip keeps them.
    uint32_t DosTime()
    {
        const std::time_t now = std::time(nullptr);
        const std::tm* const at = std::localtime(&now);
        if (!at || at->tm_year < 80)
            return 0;
        return static_cast<uint32_t>(at->tm_sec / 2 | at->tm_min << 5 | at->tm_hour << 11)
            | static_cast<uint32_t>(at->tm_mday | (at->tm_mon + 1) << 5 | (at->tm_year - 80) << 9) << 16;
    }

}

void ZipFile::Add(const std::string& name, const std::string& data, bool packed)
{
    std::string body = packed ? std::string() : Deflate(data);
    const bool deflated = !body.empty() && body.size() < data.size();
    if (!deflated)
        body = data;
    std::string common;
    Put(common, 20, 2); // needs version 2.0
    Put(common, 1u << 11, 2); // UTF-8 name
    Put(common, deflated ? 8 : 0, 2);
    Put(common, DosTime(), 4);
    Put(common, static_cast<uint32_t>(crc32(0L, reinterpret_cast<const Bytef*>(data.data()), static_cast<uInt>(data.size()))), 4);
    Put(common, static_cast<uint32_t>(body.size()), 4);
    Put(common, static_cast<uint32_t>(data.size()), 4);
    Put(common, static_cast<uint32_t>(name.size()), 2);
    Put(common, 0, 2); // extra field
    const uint32_t offset = static_cast<uint32_t>(m_files.size());
    m_files += std::string("PK\3\4", 4) + common + name + body;
    m_list += std::string("PK\1\2", 4);
    Put(m_list, 20, 2); // made by version 2.0
    m_list += common;
    Put(m_list, 0, 2); // comment
    Put(m_list, 0, 2); // disk
    Put(m_list, 0, 2); // internal attributes
    Put(m_list, 0, 4); // external attributes
    Put(m_list, offset, 4);
    m_list += name;
    m_count++;
}

std::string ZipFile::Finish() const
{
    std::string end = std::string("PK\5\6", 4);
    Put(end, 0, 4); // disks
    Put(end, m_count, 2);
    Put(end, m_count, 2);
    Put(end, static_cast<uint32_t>(m_list.size()), 4);
    Put(end, static_cast<uint32_t>(m_files.size()), 4);
    Put(end, 0, 2); // comment
    return m_files + m_list + end;
}

}

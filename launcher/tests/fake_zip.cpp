#include "launcher/tests/fake_zip.h"

#include <zlib.h>

namespace launcher_tests {

namespace {

    void Put(std::string& data, uint32_t value, int bytes)
    {
        for (int i = 0; i < bytes; ++i)
            data += static_cast<char>((value >> (8 * i)) & 255);
    }

    std::string Deflate(const std::string& data)
    {
        z_stream stream = {};
        deflateInit2(&stream, 6, Z_DEFLATED, -MAX_WBITS, 8, Z_DEFAULT_STRATEGY);
        std::string packed(deflateBound(&stream, static_cast<uLong>(data.size())), '\0');
        stream.next_in = reinterpret_cast<Bytef*>(const_cast<char*>(data.data()));
        stream.avail_in = static_cast<uInt>(data.size());
        stream.next_out = reinterpret_cast<Bytef*>(packed.data());
        stream.avail_out = static_cast<uInt>(packed.size());
        deflate(&stream, Z_FINISH);
        packed.resize(stream.total_out);
        deflateEnd(&stream);
        return packed;
    }

}

std::string MakeZip(const std::vector<ZipFile>& files, const std::string& comment)
{
    std::string zip;
    std::string list;
    for (const ZipFile& file : files) {
        const std::string packed = file.pack ? Deflate(file.data) : file.data;
        const uint32_t crc = file.sayCrc >= 0 ? static_cast<uint32_t>(file.sayCrc) : static_cast<uint32_t>(crc32(0, reinterpret_cast<const Bytef*>(file.data.data()), static_cast<uInt>(file.data.size())));
        const uint32_t size = file.saySize >= 0 ? static_cast<uint32_t>(file.saySize) : static_cast<uint32_t>(file.data.size());
        std::string common;
        Put(common, 20, 2);
        Put(common, static_cast<uint32_t>(file.flags), 2);
        Put(common, file.pack ? 8 : 0, 2);
        Put(common, 0, 4); // time
        Put(common, crc, 4);
        Put(common, static_cast<uint32_t>(packed.size()), 4);
        Put(common, size, 4);
        Put(common, static_cast<uint32_t>(file.name.size()), 2);
        Put(common, 0, 2); // extra
        const uint32_t offset = static_cast<uint32_t>(zip.size());
        zip += "PK\3\4" + common + file.name + packed;
        list += "PK\1\2";
        Put(list, file.mode != 0 ? 3u << 8 : 0, 2);
        list += common;
        Put(list, 0, 2); // comment
        Put(list, 0, 2); // disk
        Put(list, 0, 2);
        Put(list, file.mode << 16, 4);
        Put(list, offset, 4);
        list += file.name;
    }
    const uint32_t at = static_cast<uint32_t>(zip.size());
    zip += list + "PK\5\6";
    Put(zip, 0, 4);
    Put(zip, static_cast<uint32_t>(files.size()), 2);
    Put(zip, static_cast<uint32_t>(files.size()), 2);
    Put(zip, static_cast<uint32_t>(list.size()), 4);
    Put(zip, at, 4);
    Put(zip, static_cast<uint32_t>(comment.size()), 2);
    return zip + comment;
}

}

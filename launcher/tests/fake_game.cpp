#include "launcher/tests/fake_game.h"

#include "launcher/core/sha256.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <stdexcept>

namespace launcher_tests {

namespace {

    void Put32(std::string& data, uint32_t value)
    {
        for (int i = 0; i < 4; ++i)
            data += static_cast<char>((value >> (8 * i)) & 255);
    }

    void Put16(std::string& data, uint32_t value)
    {
        data += static_cast<char>(value & 255);
        data += static_cast<char>((value >> 8) & 255);
    }

    std::string Archive(char fill, size_t size)
    {
        return "BIFFV1  " + std::string(size - 8, fill);
    }

    // A compressed one: blocks of 1000 bytes that claim to unpack to 4000.
    std::string PackedArchive(char fill, uint32_t size)
    {
        std::string data = "BIFCV1.0";
        Put32(data, size);
        for (uint32_t done = 0; done < size; done += 4000) {
            Put32(data, std::min<uint32_t>(4000, size - done));
            Put32(data, 1000);
            data += std::string(1000, fill);
        }
        return data;
    }

    // A KEY file that names the archives and no resources.
    std::string Key(const std::vector<std::pair<std::string, uint32_t>>& archives)
    {
        std::string data = "KEY V1  ";
        const uint32_t table = 24;
        uint32_t name = table + static_cast<uint32_t>(archives.size()) * 12;
        uint32_t end = name;
        for (const auto& archive : archives)
            end += static_cast<uint32_t>(archive.first.size()) + 1;
        Put32(data, static_cast<uint32_t>(archives.size()));
        Put32(data, 0);
        Put32(data, table);
        Put32(data, end);
        for (const auto& archive : archives) {
            const uint32_t length = static_cast<uint32_t>(archive.first.size()) + 1;
            Put32(data, archive.second);
            Put32(data, name);
            Put16(data, length);
            Put16(data, 1);
            name += length;
        }
        for (const auto& archive : archives)
            data += archive.first + '\0';
        return data;
    }

    std::string Exe(const std::string& version)
    {
        std::string data = "MZ";
        for (const std::string& text : { std::string("ProductVersion"), std::string(), version, std::string() }) {
            for (const char c : text) {
                data += c;
                data += '\0';
            }
            data += std::string(2, '\0');
        }
        return data;
    }

}

TempFolder::TempFolder()
{
    static std::atomic<int> count { 0 };
    const auto now = std::chrono::steady_clock::now().time_since_epoch().count();
    m_path = stdfs::temp_directory_path() / launcher::FromUtf8("iwd2r t\xC3\xA9st " + std::to_string(now) + "-" + std::to_string(++count));
    stdfs::create_directories(m_path);
}

TempFolder::~TempFolder()
{
    std::error_code ec;
    stdfs::remove_all(m_path, ec);
}

void Write(const stdfs::path& path, const std::string& data)
{
    stdfs::create_directories(path.parent_path());
    const launcher::FilePtr file = launcher::OpenFile(path, "wb");
    if (!file || std::fwrite(data.data(), 1, data.size(), file.get()) != data.size())
        throw std::runtime_error("cannot write a test file");
}

std::string Read(const stdfs::path& path)
{
    std::string data;
    launcher::ReadWholeFile(path, data);
    return data;
}

void WriteKey(const stdfs::path& folder, const std::vector<std::pair<std::string, uint32_t>>& archives)
{
    Write(folder / "CHITIN.KEY", Key(archives));
}

void MakeGame(const stdfs::path& folder)
{
    WriteKey(folder, { { "data\\2DA.bif", 3000 }, { "data\\GUIbam.bif", 2500000 }, { "data\\AR1000.bif", 9000 } });
    Write(folder / "Data" / "2DA.bif", Archive('a', 3000));
    Write(folder / "Data" / "GUIbam.bif", Archive('b', 2500000));
    Write(folder / "Data" / "Credits.mve", "movie");
    Write(folder / "CD2" / "Data" / "AR1000.bif", PackedArchive('c', 9000));
    std::string text = "TLK V1  ";
    Put16(text, 0);
    Put32(text, 2);
    Put32(text, 18 + 2 * 26);
    Write(folder / "dialog.tlk", text + std::string(2 * 26, '\0') + "words");
    Write(folder / "Music" / "B1.mus", "music");
    Write(folder / "Sounds" / "a.wav", "sound");
    Write(folder / "Scripts" / "none.bcs", "script");
    Write(folder / "Override" / "20Emma.STO", "store");
    Write(folder / "Characters" / "ARIA.CHR", "character");
    Write(folder / "mpsave" / "000000004-Mine" / "ICEWIND2.GAM", "save");
    Write(folder / "icewind2.ini",
        "; Icewind Dale II\r\n[Alias]\r\nHD0:=C:\\Games\\Icewind Dale II\\\r\nCD1:=C:\\Games\\Icewind Dale II\\Data\\\r\n"
        "CD2:=C:\\Games\\Icewind Dale II\\CD2\\\r\n\r\n[Program Options]\r\nFull Screen=0\r\nVolume Music=80\r\nResolution=800\r\nGamma Correction=2\r\n\r\n"
        "[Game Options]\r\nAuto Pause State=2051\r\nPause On Trap=1\r\n\r\n[Multiplayer]\r\nLast Protocol Used=0\r\n");
    Write(folder / "Keymap.ini", "[Keymap]\r\nInventory=I\r\n");
    Write(folder / "iwd2.exe", Exe("2, 0, 1, 0"));
    Write(folder / "binkw32.dll", "library");
    Write(folder / "Manual.pdf", "manual");
    Write(folder / "Cheats.txt", "text");
    Write(folder / "cache" / "x.bif", "cache");
    Write(folder / "temp" / "x.are", "temp");
    Write(folder / "goggame-1207658891.info", "{}");
}

std::map<std::string, std::string> Snapshot(const stdfs::path& folder)
{
    std::map<std::string, std::string> files;
    for (const auto& entry : stdfs::recursive_directory_iterator(folder)) {
        const std::string name = launcher::ToUtf8Generic(entry.path().lexically_relative(folder));
        if (entry.is_regular_file())
            files[name] = launcher::Sha256Of(Read(entry.path())) + " " + std::to_string(static_cast<long long>(entry.last_write_time().time_since_epoch().count()));
        else
            files[name] = "folder";
    }
    return files;
}

}

// The container of the original game's movies: Bink 1, revision "i" (the
// seven *.mve files). Format: https://wiki.multimedia.cx/index.php/Bink_Container
#pragma once

#include <cstdint>
#include <filesystem>
#include <fstream>
#include <vector>

namespace platform::bink {

struct Header {
    int width = 0;
    int height = 0;
    uint32_t rate = 0; // pictures: rate / per a second
    uint32_t per = 0;
    bool grey = false;
    bool alpha = false;
    // The first sound track; 0 for none this player knows.
    int soundRate = 0;
    int soundChannels = 0;
};

class File {
public:
    // False when it isn't such a file. One that ends early opens with the
    // pictures it still has.
    bool Open(const std::filesystem::path& path);
    const Header& Head() const { return m_header; }
    int Frames() const { return static_cast<int>(m_offsets.size()) - 1; }
    // The packets of one frame; false when the file is damaged there. A
    // frame without sound leaves sound empty.
    bool ReadPicture(int frame, std::vector<uint8_t>* packet);
    bool ReadSound(int frame, std::vector<uint8_t>* packet);

private:
    bool Tracks(int frame, uint64_t* picture, uint64_t* sound, uint32_t* soundBytes);
    bool Read(uint64_t at, uint64_t bytes, std::vector<uint8_t>* out);

    Header m_header;
    uint32_t m_tracks = 0;
    std::vector<uint32_t> m_offsets; // of each frame, and the end of the last
    uint64_t m_size = 0;
    std::ifstream m_file;
};

}

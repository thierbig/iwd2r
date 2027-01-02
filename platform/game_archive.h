// A file as the game was sold with it: from CHITIN.KEY and the archive it
// names, past Override. The engine's own reading (CDimm) gives the file a mod
// put in its place.
#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace platform::game_archive {

constexpr uint16_t kMosaic = 0x3EC;

// Unpacked when it is a packed mosaic or animation. Empty when the game has no
// such file, or its archive can't be read. Paths as in the engine: from the
// game's folder.
std::vector<unsigned char> Read(const std::string& name, uint16_t type);

}

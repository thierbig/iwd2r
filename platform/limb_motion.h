// Smooth limbs (Program Options/Smooth Limbs with Limb Maps=<folder>, Smooth
// Motion and a Creature Pack): poses between two of a creature's poses.
//
// The game changes a creature's pose every other tick. Nothing of that is
// touched: pose numbers, sounds and hits stay. While the next pose is on its
// way the picture glides there from the last one, as Smooth Motion does with
// places, so a creature's limbs and its place stay together.
//
// A folder holds a file for each BAM (<name>.I2M, docs/smooth-limbs.md): for each
// step between two frames a coarse grid of where each part comes from in the
// one and in the other, or that the cell turns as one stiff piece (a blade).
// Both frames are painted with the palette of the moment and then moved, so
// every colour effect is kept. It also says which art it was made from: with
// other art (another pack, a mod) it is not used.
#pragma once

#include "platform/creature_pack.h"

#include <cstdint>
#include <string>
#include <unordered_map>
#include <vector>

namespace platform::limb_motion {

// One step between two frames. Places are in the pack's pixels from the
// frames' centre.
struct Step {
    int left = 0;
    int top = 0;
    int columns = 0;
    int rows = 0;
    // columns * rows of five: the way to the first frame's part (x, y) and to
    // the second's in half pixels, at the middle of the step, and the first
    // one's share of 15. A share of 16 is a part without a way (a fast axe):
    // it stands as the first frame has it, then as the second.
    std::vector<int8_t> grid;
    bool stiff = false;
    // Of the first frame and the second: the grip, the angle, the length.
    float pose[2][4] = {};
};

class File {
public:
    bool Parse(const std::vector<uint8_t>& bytes);
    // The step, or the one the other way round with *reversed set; or null.
    const Step* Find(int from, int to, bool* reversed) const;
    size_t Size() const { return m_steps.size(); }
    size_t Bytes() const { return m_bytes; }
    // The art it is for: creature_pack::File::Print, or OwnPrint without one.
    uint32_t Art() const { return m_art; }

private:
    std::unordered_map<uint32_t, Step> m_steps;
    size_t m_bytes = 0;
    uint32_t m_art = 0;
};

// The print of a BAM's own frames: of its frame entries as the file has them.
uint32_t OwnPrint(const void* entries, size_t bytes);

// A cell of a creature on its way: between first and the cell itself.
struct Moving {
    creature_pack::Cell first; // the cell with the last pose's image; empty for a cell that stands
    const Step* step = nullptr; // none: the last pose until half way, then the new one
    bool reversed = false;
    bool Moves() const { return first.pixels != nullptr || first.colours != nullptr || !first.original.empty(); }
    double at = 1; // how far this one is, for an effect, whose cells go each their own way
    bool tile = false; // an effect's: a side that is cut off straight goes on in another cell
};

// When a cell of a thing got its pose.
class Poses {
public:
    struct Pose {
        int frame = -1;
        int last = -1; // the pose before; -1 for none to come from
        int64_t since = 0;
        int span = 2; // ticks until it is reached
        int usual = 2; // ticks between its poses
        int64_t seen = 0;
    };
    // The cell of a thing in the frame begun at tick.
    const Pose& At(int64_t thing, const std::string& cell, int frame, int64_t tick);
    void Clear() { m_poses.clear(); }

private:
    std::unordered_map<std::string, Pose> m_poses;
    int64_t m_purged = 0;
};

// How far from the last pose to the one of now: 0 to 1.
double Progress(const Poses::Pose& pose, double tau);

// Program Options/Limb Maps=<folder>: false, and none, when no map is in it.
bool SetFolder(const std::string& folder);
bool HasFolder();
// Program Options/Smooth Limbs (on, 1, off or 0; on by default), and the
// Ctrl+Shift+I hotkey (Toggle returns the new state). Chosen says whether there
// is anything to show too. Without Smooth Motion there are no frames for it.
bool ParseOption(const std::string& text, bool* on);
void SetOn(bool on);
bool Toggle();
bool Chosen();
bool On();
// A new world frame: what was not used for long may go.
void BeginFrame();
// The maps of a BAM, or null: there are none, or they are still being read.
// Good until the next BeginFrame.
const File* Open(const std::string& name);
// Whether they are for this art; says it once on the console when not.
bool Fits(const File& maps, const std::string& name, uint32_t art);
// Creatures painted between two poses since the last call.
int TakeCount();

// The cells (each with its Moving, as many) at t, painted like
// creature_pack::Painted::FineOnes. Good until the next call.
const creature_pack::Paints& Paint(const std::vector<creature_pack::Cell>& cells, const std::vector<Moving>& moving, double t, int factor, const creature_pack::Place& place);

}

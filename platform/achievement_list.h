// The achievements and the file that says which are earned. For the game
// (platform/achievements.h) and the launcher's page alike, so nothing but the
// standard library is used here.
//
// The file is text, one thing a line:
//   earned prologue 2027-01-01
//   watched 1 226500 1a2b3c4d 5e6f7a8b   a chapter the game saw begin: its
//                                        number, the game's clock and the
//                                        party's names as numbers
// It is never an error: a line that makes no sense is left out, and an
// achievement this version doesn't know is kept.
#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace platform::achievements {

enum class Id {
    Prologue,
    ChapterOne,
    ChapterTwo,
    ChapterThree,
    ChapterFour,
    ChapterFive,
    Finished,
    Travelled,
    Ghost,
    Goblins,
    FellWood,
    EightChambers,
    Slaves,
    BattleSquares,
    Thorasskus,
    Xvim,
    FiveHundred,
    HeartOfFury,
    SmallCompany,
    SixOfAKind,
    AllPresent,
    FourteenDays,
    Drinking,
    DeadCat,
    kCount,
};
constexpr int kCount = static_cast<int>(Id::kCount);

struct About {
    const char* id; // in the file; never changes
    const char* name;
    const char* how;
    bool hidden; // what it is stays unsaid until it is earned
};
const About& Of(Id id);

struct Earned {
    std::string id;
    std::string day; // 2027-01-01; may be empty
};

struct Watched {
    int chapter = 0;
    uint32_t clock = 0;
    std::vector<uint32_t> party;
};

struct Record {
    std::vector<Earned> earned;
    std::vector<Watched> watched;

    const Earned* Find(const std::string& id) const;
    bool Has(Id id) const { return Find(Of(id).id) != nullptr; }
    void Add(Id id, const std::string& day); // once
};

Record Read(const std::string& text);
std::string Write(const Record& record);

}

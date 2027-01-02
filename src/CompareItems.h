// Compare Items (an iwd2r option, off by default): the description of an item,
// in the inventory and in shops, begins with what differs from the one the
// character wears in that place. Only for identified items; what is no number
// is named, not judged.
#ifndef COMPAREITEMS_H_
#define COMPAREITEMS_H_

#include <map>
#include <string>
#include <vector>

class CGameSprite;
class CItem;
class CUIControlTextDisplay;
class CUIManager;

namespace compare_items {

// What can be said of an item.
struct Fact {
    std::string name;
    std::string text; // as it is shown
    // Higher is better in each; empty for what isn't judged.
    std::vector<double> numbers;
    bool zero = true; // an item without it has none of it, which can be judged
};

struct Facts {
    std::map<int, Fact> facts; // in the order they are listed
    std::map<std::string, std::string> powers; // without a number: name, and what tells two apart
};

struct Line {
    std::string text;
    int better = 0; // 1 yes, -1 no, 0 not judged
};

// The facts of an identified item; none of any other.
Facts Of(CItem& item);
std::vector<Line> Differences(const Facts& item, const Facts& worn);

// What the character wears where the item would go: none, one or (rings) two.
// None for an item that is worn itself.
std::vector<CItem*> Worn(CGameSprite& sprite, CItem& item);

// The armour's limits by the item's type, as the engine has them in
// CGameSprite::sub_724010 and sub_724360; false for what is no armour.
bool ArmorLimits(int itemType, int* maxDexterity, int* spellFailure);
int ShieldFailure(CItem& item); // CGameSprite::sub_724270

// The engine's: at the start of an item's description.
void Write(CUIControlTextDisplay* pText, CItem* pItem);
// A turn of the shown screen's interface: the original's look has no list.
void Update(CUIManager* pManager);

}

#endif /* COMPAREITEMS_H_ */

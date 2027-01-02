// Number Details (an iwd2r option, off by default): while Tab is held, a card
// beside the armour class or the hit points under the mouse says what they are
// made of, in the inventory and on the character record, and the inventory's
// weapon in hand shows its attack and its damage (src/NumberDetails.h).
#ifndef NUMBERCARDS_H_
#define NUMBERCARDS_H_

class CUIManager;

namespace number_cards {

// A turn of the shown screen's interface. The AI thread's.
void Update(CUIManager* pManager);

}

#endif /* NUMBERCARDS_H_ */

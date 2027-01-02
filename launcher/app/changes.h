#pragma once

#include <initializer_list>

// What a player notices of the differences to the original game, for the page
// "What's different from 2002". Every one of them is also in
// docs/deviations.md, with the ones only a developer sees.

struct ChangeGroup {
    const char* title;
    std::initializer_list<const char*> changes;
};

inline const ChangeGroup kLooks {
    "How it looks",
    {
        "With the HD pack: maps, creatures, portraits, menus, chapter screens and movies in high resolution. Press the Insert key to switch to the original's look, and again to come back.",
        "With the HD pack the start screen is new: a painting of a snowy pass behind the original's stone menu. Settings can show it always or never.",
        "Whoever speaks in a conversation can have a portrait, from a mod or the HD pack.",
        "The HD pack's AI voices speak the lines the original leaves silent. You can take them out under HD pack, Config.",
        "Without the HD pack you see the original's movies, but for the three logos at the start.",
        "Any screen size, with menus as large as fit. The original had four sizes.",
        "The panels below the world can be larger in small steps, such as 1.25 or 1.5 times: Settings, Interface.",
        "The mouse wheel over the world zooms. In the original it scrolled the message window; it still does over the panels.",
        "Walking, projectiles and the camera glide instead of moving 30 times a second. The game itself is not faster.",
        "V-Sync keeps the picture in one piece when the view moves. Settings can turn it off.",
        "Torches, fires and spells can light the ground and the people near them. Settings or Ctrl+Shift+L turns that on.",
        "A line can mark the creature you point at, or everyone. Settings or Ctrl+Shift+U turns that on.",
        "The world can turn grey while the game is paused. Settings or Ctrl+Shift+Y turns that on.",
        "The mouse pointer follows your hand at once. Before, it moved 30 times a second.",
        "Ctrl+Shift+O opens a small panel in the game with a switch for each of these.",
        "The human wizard holds his staff. The original gave him the women's weapons, which hang below his hand.",
        "The letters are sharp at every size, and the tips on the loading screen are no longer cut off.",
    }
};

inline const ChangeGroup kPlays {
    "How it plays",
    {
        "Escape or a click skips the intro, also the first time.",
        "Closing the window closes the game. The original asked if you were sure.",
        "A new game pauses by itself only when an enemy is sighted or a trap is found. More reasons are in Settings.",
        "Alt shows doors, chests and loot while you hold it. Settings can give that to Tab instead.",
        "Settings has the game's speed, the cheat console and the experience for quests. Before, they needed a change in a file.",
        "There is no multiplayer.",
        "The view can follow the group while it walks. Settings or Ctrl+Shift+G turns that on.",
        "In a fight, a small bar over each creature can show how healthy it is. Settings or Ctrl+Shift+J turns that on.",
        "While you aim a spell, the ground it will cover can be shown, with a warning for friends inside. Settings or Ctrl+Shift+K turns that on.",
        "Space can press Continue and End Dialogue in conversations. Settings or Ctrl+Shift+O turns that on.",
        "With the mouse on a portrait the game can list the active spells and how long they last. Settings or Ctrl+Shift+O turns that on.",
        "The game can keep your last quick saves, up to ten, instead of one and its copy. Settings or Ctrl+Shift+O turns that on.",
        "The journal can sort its entries into open quests, finished quests and the rest. Settings or Ctrl+Shift+O turns that on.",
        "A small note can tell you when something is added to the journal. Settings or Ctrl+Shift+O turns that on.",
        "Hold Tab over armor class, hit points or your weapons in the inventory to see every bonus in the number. Settings or Ctrl+Shift+O turns that on.",
        "An item's description can begin with what differs from the one you wear, in the inventory and in shops. Settings or Ctrl+Shift+O turns that on.",
        "There are 24 achievements to earn, for all your games together. Settings or Ctrl+Shift+O turns them on, and then this launcher shows them.",
        "The keys W, A, S and D can move the view of the world. Ctrl+Shift+W turns that on.",
        "The music of an area starts when you arrive and comes back after a minute or so. In the original, Targos was silent for four minutes first. Settings has a switch.",
        "You can switch to other programs with Alt+Tab; the game waits.",
        "Areas full of creatures open faster. The original waited a moment for each of them.",
        "Ctrl+Shift+B saves a report when you find a bug.",
        "The option for 3D sound changes nothing: every sound comes from the middle.",
        "A mod's sounds may be Ogg files, as in the Enhanced Editions of the other games.",
    }
};

inline const ChangeGroup kRepairs {
    "Mistakes of the original, repaired",
    {
        "Undead Ward turns the undead with its caster's charisma and level, as its text says. Before, its strength was chance.",
        "Killing someone just before they would speak in a scene, such as Saablic Tan in the Fields of Slaughter, no longer locks the game.",
        "The attack roll shows the bonus that counted, not numbers like \"17 + 65546\".",
        "A hero you made and sent away keeps their name after saving.",
        "Saves the game makes at a new chapter have their picture and portraits.",
        "What a shop has few of can be bought before it is identified.",
        "Spells, items and effects that mods bring from the older games do nothing where the original crashed.",
        "Many crashes and freezes are gone, such as on Alt+Tab while loading, on loading while the party walks, or on aiming a spell after its caster died.",
    }
};

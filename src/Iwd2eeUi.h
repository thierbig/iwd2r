#ifndef IWD2EEUI_H_
#define IWD2EEUI_H_

// IWD2EE's interface features (docs/iwd2ee.md), native C++ in ieex/ui_*.cpp.
// The engine calls them through the seams of Iwd2eeSeam.h.

#ifdef IWD2R_IWD2EE

#include <functional>
#include <string>

#include "Iwd2eeSeam.h"

class CAIAction;
class CDerivedStats;
class CGameArea;
class CGameButtonList;
class CGameContainer;
class CGameObject;
class CGameSprite;
class CInfinity;
class CItem;
class CScreenCharacter;
class CScreenCreateChar;
class CScreenKeymaps;
class CScreenLoad;
class CScreenOptions;
class CScreenWorld;
class CUIControlButton;
class CUIControlTextDisplay;
class CUIPanel;
class CVidMode;

namespace iwd2ee {

// Once at start-up: the features' keys in icewind2.ini. The texts are
// those of IEex_TRA.LUA in the install's own dialog.tlk, -1 when it has none.
void ReadUiOptions(STRREF (*text)(const char*));

// The second of two quick clicks on the panel is a click too, not the double
// click that its buttons ignore: the level-up's classes, a dialog's choices.
bool DoubleClickIsClick(CUIPanel* pPanel);

// Dialogs: no waiting between two choices, and the space bar goes on.

// Before the engine asks whether the last choice is 0.6 seconds old.
void SkipDialogDelay(DWORD& nLastChoice);
// The key presses the dialog's Continue or End button, which is there.
bool ContinuesDialog(CScreenWorld* pWorld, BYTE nKey);

// Quickloot: a strip above the toolbar with what lies on the ground.

void SetQuickloot(bool enabled, STRREF strTooltip);
void ToggleQuickloot();
// The strip's key is another one: its button's tooltip.
void ShowQuicklootKey();

// The world screen's panels are new (a game starts or is loaded).
void OnWorldPanelsMade(CScreenWorld* pWorld);
// The player is about to hide or show the toolbar's parts.
void OnWorldPanelsChange(CScreenWorld* pWorld);
// Every tick of the game thread, and before the panels are drawn.
void OnWorldScreenTick(CScreenWorld* pWorld);
void OnWorldScreenDraw(CScreenWorld* pWorld);
// The pile whose item the mouse is on in the strip, or INVALID_INDEX.
LONG QuicklootPile();

// A spell's description over the world, by a right click on the action bar.

void SetSpellInfo(bool enabled);
void AddSpellInfoPanel(CScreenWorld* pWorld);
// A button of the list pList, whose first shown entry is nFirst.
void OnActionButtonRightClick(INT nState, INT nButtonType, const CGameButtonList* pList, INT nFirst);
// The Esc key: true when it closed the description.
bool CloseSpellInfo(CScreenWorld* pWorld);
// Every tick of the game thread: closes it when the input is not the player's.
void CheckSpellInfo(CScreenWorld* pWorld);
// Before the panels are drawn: where it lies; and after the world was.
void PlaceSpellInfo(CScreenWorld* pWorld);
void DrawSpellInfo(CScreenWorld* pWorld);

// Esc ends a cut scene that has a script for it, and the middle mouse button
// drags the view.

void SetInput(bool skipCutScenes, bool middleScroll);
// An action of a script: whether it named the script that ends the cut scene.
bool NamesCutSceneSkip(CAIAction& action);
void ForgetCutScene();
bool SkipsCutScene(BYTE nKey);
// Every tick of the game thread.
void AskMiddleButton();
// Before the view scrolls: true while the button is down.
bool DragsView(CInfinity& view);

// The Reform Party button of the character record.

void SetReformButton(bool enabled, STRREF strText);
void AddReformButton(CScreenCharacter* pCharacter);
void UpdateReformButton(CUIPanel* pPanel, LONG id);

// Panel 17 serves both the cleric and the smaller domain list.
void ResetClericRow(CUIPanel* pPanel, CGameSprite* pSprite, bool bDomain);

// The ability scores of a new character: rolled, stored, called back and
// given out anew, or bought, as IWD2EE's installer was told.

void SetAbilityRolls(bool enabled);
void ReadAbilityRules(const std::function<std::string(const std::string&)>& text);
void AddAbilityButtons(CScreenCreateChar* pCreateChar);
// A panel of character creation comes up: another race or class ends a roll.
void OnCreationPanel(DWORD nPanel);
// The panel of the scores is ready with the original's points.
void StartAbilities(CScreenCreateChar* pCreateChar, CGameSprite* pSprite);
void NoteAbilityHelp(DWORD nPanel, STRREF strText);
// Numbers are left to give out: the panel cannot be left with Done.
bool HasOpenAbilities();
// The plus or minus button; true when it is done.
bool AdjustsAbility(CScreenCreateChar* pCreateChar, DWORD nControl);
// 1 to nSides, from the Lua's own random numbers.
INT RollDie(INT nSides);

// The cheat keys are on from the start when the console is ([Game Options]
// Cheats).
bool CheatKeysOn();

// The keys of [IEex] in Keymap.ini: the quickloot strip's always, those that
// scroll the view and record spells with the option.

void SetKeys(bool enabled, STRREF (*text)(const char*));
// The quickloot strip's key as the player reads it, empty for none.
CString QuicklootKeyText();
// A key of the world screen that is no cheat key.
void OnWorldKey(CScreenWorld* pWorld, BYTE nKey);
// The engine's own scroll keys, which are the player's to choose now.
bool IsScrollKey(BYTE nKey);
// Every tick of the game thread: which keys are held; and before the view
// scrolls by itself.
void AskScrollKeys(CScreenWorld* pWorld);
void ScrollsByKeys(CInfinity& view);

// The arrows and the keypad have names in Keymap.ini. Both are false for a
// key of one character, which the engine reads and writes itself.
bool ReadsNamedKey(const CString& sValue, BYTE* pKey, BYTE* pCtrl);
bool WritesNamedKey(const char* szName, BYTE nKey, BYTE nCtrl);
void NamesToolTipKey(SHORT nKey1, SHORT nKey2, CString& sKey);

// The key screen with a second page for them. What returns a bool is true
// when it did all of the engine's function.
void StartsKeyScreen(CScreenKeymaps* pScreen);
bool ShowsKeys(CScreenKeymaps* pScreen);
bool TurnsKeyPage(CScreenKeymaps* pScreen, INT nButton);
bool SelectsKey(CScreenKeymaps* pScreen, INT nRow);
bool SetsKey(CScreenKeymaps* pScreen, INT nPage, INT nRow, BYTE nKey, BYTE nCtrl);
// A key pressed for the selected row, 0 for none.
bool AssignsKey(CScreenKeymaps* pScreen, BYTE nKey);
bool AssignsPreset(CScreenKeymaps* pScreen);
// The player gives the selected row a key that others have, takes all the
// presets, leaves with Done.
void DropsConflict(CScreenKeymaps* pScreen);
void StagesPresets();
void SavesKeys();

// The "IEex Options" menu of the options screen: IWD2EE's own switches, in
// [IEex Options] of icewind2.ini, changed while the game runs.
enum class ModOption {
    SoftFog,
    ActionIndicators,
    GrayContainers,
    NoArmorInCombat,
};
void ReadModOptions(STRREF (*text)(const char*));
bool ModOptionOn(ModOption option);
// The mod's Lua keeps armor off in combat: it learns the switch, at the start
// and when it changes.
void TellRules();
// The options screen's panels are made.
void AddOptionsMenu(CScreenOptions* pOptions);
// The menu's panel, which the options screen does not know.
bool IsOptionsMenu(DWORD nPanel);
// Enter and Esc: true when the menu took the key.
bool OptionsMenuKey(CScreenOptions* pOptions, BYTE nKey);
// The colours that a container without items is highlighted in.
void GraysEmptyContainer(CGameContainer& container, COLORREF& rgbPicked, COLORREF& rgbAction, COLORREF& rgbDrawPoly);

// The fog of war without the dither. The engine's own is not drawn then.
bool SoftFog();
void BeforeAreaDraw(CGameArea& area);
// When the ground is down and nothing stands on it; and when all does.
void DrawUnexplored(CGameArea& area, CVidMode* pVidMode, INT nSurface);
void DrawFog(CGameArea& area, CVidMode* pVidMode, INT nSurface);
// A text over a head is drawn after the fog, not now.
bool TextWaitsForFog(const CGameObject& text);

// What each character is doing, over the portraits. An order just given; every
// tick; before the panels are drawn, and after the world is.
void NoteOrder(const CGameSprite& sprite);
void LookAtOrders();
void PlaceIndicators(CScreenWorld* pWorld);
void DrawIndicators(CVidMode* pVidMode);

// A second quick click on an action, on an item of a container or on a
// dialog's Continue is a click of its own.
bool TakesDoubleClick(CUIControlButton* pButton);
// The portraits and health bars of the inventory while a window lies on it:
// they are not drawn over it.
bool IsUnderPopup(CUIControlButton* pButton);
// A tooltip that goes because a character's effects were gone through comes
// back at once.
void InEffectList(bool in);
bool KeepsTooltip();
// The record screen's text is written: the mod's rules correct its lines.
void CorrectRecord(CScreenCharacter* pScreen, CGameSprite* pSprite, CUIControlTextDisplay* pText);
// The start screen's picture is shown as it is, without the gamma correction.
BYTE TakeGamma(const CUIPanel& panel);
void GiveGamma(const CUIPanel& panel, BYTE nGamma);

// The level-up: how many of the levels the experience is enough for.

void SetChooseLevels(bool enabled);
// The class panel opens: nothing is chosen.
void ResetLevelChoice();
// A click on a class: one level, or one more on the class that was chosen.
void OnLevelUpClassClick(BYTE nClass, CGameSprite* pSprite);
// How many of nAvailable levels the choice takes.
INT LevelsTaken(INT nAvailable);
// `stats` holds oldStats with every available level in nClass: gives back
// the levels that were not chosen.
void TakeChosenLevels(BYTE nClass, const CDerivedStats& oldStats, CDerivedStats& stats);

// What the level-up gives besides: spells a wizard learns, spells a bard or
// sorcerer exchanges, more skill points by an effect. `number` answers a Lua
// expression, 0 when it is none.
void ReadLevelUpRules(const std::function<int(const std::string&)>& number);
void AddLearnPanel(CScreenCharacter* pCharacter);
// The class panel is left with Done; the skill points of the levels.
void NoteLevelUp(BYTE nClass, INT nLevels);
INT AddSkillPoints(CGameSprite* pSprite, INT nPoints);
// The levels are taken and the panels are gone: opens the one for the spells.
void LearnSpells(CScreenCharacter* pCharacter, CGameSprite* pSprite);
// Enter and Esc: true when that panel took the key.
bool LearnPanelKey(CScreenCharacter* pCharacter, BYTE nKey);
// Paladins and monks may go on in their class after another one.
void FreeOrders(CGameSprite* pSprite);

// Scrolls the character can still write into the spellbook are tinted green.

void SetTintScrolls(bool enabled);
// After the item is drawn at x, y, for an item the character can use.
void TintLearnableScroll(CGameSprite* pSprite, CItem* pItem, INT x, INT y, const CRect& rClip, BOOL bDoubleSize);

// The load screen asks before it loads a game that was saved without IWD2EE.
// IEex has no such question; iwd2r's own.

// The saved game's variables do not hold IWD2EE's counter, which its rules
// make with the first creature they see. False when the file cannot be read.
bool IsForeignSave(const CString& sGamFile);
// The start screen's Quick Load would load such a game: it opens the load
// screen in place of that.
bool IsQuickSaveForeign();
// The slot of m_aGameSlots is about to be loaded: true when the question is
// put, and nothing is loaded now.
bool AsksForeignSave(CScreenLoad* pLoad, INT nGameSlot);
// A button of the question; true when it was this one.
bool AnswersForeignSave(CScreenLoad* pLoad, INT nButton);

} // namespace iwd2ee

#endif // IWD2R_IWD2EE

#endif // IWD2EEUI_H_

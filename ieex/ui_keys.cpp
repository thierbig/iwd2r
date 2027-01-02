// The keys IWD2EE adds to Keymap.ini, what they do in the world, and the
// second page of the key screen, where the player sets them.
//
// Keys, names, texts and rows are IEex's (IEex_Gui_State.lua:3827-4300,
// IEex_UncapFPS.lua:15-155, IEex_Key_State.lua:376-475, by Bubb and the
// IWD2EE team; docs/THIRD_PARTY.md); no code is copied. As there, a recording
// of spells is kept as effects of the casters, by the Lua itself.
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <iterator>
#include <string>
#include <utility>
#include <vector>

#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CScreenKeymaps.h"
#include "CScreenWorld.h"
#include "CUIControlLabel.h"
#include "CUIPanel.h"
#include "ieex/engine_host.h"
#include "ieex/ui_logic.h"
#include "render/follow_camera.h"

namespace iwd2ee {
namespace {

    constexpr LONG kExact = 10000;
    constexpr DWORD kKeyLabels = 0x10000005;
    constexpr DWORD kNameLabels = 0x10000041;
    constexpr DWORD kPageLabel = 0x10000001;
    constexpr STRREF kNoText = static_cast<STRREF>(-1);
    constexpr STRREF kTextCtrl = 24638;
    constexpr STRREF kTextPage = 33483;
    constexpr STRREF kTextConflict = 33480;
    constexpr STRREF kTextYes = 33481;
    constexpr STRREF kTextNo = 33482;
    constexpr const char* kSection = "IEex";
    constexpr const char* kFile = ".\\Keymap.ini";

    constexpr INT kPages = CSCREENKEYMAPS_PAGE_TABLES;

    struct KeyInfo {
        const char* name; // in Keymap.ini
        const char* preset;
        const char* text; // of IEex_TRA.LUA
    };
    constexpr KeyInfo kInfo[] = {
        { "Toggle Quickloot", "`", "ex_tra_55927" },
        { "Scroll Up", "Up", "ex_tra_55910" },
        { "Scroll Up (Alt)", "Keypad 8", "ex_tra_55914" },
        { "Scroll Left", "Left", "ex_tra_55911" },
        { "Scroll Left (Alt)", "Keypad 4", "ex_tra_55915" },
        { "Scroll Down", "Down", "ex_tra_55912" },
        { "Scroll Down (Alt)", "Keypad 2", "ex_tra_55916" },
        { "Scroll Right", "Right", "ex_tra_55913" },
        { "Scroll Right (Alt)", "Keypad 6", "ex_tra_55917" },
        { "Scroll Top Left", "", "ex_tra_55918" },
        { "Scroll Top Left (Alt)", "Keypad 7", "ex_tra_55922" },
        { "Scroll Bottom Left", "", "ex_tra_55919" },
        { "Scroll Bottom Left (Alt)", "Keypad 1", "ex_tra_55923" },
        { "Scroll Bottom Right", "", "ex_tra_55920" },
        { "Scroll Bottom Right (Alt)", "Keypad 3", "ex_tra_55924" },
        { "Scroll Top Right", "", "ex_tra_55921" },
        { "Scroll Top Right (Alt)", "Keypad 9", "ex_tra_55925" },
        { "Toggle Buff Recording", "[", "ex_tra_55928" },
        { "Erase Recording", "]", "ex_tra_55929" },
        { "Cast Recorded Buffs", ";", "ex_tra_55930" },
    };
    static_assert(std::size(kInfo) == ui::kCustomKeys, "one entry for each key");

    // The second page, 20 rows to a column: a key, a heading or an empty row.
    constexpr int kEmpty = -1;
    constexpr int kScrolling = -2;
    constexpr int kOther = -3;
    constexpr int kPageRows[] = {
        kScrolling, ui::kKeyUp, ui::kKeyLeft, ui::kKeyDown, ui::kKeyRight, kEmpty,
        ui::kKeyUp2, ui::kKeyLeft2, ui::kKeyDown2, ui::kKeyRight2, kEmpty,
        ui::kKeyTopLeft, ui::kKeyBottomLeft, ui::kKeyBottomRight, ui::kKeyTopRight, kEmpty,
        ui::kKeyTopLeft2, ui::kKeyBottomLeft2, ui::kKeyBottomRight2, ui::kKeyTopRight2,
        kOther, ui::kKeyQuickloot, ui::kKeyRecordBuffs, ui::kKeyEraseBuffs, ui::kKeyCastBuffs
    };
    static_assert(std::size(kPageRows) <= CSCREENKEYMAPS_PER_PAGE, "one page");

    // Read once at start.
    bool g_on = false;

    // All of the game thread: the keys in use, and those of the key screen
    // until Done.
    ui::Key g_keys[ui::kCustomKeys];
    ui::Key g_staged[ui::kCustomKeys];

    // Where the held keys push the view, for the drawing thread: 3 * y + x.
    std::atomic<int> g_way { 0 };

    void ReadKeys(int count)
    {
        for (int i = 0; i < count; i++) {
            char value[32];
            GetPrivateProfileStringA(kSection, kInfo[i].name, kInfo[i].preset, value, sizeof(value), kFile);
            g_keys[i] = ui::ParseKey(value);
        }
    }

    CString Text(const ui::Key& key)
    {
        const CString sName(ui::KeyName(key.code).c_str());
        return key.ctrl ? CBaldurEngine::FetchString(kTextCtrl) + sName : sName;
    }

    // A row's key is one of the engine's own, or (from the size of its table
    // on) one of these.
    int CustomAt(INT nPage, INT nRow)
    {
        return CScreenKeymaps::dword_8B3FE0[nPage][nRow] - CINFGAME_KEYMAP_SIZE;
    }

    ui::Key KeyAt(const CScreenKeymaps* pScreen, INT nPage, INT nRow)
    {
        const int custom = CustomAt(nPage, nRow);
        if (custom >= 0) {
            return g_staged[custom];
        }
        const int own = CScreenKeymaps::dword_8B3FE0[nPage][nRow];
        ui::Key key;
        if (own >= 0) {
            key.code = pScreen->m_pKeymap[own];
            key.ctrl = pScreen->m_pKeymapFlags[own] != 0;
        }
        return key;
    }

    CString NameAt(INT nPage, INT nRow)
    {
        const STRREF text = CScreenKeymaps::dword_8B40D0[nPage][nRow];
        const int custom = CustomAt(nPage, nRow);
        // An install of 3.3.3 has no text for the last three.
        return custom >= 0 && text == kNoText ? CString(kInfo[custom].name) : CBaldurEngine::FetchString(text);
    }

    CUIControlLabel* Label(CScreenKeymaps* pScreen, DWORD nId)
    {
        return static_cast<CUIControlLabel*>(pScreen->GetManager()->GetPanel(0)->GetControl(nId));
    }

    // The column is made for one character: IWD2EE shows "Keypad" for all ten.
    CString ShortText(CUIControlLabel* pLabel, const ui::Key& key)
    {
        const CString sText = Text(key);
        const std::string name = ui::KeyName(key.code);
        const bool onKeypad = name.size() > 1 && name.back() >= '0' && name.back() <= '9';
        const CString sName(onKeypad ? (std::string("KP ") + name.back()).c_str() : name.c_str());
        const CString sShort = key.ctrl ? CString("^") + sName : sName;
        return pLabel->m_cVidFont.GetStringLength(sText, TRUE) <= pLabel->m_size.cx ? sText : sShort;
    }

    void ShowKey(CScreenKeymaps* pScreen, INT nRow)
    {
        const ui::Key key = KeyAt(pScreen, pScreen->m_nPage, nRow);
        CUIControlLabel* pLabel = Label(pScreen, kKeyLabels + nRow);
        pLabel->SetText(key.code == 0 && nRow == pScreen->m_nSelectedKeymapIndex ? CString("_") : ShortText(pLabel, key));
    }

    void Assign(CScreenKeymaps* pScreen, const ui::Key& key)
    {
        const INT nPage = pScreen->m_nPage;
        const INT nRow = pScreen->m_nSelectedKeymapIndex;
        for (INT i = 0; key.code != 0 && i < kPages * CSCREENKEYMAPS_PER_PAGE; i++) {
            const INT nOtherPage = i / CSCREENKEYMAPS_PER_PAGE;
            const INT nOther = i % CSCREENKEYMAPS_PER_PAGE;
            if (KeyAt(pScreen, nOtherPage, nOther) == key && (nOtherPage != nPage || nOther != nRow)) {
                pScreen->m_nConflictKey = static_cast<BYTE>(key.code);
                pScreen->m_nConflictKeyFlag = static_cast<BYTE>(key.ctrl);
                g_pBaldurChitin->GetTlkTable().SetToken(CString("KEY"), Text(key));
                g_pBaldurChitin->GetTlkTable().SetToken(CString("OPERATION"), NameAt(nOtherPage, nOther));
                pScreen->m_dwErrorTextId = kTextConflict;
                pScreen->m_strErrorButtonText[0] = kTextYes;
                pScreen->m_strErrorButtonText[1] = kTextNo;
                pScreen->SummonPopup(1);
                return;
            }
        }
        pScreen->SetKeymap(nPage, nRow, static_cast<BYTE>(key.code), static_cast<BYTE>(key.ctrl));
        pScreen->SelectKeymap(-1);
        pScreen->sub_63A660(g_pBaldurChitin->m_ptPointer);
    }

    // Whether the player, not a script or a text field, has the keys.
    bool TakesKeys(CScreenWorld* pWorld)
    {
        const BYTE nMode = static_cast<BYTE>(g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode);
        const CUIManager* pManager = pWorld->GetManager();
        const bool inField = (nMode & 0x2) != 0 && !pManager->m_bHidden && pManager->m_pFocusedControl != NULL && pManager->m_nCaptureType == CUIManager::KEYBOARD;
        return (nMode & 0x1) != 0 && !inField && !(pWorld->m_bCheatKeysEnabled && pWorld->m_bCtrlKeyDown);
    }

} // namespace

void SetKeys(bool enabled, STRREF (*text)(const char*))
{
    g_on = enabled;
    std::fill(std::begin(CScreenKeymaps::dword_8B3FE0[1]), std::end(CScreenKeymaps::dword_8B3FE0[1]), -1);
    std::fill(std::begin(CScreenKeymaps::dword_8B40D0[1]), std::end(CScreenKeymaps::dword_8B40D0[1]), kNoText);
    for (std::size_t i = 0; i < std::size(kPageRows); i++) {
        const int key = kPageRows[i];
        if (key >= 0) {
            CScreenKeymaps::dword_8B3FE0[1][i] = CINFGAME_KEYMAP_SIZE + key;
        }
        if (key != kEmpty) {
            CScreenKeymaps::dword_8B40D0[1][i] = text(key >= 0 ? kInfo[key].text : (key == kScrolling ? "ex_tra_55909" : "ex_tra_55926"));
        }
    }
    // The quickloot strip's key is there without the others.
    ReadKeys(enabled ? ui::kCustomKeys : ui::kKeyQuickloot + 1);
}

CString QuicklootKeyText()
{
    return Text(g_keys[ui::kKeyQuickloot]);
}

// --- Keymap.ini, the engine's own keys ---

bool ReadsNamedKey(const CString& sValue, BYTE* pKey, BYTE* pCtrl)
{
    const ui::Key key = ui::ParseKey(static_cast<LPCSTR>(sValue));
    if (ui::KeyName(key.code).size() < 2) {
        return false;
    }
    *pKey = static_cast<BYTE>(key.code);
    *pCtrl = static_cast<BYTE>(key.ctrl);
    return true;
}

bool WritesNamedKey(const char* szName, BYTE nKey, BYTE nCtrl)
{
    ui::Key key;
    key.code = nKey;
    key.ctrl = nCtrl != 0;
    if (ui::KeyName(key.code).size() < 2) {
        return false;
    }
    WritePrivateProfileStringA("Keymap", szName, ui::WriteKey(key).c_str(), kFile);
    return true;
}

void NamesToolTipKey(SHORT nKey1, SHORT nKey2, CString& sKey)
{
    const CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    for (SHORT nKey : { nKey1, nKey2 }) {
        ui::Key key;
        if (nKey >= 0 && nKey < CINFGAME_KEYMAP_SIZE) {
            key.code = pGame->m_pKeymap[nKey];
            key.ctrl = pGame->m_pKeymapFlags[nKey] != 0;
        }
        if (key.code != 0) {
            if (ui::KeyName(key.code).size() > 1) {
                sKey = Text(key);
            }
            return;
        }
    }
}

// --- the key screen ---

void StartsKeyScreen(CScreenKeymaps* pScreen)
{
    if (g_on) {
        pScreen->m_nPage = 0;
        ReadKeys(ui::kCustomKeys);
        std::copy(std::begin(g_keys), std::end(g_keys), std::begin(g_staged));
    }
}

bool ShowsKeys(CScreenKeymaps* pScreen)
{
    if (!g_on) {
        return false;
    }
    const auto number = [](const char* token, INT nNumber) {
        CString sNumber;
        sNumber.Format("%d", nNumber);
        g_pBaldurChitin->GetTlkTable().SetToken(CString(token), sNumber);
    };
    number("PAGE", pScreen->m_nPage + 1);
    number("NUMPAGES", kPages);
    Label(pScreen, kPageLabel)->SetText(CBaldurEngine::FetchString(kTextPage));
    for (INT nRow = 0; nRow < CSCREENKEYMAPS_PER_PAGE; nRow++) {
        Label(pScreen, kNameLabels + nRow)->SetText(NameAt(pScreen->m_nPage, nRow));
        ShowKey(pScreen, nRow);
    }
    pScreen->sub_63A660(g_pBaldurChitin->m_ptPointer);
    return true;
}

bool TurnsKeyPage(CScreenKeymaps* pScreen, INT nButton)
{
    if (!g_on) {
        return false;
    }
    pScreen->m_nPage = nButton != 0 ? kPages - 1 : 0;
    pScreen->m_nSelectedKeymapIndex = -1;
    return ShowsKeys(pScreen);
}

bool SetsKey(CScreenKeymaps* pScreen, INT nPage, INT nRow, BYTE nKey, BYTE nCtrl)
{
    if (!g_on) {
        return false;
    }
    const int custom = CustomAt(nPage, nRow);
    if (custom >= 0) {
        g_staged[custom].code = nKey;
        g_staged[custom].ctrl = nCtrl != 0;
    } else {
        const int own = CScreenKeymaps::dword_8B3FE0[nPage][nRow];
        pScreen->m_pKeymap[own] = nKey;
        pScreen->m_pKeymapFlags[own] = nCtrl;
    }
    if (nPage == pScreen->m_nPage) {
        ShowKey(pScreen, nRow);
    }
    return true;
}

bool SelectsKey(CScreenKeymaps* pScreen, INT nRow)
{
    if (!g_on) {
        return false;
    }
    const INT nBefore = std::exchange(pScreen->m_nSelectedKeymapIndex, nRow);
    for (INT nChanged : { nBefore, nRow }) {
        if (nChanged >= 0) {
            ShowKey(pScreen, nChanged);
        }
    }
    return true;
}

bool AssignsKey(CScreenKeymaps* pScreen, BYTE nKey)
{
    if (!g_on) {
        return false;
    }
    ui::Key key;
    if (nKey != VK_DELETE && nKey != VK_BACK && nKey != 0) {
        key.code = nKey;
        key.ctrl = pScreen->m_bSystemKeyCtrl != FALSE;
        // Ctrl with a number is the party's formations, as before.
        if (ui::KeyName(key.code).empty() || (key.ctrl && nKey >= '0' && nKey <= '9')) {
            return true;
        }
    }
    Assign(pScreen, key);
    return true;
}

bool AssignsPreset(CScreenKeymaps* pScreen)
{
    const INT nRow = pScreen->m_nSelectedKeymapIndex;
    const int custom = g_on && nRow >= 0 ? CustomAt(pScreen->m_nPage, nRow) : -1;
    if (custom < 0) {
        return false;
    }
    Assign(pScreen, ui::ParseKey(kInfo[custom].preset));
    return true;
}

void DropsConflict(CScreenKeymaps* pScreen)
{
    ui::Key taken;
    taken.code = pScreen->m_nConflictKey;
    taken.ctrl = pScreen->m_nConflictKeyFlag != 0;
    std::replace(std::begin(g_staged), std::end(g_staged), taken, ui::Key());
}

void StagesPresets()
{
    for (int i = 0; i < ui::kCustomKeys; i++) {
        g_staged[i] = ui::ParseKey(kInfo[i].preset);
    }
}

void SavesKeys()
{
    for (int i = 0; g_on && i < ui::kCustomKeys; i++) {
        if (g_keys[i] != g_staged[i]) {
            g_keys[i] = g_staged[i];
            WritePrivateProfileStringA(kSection, kInfo[i].name, ui::WriteKey(g_keys[i]).c_str(), kFile);
        }
    }
    ShowQuicklootKey();
}

// --- in the world ---

void OnWorldKey(CScreenWorld* pWorld, BYTE nKey)
{
    ui::Key pressed;
    pressed.code = nKey;
    pressed.ctrl = pWorld->m_bCtrlKeyDown != FALSE;
    const char* function;
    switch (ui::FindCustomKey(g_keys, pressed)) {
    case ui::kKeyQuickloot:
        if (!pWorld->GetManager()->m_bHidden) {
            ToggleQuickloot();
        }
        return;
    case ui::kKeyRecordBuffs:
        // The Lua's message names both keys, but sets neither.
        g_pBaldurChitin->GetTlkTable().SetToken(CString("EXRCKEYRECORD"), Text(g_keys[ui::kKeyRecordBuffs]));
        g_pBaldurChitin->GetTlkTable().SetToken(CString("EXRCKEYDELETE"), Text(g_keys[ui::kKeyEraseBuffs]));
        function = "IEex_ToggleBuffRecording";
        break;
    case ui::kKeyEraseBuffs:
        function = "IEex_EraseRecording";
        break;
    case ui::kKeyCastBuffs:
        function = "IEex_CastRecordedBuffs";
        break;
    default:
        return;
    }
    if (EngineRuntime() != nullptr && RulesOn() && AsyncReady()) {
        EngineRuntime()->call_global(1, function, {});
    }
}

bool IsScrollKey(BYTE nKey)
{
    return g_on && ((nKey >= VK_LEFT && nKey <= VK_DOWN) || (nKey >= VK_NUMPAD1 && nKey <= VK_NUMPAD9 && nKey != VK_NUMPAD5));
}

void AskScrollKeys(CScreenWorld* pWorld)
{
    ui::ScrollWay way;
    if (g_on && TakesKeys(pWorld)) {
        // How long each key is held already, and what it is for.
        std::vector<std::pair<ULONG, int>> held;
        for (const CKeyInfo& key : pWorld->m_pVirtualKeys) {
            ui::Key pressed;
            pressed.code = key.m_keyCode;
            pressed.ctrl = pWorld->m_bCtrlKeyDown != FALSE;
            const int custom = key.m_repeatCount != 0 ? ui::FindCustomKey(g_keys, pressed) : -1;
            // The engine stops counting without the window or with Alt held.
            if (custom >= ui::kKeyUp && custom <= ui::kKeyTopRight2 && GetAsyncKeyState(key.m_keyCode) < 0) {
                held.emplace_back(key.m_repeatCount, custom);
            }
        }
        std::stable_sort(held.begin(), held.end(), [](const auto& a, const auto& b) { return a.first > b.first; });
        for (const auto& h : held) {
            way.Hold(h.second);
        }
    }
    g_way = 3 * way.y + way.x;
}

void ScrollsByKeys(CInfinity& view)
{
    using Clock = std::chrono::steady_clock;
    static Clock::time_point last;
    const Clock::time_point now = Clock::now();
    const double ms = (std::min)(std::chrono::duration<double, std::milli>(now - std::exchange(last, now)).count(), 100.0);
    const int way = g_way;
    if (way != 0) {
        render::follow_camera::ByHand();
    }
    if (way == 0 || view.m_ptScrollDest.x != -1 || view.m_ptScrollDest.y != -1) {
        return;
    }
    const int y = (way + 4) / 3 - 1;
    const int x = way - 3 * y;
    // A third of the option's speed every 25 ms, the same in every direction.
    const double step = g_pBaldurChitin->GetObjectGame()->m_cOptions.m_nKeyboardScrollSpeed / 3.0 * ms / 25.0 * kExact;

    CSingleLock lock(&view.m_currentPosCritSect, FALSE);
    lock.Lock(INFINITE);
    view.m_ptCurrentPosExact.x += std::lround(x * step);
    view.m_ptCurrentPosExact.y += std::lround(y * step);
    view.SetViewPosition(static_cast<INT>(std::floor(static_cast<double>(view.m_ptCurrentPosExact.x) / kExact)),
        static_cast<INT>(std::floor(static_cast<double>(view.m_ptCurrentPosExact.y) / kExact)), FALSE);
    lock.Unlock();
}

} // namespace iwd2ee

// IWD2EE's opcodes 500 (InvokeLua), 501 (ModifyData) and 502
// (ScreenEffects): inert effects that a save's effect list carries through a
// load and a save unchanged (CGameEffect.h). Built only with the CMake option
// IWD2R_IWD2EE (tests/CMakeLists.txt); tools/iwd2ee_saves.py does the same
// with real IWD2EE saves.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CGameEffect.h"
#include "CGameEffectList.h"
#include "Iwd2eeUi.h"
#include "engine_world.h"

#include <chrono>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <memory>
#include <string>
#include <vector>

#ifndef IWD2R_IWD2EE
#error "test_iwd2ee_effects.cpp is built only with IWD2R_IWD2EE"
#endif

using engine_world::DataDir;
using engine_world::FinishedCharacter;
using engine_world::FramePump;
using engine_world::NewGameInStartArea;
using engine_world::StartEngine;

namespace {

// CGameEffect::CopyFromBase 0x48C670 copies a saved record up to and
// including m_secondaryType; the rest (m_pad) is the constructor's zeros.
constexpr size_t kKept = offsetof(CGameEffectBase, m_secondaryType) + sizeof(DWORD);

void StartOrSkip()
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    INFO(error);
    REQUIRE(StartEngine(error));
}

// A saved effect record (the effect file V2 block, as Unmarshal reads it) of
// opcode `id`: every numeric byte a distinct value, the resrefs IWD2EE
// names in upper case (CResRef keeps them as written), a script name.
std::vector<BYTE> Record(DWORD id, BYTE seed)
{
    std::vector<BYTE> bytes(sizeof(CGameEffectBase), 0);
    for (size_t i = 0; i < kKept; i++) {
        bytes[i] = static_cast<BYTE>(seed + i * 7 + 1);
    }
    auto put = [&bytes](size_t at, const char* text, size_t size) {
        std::memset(&bytes[at], 0, size);
        std::memcpy(&bytes[at], text, std::strlen(text));
    };
    put(offsetof(CGameEffectBase, m_version), "IEEXTEST", 8);
    put(offsetof(CGameEffectBase, m_res), "MECOPYEQ", 8);
    put(offsetof(CGameEffectBase, m_res2), "EXDAMAGE", 8);
    put(offsetof(CGameEffectBase, m_res3), "MEPOLYBL", 8);
    put(offsetof(CGameEffectBase, m_sourceRes), "USEXPR05", 8);
    put(offsetof(CGameEffectBase, m_scriptName), "IEEX_TEST", sizeof(SCRIPTNAME));
    std::memcpy(&bytes[offsetof(CGameEffectBase, m_effectID)], &id, sizeof(id));
    return bytes;
}

} // namespace

TEST_CASE("IWD2EE opcodes 500-502 decode to inert effects that save back unchanged", "[effects][data][iwd2ee]")
{
    StartOrSkip();

    const DWORD ids[] = { IWD2EE_CGAMEEFFECT_INVOKELUA, IWD2EE_CGAMEEFFECT_MODIFYDATA, IWD2EE_CGAMEEFFECT_SCREENEFFECTS };
    std::vector<std::vector<BYTE>> saved;
    std::vector<BYTE> data;
    for (int k = 0; k < 3; k++) {
        saved.push_back(Record(ids[k], static_cast<BYTE>(0x10 * (k + 1))));
        data.insert(data.end(), saved.back().begin(), saved.back().end());
    }

    CGameEffectList list;
    list.Unmarshal(data.data(), static_cast<ULONG>(data.size()), NULL, 1);
    REQUIRE(list.GetCount() == 3);

    POSITION pos = list.GetHeadPosition();
    CGameEffect* first = list.GetNext(pos);
    CGameEffect* second = list.GetNext(pos);
    CGameEffect* third = list.GetNext(pos);
    CHECK(dynamic_cast<CGameEffectInvokeLua*>(first) != nullptr);
    CHECK(dynamic_cast<CGameEffectModifyData*>(second) != nullptr);
    CHECK(dynamic_cast<CGameEffectScreenEffects*>(third) != nullptr);

    BYTE* out = NULL;
    const ULONG size = list.Marshal(&out, 1, FALSE);
    REQUIRE(size == saved.size() * sizeof(CGameEffectBase));
    for (size_t k = 0; k < saved.size(); k++) {
        INFO("record " << k);
        const BYTE* want = saved[k].data();
        const BYTE* got = out + k * sizeof(CGameEffectBase);
        CHECK(std::memcmp(want, got, kKept) == 0);
    }
    delete[] reinterpret_cast<CGameEffectBase*>(out);

    // Copy (as the engine copies an effect it applies or moves between lists)
    // keeps the record and the class.
    std::unique_ptr<CGameEffect> copy(first->Copy());
    CHECK(dynamic_cast<CGameEffectInvokeLua*>(copy.get()) != nullptr);
    CHECK(std::memcmp(static_cast<const void*>(static_cast<CGameEffectBase*>(copy.get())), saved[0].data(), kKept) == 0);
    std::unique_ptr<CGameEffect> copy2(second->Copy());
    CHECK(dynamic_cast<CGameEffectModifyData*>(copy2.get()) != nullptr);
    CHECK(std::memcmp(static_cast<const void*>(static_cast<CGameEffectBase*>(copy2.get())), saved[1].data(), kKept) == 0);
    std::unique_ptr<CGameEffect> copy3(third->Copy());
    CHECK(dynamic_cast<CGameEffectScreenEffects*>(copy3.get()) != nullptr);
    CHECK(std::memcmp(static_cast<const void*>(static_cast<CGameEffectBase*>(copy3.get())), saved[2].data(), kKept) == 0);
}

TEST_CASE("IWD2EE opcodes 500-502 do nothing when applied", "[effects][data][iwd2ee]")
{
    StartOrSkip();
    static FramePump pump;
    std::vector<BYTE> bytes = FinishedCharacter();
    if (bytes.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    static CGameSprite* pSprite = NewGameInStartArea(bytes);
    REQUIRE(pSprite != NULL);

    // What IEex's ApplyEffect returns (CGameEffect.h): TRUE for 500 and 502,
    // FALSE for 501 (the exe's 0x799E20, `xor eax, eax`).
    const struct {
        WORD id;
        BOOL applied;
    } cases[] = {
        { IWD2EE_CGAMEEFFECT_INVOKELUA, TRUE },
        { IWD2EE_CGAMEEFFECT_MODIFYDATA, FALSE },
        { IWD2EE_CGAMEEFFECT_SCREENEFFECTS, TRUE },
    };
    for (const auto& c : cases) {
        const WORD id = c.id;
        INFO("opcode " << id);
        ITEM_EFFECT effect;
        std::memset(&effect, 0, sizeof(effect));
        effect.effectID = id;
        effect.durationType = 1;
        effect.probabilityUpper = 100;
        std::memcpy(effect.res, "MECOPYEQ", 8);
        std::unique_ptr<CGameEffect> pEffect(CGameEffect::DecodeEffect(&effect, CPoint(-1, -1), -1, CPoint(-1, -1)));
        REQUIRE(pEffect != nullptr);
        CHECK(pEffect->m_effectID == id);
        CHECK(pEffect->ApplyEffect(pSprite) == c.applied);
        CHECK_FALSE(pEffect->m_done);
    }
}

// IEex_EnsureSpriteEffectListProcessed at the end of the constructor
// (0x6F296D) meets the death of a creature that was shattered as the party left.
TEST_CASE("IWD2EE: a death waits until the creature is in an area", "[effects][data][iwd2ee]")
{
    StartOrSkip();
    static FramePump pump;
    std::vector<BYTE> bytes = FinishedCharacter();
    if (bytes.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    static CGameSprite* pCharacter = NewGameInStartArea(bytes);
    REQUIRE(pCharacter != NULL);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    CGameSprite* pWolf = engine_world::AddCreature(pArea, "12WOLF", CPoint(pCharacter->GetPos().x + 60, pCharacter->GetPos().y));
    REQUIRE(pWolf != NULL);

    for (const DWORD type : { 0x40, 0x80 }) {
        INFO("death type " << type);
        ITEM_EFFECT effect;
        std::memset(&effect, 0, sizeof(effect));
        effect.effectID = CGAMEEFFECT_DEATH;
        effect.dwFlags = type;
        effect.durationType = 1;
        effect.probabilityUpper = 100;
        std::unique_ptr<CGameEffect> pEffect(CGameEffect::DecodeEffect(&effect, CPoint(-1, -1), -1, CPoint(-1, -1)));
        REQUIRE(pEffect != nullptr);
        pWolf->m_timedEffectList.AddTail(pEffect.release());

        const bool bWasActive = iwd2ee::g_iwd2eeActive;
        iwd2ee::g_iwd2eeActive = true;
        pWolf->m_pArea = NULL;
        pWolf->field_562C = TRUE;
        iwd2ee::ProcessEffectListForLua(pWolf);
        pWolf->m_pArea = pArea;
        iwd2ee::g_iwd2eeActive = bWasActive;

        CHECK((pWolf->m_baseStats.m_generalState & STATE_DEAD) == 0);
        CHECK(pWolf->m_timedEffectList.IsTypeOnList(CGAMEEFFECT_DEATH));
        CHECK(pWolf->field_562C == TRUE);
        if (type == 0x40) {
            delete pWolf->m_timedEffectList.RemoveTail();
        }
    }

    // In its area it dies.
    pWolf->ProcessEffectList();
    CHECK((pWolf->m_baseStats.m_generalState & STATE_DEAD) != 0);
    CHECK_FALSE(pWolf->m_timedEffectList.IsTypeOnList(CGAMEEFFECT_DEATH));
}

// IWD2EE's Reform Party button sends a dead member away: LeaveParty puts the
// body back into the area and takes the member off the area's count, which
// still holds the one who stays.
TEST_CASE("IWD2EE: a dead member who leaves is counted once", "[effects][data][iwd2ee]")
{
    StartOrSkip();
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }

    CGameSprite* pLeader = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pLeader->m_pArea;
    REQUIRE(pArea != NULL);
    const BYTE nCount = pArea->m_nCharacters;

    CGameSprite* pLeaver = new CGameSprite(cre.data(), static_cast<LONG>(cre.size()), 0, 0,
        static_cast<DWORD>(-1), 0, 0, INT_MAX, CPoint(-1, -1), 0);
    REQUIRE(pGame->AddCharacterToParty(pLeaver->GetId(), -1) == TRUE);
    pLeaver->m_bGlobal = TRUE;
    pLeaver->AddToArea(pArea, pLeader->GetPos(), 0, CGameObject::LIST_FRONT);
    REQUIRE(pArea->m_nCharacters == nCount + 1);
    pLeaver->m_baseStats.m_hitPoints = 0;
    pLeaver->m_baseStats.m_generalState |= STATE_DEAD;
    pLeaver->m_derivedStats.m_generalState |= STATE_DEAD;
    pLeaver->RemoveFromArea();
    REQUIRE(pArea->m_nCharacters == nCount);

    CAIAction leave;
    leave.m_actionID = 21;
    pLeaver->SetCurrAction(leave);
    iwd2ee::g_iwd2eeActive = true;
    pLeaver->ExecuteAction();
    iwd2ee::g_iwd2eeActive = false;

    CHECK(pLeaver->m_pArea == pArea);
    CHECK_FALSE(pLeaver->m_bGlobal);
    CHECK(pArea->m_nCharacters == nCount);
}

TEST_CASE("IWD2EE: a saved game without the mod's counter is asked about", "[iwd2ee]")
{
    const std::filesystem::path file = std::filesystem::temp_directory_path()
        / ("iwd2r-gam-" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()) + ".gam");
    const auto foreign = [&](const std::string& bytes) {
        std::ofstream(file, std::ios::binary | std::ios::trunc).write(bytes.data(), static_cast<std::streamsize>(bytes.size()));
        return iwd2ee::IsForeignSave(CString(file.string().c_str()));
    };
    // The name lies anywhere, also across two of the reads.
    const std::string counter = "EX_CONSTANT_ID";
    CHECK(foreign("GAMEV2.2" + std::string(100, '\0') + "CHAPTER"));
    CHECK_FALSE(foreign("GAMEV2.2" + std::string(100, '\0') + counter));
    CHECK_FALSE(foreign("GAMEV2.2" + std::string(0x4000 - 8 - 5, '\0') + counter + "tail"));
    // Not a saved game, or none there: the engine's own answer.
    CHECK_FALSE(foreign("text"));
    CHECK_FALSE(foreign(""));
    std::filesystem::remove(file);
    CHECK_FALSE(iwd2ee::IsForeignSave(CString(file.string().c_str())));
}

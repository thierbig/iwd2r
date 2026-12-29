// The CProjectileArea arrival (0x56F410): the deny-wheel gate, the
// arrival sound, the explosion object and the two explosion sounds —
// with the looping sound read from the THIRD explosion's description
// (exe block at 0x56f6d7 reads m_explosion3.m_sound at +0x554, not
// m_explosion2's).
//
// Driven on a bare CChitin with a synthetic key table (the
// test_wall_projectile.cpp precedent): no install is needed. Every
// explosion animation is left empty, so the points and explosion-object
// allocations are skipped and m_pArea is never dereferenced; a zeroed
// sound mixer keeps every CSound call that reaches the mixer on the
// "not initialized" early return. Each explosion's sound is a distinct
// planted resref so a wrong source member cannot pass.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDimmKeyTable.h"
#include "CInfGame.h"
#include "CProjectileArea.h"
#include "CProjectileSingleTarget.h"
#include "CSound.h"
#include "CSoundMixer.h"
#include "CVidMode.h"
#include "CWarp.h"
#include "engine_world.h"

#include <cstdint>
#include <vector>

using namespace engine_world;

namespace {

constexpr USHORT kResTypeWave = 4;
constexpr int kKeyEntries = 128;

// CChitin declares the thread entry points pure and the fixture never
// starts one (the test_infinity.cpp precedent).
class AreaChitin : public CChitin {
public:
    void MessageThreadMain(void*) override { }
    void RSThreadMain(void*) override { }
    void MainAIThread(void*) override { }
    void MusicThreadMain(void*) override { }
};

// g_pChitin is a real CChitin (its ctor makes the critical sections and
// the CDimm request lists) with a synthetic key table: the entries are
// all empty except the two planted sound resrefs at their hash slots, so
// CResHelper::SetResRef takes the GetResObject -> Request path and finds
// a resource without reading a file (Request only queues). Every
// projectile is destroyed before this fixture's destructor (it releases
// anything still queued while g_pChitin still points here).
class AreaFixture {
public:
    AreaFixture()
    {
        m_pPreviousChitin = g_pChitin;
        m_pPreviousBaldur = g_pBaldurChitin;
        m_pPreviousMixer = CSound::m_pSoundMixer;
        m_previousWarpChitin = CWarp::pChitin;
        m_previousWarpDimm = CWarp::pDimm;
        m_previousWarpVideo = CWarp::pVideo;
        m_previousWarpMixer = CWarp::pSoundMixer;
        g_pChitin = &m_chitin;
        // CVidPalette::SetType(TYPE_RANGE), run by the projectile ctor,
        // asks CChitin::GetCurrentVideoMode() -- the active engine's
        // pVidMode -- for its transparent colour.
        m_pEngine = new CWarp();
        m_pEngine->pVidMode = &m_vidMode;
        m_chitin.pActiveEngine = m_pEngine;

        m_entries.resize(kKeyEntries);
        for (CDimmKeyTableEntry& entry : m_entries) {
            entry.resRef = "";
            entry.pRes = NULL;
            entry.nID = static_cast<RESID>(-1);
            entry.field_10 = 0;
            entry.nResType = 0xFFFF;
            entry.bUpdated = FALSE;
        }

        CDimmKeyTable& table = m_chitin.cDimm.m_cKeyTable;
        table.m_nEntries = kKeyEntries;
        table.m_pEntries = m_entries.data();

        for (const char* resRef : { "AAA00001", "BBB00002", "CCC00003" }) {
            unsigned int slot = table.Hash(CResRef(resRef), kResTypeWave);
            CDimmKeyTableEntry& entry = m_entries[slot];
            entry.resRef = CResRef(resRef);
            entry.nResType = kResTypeWave;
            entry.nID = 0;
        }

        // A zeroed mixer: GetMixerInitialized() is FALSE, so SetChannel
        // returns before storing anything and Play bails on m_nArea == 0.
        // The projectile ctor points CSound::m_pSoundMixer at the bare
        // chitin's uninitialised mixer; tests re-point it after
        // constructing.
        m_mixerStorage.assign(sizeof(CSoundMixer), 0);

        // A zeroed CBaldurChitin with a zeroed CInfGame behind
        // m_pObjectGame (the test_cluaconsole.cpp precedent): AIUpdate's
        // time-stop head reads g_pBaldurChitin->GetObjectGame() and gates
        // on game->m_nTimeStop != 0 (exe [game+0x4b40], 0x56fb18) before
        // comparing m_nTimeStopCaster (exe [game+0x4b44], 0x56fb25); a
        // zeroed game takes the no-time-stop path.
        m_baldurStorage.assign(sizeof(CBaldurChitin), 0);
        m_gameStorage.assign(sizeof(CInfGame), 0);
        g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(m_baldurStorage.data());
        g_pBaldurChitin->m_pObjectGame = reinterpret_cast<CInfGame*>(m_gameStorage.data());
    }

    ~AreaFixture()
    {
        CDimmKeyTable& table = m_chitin.cDimm.m_cKeyTable;
        for (CDimmKeyTableEntry& entry : m_entries) {
            if (entry.pRes != NULL) {
                m_chitin.cDimm.ReleaseResObject(entry.pRes);
            }
        }
        table.m_pEntries = NULL;
        table.m_nEntries = 0;
        m_chitin.pActiveEngine = NULL;
        delete m_pEngine;
        m_pEngine = NULL;
        g_pChitin = m_pPreviousChitin;
        g_pBaldurChitin = m_pPreviousBaldur;
        CSound::m_pSoundMixer = m_pPreviousMixer;
        CWarp::pChitin = m_previousWarpChitin;
        CWarp::pDimm = m_previousWarpDimm;
        CWarp::pVideo = m_previousWarpVideo;
        CWarp::pSoundMixer = m_previousWarpMixer;
    }

    AreaFixture(const AreaFixture&) = delete;
    AreaFixture& operator=(const AreaFixture&) = delete;

    // Silence every mixer touch made after this call (see the ctor note).
    void SilenceMixer()
    {
        CSound::m_pSoundMixer = reinterpret_cast<CSoundMixer*>(m_mixerStorage.data());
    }

private:
    CChitin* m_pPreviousChitin = NULL;
    CBaldurChitin* m_pPreviousBaldur = NULL;
    CSoundMixer* m_pPreviousMixer = NULL;
    CChitin* m_previousWarpChitin = NULL;
    CDimm* m_previousWarpDimm = NULL;
    CVideo* m_previousWarpVideo = NULL;
    CSoundMixer* m_previousWarpMixer = NULL;
    AreaChitin m_chitin;
    CVidMode m_vidMode;
    CWarp* m_pEngine = NULL;
    std::vector<CDimmKeyTableEntry> m_entries;
    std::vector<unsigned char> m_mixerStorage;
    std::vector<unsigned char> m_baldurStorage;
    std::vector<unsigned char> m_gameStorage;
};

} // namespace

// The looping sound comes from the THIRD explosion description; the first
// one drives the (non-looping) explosion sound, and the second one is the
// decoy -- the pre-fix port read it here (the exe's 0x56f6d7 block reads
// +0x554, m_explosion3.m_sound, not +0x51E, m_explosion2.m_sound).
TEST_CASE("area arrival (0x56F410): the looping sound is the third explosion's", "[areaprojectile]")
{
    AreaFixture fixture;

    CProjectileArea proj(30);
    fixture.SilenceMixer();
    proj.m_pos = CPoint(120, 240);
    // Never dereferenced: every explosion animation is empty, so neither
    // the points nor the explosion object is built, and the arrival
    // sound is unplanted.
    proj.m_pArea = reinterpret_cast<CGameArea*>(0x1234);
    proj.m_explosion1.m_sound = "AAA00001";
    proj.m_explosion2.m_sound = "BBB00002";
    proj.m_explosion3.m_sound = "CCC00003";
    REQUIRE(proj.m_callBackProjectile == CGameObjectArray::INVALID_INDEX);
    REQUIRE(proj.m_explosionSound.GetResRef() == "");
    REQUIRE(proj.m_loopingSound.GetResRef() == "");

    proj.OnArrival();

    CHECK(proj.m_bExploded == TRUE);
    CHECK(proj.field_1DE == FALSE);
    // Block 1: the first explosion's sound plays (non-looping) -- the
    // request path found the synthetic entry and queued it.
    CHECK(proj.m_explosionSound.GetResRef() == "AAA00001");
    CHECK(proj.m_explosionSound.pRes != NULL);
    CHECK(proj.m_explosionSound.bLoading == TRUE);
    // Block 2: the LOOPING sound is the third explosion's (the request
    // path again; no Play call follows it, the exe's tail has none).
    CHECK(proj.m_loopingSound.GetResRef() == "CCC00003");
    CHECK(proj.m_loopingSound.pRes != NULL);
    CHECK(proj.m_loopingSound.bLoading == TRUE);
    CHECK(proj.m_loopingSound.m_nLooping == 1);
}

// Block 2's gate: no third-explosion sound, no looping sound -- the
// first explosion's sound still plays.
TEST_CASE("area arrival (0x56F410): an empty third sound leaves the loop silent", "[areaprojectile]")
{
    AreaFixture fixture;

    CProjectileArea proj(30);
    fixture.SilenceMixer();
    proj.m_pos = CPoint(11, 22);
    proj.m_pArea = reinterpret_cast<CGameArea*>(0x5678);
    proj.m_explosion1.m_sound = "AAA00001";
    proj.m_explosion2.m_sound = "BBB00002";
    REQUIRE(proj.m_loopingSound.GetResRef() == "");

    proj.OnArrival();

    CHECK(proj.m_explosionSound.GetResRef() == "AAA00001");
    CHECK(proj.m_explosionSound.pRes != NULL);
    CHECK(proj.m_loopingSound.GetResRef() == "");
    CHECK(proj.m_loopingSound.pRes == NULL);
}

// The arrival sound (m_arrivalSoundRef) goes through the projectile's own
// m_sound with fire-and-forget, before any explosion work.
TEST_CASE("area arrival (0x56F410): the arrival sound is requested on m_sound", "[areaprojectile]")
{
    AreaFixture fixture;

    CProjectileArea proj(30);
    fixture.SilenceMixer();
    proj.m_pos = CPoint(1, 2);
    proj.m_pArea = reinterpret_cast<CGameArea*>(0x9ABC);
    proj.m_arrivalSoundRef = CResRef("CCC00003");
    proj.m_loopArrivalSound = TRUE;
    REQUIRE(proj.m_sound.GetResRef() == "");

    proj.OnArrival();

    CHECK(proj.m_bExploded == TRUE);
    CHECK(proj.m_sound.GetResRef() == "CCC00003");
    CHECK(proj.m_sound.pRes != NULL);
    CHECK(proj.m_sound.bLoading == TRUE);
    // SetFireForget(TRUE) was passed, but its mixer-initialized gate
    // (exe behavior too) returns before storing under the zeroed mixer.
    CHECK(proj.m_sound.m_bFireForget == FALSE);
    // No explosion sound was planted: both blocks skipped.
    CHECK(proj.m_explosionSound.GetResRef() == "");
    CHECK(proj.m_loopingSound.GetResRef() == "");
}

namespace {
// AIUpdate's trigger tail fetches its targets through the virtual
// GetTargets/ApplyToTargets pair; the real GetTargets walks m_pArea,
// which these tests plant as a raw pointer, so the tick tests substitute
// empty overrides.
class TickProjectile : public CProjectileArea {
public:
    explicit TickProjectile(WORD id)
        : CProjectileArea(id)
    {
    }

    std::list<LONG> GetTargets() override
    {
        return std::list<LONG>();
    }

    void ApplyToTargets(std::list<LONG>& targets) override
    {
        (void)targets;
    }
};
} // namespace

// The looping sound replays from the THIRD explosion description; the
// second one is the decoy -- the exe's tick gate (0x56fd5b) reads
// +0x558, m_explosion3.m_sound.m_nLen, not +0x51E,
// m_explosion2.m_sound.m_nLen (the same slip OnArrival's 0x56f6d7 block
// had, fixed there already).
TEST_CASE("area tick (0x56FAF0): the looping gate reads the third explosion's sound", "[areaprojectile]")
{
    AreaFixture fixture;

    TickProjectile proj(30);
    fixture.SilenceMixer();
    proj.m_pos = CPoint(120, 240);
    proj.m_pArea = reinterpret_cast<CGameArea*>(0x1234);
    proj.m_bExploded = TRUE;
    proj.m_nTriggerCountdown = 1;
    proj.m_nTriggerInterval = 1;
    proj.m_nDuration = 10;
    proj.m_explosion2.m_sound = "BBB00002";
    proj.m_explosion3.m_sound = "CCC00003";
    // OnArrival's channel state without the mixer machinery: Play(x,y,z)
    // proceeds only when m_bMixerInitialized is set (the exe guard at
    // 0x7A9DBC returns FALSE on a zeroed mixer), so set it, match the area
    // id with the mixer's active area, and give the mixer a negative
    // listener x so Play takes its early range-volume arm
    // (src/CSound.cpp:709) and the pan/range division never runs on the
    // zeroed mixer's m_nPanRange.
    proj.m_loopingSound.m_nArea = reinterpret_cast<DWORD_PTR>(proj.m_pArea);
    CSoundMixer* pMixer = static_cast<CSoundMixer*>(CSound::m_pSoundMixer);
    pMixer->m_bMixerInitialized = TRUE;
    pMixer->m_nActiveArea = reinterpret_cast<DWORD_PTR>(proj.m_pArea);
    pMixer->m_nXCoordinate = -1;
    proj.m_loopingSound.m_nXCoordinate = -77;

    proj.AIUpdate();

    // The gate passed on m_explosion3.m_sound: Play stored the tick's
    // position into the looping sound.
    CHECK(proj.m_loopingSound.m_nXCoordinate == 120);
    CHECK(proj.m_loopingSound.m_nYCoordinate == 240);
    CHECK(proj.m_loopingSound.m_nZCoordinate == 0);
    // The trigger reloaded from the interval; the duration still ticked.
    CHECK(proj.m_nTriggerCountdown == 1);
    CHECK(proj.m_nDuration == 9);
}

TEST_CASE("area tick (0x56FAF0): an empty third sound leaves the loop silent", "[areaprojectile]")
{
    AreaFixture fixture;

    TickProjectile proj(30);
    fixture.SilenceMixer();
    proj.m_pos = CPoint(120, 240);
    proj.m_pArea = reinterpret_cast<CGameArea*>(0x1234);
    proj.m_bExploded = TRUE;
    proj.m_nTriggerCountdown = 1;
    proj.m_nTriggerInterval = 1;
    proj.m_nDuration = 10;
    // Only the decoy second explosion carries a sound -- the pre-fix
    // port gated on it and played; the exe ignores it here.
    proj.m_explosion2.m_sound = "BBB00002";
    proj.m_explosion3.m_sound = "";
    proj.m_loopingSound.m_nArea = reinterpret_cast<DWORD_PTR>(proj.m_pArea);
    static_cast<CSoundMixer*>(CSound::m_pSoundMixer)->m_nActiveArea = reinterpret_cast<DWORD_PTR>(proj.m_pArea);
    proj.m_loopingSound.m_nXCoordinate = -77;

    proj.AIUpdate();

    // Play never ran: the coordinates are untouched.
    CHECK(proj.m_loopingSound.m_nXCoordinate == -77);
    CHECK(proj.m_loopingSound.m_nYCoordinate == 0);
    CHECK(proj.m_nTriggerCountdown == 1);
    CHECK(proj.m_nDuration == 9);
}

// The walls of moonlight and fire: each class allows one wall at a time and
// counts it; the destructor takes it off (0x5803E0, 0x581DD0). A wall that
// cannot be placed (0x580600, 0x581FF0) deletes itself and the counter is as
// before; the original leaks it.
template <class Wall>
static void CheckWallCounter(int& nWalls)
{
    AreaFixture fixture;

    nWalls = 2;
    delete new Wall();
    CHECK(nWalls == 1);
    delete new Wall();
    CHECK(nWalls == 0);
    delete new Wall();
    CHECK(nWalls == 0);

    // The second wall.
    nWalls = 1;
    (new Wall())->Fire(NULL, CGameObjectArray::INVALID_INDEX, CGameObjectArray::INVALID_INDEX, CPoint(700, 650), 0, 0);
    CHECK(nWalls == 1);

    // The first, whose caster is gone.
    nWalls = 0;
    (new Wall())->Fire(NULL, CGameObjectArray::INVALID_INDEX, CGameObjectArray::INVALID_INDEX, CPoint(700, 650), 0, 0);
    CHECK(nWalls == 0);
}

TEST_CASE("wall_counter: one wall at a time, taken off by its destructor", "[areaprojectile]")
{
    CheckWallCounter<CProjectileWallOfMoonlight>(CInfGame::dword_8E52EC);
    CheckWallCounter<CProjectileWallOfFire>(CInfGame::dword_8E52F0);
}

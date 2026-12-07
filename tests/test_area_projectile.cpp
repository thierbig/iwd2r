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

#include "CChitin.h"
#include "CDimmKeyTable.h"
#include "CProjectileArea.h"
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
            entry.nID = -1;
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
        CSound::m_pSoundMixer =
            reinterpret_cast<CSoundMixer*>(m_mixerStorage.data());
    }

private:
    CChitin* m_pPreviousChitin = NULL;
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

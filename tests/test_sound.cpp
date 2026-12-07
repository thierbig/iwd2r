// CSound::~CSound (0x7A8E20): the uninitialized-mixer arm.  The exe makes
// the mixer-static call unconditional on m_bMixerInitialized (read through
// CSound::m_pSoundMixer, [0x9060EC] = g_pChitin + 0x3C8, planted by every
// CSound constructor at 0x7A8BFE-0x7A8C0C) and then branches on the arms:
//
//   initialized & fire-forget  -> TransferBuffer (0x7A8E66)
//   initialized & !fire-forget -> RemoveFromLoopingList when looping
//                                 (inlined Lock 0x7A8EB7 / Find 0x7A8EC6 /
//                                 RemoveAt 0x7A8EDB / Unlock 0x7A8EE2),
//                                 then ExclusiveStop 0x7A8EEC always
//   NOT initialized            -> 0x7A8E74: looping == 0 jumps straight to
//                                 the sound-buffer release (je 0x7A8EF1,
//                                 NO mixer call); looping != 0 does the
//                                 same inlined looping-list walk
//                                 (0x7A8E79-0x7A8EAE) and still NO
//                                 ExclusiveStop.
//
// The reconstruction's !initialized arm used to call ExclusiveStop()
// unconditionally - a call-sequence divergence the 0x503E60 differential
// case surfaced (CMessage112::Run always runs the dtor with the mixer
// uninitialized and m_nLooping == 0).  These tests pin the exe shape:
// the !initialized arm removes the sound from the looping list only when
// m_nLooping is set, and never touches the waiting list.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CChitin.h"
#include "CResRef.h"
#include "CSound.h"
#include "CSoundMixer.h"

#include <climits>

extern CChitin* g_pChitin;

namespace {

class TestChitin : public CChitin {
public:
    void MessageThreadMain(void*) override { }
    void RSThreadMain(void*) override { }
    void MainAIThread(void*) override { }
    void MusicThreadMain(void*) override { }
};

class ChitinScope {
public:
    ChitinScope()
        : m_previous(g_pChitin)
    {
        g_pChitin = &m_chitin;
    }
    ~ChitinScope() { g_pChitin = m_previous; }

    ChitinScope(const ChitinScope&) = delete;
    ChitinScope& operator=(const ChitinScope&) = delete;

private:
    CChitin* m_previous;
    TestChitin m_chitin;
};

} // namespace

TEST_CASE("sound: dtor without an initialized mixer removes looping sounds "
          "from the looping list only",
          "[sound]")
{
    ChitinScope chitin;
    CSoundMixer& mixer = g_pChitin->cSoundMixer;

    // The chitin constructor leaves the mixer uninitialized.
    REQUIRE(mixer.GetMixerInitialized() == FALSE);

    CSound* sound = new CSound();
    CHECK(sound->m_pSoundMixer == &mixer);

    // A looping sound registered in both lists: the waiting list is ONLY
    // touched by the ExclusiveStop call the exe does not make here
    // (IsSoundWaiting -> RemoveWaiting), so surviving in it pins the
    // removed call.
    sound->m_nLooping = 1;
    sound->cResRef = CResRef("AMB1");
    mixer.m_lLooping.AddTail(sound);
    mixer.m_lWaiting.AddTail(sound);

    // CPtrList::Find compares stored pointers only, so the heap address
    // stays usable as a membership key across the delete.
    delete sound;
    CHECK(mixer.m_lLooping.Find(sound) == NULL);
    CHECK(mixer.m_lWaiting.Find(sound) != NULL);
}

TEST_CASE("sound: dtor without an initialized mixer leaves non-looping "
          "sounds untouched",
          "[sound]")
{
    ChitinScope chitin;
    CSoundMixer& mixer = g_pChitin->cSoundMixer;
    REQUIRE(mixer.GetMixerInitialized() == FALSE);

    CSound* sound = new CSound();
    sound->m_nLooping = 0;
    sound->cResRef = CResRef("AMB1");
    mixer.m_lWaiting.AddTail(sound);

    delete sound;   // exe 0x7A8E74-0x7A8E77: looping == 0 skips the whole arm

    // The waiting list must survive: no ExclusiveStop/RemoveWaiting call.
    CHECK(mixer.m_lWaiting.Find(sound) != NULL);
}

TEST_CASE("sound: default constructor plants the mixer static and the "
          "resource-swap defaults",
          "[sound]")
{
    ChitinScope chitin;
    CSoundMixer& mixer = g_pChitin->cSoundMixer;

    CSound sound;
    CHECK(sound.m_pSoundMixer == &mixer);
    CHECK(sound.m_nLooping == 0);
    CHECK(sound.m_bFireForget == FALSE);
    CHECK(sound.pSoundBuffer == NULL);
    CHECK(sound.m_nVolume == 100);
    CHECK(sound.m_nPriority == INT_MAX);
    CHECK(sound.m_nRange == 768);
    CHECK(sound.cResRef == CResRef(""));
}

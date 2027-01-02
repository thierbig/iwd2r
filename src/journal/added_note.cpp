#include "journal/added_note.h"

#include "CBaldurChitin.h"
#include "CInfGame.h"
#include "CScreenWorld.h"
#include "CVideo.h"
#include "journal/quest_pages.h"
#include "platform/cards.h"
#include "platform/classic_look.h"
#include "platform/journal_note.h"
#include "platform/player_options.h"
#include "platform/replay.h"

#include <chrono>
#include <cmath>
#include <mutex>
#include <string>

namespace iwd2 {
namespace journal {

    namespace {

        using Clock = std::chrono::steady_clock;

        std::mutex g_mutex;
        platform::journal_note::Queue g_notes;

        bool On()
        {
            return platform::player_options::On(platform::player_options::Option::JournalPopup) && !platform::replay::Active();
        }

        // A conversation or a scene has the screen otherwise, or a key's own
        // note or an achievement stands where ours would.
        bool HasRoom()
        {
            CGameSave* pSave = g_pBaldurChitin->GetObjectGame()->GetGameSave();
            return (pSave->m_mode & 0x1) != 0 && !pSave->m_cutScene && !platform::classic_look::Noting() && !platform::cards::On(platform::cards::Place::Achievement);
        }

    }

    void NoteAdded(STRREF strText)
    {
        if (!On()) {
            return;
        }
        STR_RES strRes;
        g_pBaldurChitin->GetTlkTable().Fetch(strText, strRes);
        const std::string line = platform::journal_note::FirstLine(static_cast<const char*>(strRes.szText));
        const std::lock_guard<std::mutex> lock(g_mutex);
        g_notes.Add(strText, line);
    }

    void ForgetNotes()
    {
        if (!On()) {
            return; // UpdateNote has emptied it
        }
        const std::lock_guard<std::mutex> lock(g_mutex);
        g_notes.Clear();
    }

    void UpdateNote(CScreenWorld& world)
    {
        // Only this thread comes here.
        static bool running = false;
        static Clock::time_point last;
        if (!On()) {
            if (running) {
                running = false;
                platform::journal_note::Taken();
                const std::lock_guard<std::mutex> lock(g_mutex);
                g_notes.Clear();
                platform::cards::Hide(platform::cards::Place::Journal);
            }
            return;
        }
        const Clock::time_point now = Clock::now();
        const double seconds = running ? std::chrono::duration<double>(now - last).count() : 0;
        last = now;
        running = true;

        const platform::journal_note::Press press = platform::journal_note::Taken();
        platform::cards::Card card;
        STRREF strEntry;
        {
            const std::lock_guard<std::mutex> lock(g_mutex);
            if (!g_notes.Step(seconds, HasRoom())) {
                platform::cards::Hide(platform::cards::Place::Journal);
                return;
            }
            strEntry = g_notes.Entry();
            if (press != platform::journal_note::Press::None) {
                g_notes.Clear();
            }
            platform::cards::Line title;
            title.text = g_notes.Count() > 1 ? std::to_string(g_notes.Count()) + " new journal entries" : std::string("New journal entry");
            title.color = platform::cards::kTitle;
            platform::cards::Line text;
            text.text = g_notes.Text();
            card.lines = { title, text };
            // At the top in the middle, and from over the edge on its way.
            const LONG nAbove = std::lround(80 * (1 - g_notes.Slid()));
            card.about = { 0, -nAbove, CVideo::SCREENWIDTH, nAbove + 64 };
            card.inside = true;
            card.widest = 340;
        }
        if (press == platform::journal_note::Press::None) {
            platform::cards::Show(platform::cards::Place::Journal, card);
            return;
        }
        platform::cards::Hide(platform::cards::Place::Journal);
        if (press == platform::journal_note::Press::Open) {
            OpenAt(strEntry);
            world.OnLeftPanelButtonClick(6);
        }
    }

} // namespace journal
} // namespace iwd2

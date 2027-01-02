#include "render/achievements.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenWorld.h"
#include "CVideo.h"
#include "platform/achievements.h"
#include "platform/cards.h"
#include "platform/classic_look.h"
#include "platform/player_options.h"
#include "platform/replay.h"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <utility>

extern CBaldurChitin* g_pBaldurChitin;

namespace render::achievements {

namespace list = platform::achievements;
namespace cards = platform::cards;
using Clock = std::chrono::steady_clock;

namespace {

    constexpr auto kBetweenLooks = std::chrono::seconds(1);
    constexpr auto kNoteStays = std::chrono::seconds(7);
    // A tick after a pause of the program is not time the note was seen.
    constexpr auto kLongestTick = std::chrono::milliseconds(100);

    bool g_cheated = false;
    bool g_forgotten = false; // the marks of the cheated game
    int g_chapter = 0; // that began, until it is looked at
    bool g_finished = false;
    Clock::time_point g_looked;
    list::Record g_record;

    std::vector<list::Id> g_waiting;
    list::Note g_note;
    Clock::duration g_left {};
    Clock::time_point g_shown;

    bool On()
    {
        return platform::player_options::On(platform::player_options::Option::Achievements) && !platform::replay::Active();
    }

    std::string Today()
    {
        const CTime now = CTime::GetCurrentTime();
        char text[16];
        std::snprintf(text, sizeof(text), "%04d-%02d-%02d", now.GetYear(), now.GetMonth(), now.GetDay());
        return text;
    }

    int OnlyClass(CGameSprite* pSprite)
    {
        int only = 0;
        for (int i = 1; i <= CAIOBJECT_CLASS_MAX; i++) {
            if (pSprite->GetClassLevel(i) > 0) {
                if (only != 0) {
                    return 0;
                }
                only = i;
            }
        }
        return only;
    }

    list::Hero Look(CGameSprite* pSprite)
    {
        list::Hero hero;
        hero.name = static_cast<LPCSTR>(pSprite->GetName());
        const char* pScriptName = reinterpret_cast<const char*>(pSprite->m_scriptName);
        hero.script.assign(pScriptName, strnlen(pScriptName, sizeof(pSprite->m_scriptName)));
        hero.kills = pSprite->m_cGameStats.m_nGameKillsNumber;
        hero.onlyClass = OnlyClass(pSprite);
        for (CItem* pItem : pSprite->m_equipment.m_items) {
            hero.deadCat |= pItem != NULL && pItem->cResRef == "00MISC02";
        }
        return hero;
    }

    int PlacesVisited(CVariableHash* pVariables)
    {
        int count = 0;
        for (LONG n = 0; n < pVariables->m_nTableEntries; n++) {
            CVariable& variable = pVariables->m_hashEntries[n];
            if (variable.m_intValue == 0 || (variable.m_name[0] != 'A' && variable.m_name[0] != 'a')) {
                continue;
            }
            CString sName = variable.GetName();
            sName.MakeUpper();
            count += sName.GetLength() == 14 && sName.Left(2) == "AR" && sName.Right(8) == "_VISITED";
        }
        return count;
    }

    list::World Look(CInfGame* pGame)
    {
        list::World world;
        world.variable = [pGame](const std::string& name) -> long {
            CVariable* pVariable = pGame->GetVariables()->FindKey(CString(name.c_str()));
            return pVariable != NULL ? pVariable->m_intValue : 0;
        };
        world.visited = PlacesVisited(pGame->GetVariables());
        world.clock = pGame->GetWorldTimer()->m_gameTime;
        world.heartOfFury = pGame->GetOptions()->m_nNightmareMode == 1;
        for (SHORT n = 0; n < pGame->GetNumCharacters(); n++) {
            const LONG id = pGame->GetCharacterId(n);
            CGameObject* pObject = NULL;
            if (id == CGameObjectArray::INVALID_INDEX
                || pGame->GetObjectArray()->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE) != CGameObjectArray::SUCCESS) {
                continue;
            }
            if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
                world.party.push_back(Look(static_cast<CGameSprite*>(pObject)));
            }
            pGame->GetObjectArray()->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
        }
        return world;
    }

    // The file as it is now, with what this run earned: another iwd2r may have
    // written it, or it can't be written at all.
    void ReadAgain()
    {
        const list::Record mine = std::move(g_record);
        g_record = list::Load();
        for (const list::Earned& one : mine.earned) {
            if (g_record.Find(one.id) == nullptr) {
                g_record.earned.push_back(one);
            }
        }
    }

    // What is new goes into the file and the next note.
    void Earn(const std::vector<list::Id>& ids)
    {
        const auto isNew = [](list::Id id) { return !g_record.Has(id); };
        if (std::none_of(ids.begin(), ids.end(), isNew)) {
            return;
        }
        ReadAgain();
        for (const list::Id id : ids) {
            if (isNew(id)) {
                g_record.Add(id, Today());
                g_waiting.push_back(id);
            }
        }
        list::Save(g_record);
    }

    void EarnFinished()
    {
        if (std::exchange(g_finished, false) && !g_cheated) {
            Earn({ list::Id::Finished });
        }
    }

    void Watch(CInfGame* pGame)
    {
        const Clock::time_point now = Clock::now();
        if ((g_chapter == 0 && now - g_looked < kBetweenLooks) || (g_cheated && g_forgotten)) {
            return;
        }
        if (g_looked == Clock::time_point()) {
            ReadAgain();
        }
        g_looked = now;
        const int nChapter = std::exchange(g_chapter, 0);
        const list::World world = Look(pGame);
        if (g_cheated) {
            ReadAgain();
            if (list::Forget(g_record, world)) {
                list::Save(g_record);
            }
            g_forgotten = true;
            return;
        }
        Earn(list::Standing(world));
        if (nChapter == 0 || world.variable("CHAPTER") != nChapter) {
            return;
        }
        Earn(list::AtChapter(world, nChapter, g_record));
        if (nChapter == 1) {
            ReadAgain();
            list::AddMark(g_record, list::Mark(world, nChapter));
            list::Save(g_record);
        }
    }

    void ShowNote(const RECT& rPlace)
    {
        const Clock::time_point now = Clock::now();
        if (g_left <= Clock::duration::zero()) {
            // The journal's note has the same place.
            if (g_waiting.empty() || cards::On(cards::Place::Journal)) {
                return;
            }
            g_note = list::NoteFor(g_waiting);
            g_waiting.clear();
            g_left = kNoteStays;
            g_shown = now;
        }
        // The note is not there in the original's look, so its time stands still.
        if (!platform::classic_look::Shown()) {
            g_left -= std::min<Clock::duration>(now - g_shown, kLongestTick);
        }
        g_shown = now;
        cards::Card card;
        card.about = rPlace;
        card.inside = true;
        if (!g_note.over.empty()) {
            card.lines.push_back({ g_note.over, "", cards::kFaint });
        }
        card.lines.push_back({ g_note.title, "", cards::kTitle });
        for (const std::string& line : g_note.lines) {
            card.lines.push_back({ line });
        }
        cards::Show(cards::Place::Achievement, card);
    }

    void DropNotes()
    {
        g_waiting.clear();
        g_left = {};
    }

}

void ChapterBegins(int nChapter) { g_chapter = nChapter; }

void GameFinished() { g_finished = true; }

void Cheated() { g_cheated = true; }

void CheatKey(int nKey)
{
    // Not those that only show something (A, S, X and the numbers).
    if (nKey != 0 && std::strchr("BCEGIJKQRYZ", nKey) != NULL) {
        Cheated();
    }
}

void Update(const CScreenWorld& world)
{
    if (!On()) {
        g_chapter = 0;
        g_finished = false;
        DropNotes();
        return;
    }
    CInfGame* const pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* const pArea = pGame->GetVisibleArea();
    if (!pGame->m_bGameLoaded || pArea == NULL) {
        return;
    }
    Watch(pGame);
    EarnFinished();
    if ((pGame->GetGameSave()->m_mode & 0x1) != 0 && !pGame->GetGameSave()->m_cutScene && !world.m_bPlayEndCredits) {
        // The screen and not the view: the camera's zoom changes the view's size.
        ShowNote({ 0, 0, CVideo::SCREENWIDTH, 64 });
    }
}

void UpdateStart()
{
    if (On()) {
        EarnFinished();
        ShowNote({ 0, 0, CVideo::SCREENWIDTH, CVideo::SCREENHEIGHT });
    }
}

}

#define NOMINMAX
#include "render/world_marks.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenWorld.h"
#include "platform/classic_look.h"
#include "platform/creature_outline.h"
#include "platform/health_bars.h"
#include "render/creature_outline.h"
#include "render/spell_area.h"

#include <algorithm>
#include <unordered_map>
#include <utility>

extern CBaldurChitin* g_pBaldurChitin;

namespace render::world_marks {

namespace health = platform::health_bars;
namespace marks = platform::world_marks;

namespace {

    thread_local bool t_drawing = false;

    // The main thread's.
    struct Kept {
        health::Height height;
        DWORD animation = 0;
        unsigned drawn = 0; // the picture it was last in
    };
    struct State {
        const CGameArea* area = nullptr;
        unsigned picture = 0;
        bool bars = false; // in this picture
        bool fights = false; // somebody was seen fighting in this area
        ULONG fought = 0; // and last when, in the game's time
        marks::Scene scene; // in the world's pixels
        std::unordered_map<LONG, Kept> kept;
    } g;

    // How long a fight goes on after the last blow: as the battle music, 150
    // ticks, which are 10 seconds.
    constexpr ULONG kFightTime = 150;

    // The music alone does not tell: many areas have none for a battle.
    bool Fights(const CGameSprite& sprite)
    {
        const SHORT action = sprite.m_curAction.m_actionID;
        if (action == CAIAction::ATTACK || action == CAIAction::ATTACKNOSOUND || action == CAIAction::ATTACKONEROUND
            || action == CAIAction::ATTACKREEVALUATE || action == CAIAction::GROUPATTACK) {
            return true;
        }
        return sprite.m_liveTypeAI.m_nEnemyAlly >= CAIObjectType::EA_EVILCUTOFF
            && (action == CAIAction::SPELL || action == CAIAction::SPELLPOINT);
    }

    void AddBar(CGameSprite& sprite, const POINT& pos, LONG posZ, const POINT& reference)
    {
        const CRect& ellipse = sprite.GetAnimation()->GetEllipseRect();
        const DWORD state = sprite.GetDerivedStats()->m_generalState;
        const int hitPoints = sprite.GetBaseStats()->m_hitPoints;
        const int most = sprite.GetDerivedStats()->m_nMaxHitPoints;
        if ((state & STATE_DEAD) != 0 || hitPoints <= 0 || most <= 0 || ellipse.right == 0) {
            return;
        }

        marks::Bar bar;
        const BYTE side = sprite.m_liveTypeAI.m_nEnemyAlly;
        if (g_pBaldurChitin->GetObjectGame()->GetCharacterPortraitNum(sprite.GetId()) != -1) {
            if (sprite.GetDerivedStats()->m_spellStates[SPLSTATE_SUPPRESS_HP_INFO]) {
                return;
            }
            bar.filled = health::Filled(hitPoints, most);
        } else {
            // As the tip at the pointer: nothing for the neutral, and for those
            // whose health the game keeps to itself.
            if ((sprite.GetBaseStats()->m_flags & 0x1000) != 0 || (side > CAIObjectType::EA_GOODCUTOFF && side < CAIObjectType::EA_EVILCUTOFF)) {
                return;
            }
            bar.pieces = health::kPieces;
            bar.filled = static_cast<double>(health::PiecesFilled(hitPoints, most)) / health::kPieces;
        }
        bar.colour = side <= CAIObjectType::EA_GOODCUTOFF ? 0x2FC43A : 0xE03028;

        Kept& kept = g.kept[sprite.GetId()];
        const DWORD animation = sprite.GetBaseStats()->m_animationType;
        if (kept.animation != animation || kept.drawn + 90 < g.picture) {
            kept = {};
            kept.animation = animation;
        }
        kept.drawn = g.picture;
        const bool calm = sprite.m_nSequence == CGameSprite::SEQ_WALK || sprite.m_nSequence == CGameSprite::SEQ_READY || sprite.m_nSequence == CGameSprite::SEQ_HEAD_TURN;
        bar.x = pos.x;
        bar.y = pos.y + posZ - kept.height.Next(reference.y, calm) - 3;
        bar.width = std::clamp<double>(ellipse.right * 1.8, 20, 64);
        g.scene.bars.push_back(bar);
    }

}

bool Wanted()
{
    return (health::On() || platform::creature_outline::Get() != platform::creature_outline::Mode::Off || spell_area::Aims()) && !platform::classic_look::Drawn();
}

bool Plays(const CInfGame& game)
{
    const CBaldurEngine* const pEngine = g_pBaldurChitin->GetActiveEngine();
    const CScreenWorld* const pWorld = g_pBaldurChitin->GetScreenWorld();
    return pEngine == pWorld && (game.m_gameSave.m_mode & 0x1) != 0 && !game.m_gameSave.m_cutScene
        && pWorld->m_scrollLockId == CGameObjectArray::INVALID_INDEX;
}

void Begin(CGameArea& area)
{
    t_drawing = true;
    g.scene = {};
    g.picture++;
    if (g.area != &area || g.kept.size() > 1000) {
        g.area = &area;
        g.kept.clear();
        g.fights = false;
    }
    const CInfGame* const pGame = g_pBaldurChitin->GetObjectGame();
    creature_outline::Begin();
    spell_area::AddArea(area, &g.scene);
    const ULONG now = pGame->m_worldTime.m_gameTime;
    if (now < g.fought || now - g.fought > kFightTime) {
        g.fights = false;
    }
    g.bars = health::On() && Plays(*pGame) && (g.fights || area.GetBattleSongCounter() > 0);
}

std::shared_ptr<const marks::Scene> End(int left, int top, int atX, int atY)
{
    t_drawing = false;
    creature_outline::End(&g.scene);
    if (g.scene.bars.empty() && g.scene.strokes.empty() && g.scene.halos.empty()) {
        return nullptr;
    }
    for (marks::Stroke& stroke : g.scene.strokes) {
        for (platform::smooth_line::Point& p : stroke.points) {
            p.x += atX - left;
            p.y += atY - top;
        }
    }
    for (marks::Bar& bar : g.scene.bars) {
        bar.x += atX - left;
        bar.y += atY - top;
    }
    return std::make_shared<marks::Scene>(std::exchange(g.scene, {}));
}

void Creature(CGameSprite& sprite, const POINT& pos, LONG posZ, const POINT& reference)
{
    if (!Wanted() || !t_drawing) {
        return;
    }
    CVisibilityMap& visibility = sprite.GetArea()->m_visibility;
    // As CGameSprite::Render asks.
    const CInfinity& infinity = *sprite.GetArea()->GetInfinity();
    const CPoint at(std::clamp<LONG>(sprite.GetPos().x, 0, infinity.nAreaX - 1), std::clamp<LONG>(sprite.GetPos().y, 0, infinity.nAreaY - 1));
    if (!visibility.IsTileVisible(visibility.PointToTile(at))) {
        return;
    }
    if (Fights(sprite)) {
        g.fights = true;
        g.fought = g_pBaldurChitin->GetObjectGame()->m_worldTime.m_gameTime;
    }
    if (g.bars) {
        AddBar(sprite, pos, posZ, reference);
    }
    spell_area::AddCreature(sprite, pos, &g.scene);
}

}

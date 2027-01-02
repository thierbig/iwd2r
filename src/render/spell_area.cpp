#define NOMINMAX
#include "render/spell_area.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CPathSearch.h"
#include "CProjectile.h"
#include "CProjectileArea.h"
#include "CProjectileBAM.h"
#include "CProjectileSingleTarget.h"
#include "CRuleTables.h"
#include "CScreenWorld.h"
#include "CSpell.h"
#include "IcewindMisc.h"
#include "Iwd2eeSeam.h"
#include "platform/replay.h"
#include "platform/spell_area.h"
#include "render/world_marks.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstring>
#include <memory>
#include <mutex>
#include <optional>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

extern CBaldurChitin* g_pBaldurChitin;

namespace render::spell_area {

namespace area = platform::spell_area;
namespace marks = platform::world_marks;
using platform::smooth_line::Point;

namespace {

    // What the aimed spell or item has in its file.
    struct Ability {
        WORD missile = 0;
        int range = 0;
        DWORD flags = 0; // a spell's
        bool carries = false; // its projectile brings something
        bool helpful = false; // and that does good
    };

    // What its projectile does.
    struct Reach {
        enum class Kind {
            None, // not known, or no area
            Burst, // around where it lands
            Cone,
            Bolt, // four of them for a cross
            Scorch, // between the caster and the target
            Wall, // at the target, across the way to it
        };
        Kind kind = Kind::None;
        int radius = 0;
        int speed = 0;
        bool flies = false; // from the caster to the target
        int halfAtStart = 0; // a cone's
        int width = 0;
        int length = 0; // a bolt's too
        bool cross = false;
        CAIObjectType type { CAIObjectType::ANYONE };
        BYTE terrain[16] = {};
        bool nonSprites = false;
        bool notCaster = false;
        bool notUndead = false;
    };

    // The aimed one, for which a Reach is kept.
    struct Aimed {
        LONG caster = CGameObjectArray::INVALID_INDEX;
        BYTE side = 0;
        SHORT kind = 0;
        SHORT item = 0;
        SHORT ability = 0;
        std::string res;
        BYTE nClass = 0;
        SHORT domain = 0;
        SHORT level = 0;

        bool operator!=(const Aimed& other) const
        {
            const auto all = [](const Aimed& a) { return std::tie(a.caster, a.side, a.kind, a.item, a.ability, a.res, a.nClass, a.domain, a.level); };
            return all(*this) != all(other);
        }
    };

    // What is drawn.
    struct Shown {
        const CGameArea* pArea = nullptr;
        std::vector<std::vector<Point>> edges;
        int ring = 0; // in their place, for what goes with the pointer
        POINT ringOff {}; // from the pointer to its centre
        std::vector<std::pair<LONG, area::Mark>> inside;
    };

    std::mutex g_lock;
    Shown g_shown; // under g_lock
    std::atomic<bool> g_aims { false };

    // The asynchronous thread's.
    Aimed g_aimed;
    Ability g_ability;
    std::optional<Reach> g_reach; // for when there is a game
#ifdef IWD2R_IWD2EE
    unsigned g_asked = 0;
#endif

    void Show(Shown shown)
    {
        const bool aims = !shown.edges.empty() || shown.ring != 0;
        const std::lock_guard<std::mutex> lock(g_lock);
        g_shown = std::move(shown);
        g_aims = aims;
    }

    // A share of an object for as long as this lives.
    class Shared {
    public:
        explicit Shared(LONG id)
            : m_id(id)
        {
            if (id == CGameObjectArray::INVALID_INDEX
                || Objects()->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &m_pObject, INFINITE) != CGameObjectArray::SUCCESS)
                m_pObject = nullptr;
        }
        ~Shared()
        {
            if (m_pObject != nullptr)
                Objects()->ReleaseShare(m_id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
        }
        Shared(const Shared&) = delete;
        Shared& operator=(const Shared&) = delete;

        CGameObject* Get() const { return m_pObject; }
        CGameSprite* Sprite() const
        {
            return m_pObject != nullptr && m_pObject->GetObjectType() == CGameObject::TYPE_SPRITE ? static_cast<CGameSprite*>(m_pObject) : nullptr;
        }

    private:
        static CGameObjectArray* Objects() { return g_pBaldurChitin->GetObjectGame()->GetObjectArray(); }

        LONG m_id;
        CGameObject* m_pObject = nullptr;
    };

    // As CGameSprite::UseItemPoint and SpellPoint choose it.
    bool ReadAbility(CGameSprite& caster, const Aimed& aimed, Ability* ability)
    {
        *ability = {};
        // Of those for who is hit (2); the others go past the projectile.
        std::vector<area::Effect> effects;
        const auto take = [&effects](const ITEM_EFFECT& effect) {
            if (effect.targetType == 2) {
                effects.push_back({ static_cast<int>(effect.effectID), static_cast<int>(effect.effectAmount) });
            }
        };
        if (aimed.kind == 2) {
            CItem* const pItem = aimed.item >= 0 && aimed.item < static_cast<SHORT>(std::size(caster.m_equipment.m_items)) ? caster.m_equipment.m_items[aimed.item] : nullptr;
            if (pItem == nullptr || !pItem->Demand()) {
                return false;
            }
            const ITEM_ABILITY* const pAbility = pItem->GetAbility(aimed.ability);
            if (pAbility != nullptr) {
                ability->missile = pAbility->missileType;
                ability->range = pAbility->range;
                for (int i = 0; i < pAbility->effectCount; i++) {
                    if (const ITEM_EFFECT* const pEffect = pItem->pRes->GetAbilityEffect(aimed.ability, i)) {
                        take(*pEffect);
                    }
                }
            }
            pItem->Release();
            ability->carries = !effects.empty();
            ability->helpful = area::Helps(effects);
            return pAbility != nullptr;
        }

        CSpell spell { CResRef(aimed.res.c_str()) };
        if (!spell.Demand()) {
            return false;
        }
        const DWORD special = g_pBaldurChitin->GetObjectGame()->GetRuleTables().GetSpecializationMask(aimed.nClass, static_cast<BYTE>(aimed.domain));
        const SHORT level = caster.GetCasterLevel(&spell, aimed.nClass, special);
        int n = 0;
        while (n < spell.GetAbilityCount() && level >= spell.GetAbility(n)->minCasterLevel) {
            n++;
        }
        n--;
        if (n >= 0) {
            const SPELL_ABILITY* const pAbility = spell.GetAbility(n);
            ability->missile = pAbility->missileType;
            ability->range = static_cast<SHORT>(pAbility->range);
            ability->flags = spell.GetItemFlags();
            for (int i = 0; i < pAbility->effectCount; i++) {
                // The file's, without the duration the game puts in.
                take(spell.pRes->m_pEffects[pAbility->startingEffect + i]);
            }
        }
        spell.Release();
        ability->carries = !effects.empty();
        // 0x400: a hostile spell.
        ability->helpful = (ability->flags & 0x400) == 0 && area::Helps(effects);
        return n >= 0;
    }

    Reach ReachOf(CProjectile& projectile)
    {
        using Kind = Reach::Kind;
        Reach reach;
        reach.speed = projectile.m_speed;
        std::memcpy(reach.terrain, projectile.m_terrainTable, sizeof(reach.terrain));

        if (const auto* const pArea = dynamic_cast<CProjectileArea*>(&projectile)) {
            // Around whoever it is on or whom it takes along, or one only.
            if (dynamic_cast<const CProjectileArea850384*>(pArea) != nullptr
                || dynamic_cast<const CProjectileArea8507C8*>(pArea) != nullptr
                || dynamic_cast<const CProjectilePortalAnimFlip*>(pArea) != nullptr
                || dynamic_cast<const CProjectileArea85072C*>(pArea) != nullptr
                || dynamic_cast<const CProjectileArea850A38*>(pArea) != nullptr
                || dynamic_cast<const CProjectileBigBoulder*>(pArea) != nullptr
                || dynamic_cast<const CProjectileArea850078*>(pArea) != nullptr
                || dynamic_cast<const CProjectileArea850114*>(pArea) != nullptr
                || dynamic_cast<const CProjectileArea8505F4*>(pArea) != nullptr) {
                return reach;
            }
            reach.kind = Kind::Burst;
            reach.radius = pArea->m_nRadius;
            reach.flies = pArea->m_bTravels != FALSE;
            reach.type.Set(pArea->m_targetType);
            reach.nonSprites = pArea->m_bCheckForNonSprites != FALSE;
            reach.notCaster = dynamic_cast<const CProjectileArea8504BC*>(pArea) != nullptr;
            reach.notUndead = dynamic_cast<const CProjectileHoldMonster*>(pArea) != nullptr;
        } else if (const auto* const pBurst = dynamic_cast<CProjectileExploding*>(&projectile)) {
            reach.kind = Kind::Burst;
            reach.radius = pBurst->m_strikeRange;
            reach.flies = true;
            reach.type.Set(pBurst->m_targetType);
            reach.nonSprites = pBurst->m_bCheckNonSprites != 0;
        } else if (const auto* const pCone = dynamic_cast<CProjectile850DDC*>(&projectile)) {
            reach.kind = Kind::Cone;
            reach.halfAtStart = pCone->m_nHalfWidth;
            reach.width = pCone->m_nWidth;
            reach.length = pCone->m_nLength;
            reach.notCaster = true;
        } else if (const auto* const pBolt = dynamic_cast<CProjectileLightningBolt*>(&projectile)) {
            reach.kind = Kind::Bolt;
            reach.radius = pBolt->m_targetMap.m_nRange;
            reach.length = pBolt->m_beamRange;
        } else if (dynamic_cast<CProjectile85133C*>(&projectile) != nullptr) {
            // What its Fire gives each of the four.
            reach.kind = Kind::Bolt;
            reach.cross = true;
            reach.radius = 50;
            reach.length = 300;
            reach.speed = 20;
        } else if (dynamic_cast<IcewindCProjectileScorcher*>(&projectile) != nullptr) {
            reach.kind = Kind::Scorch;
            reach.notCaster = true;
        } else if (auto* const pMoonlight = dynamic_cast<CProjectileWallOfMoonlight*>(&projectile)) {
            reach.kind = Kind::Wall;
            reach.radius = pMoonlight->m_targetMap.m_nRange;
            reach.width = pMoonlight->m_targetMap.field_36;
        } else if (auto* const pFire = dynamic_cast<CProjectileWallOfFire*>(&projectile)) {
            reach.kind = Kind::Wall;
            reach.radius = pFire->m_targetMap.m_nRange;
            reach.width = pFire->m_targetMap.field_36;
        }
        return reach;
    }

    // The projectile the ability would fire, asked and thrown away. Making one
    // has no effect on the game but for the count of walls.
    Reach Probe(CGameSprite& caster, [[maybe_unused]] const Aimed& aimed, const Ability& ability)
    {
        if (!area::CanProbe(ability.missile)) {
            return {};
        }
        const int moonlight = CInfGame::dword_8E52EC;
        const int fire = CInfGame::dword_8E52F0;
        Reach reach;
        {
#ifdef IWD2R_IWD2EE
            // IWD2EE's Lua changes the size of some, by the caster.
            std::unique_ptr<iwd2ee::ProjectileProbe> pProbe;
            if (iwd2ee::g_iwd2eeActive) {
                pProbe = std::make_unique<iwd2ee::ProjectileProbe>(&caster, aimed.kind == 2 ? "" : aimed.res.c_str(), aimed.nClass, static_cast<BYTE>(aimed.domain), static_cast<BYTE>(aimed.level));
            }
#endif
            const std::unique_ptr<CProjectile> pProjectile(CProjectile::DecodeProjectile(ability.missile, &caster, 0));
            if (pProjectile != nullptr) {
                reach = ReachOf(*pProjectile);
            }
        }
        CInfGame::dword_8E52EC = moonlight;
        CInfGame::dword_8E52F0 = fire;
        // The Scorcher has its effects from elsewhere.
        if (!ability.carries && reach.kind != Reach::Kind::Scorch) {
            reach.kind = Reach::Kind::None;
        }
        return reach;
    }

    using Found = CTypedPtrList<CPtrList, LONG*>;

    void FindAround(CGameArea& world, const Reach& reach, POINT centre, int radius, Found* found)
    {
        world.GetAllInRange(CPoint(centre), reach.type, static_cast<SHORT>(radius), reach.terrain, *found, TRUE, reach.nonSprites);
        world.GetAllInRangeBack(CPoint(centre), reach.type, static_cast<SHORT>(radius), reach.terrain, *found, TRUE, FALSE, reach.nonSprites);
    }

    std::vector<Point> FindInside(CGameArea& world, const std::array<POINT, 4>& corners, bool back, Found* found)
    {
        CPoint polygon[4];
        CRect bounds(corners[0].x, corners[0].y, corners[0].x, corners[0].y);
        std::vector<Point> edge;
        for (size_t i = 0; i < 4; i++) {
            const POINT& p = corners[i];
            polygon[i] = CPoint(p);
            bounds.left = std::min(bounds.left, p.x);
            bounds.top = std::min(bounds.top, p.y);
            bounds.right = std::max(bounds.right, p.x);
            bounds.bottom = std::max(bounds.bottom, p.y);
            edge.push_back({ static_cast<double>(p.x), static_cast<double>(p.y) });
        }
        world.GetAllInPoly(bounds, polygon, 4, CAIObjectType::ANYONE, world.m_visibleTerrainTable, *found, back);
        return edge;
    }

    // Who is marked of those the projectile finds.
    void Keep(CGameArea& world, const Reach& reach, const Ability& ability, LONG caster, const POINT* origin, const Found& found, Shown* shown)
    {
        // What only finds the good is no attack.
        const BYTE side = reach.type.m_nEnemyAlly;
        const bool harmful = !ability.helpful && (side == CAIObjectType::EA_ALL || side > CAIObjectType::EA_GOODCUTOFF);
        for (POSITION pos = found.GetHeadPosition(); pos != NULL;) {
            const LONG id = static_cast<LONG>(reinterpret_cast<INT_PTR>(found.GetNext(pos)));
            if ((reach.notCaster && id == caster)
                || std::any_of(shown->inside.begin(), shown->inside.end(), [id](const auto& entry) { return entry.first == id; })) {
                continue;
            }
            const Shared share(id);
            CGameSprite* const pSprite = share.Sprite();
            if (pSprite == nullptr || IcewindMisc::IsDead(pSprite)
                || (reach.notUndead && IcewindMisc::IsUndead(pSprite))
                || (origin != nullptr && !world.CheckLOS(CPoint(*origin), pSprite->GetPos(), reach.terrain, FALSE))) {
                continue;
            }
            const bool friendly = pSprite->GetAIType().m_nEnemyAlly <= CAIObjectType::EA_GOODCUTOFF;
            shown->inside.emplace_back(id, area::MarkOf(friendly, harmful));
        }
    }

    Shown Look(CGameArea& world, CGameSprite& caster, const Aimed& aimed, const Ability& ability, const Reach& reach, const POINT& target, bool atPointer)
    {
        using Kind = Reach::Kind;
        Shown shown;
        shown.pArea = &world;

        // Whether the caster stays where he is: as SpellPoint and UseItemPoint
        // ask it.
        const CPoint pos = caster.GetPos();
        const LONG dx = pos.x / CPathSearch::GRID_SQUARE_SIZEX - target.x / CPathSearch::GRID_SQUARE_SIZEX;
        const LONG dy = pos.y / CPathSearch::GRID_SQUARE_SIZEY - target.y / CPathSearch::GRID_SQUARE_SIZEY;
        const int range = aimed.kind == 2 ? ability.range + 1 + ((caster.GetAnimation()->GetPersonalSpace() - 1) >> 1) : ability.range + 2;
        const bool stays = ((aimed.kind != 2 && ability.range == -1) || dx * dx + dy * dy <= range * range)
            && ((ability.flags & 0x800) != 0 || world.CheckLOS(pos, CPoint(target), caster.GetVisibleTerrainTable(), FALSE));
        const CRect& ellipse = caster.GetAnimation()->GetEllipseRect();
        POINT start = area::Launch(pos, caster.GetDirection(CPoint(target)), ellipse.right, ellipse.bottom);

        Found found;
        if (reach.kind == Kind::Burst) {
            // One that flies stops a bit before the point. From where is only
            // known when he doesn't walk first.
            const POINT centre = reach.flies && stays ? area::Landing(start, target, reach.speed) : target;
            FindAround(world, reach, centre, reach.radius, &found);
            Keep(world, reach, ability, caster.GetId(), nullptr, found, &shown);
            if (atPointer) {
                shown.ring = reach.radius;
                shown.ringOff = { centre.x - target.x, centre.y - target.y };
            } else {
                shown.edges.push_back(area::Ring({ static_cast<double>(centre.x), static_cast<double>(centre.y) }, reach.radius));
            }
            return shown;
        }
        if (reach.kind == Kind::Wall) {
            IcewindCProjectileWallTargetMap wall;
            wall.m_nRange = static_cast<WORD>(reach.radius);
            wall.field_34 = 0;
            wall.field_36 = reach.width;
            if (!stays || pos == CPoint(target)) {
                return shown;
            }
            wall.SetCorners(pos, CPoint(target));
            std::array<POINT, 4> corners;
            for (size_t i = 0; i < 4; i++) {
                corners[i] = { target.x + wall.m_corners[i].x, target.y + wall.m_corners[i].y };
            }
            shown.edges.push_back(FindInside(world, corners, false, &found));
            Keep(world, reach, ability, caster.GetId(), nullptr, found, &shown);
            return shown;
        }
        // The rest begins at the caster, who has to be where he will stand.
        if (!stays || pos == CPoint(target)) {
            return shown;
        }

        if (reach.kind == Kind::Cone) {
            const std::array<POINT, 4> corners = area::Cone(start, target, reach.halfAtStart, reach.width, reach.length);
            shown.edges.push_back(FindInside(world, corners, true, &found));
            Keep(world, reach, ability, caster.GetId(), &start, found, &shown);
        } else if (reach.kind == Kind::Scorch) {
            const CPoint& side = IcewindCProjectileScorcher::m_offsets[caster.GetDirection(CPoint(target))];
            const std::array<POINT, 4> corners { POINT { start.x + side.x, start.y + side.y }, POINT { start.x - side.x, start.y - side.y },
                POINT { target.x - side.x, target.y - side.y }, POINT { target.x + side.x, target.y + side.y } };
            shown.edges.push_back(FindInside(world, corners, true, &found));
            Keep(world, reach, ability, caster.GetId(), &start, found, &shown);
        } else if (reach.kind == Kind::Bolt) {
            const int away = static_cast<int>(std::sqrt(static_cast<double>((target.x - pos.x) * (target.x - pos.x) + (target.y - pos.y) * (target.y - pos.y))));
            const LONG wx = target.x - pos.x;
            const LONG wy = target.y - pos.y;
            const CPoint ways[4] = { CPoint(target), IcewindMisc::sub_5847B0(pos, -wy, wx, away), IcewindMisc::sub_5847B0(pos, wy, -wx, away), IcewindMisc::sub_5847B0(pos, -wx, -wy, away) };
            for (int i = 0; i < (reach.cross ? 4 : 1); i++) {
                // One aimed at a creature ends there.
                const CPoint end = atPointer || reach.cross ? IcewindMisc::sub_5847B0(pos, ways[i].x - pos.x, ways[i].y - pos.y, reach.length) : ways[i];
                const LONG gx = end.x / CPathSearch::GRID_SQUARE_SIZEX - start.x / CPathSearch::GRID_SQUARE_SIZEX;
                const LONG gy = end.y / CPathSearch::GRID_SQUARE_SIZEY - start.y / CPathSearch::GRID_SQUARE_SIZEY;
                const POINT from = gx * gx + gy * gy <= 2 ? POINT(pos) : start;
                const std::vector<POINT> places = area::Bolt(from, end, reach.speed, [&](POINT p, bool entered) {
                    SHORT index;
                    return p.x >= 0 && p.y >= 0 && p.x < world.m_cInfinity.nAreaX && p.y < world.m_cInfinity.nAreaY
                        && (!entered || world.m_search.GetLOSCost(CPoint(p.x / CPathSearch::GRID_SQUARE_SIZEX, p.y / CPathSearch::GRID_SQUARE_SIZEY), reach.terrain, index, FALSE) != CPathSearch::COST_IMPASSABLE);
                });
                for (const POINT& place : places) {
                    FindAround(world, reach, place, reach.radius, &found);
                }
                shown.edges.push_back(area::Chain(places, reach.radius));
            }
            Keep(world, reach, ability, caster.GetId(), nullptr, found, &shown);
        }
        return shown;
    }

    // Whether the player aims a spell or an item, at the ground or at someone,
    // and with what.
    bool Find(CInfGame& game, CGameSprite& caster, Aimed* aimed)
    {
        const CAbilityId& ability = caster.m_currentUseButton.m_abilityId;
        const BYTE icon = game.GetIconIndex();
        // The forced ones (4, 5) are never a player's.
        if ((icon != 20 && icon != 255) || ability.m_itemType < 1 || ability.m_itemType > 3) {
            return false;
        }
        aimed->caster = caster.GetId();
        aimed->side = caster.GetAIType().m_nEnemyAlly;
        aimed->kind = ability.m_itemType;
        aimed->item = ability.m_itemNum;
        aimed->ability = ability.m_abilityNum;
        CString res;
        ability.m_res.CopyToString(res);
        aimed->res = static_cast<const char*>(res);
        aimed->nClass = ability.m_nClass;
        aimed->domain = ability.field_1E;
        aimed->level = ability.field_1D;
        return true;
    }

    Shown Aim()
    {
        CInfGame& game = *g_pBaldurChitin->GetObjectGame();
        const SHORT state = game.GetState();
        CGameArea* const pArea = game.GetVisibleArea();
        if ((state != 1 && state != 2) || pArea == nullptr || !pArea->m_bAreaLoaded || !world_marks::Plays(game)
            || game.m_group.m_memberList.IsEmpty()) {
            return {};
        }

        const CInfinity& view = pArea->m_cInfinity;
        const CPoint pointer = pArea->m_ptMousePos;
        if (!view.GetScreenView().PtInRect(pointer) || view.IsOnPanels(pointer)) {
            return {};
        }

        const Shared share(static_cast<LONG>(reinterpret_cast<INT_PTR>(game.m_group.m_memberList.GetHead())));
        CGameSprite* const pCaster = share.Sprite();
        Aimed aimed;
        if (pCaster == nullptr || pCaster->GetArea() != pArea || !Find(game, *pCaster, &aimed)) {
            return {};
        }
        bool again = aimed != g_aimed;
#ifdef IWD2R_IWD2EE
        // What the caster is under may change meanwhile.
        again = again || (iwd2ee::g_iwd2eeActive && ++g_asked % 30 == 0);
#endif
        if (again) {
            g_aimed = aimed;
            g_reach.reset();
            if (ReadAbility(*pCaster, aimed, &g_ability)) {
                g_reach = Probe(*pCaster, aimed, g_ability);
            }
        }
        if (!g_reach || g_reach->kind == Reach::Kind::None) {
            return {};
        }

        if (state == 2) {
            // Nobody there: how far it will reach, at the pointer.
            const Shared picked(pArea->m_iPicked);
            if (CGameSprite* const pTarget = picked.Sprite()) {
                return Look(*pArea, *pCaster, aimed, g_ability, *g_reach, pTarget->GetPos(), false);
            }
            Shown shown;
            shown.pArea = pArea;
            shown.ring = g_reach->kind == Reach::Kind::Burst ? g_reach->radius : 0;
            return shown;
        }

        // Where a click does nothing there is nothing to show
        // (CGameArea::OnActionButtonUp, OnActionButtonClickGround).
        const CPoint target = pArea->m_cInfinity.GetWorldCoordinates(pointer);
        SHORT index;
        if (target.x < 0 || target.y < 0 || target.x >= view.nAreaX || target.y >= view.nAreaY
            || !pArea->m_visibility.IsTileExplored(pArea->m_visibility.PointToTile(target))
            || pArea->m_search.GetLOSCost(CPoint(target.x / CPathSearch::GRID_SQUARE_SIZEX, target.y / CPathSearch::GRID_SQUARE_SIZEY), pArea->m_terrainTable, index, FALSE) == CPathSearch::COST_IMPASSABLE) {
            return {};
        }
        return Look(*pArea, *pCaster, aimed, g_ability, *g_reach, target, true);
    }

    constexpr uint32_t kCalm = 0xFFF0C8;
    constexpr uint32_t kWarning = 0xFF8418;

}

void Update(CScreenWorld&)
{
    if (area::On() && !platform::replay::Active()) {
        Show(Aim());
    } else if (g_aims) {
        Show({});
    }
    if (!g_aims && g_pBaldurChitin->GetObjectGame()->GetState() == 0) {
        g_aimed = {};
    }
}

bool Aims() { return g_aims; }

void AddArea(CGameArea& world, marks::Scene* scene)
{
    const std::lock_guard<std::mutex> lock(g_lock);
    if (g_shown.pArea != &world) {
        return;
    }
    std::vector<std::vector<Point>> edges = g_shown.edges;
    if (g_shown.ring != 0) {
        const CPoint at = world.m_cInfinity.GetWorldCoordinates(world.m_ptMousePos);
        edges.push_back(area::Ring({ static_cast<double>(at.x + g_shown.ringOff.x), static_cast<double>(at.y + g_shown.ringOff.y) }, g_shown.ring));
    }
    for (std::vector<Point>& edge : edges) {
        marks::Stroke stroke;
        stroke.points = std::move(edge);
        stroke.thickness = 1.25;
        stroke.colour = kCalm;
        stroke.alpha = 210;
        stroke.inside = 26;
        scene->strokes.push_back(std::move(stroke));
    }
}

void AddCreature(CGameSprite& sprite, const POINT& pos, marks::Scene* scene)
{
    const LONG id = sprite.GetId();
    area::Mark mark;
    {
        const std::lock_guard<std::mutex> lock(g_lock);
        const auto entry = std::find_if(g_shown.inside.begin(), g_shown.inside.end(), [id](const auto& e) { return e.first == id; });
        if (g_shown.pArea != sprite.GetArea() || entry == g_shown.inside.end()) {
            return;
        }
        mark = entry->second;
    }
    const CRect& ellipse = sprite.GetAnimation()->GetEllipseRect();
    marks::Stroke stroke;
    stroke.points = area::Ring({ static_cast<double>(pos.x), static_cast<double>(pos.y) }, std::max<double>(ellipse.right, 10) + 3);
    stroke.thickness = 2;
    stroke.colour = mark == area::Mark::Warning ? kWarning : kCalm;
    stroke.inside = 90;
    scene->strokes.push_back(std::move(stroke));
}

}

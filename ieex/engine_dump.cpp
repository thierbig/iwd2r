// The creatures', objects' and projectiles' state for tools/iwd2ee_rules.py: read from the engine's
// objects by this build's own member tables (ieex/layout.h), without the Lua
// or its address space.
#include <bitset>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <set>
#include <sstream>
#include <string>
#include <typeinfo>
#include <vector>

#include "ieex/engine_host.h"
#include "ieex/layout.h"

#include "CBaldurChitin.h"
#include "CGameAnimation.h"
#include "CGameAnimationType.h"
#include "CGameArea.h"
#include "CGameEffect.h"
#include "CGameEffectList.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CProjectile.h"

namespace iwd2ee {

namespace {

    using iwd2r::ieex::ClassInfo;
    using iwd2r::ieex::Kind;
    using iwd2r::ieex::MemberInfo;
    using iwd2r::ieex::TypeDesc;

    std::string Quoted(const char* s, std::size_t n)
    {
        std::string out = "\"";
        for (std::size_t i = 0; i < n && s[i] != '\0'; i++) {
            const auto c = static_cast<unsigned char>(s[i]);
            if (c < 0x20 || c >= 0x7F || c == '"' || c == '\\') {
                char hex[8];
                std::snprintf(hex, sizeof(hex), "\\u%04x", static_cast<unsigned>(c));
                out += hex;
            } else {
                out += static_cast<char>(c);
            }
        }
        return out + "\"";
    }

    std::string Number(const std::uint8_t* p, const TypeDesc* t)
    {
        std::uint64_t v = 0;
        std::memcpy(&v, p, t->host_size > 8 ? 8 : t->host_size);
        if (t->is_signed && t->host_size < 8 && ((v >> (8 * t->host_size - 1)) & 1) != 0) {
            v |= ~std::uint64_t { 0 } << (8 * t->host_size);
        }
        return t->is_signed ? std::to_string(static_cast<std::int64_t>(v)) : std::to_string(v);
    }

    void Members(std::ostream& out, const std::string& path, const ClassInfo* c, const std::uint8_t* p);

    void Value(std::ostream& out, const std::string& path, const TypeDesc* t, const std::uint8_t* p)
    {
        if (t->kind == Kind::Scalar) {
            // A zero is left out: most of the 9,000 fields are zero.
            if (const std::string sValue = Number(p, t); sValue != "0") {
                out << ",\n\"" << path << "\":" << sValue;
            }
        } else if (t->kind == Kind::Array && t->elem != nullptr) {
            for (std::uint32_t i = 0; i < t->count; i++) {
                Value(out, path + "[" + std::to_string(i) + "]", t->elem, p + i * t->elem->host_size);
            }
        } else if (t->kind == Kind::Class) {
            const ClassInfo* c = iwd2r::ieex::find_class(t->key);
            if (t->key == &iwd2r::ieex::TypeKey<CResRef>::id) {
                out << ",\n\"" << path << "\":" << Quoted(reinterpret_cast<const char*>(p), RESREF_SIZE);
            } else if (t->key == &iwd2r::ieex::TypeKey<std::bitset<256>>::id) {
                const auto* bits = reinterpret_cast<const std::bitset<256>*>(p);
                for (std::size_t i = 0; i < bits->size(); i++) {
                    if (bits->test(i)) {
                        out << ",\n\"" << path << "[" << i << "]\":1";
                    }
                }
            } else if (t->key == &iwd2r::ieex::TypeKey<CPoint>::id) {
                const auto* pPoint = reinterpret_cast<const CPoint*>(p);
                out << ",\n\"" << path << ".x\":" << pPoint->x << ",\n\"" << path << ".y\":" << pPoint->y;
            } else if (c != nullptr) {
                Members(out, path + ".", c, p);
            }
        }
    }

    void Members(std::ostream& out, const std::string& path, const ClassInfo* c, const std::uint8_t* p)
    {
        for (std::uint32_t i = 0; i < c->member_count; i++) {
            const MemberInfo& m = c->members[i];
            // The inherited members' tables repeat Base:: in front.
            const char* leaf = std::strrchr(m.name, ':');
            Value(out, path + (leaf == nullptr ? m.name : leaf + 1), m.type, p + m.host_off);
        }
    }

    void Effects(std::ostream& out, const char* name, CGameEffectList& list)
    {
        const ClassInfo* c = iwd2r::ieex::find_class(&iwd2r::ieex::TypeKey<CGameEffect>::id);
        out << ",\n\"" << name << "\":[";
        bool first = true;
        POSITION pos = list.GetHeadPosition();
        while (pos != NULL && c != nullptr) {
            CGameEffect* pEffect = list.GetNext(pos);
            out << (first ? "{" : ",\n{") << "\"class\":\"effect\"";
            Members(out, "", c, reinterpret_cast<const std::uint8_t*>(pEffect));
            out << "}";
            first = false;
        }
        out << "]";
    }

    void Creature(std::ostream& out, CGameSprite* pSprite, SHORT nPortrait)
    {
        const ClassInfo* c = iwd2r::ieex::find_class(&iwd2r::ieex::TypeKey<CGameSprite>::id);
        out << "{\"portrait\":" << nPortrait;
        if (c != nullptr) {
            Members(out, "", c, reinterpret_cast<const std::uint8_t*>(pSprite));
        }
        const ClassInfo* a = iwd2r::ieex::find_class(&iwd2r::ieex::TypeKey<CGameAnimationType>::id);
        if (a != nullptr && pSprite->m_animation.m_animation != nullptr) {
            Members(out, "animation.", a, reinterpret_cast<const std::uint8_t*>(pSprite->m_animation.m_animation));
        }
        for (int i = 0; i < 51; i++) {
            const CItem* pItem = pSprite->m_equipment.m_items[i];
            if (pItem != nullptr) {
                out << ",\n\"item[" << i << "]\":" << Quoted(reinterpret_cast<const char*>(pItem->cResRef.GetResRef()), RESREF_SIZE);
                out << ",\n\"item[" << i << "].m_flags\":" << pItem->m_flags;
                out << ",\n\"item[" << i << "].m_useCount1\":" << pItem->m_useCount1;
            }
        }
        Effects(out, "timed", pSprite->m_timedEffectList);
        Effects(out, "equipped", pSprite->m_equipedEffectList);
        out << "}";
    }

    // A container, a door, a trap or a projectile, as its own class.
    void Object(std::ostream& out, const CGameObject* pObject)
    {
        const ClassInfo* c = iwd2r::ieex::find_class_type(typeid(*pObject));
        out << "{\"class\":\"" << (c != nullptr ? c->name : "?") << "\"";
        if (c != nullptr) {
            Members(out, "", c, static_cast<const std::uint8_t*>(dynamic_cast<const void*>(pObject)));
        }
    }

    // The projectiles made so far, oldest first: each with the exe's return
    // address of its maker, the type asked for, and the effects it got.
    // Projectiles are made on the game thread only.
    struct Shot {
        const CProjectile* pProjectile;
        std::string sText;
        std::string sEffects;
    };
    std::vector<Shot> g_shots;

    bool Dumping()
    {
        static const bool bOn = std::getenv("IWD2R_IWD2EE_DUMP") != nullptr;
        return bOn;
    }

} // namespace

void NoteProjectile(const CProjectile* pProjectile, DWORD nReturn, WORD nAsked)
{
    if (Dumping()) {
        std::ostringstream out;
        Object(out, pProjectile);
        out << ",\n\"return\":" << nReturn << ",\n\"asked\":" << nAsked;
        g_shots.push_back({ pProjectile, out.str(), "" });
    }
}

void NoteProjectileEffect(const CProjectile* pProjectile, const CGameEffect* pEffect)
{
    const ClassInfo* c = iwd2r::ieex::find_class(&iwd2r::ieex::TypeKey<CGameEffect>::id);
    for (std::size_t n = g_shots.size(); Dumping() && c != nullptr && n-- > 0;) {
        if (g_shots[n].pProjectile == pProjectile) {
            std::ostringstream out;
            out << (g_shots[n].sEffects.empty() ? "{" : ",\n{") << "\"class\":\"effect\"";
            Members(out, "", c, reinterpret_cast<const std::uint8_t*>(pEffect));
            g_shots[n].sEffects += out.str() + "}";
            break;
        }
    }
}

void DumpCreatures(const std::string& path)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame == nullptr || pGame->GetVisibleArea() == nullptr) {
        return;
    }
    std::ofstream out(path);
    out << "{\"time\":" << pGame->GetWorldTimer()->m_gameTime << ",\n\"creatures\":[";
    std::vector<LONG> ids;
    for (SHORT n = 0; n < pGame->GetNumCharacters(); n++) {
        ids.push_back(pGame->GetCharacterId(n));
    }
    for (CPtrList* pList : { &pGame->GetVisibleArea()->m_lVertSort, &pGame->GetVisibleArea()->m_lVertSortBack,
             &pGame->GetVisibleArea()->m_lVertSortFlight }) {
        POSITION pos = pList->GetHeadPosition();
        while (pos != NULL) {
            ids.push_back(static_cast<LONG>(reinterpret_cast<std::intptr_t>(pList->GetNext(pos))));
        }
    }
    std::set<LONG> seen;
    std::ostringstream objects;
    bool first = true;
    for (LONG id : ids) {
        CGameObject* pObject = nullptr;
        if (!seen.insert(id).second
            || pGame->GetObjectArray()->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE)
                != CGameObjectArray::SUCCESS) {
            continue;
        }
        if (auto* pSprite = dynamic_cast<CGameSprite*>(pObject)) {
            out << (first ? "\n" : ",\n");
            Creature(out, pSprite, pGame->GetCharacterPortraitNum(id));
            first = false;
        } else {
            objects << (objects.tellp() == 0 ? "\n" : ",\n");
            Object(objects, pObject);
            objects << "}";
        }
        pGame->GetObjectArray()->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    }
    out << "\n],\n\"objects\":[" << objects.str() << "\n],\n\"projectiles\":[";
    for (std::size_t n = 0; n < g_shots.size(); n++) {
        out << (n == 0 ? "\n" : ",\n") << g_shots[n].sText << ",\n\"effects\":[" << g_shots[n].sEffects << "]}";
    }
    out << "\n],\n\"globals\":{";
    CVariable* pVariables = nullptr;
    WORD nVariables = 0;
    pGame->GetVariables()->Marshal(&pVariables, &nVariables);
    for (WORD n = 0; n < nVariables; n++) {
        const CString sName = pVariables[n].GetName();
        out << (n == 0 ? "\n" : ",\n") << Quoted(sName, sName.GetLength()) << ":" << pVariables[n].GetIntValue();
    }
    delete[] pVariables;
    out << "}}\n";
}

} // namespace iwd2ee

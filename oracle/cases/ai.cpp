// Script AI helpers (CGameAIBase::GetGlobalVariable, CAIObjectType::Decode),
// the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Both functions reach the game through g_pBaldurChitin (0x8CF6DC)
// -> m_pObjectGame (0x1C54). The original's chitin and game are zeroed blocks
// from its operator new with only the members the functions read filled in:
// the GLOBAL variables (0x47FC, built in place by CVariableHash's constructor
// 0x54FB40 and filled by its own AddKey), the named creatures (0x4808,
// CNamedCreatureVariableHash's constructor 0x550A20 and AddKey), the area
// table (0x37E2, zeroed areas holding only their resref at 0x1F0 and their
// variables at 0xACE), the party (0x3816) and the object array (0x372C:
// m_pArray 0x20, m_nArraySize 0x24, m_nMaxArrayIndex 0x28, m_nNextObjectId
// 0x2A; its critical section is never taken on the AI thread). The objects
// Decode walks are original CGameAIBases from their constructor (0x44C4B0)
// with only their id, position and script object fields set. Ours gets the
// same: zeroed storage for the chitin and the game, our hashes and
// CGameAIBases from their constructors, and our g_pBaldurChitin, put back to
// null when the case ends. Original objects are never freed; ours are leaked
// too (their destructors reach the object array).
//
// Calling conventions (objdump of the vanilla exe): __thiscall, called here
// through __fastcall pointers whose edx argument is unused; GetGlobalVariable
// is a static __cdecl.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CAIObjectType.h"
#include "CBaldurChitin.h"
#include "CGameAIBase.h"
#include "CGameArea.h"
#include "CGameDoor.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CSearchBitmap.h"
#include "CVariableHash.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <new>
#include <random>
#include <string>
#include <vector>

namespace {

// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// CString::CString(const char*) (0x7FCC88): `ret 4`.
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;

// CGameAIBase::GetGlobalVariable(const CString& sScope, const CString& sName,
// int) (0x4686C0): static __cdecl, plain ret at 0x468893; the CVariable* in
// eax.
using GetGlobalVariableFn = uint8_t*(__cdecl*)(const void* scope, const void* name, int a3);
constexpr uintptr_t kGetGlobalVariable = 0x4686C0;

// CVariableHash::CVariableHash(LONG nSize) (0x54FB40), `ret 4` at 0x54FC08;
// CNamedCreatureVariableHash::CNamedCreatureVariableHash(LONG nSize)
// (0x550A20), `ret 4` at 0x550A8C. AddKey(CVariable&) is their first
// virtual, `ret 4`.
using HashCtorFn = void(__fastcall*)(void* self, void* edx, int32_t nSize);
constexpr uintptr_t kVariableHashCtor = 0x54FB40;
constexpr uintptr_t kNamedHashCtor = 0x550A20;
using AddKeyFn = int32_t(__fastcall*)(void* self, void* edx, void* var);

// CAIObjectType::CAIObjectType(BYTE x8, int nInstance, BYTE nAvClass,
// int nClassMask) (0x40AE80), `ret 0x2C` at 0x40AFB1; Decode(CGameAIBase*)
// (0x40B880), `ret 4` at 0x40BAB2.
using TypeCtorFn = void(__fastcall*)(void* self, void* edx, uint32_t ea, uint32_t general, uint32_t race,
    uint32_t subRace, uint32_t cls, uint32_t specific, uint32_t gender, uint32_t alignment, int32_t instance,
    uint32_t avClass, int32_t classMask);
constexpr uintptr_t kTypeCtor = 0x40AE80;
using DecodeFn = void(__fastcall*)(void* self, void* edx, void* caller);
constexpr uintptr_t kDecode = 0x40B880;
constexpr size_t kTypeSize = 0x3C;

// CGameAIBase::CGameAIBase() (0x44C4B0), plain ret at 0x44CB0D.
using AIBaseCtorFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kAIBaseCtor = 0x44C4B0;
constexpr size_t kAIBaseSize = 0x598;

constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr size_t kChitinSize = 0x1C58;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kGameSize = 0x4820;
constexpr size_t kGameVariablesOffset = 0x47FC;
constexpr size_t kGameNamedOffset = 0x4808;
constexpr size_t kGameAreasOffset = 0x37E2;
constexpr size_t kGameCharactersOffset = 0x3816;
constexpr size_t kObjectArrayOffset = 0x372C;
constexpr size_t kAreaSize = 0xAE0;
constexpr size_t kAreaResRefOffset = 0x1F0;
constexpr size_t kAreaVariablesOffset = 0xACE;
constexpr size_t kVariableSize = 0x54;

void* OriginalNew(size_t size)
{
    return reinterpret_cast<OriginalNewFn>(kOriginalNew)(size);
}

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(OriginalNew(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Address(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

template <typename T>
void Put(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(T));
}

template <typename T>
T Get(const uint8_t* at)
{
    T value;
    std::memcpy(&value, at, sizeof(T));
    return value;
}

const void* OriginalString(const std::string& text)
{
    void* at = OriginalNew(4);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at, nullptr, text.c_str());
    return at;
}

// An original CVariable named `name` holding `value`, added to the original
// hash at `hash` through its own AddKey.
void OriginalAddKey(uint8_t* hash, const std::string& name, int32_t value)
{
    uint8_t* var = OriginalBlock(kVariableSize);
    std::strncpy(reinterpret_cast<char*>(var), name.c_str(), 32);
    Put<int32_t>(var + 0x28, value);
    const uint32_t vtable = Get<uint32_t>(hash);
    const uint32_t addKey = *reinterpret_cast<const uint32_t*>(static_cast<uintptr_t>(vtable));
    reinterpret_cast<AddKeyFn>(static_cast<uintptr_t>(addKey))(hash, nullptr, var);
}

void OursAddKey(CVariableHashBase* hash, const std::string& name, int32_t value)
{
    CVariable var;
    var.SetName(CString(name.c_str()));
    var.m_intValue = value;
    hash->AddKey(var);
}

// Puts our g_pBaldurChitin back when the case ends, however it ends.
struct OurChitinReset {
    ~OurChitinReset() { g_pBaldurChitin = nullptr; }
};

// Our chitin and game: zeroed storage with only what the functions read.
CInfGame* OursGame()
{
    auto* chitin = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitin, 0, sizeof(CBaldurChitin));
    auto* game = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(game, 0, sizeof(CInfGame));
    CInfGame* pGame = reinterpret_cast<CInfGame*>(game);
    reinterpret_cast<CBaldurChitin*>(chitin)->m_pObjectGame = pGame;
    g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(chitin);
    new (&pGame->m_variables) CVariableHash(512);
    new (&pGame->m_namedCreatures) CNamedCreatureVariableHash(512);
    return pGame;
}

// The original's chitin and game, g_pBaldurChitin pointing at them. The game
// block is kGameSize unless a caller needs members past it (CanSpeak reads
// m_nTimeStop at 0x4B40).
uint8_t* OriginalGame(size_t gameSize = kGameSize)
{
    uint8_t* chitin = OriginalBlock(kChitinSize);
    uint8_t* game = OriginalBlock(gameSize);
    Put<uint32_t>(chitin + kObjectGameOffset, Address(game));
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kBaldurChitin), Address(chitin));
    reinterpret_cast<HashCtorFn>(kVariableHashCtor)(game + kGameVariablesOffset, nullptr, 512);
    reinterpret_cast<HashCtorFn>(kNamedHashCtor)(game + kGameNamedOffset, nullptr, 512);
    return game;
}

// ---------------------------------------------------------------------------
// ai/global_variable

struct VariableInput {
    std::string scope;
    std::string name;
};

const char* const kScopes[] = { "GLOBAL", "global", "LOCALS", "MYAREA", "AR1000", "ar1000", "AR1001", "AR9999", "" };
const char* const kNames[] = { "CHAPTER", "chapter", "AR1000_VISITED", "HEDRON_TALKED", "NOT_THERE", "", "A_NAME_LONGER_THAN_THIRTY_TWO_CHARS" };

void GlobalVariable(CaseContext& ctx)
{
    OurChitinReset reset;
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed));

    for (int round = 0; round < 20; ++round) {
        // A fresh game per round: two areas, a few variables in each table.
        std::vector<VariableInput> calls;
        for (int i = 0; i < 12; ++i) {
            calls.push_back({ kScopes[rng() % (sizeof(kScopes) / sizeof(kScopes[0]))],
                kNames[rng() % (sizeof(kNames) / sizeof(kNames[0]))] });
        }
        const int32_t chapter = static_cast<int32_t>(rng() % 9) - 1;
        const int32_t visited = static_cast<int32_t>(rng() % 3);
        const int32_t talked = static_cast<int32_t>(rng() % 5);

        std::vector<std::string> original;
        ctx.SetInputs("round " + std::to_string(round) + ": building the original's game");
        ctx.CallOriginal([&] {
            uint8_t* game = OriginalGame();
            OriginalAddKey(game + kGameVariablesOffset, "CHAPTER", chapter);
            OriginalAddKey(game + kGameVariablesOffset, "HEDRON_TALKED", talked);
            const char* const areaNames[] = { "AR1000", "AR1001" };
            for (int a = 0; a < 2; ++a) {
                uint8_t* area = OriginalBlock(kAreaSize);
                std::memcpy(area + kAreaResRefOffset, areaNames[a], 6);
                reinterpret_cast<HashCtorFn>(kVariableHashCtor)(area + kAreaVariablesOffset, nullptr, 32);
                if (a == 0) {
                    OriginalAddKey(area + kAreaVariablesOffset, "AR1000_VISITED", visited);
                }
                Put<uint32_t>(game + kGameAreasOffset + 4 * a, Address(area));
            }
            for (const VariableInput& call : calls) {
                const uint8_t* var = reinterpret_cast<GetGlobalVariableFn>(kGetGlobalVariable)(
                    OriginalString(call.scope), OriginalString(call.name), 0);
                if (var == nullptr) {
                    original.push_back("null");
                } else {
                    original.push_back(std::string(reinterpret_cast<const char*>(var),
                                           strnlen(reinterpret_cast<const char*>(var), 32))
                        + "=" + std::to_string(Get<int32_t>(var + 0x28)));
                }
            }
        });

        CInfGame* pGame = OursGame();
        OursAddKey(&pGame->m_variables, "CHAPTER", chapter);
        OursAddKey(&pGame->m_variables, "HEDRON_TALKED", talked);
        const char* const areaNames[] = { "AR1000", "AR1001" };
        for (int a = 0; a < 2; ++a) {
            auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameArea)));
            std::memset(storage, 0, sizeof(CGameArea));
            CGameArea* pArea = reinterpret_cast<CGameArea*>(storage);
            new (&pArea->m_resRef) CResRef(areaNames[a]);
            new (&pArea->m_variables) CVariableHash(32);
            if (a == 0) {
                OursAddKey(&pArea->m_variables, "AR1000_VISITED", visited);
            }
            pGame->m_gameAreas[a] = pArea;
        }

        for (size_t i = 0; i < calls.size(); ++i) {
            ctx.SetInputs("round " + std::to_string(round) + " (CHAPTER " + std::to_string(chapter)
                + ", AR1000_VISITED " + std::to_string(visited) + "), call " + std::to_string(i) + ": scope \""
                + calls[i].scope + "\", name \"" + calls[i].name + "\"");
            const CVariable* var = CGameAIBase::GetGlobalVariable(CString(calls[i].scope.c_str()),
                CString(calls[i].name.c_str()),
                0);
            std::string ours = "null";
            if (var != nullptr) {
                ours = std::string(var->m_name, strnlen(var->m_name, 32)) + "=" + std::to_string(var->m_intValue);
            }
            ctx.CountInputs(1);
            oracle::Compare(ctx, original[i], ours);
        }
    }
}

// ---------------------------------------------------------------------------
// ai/decode

// The object specifiers Decode follows without a game area. The nearest
// and strongest families (4-7, 12, 14, 28-50, 52, 53) and Protagonist (27,
// which reads the world screen) are not inputs: ours does not port them yet
// (docs/evidence/40B880.md) and the original's need an area.
const uint8_t kSpecials[] = { 1, 2, 3, 8, 9, 10, 11, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 51, 54, 55,
    56, 100, 254, 255 };

// The CAIObjectType fields of a CGameAIBase that the specifiers follow, by
// offset.
const size_t kFieldOffsets[] = { 0x6E, 0xAE, 0xEA, 0x126, 0x162, 0x1DA, 0x216, 0x252, 0x28E, 0x2CA, 0x342, 0x37E, 0x3BA };

CAIObjectType* OursField(CGameAIBase* p, size_t offset)
{
    switch (offset) {
    case 0x6E:
        return &p->m_lAttacker;
    case 0xAE:
        return &p->m_lOrderedBy;
    case 0xEA:
        return &p->field_EA;
    case 0x126:
        return &p->field_126;
    case 0x162:
        return &p->field_162;
    case 0x1DA:
        return &p->m_lHelp;
    case 0x216:
        return &p->m_lTrigger;
    case 0x252:
        return &p->m_lSeen;
    case 0x28E:
        return &p->m_lTalkedTo;
    case 0x2CA:
        return &p->m_lHeard;
    case 0x342:
        return &p->field_342;
    case 0x37E:
        return &p->field_37E;
    default:
        return &p->field_3BA;
    }
}

constexpr int kObjects = 5;

struct ObjectSetup {
    uint8_t ea[kObjects];
    uint8_t general[kObjects];
    int32_t fieldTarget[kObjects][13]; // -1: NOONE, else an object index
    int32_t party[6]; // -1: none
};

struct DecodeInput {
    std::string name;
    int32_t instance; // -1, or an object index
    uint8_t specials[5];
};

int32_t ObjectId(int index)
{
    return (index << 16) | (index + 1);
}

std::string DescribeType(const uint8_t* t)
{
    std::string text = "ea " + std::to_string(t[4]) + " general " + std::to_string(t[5]) + " race "
        + std::to_string(t[6]) + " subrace " + std::to_string(t[7]) + " class " + std::to_string(t[8])
        + " instance " + std::to_string(Get<int32_t>(t + 0xA)) + " special";
    for (int i = 0; i < 5; ++i) {
        text += " " + std::to_string(t[0xE + i]);
    }
    text += " specific " + std::to_string(t[0x13]) + " gender " + std::to_string(t[0x14]) + " alignment "
        + std::to_string(t[0x15]) + " avclass " + std::to_string(t[0x16]) + " classmask "
        + std::to_string(Get<int32_t>(t + 0x18)) + " location " + std::to_string(Get<int32_t>(t + 0x1C));
    return text;
}

std::string DescribeOurs(const CAIObjectType& t)
{
    uint8_t bytes[0x20] = {};
    bytes[4] = t.m_nEnemyAlly;
    bytes[5] = t.m_nGeneral;
    bytes[6] = t.m_nRace;
    bytes[7] = t.m_nSubRace;
    bytes[8] = t.m_nClass;
    Put<int32_t>(bytes + 0xA, t.m_nInstance);
    std::memcpy(bytes + 0xE, t.m_SpecialCase, 5);
    bytes[0x13] = t.m_nSpecific;
    bytes[0x14] = t.m_nGender;
    bytes[0x15] = t.m_nAlignment;
    bytes[0x16] = t.m_nAvClass;
    Put<int32_t>(bytes + 0x18, t.m_nClassMask);
    Put<int32_t>(bytes + 0x1C, t.m_nLocationType);
    return DescribeType(bytes);
}

std::string DescribeInput(const DecodeInput& in)
{
    std::string text = "name \"" + in.name + "\" instance " + std::to_string(in.instance) + " specials";
    for (uint8_t s : in.specials) {
        text += " " + std::to_string(s);
    }
    return text;
}

void Decode(CaseContext& ctx)
{
    OurChitinReset reset;
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed ^ 0xDEC0DEu));

    for (int round = 0; round < 25; ++round) {
        ObjectSetup setup;
        for (int o = 0; o < kObjects; ++o) {
            setup.ea[o] = static_cast<uint8_t>(rng() % 256);
            setup.general[o] = static_cast<uint8_t>(rng() % 8);
            for (int f = 0; f < 13; ++f) {
                setup.fieldTarget[o][f] = rng() % 3 == 0 ? -1 : static_cast<int32_t>(rng() % kObjects);
            }
        }
        for (int32_t& p : setup.party) {
            p = rng() % 4 == 0 ? -1 : static_cast<int32_t>(rng() % kObjects);
        }

        std::vector<DecodeInput> inputs;
        for (int i = 0; i < 16; ++i) {
            DecodeInput in;
            const int pickName = static_cast<int>(rng() % 5);
            in.name = pickName == 0 ? "OBJECT3" : pickName == 1 ? "nobody"
                : pickName == 2                                 ? "object2"
                                                                : "";
            in.instance = rng() % 5 == 0 ? static_cast<int32_t>(rng() % kObjects) : -1;
            const int count = static_cast<int>(rng() % 4);
            std::memset(in.specials, 0, sizeof(in.specials));
            for (int s = 0; s < count; ++s) {
                in.specials[s] = kSpecials[rng() % sizeof(kSpecials)];
            }
            if (rng() % 8 == 0) {
                // Five specifiers: the original returns without a result.
                for (uint8_t& s : in.specials) {
                    s = kSpecials[rng() % 3];
                }
            }
            inputs.push_back(in);
        }

        std::vector<std::string> original;
        ctx.SetInputs("round " + std::to_string(round) + ": building the original's objects");
        ctx.CallOriginal([&] {
            uint8_t* game = OriginalGame();
            uint8_t* objects[kObjects];
            uint8_t* entries = OriginalBlock(kObjects * 0xC);
            for (int o = 0; o < kObjects; ++o) {
                objects[o] = OriginalBlock(kAIBaseSize);
                reinterpret_cast<AIBaseCtorFn>(kAIBaseCtor)(objects[o], nullptr);
                Put<int32_t>(objects[o] + 0x5C, ObjectId(o));
                Put<int32_t>(objects[o] + 0x6, 100 * o);
                Put<int32_t>(objects[o] + 0xA, 50 * o);
                objects[o][0x20 + 4] = setup.ea[o];
                objects[o][0x20 + 5] = setup.general[o];
                Put<int32_t>(objects[o] + 0x20 + 0xA, ObjectId(o));
                Put<int16_t>(entries + o * 0xC + 6, static_cast<int16_t>(ObjectId(o) & 0xFFFF));
                Put<uint32_t>(entries + o * 0xC + 8, Address(objects[o]));
            }
            for (int o = 0; o < kObjects; ++o) {
                for (int f = 0; f < 13; ++f) {
                    if (setup.fieldTarget[o][f] >= 0) {
                        uint8_t* field = objects[o] + kFieldOffsets[f];
                        std::memset(field + 4, 0, 0x38);
                        Put<int32_t>(field + 0xA, ObjectId(setup.fieldTarget[o][f]));
                    }
                }
            }
            uint8_t* array = game + kObjectArrayOffset;
            Put<uint32_t>(array + 0x20, Address(entries));
            Put<int16_t>(array + 0x24, kObjects);
            Put<int16_t>(array + 0x28, kObjects - 1);
            Put<int16_t>(array + 0x2A, kObjects + 1);
            for (int p = 0; p < 6; ++p) {
                Put<int32_t>(game + kGameCharactersOffset + 4 * p,
                    setup.party[p] < 0 ? -1 : ObjectId(setup.party[p]));
            }
            OriginalAddKey(game + kGameNamedOffset, "OBJECT3", ObjectId(3));
            OriginalAddKey(game + kGameNamedOffset, "OBJECT2", ObjectId(2));

            for (const DecodeInput& in : inputs) {
                uint8_t* type = OriginalBlock(kTypeSize);
                reinterpret_cast<TypeCtorFn>(kTypeCtor)(type, nullptr, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
                const void* name = OriginalString(in.name);
                std::memcpy(type, name, 4);
                Put<int32_t>(type + 0xA, in.instance < 0 ? -1 : ObjectId(in.instance));
                std::memcpy(type + 0xE, in.specials, 5);
                reinterpret_cast<DecodeFn>(kDecode)(type, nullptr, objects[0]);
                const char* text = *reinterpret_cast<const char* const*>(type);
                original.push_back(DescribeType(type) + " name \"" + std::string(text) + "\"");
            }
        });

        CInfGame* pGame = OursGame();
        CGameAIBase* objects[kObjects];
        auto* entries = new CGameObjectArrayEntry[kObjects];
        for (int o = 0; o < kObjects; ++o) {
            objects[o] = new CGameAIBase();
            objects[o]->m_id = ObjectId(o);
            objects[o]->m_pos.x = 100 * o;
            objects[o]->m_pos.y = 50 * o;
            objects[o]->m_typeAI.m_nEnemyAlly = setup.ea[o];
            objects[o]->m_typeAI.m_nGeneral = setup.general[o];
            objects[o]->m_typeAI.m_nInstance = ObjectId(o);
            std::memset(&entries[o], 0, sizeof(entries[o]));
            entries[o].m_objectId = static_cast<SHORT>(ObjectId(o) & 0xFFFF);
            entries[o].m_objectPtr = objects[o];
        }
        for (int o = 0; o < kObjects; ++o) {
            for (int f = 0; f < 13; ++f) {
                if (setup.fieldTarget[o][f] >= 0) {
                    CAIObjectType* field = OursField(objects[o], kFieldOffsets[f]);
                    CAIObjectType blank(0, 0, 0, 0, 0, 0, 0, 0, ObjectId(setup.fieldTarget[o][f]), 0, 0);
                    field->Set(blank);
                    field->m_nLocationType = 0;
                    field->m_ptCenter = CPoint(0, 0);
                    field->m_nRadius = 0;
                    field->m_rect = CRect(0, 0, 0, 0);
                }
            }
        }
        CGameObjectArray* array = &pGame->m_cObjectArray;
        array->m_pArray = entries;
        array->m_nArraySize = kObjects;
        array->m_nMaxArrayIndex = kObjects - 1;
        array->m_nNextObjectId = kObjects + 1;
        for (int p = 0; p < 6; ++p) {
            pGame->m_characters[p] = setup.party[p] < 0 ? -1 : ObjectId(setup.party[p]);
        }
        OursAddKey(&pGame->m_namedCreatures, "OBJECT3", ObjectId(3));
        OursAddKey(&pGame->m_namedCreatures, "OBJECT2", ObjectId(2));

        for (size_t i = 0; i < inputs.size(); ++i) {
            ctx.SetInputs("round " + std::to_string(round) + ", " + DescribeInput(inputs[i]));
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, inputs[i].instance < 0 ? -1 : ObjectId(inputs[i].instance), 0, 0);
            type.m_sName = inputs[i].name.c_str();
            std::memcpy(type.m_SpecialCase, inputs[i].specials, 5);
            type.Decode(objects[0]);
            const std::string ours = DescribeOurs(type) + " name \"" + std::string(type.m_sName) + "\"";
            ctx.CountInputs(1);
            oracle::Compare(ctx, original[i], ours);
        }
    }
}

// ---------------------------------------------------------------------------
// ai/closer_dest_pt

// CGameDoor::GetCloserDestPt(const CPoint& pt) (0x48B2C0), `ret 4`: reads
// the walk-to points at 0x5E0 and 0x5E8 and returns the address of one.
using CloserDestFn = const int32_t*(__fastcall*)(void* self, void* edx, const int32_t* pt);
constexpr uintptr_t kCloserDest = 0x48B2C0;
constexpr size_t kDoorSize = 0x710;

void CloserDestPt(CaseContext& ctx)
{
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed ^ 0xD00Bu));
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameDoor)));
    std::memset(storage, 0, sizeof(CGameDoor));
    CGameDoor* ours = reinterpret_cast<CGameDoor*>(storage);
    uint8_t* door = nullptr;
    ctx.CallOriginal([&] { door = OriginalBlock(kDoorSize); });

    for (int i = 0; i < 2000; ++i) {
        // Mostly map-sized coordinates, sometimes equal distances.
        int32_t v[6];
        for (int32_t& x : v) {
            x = static_cast<int32_t>(rng() % 4000);
        }
        if (i % 7 == 0) {
            v[2] = 2 * v[0] - v[4];
            v[3] = 2 * v[1] - v[5];
        }
        const int32_t pt[2] = { v[0], v[1] };
        ctx.SetInputs("pt (" + std::to_string(v[0]) + "," + std::to_string(v[1]) + "), dest1 ("
            + std::to_string(v[2]) + "," + std::to_string(v[3]) + "), dest2 (" + std::to_string(v[4]) + ","
            + std::to_string(v[5]) + ")");
        int original = 0;
        ctx.CallOriginal([&] {
            std::memcpy(door + 0x5E0, &v[2], 8);
            std::memcpy(door + 0x5E8, &v[4], 8);
            const int32_t* at = reinterpret_cast<CloserDestFn>(kCloserDest)(door, nullptr, pt);
            original = at == reinterpret_cast<const int32_t*>(door + 0x5E0) ? 1
                : at == reinterpret_cast<const int32_t*>(door + 0x5E8)      ? 2
                                                                            : 0;
        });
        ours->m_ptDest1 = CPoint(v[2], v[3]);
        ours->m_ptDest2 = CPoint(v[4], v[5]);
        const CPoint& at = ours->GetCloserDestPt(CPoint(v[0], v[1]));
        const int oursWhich = &at == &ours->m_ptDest1 ? 1 : &at == &ours->m_ptDest2 ? 2
                                                                                    : 0;
        ctx.CountInputs(1);
        oracle::Compare(ctx, original, oursWhich);
    }
}

// ---------------------------------------------------------------------------
// ai/named_add_key

// CNamedCreatureVariableHash::AddKey(CVariable&) (0x550D10), `ret 4`, the
// first virtual. Fixture (R10a): the original's hash from its constructor
// (0x550A20) in a block from its operator new, ours from our constructor;
// the variables are zeroed blocks with a name and a value. After each call
// the return value and the variable's name (AddKey writes the stored form
// back into it) are compared; after each round, every bucket's chain (the
// entries' names and values, next at +0x54).
constexpr size_t kNamedHashSize = 0x10;
constexpr size_t kNamedEntryNext = 0x54;

const char* const kAddKeyNames[] = { "Hedron", "HEDRON", "he dron", " Reig ", "reig", "", "   ",
    "A_NAME_LONGER_THAN_THIRTY_TWO_CHARACTERS_X", "AN AME WITH MANY SPACES IN IT AND MORE THAN 32", "AR1000_Door5",
    "ar1000_door5", "Probe", "p r o b e" };

std::string RandomName(std::mt19937& rng)
{
    if (rng() % 2 == 0) {
        return kAddKeyNames[rng() % (sizeof(kAddKeyNames) / sizeof(kAddKeyNames[0]))];
    }
    static const char kLetters[] = "abcXYZ_ 09";
    std::string name;
    const size_t length = rng() % 40;
    for (size_t i = 0; i < length; ++i) {
        name += kLetters[rng() % (sizeof(kLetters) - 1)];
    }
    return name;
}

void NamedAddKey(CaseContext& ctx)
{
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed ^ 0x550D10u));
    const int32_t kSizes[] = { 16, 64, 512 };
    for (int round = 0; round < 60; ++round) {
        const int32_t size = kSizes[round % 3];
        std::vector<std::string> names;
        std::vector<int32_t> values;
        for (int i = 0; i < 12; ++i) {
            names.push_back(RandomName(rng));
            values.push_back(static_cast<int32_t>(rng() % 1000));
        }

        std::vector<std::string> original;
        std::string originalTable;
        ctx.SetInputs("round " + std::to_string(round) + ": the original's hash");
        ctx.CallOriginal([&] {
            uint8_t* hash = OriginalBlock(kNamedHashSize);
            reinterpret_cast<HashCtorFn>(kNamedHashCtor)(hash, nullptr, size);
            const uint32_t addKey = *reinterpret_cast<const uint32_t*>(static_cast<uintptr_t>(Get<uint32_t>(hash)));
            for (size_t i = 0; i < names.size(); ++i) {
                uint8_t* var = OriginalBlock(kVariableSize);
                std::strncpy(reinterpret_cast<char*>(var), names[i].c_str(), 32);
                Put<int32_t>(var + 0x28, values[i]);
                const int32_t rc = reinterpret_cast<AddKeyFn>(static_cast<uintptr_t>(addKey))(hash, nullptr, var);
                original.push_back(std::to_string(rc) + " "
                    + std::string(reinterpret_cast<const char*>(var), strnlen(reinterpret_cast<const char*>(var), 32)));
            }
            const int32_t entries = Get<int32_t>(hash + 4);
            const uint8_t* table = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Get<uint32_t>(hash + 8)));
            for (int32_t b = 0; b < entries; ++b) {
                const uint8_t* entry = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Get<uint32_t>(table + 4 * b)));
                while (entry != nullptr) {
                    originalTable += std::to_string(b) + ":"
                        + std::string(reinterpret_cast<const char*>(entry), strnlen(reinterpret_cast<const char*>(entry), 32))
                        + "=" + std::to_string(Get<int32_t>(entry + 0x28)) + " ";
                    entry = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Get<uint32_t>(entry + kNamedEntryNext)));
                }
            }
        });

        CNamedCreatureVariableHash* ours = new CNamedCreatureVariableHash(size);
        for (size_t i = 0; i < names.size(); ++i) {
            ctx.SetInputs("round " + std::to_string(round) + " (size " + std::to_string(size) + "), call "
                + std::to_string(i) + ": \"" + names[i] + "\" = " + std::to_string(values[i]));
            CVariable var;
            std::memset(&var, 0, sizeof(var));
            std::strncpy(var.m_name, names[i].c_str(), 32);
            var.m_intValue = values[i];
            const BOOL rc = ours->AddKey(var);
            ctx.CountInputs(1);
            oracle::Compare(ctx, original[i], std::to_string(rc) + " " + std::string(var.m_name, strnlen(var.m_name, 32)));
        }
        std::string oursTable;
        for (LONG b = 0; b < ours->m_nTableEntries; ++b) {
            for (CNamedCreatureVariableHashEntry* entry = ours->m_hashEntries[b]; entry != NULL; entry = entry->m_pNext) {
                oursTable += std::to_string(b) + ":"
                    + std::string(entry->m_variable.m_name, strnlen(entry->m_variable.m_name, 32)) + "="
                    + std::to_string(entry->m_variable.m_intValue) + " ";
            }
        }
        ctx.SetInputs("round " + std::to_string(round) + " (size " + std::to_string(size) + "): the table");
        oracle::Compare(ctx, originalTable, oursTable);
    }
}

// ---------------------------------------------------------------------------
// ai/door_blocker_points

// CSearchBitmap 0x54A210(const CPoint& pt, BYTE nPersonalSpace, const CPoint*
// pPoints, USHORT nPoints), `ret 0x10`, the answer in al. It reads only the
// grid size (+0xE6, +0xEA). Fixture (R10b): a zeroed block from the
// original's operator new with the size set; ours a zeroed CSearchBitmap
// with m_GridSquareDimensions set.
using DoorBlockerFn = uint8_t(__fastcall*)(void* self, void* edx, const int32_t* pt, uint32_t nPersonalSpace,
    const int32_t* pPoints, uint32_t nPoints);
constexpr uintptr_t kDoorBlocker = 0x54A210;
constexpr size_t kSearchBitmapBlock = 0x100;

void DoorBlockerPoints(CaseContext& ctx)
{
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed ^ 0x54A210u));
    uint8_t* block = nullptr;
    ctx.CallOriginal([&] { block = OriginalBlock(kSearchBitmapBlock); });
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CSearchBitmap)));
    std::memset(storage, 0, sizeof(CSearchBitmap));
    CSearchBitmap* ours = reinterpret_cast<CSearchBitmap*>(storage);

    const uint32_t kSpaces[] = { 0, 1, 2, 3, 5, 7, 9, 255 };
    for (int i = 0; i < 4000; ++i) {
        // Map sizes around AR1000's (200 x 192) and the 320 bound.
        const int32_t width = 1 + static_cast<int32_t>(rng() % 330);
        const int32_t height = 1 + static_cast<int32_t>(rng() % 330);
        // Centres at the edges, inside, outside and past 320.
        int32_t pt[2];
        for (int k = 0; k < 2; ++k) {
            const int32_t extent = k == 0 ? width : height;
            switch (rng() % 6) {
            case 0:
                pt[k] = 0;
                break;
            case 1:
                pt[k] = extent - 1;
                break;
            case 2:
                pt[k] = static_cast<int32_t>(rng() % 3) - 2;
                break;
            case 3:
                pt[k] = 318 + static_cast<int32_t>(rng() % 4);
                break;
            default:
                pt[k] = static_cast<int32_t>(rng() % (extent + 4)) - 2;
                break;
            }
        }
        const uint32_t space = kSpaces[rng() % (sizeof(kSpaces) / sizeof(kSpaces[0]))];
        // A few points near the centre (a door's closed squares).
        const uint32_t count = rng() % 9;
        std::vector<int32_t> points(2 * (count == 0 ? 1 : count));
        for (uint32_t n = 0; n < count; ++n) {
            points[2 * n] = pt[0] + static_cast<int32_t>(rng() % 15) - 7;
            points[2 * n + 1] = pt[1] + static_cast<int32_t>(rng() % 15) - 7;
        }
        std::string inputs = "grid " + std::to_string(width) + "x" + std::to_string(height) + ", pt ("
            + std::to_string(pt[0]) + "," + std::to_string(pt[1]) + "), space " + std::to_string(space) + ", points";
        for (uint32_t n = 0; n < count; ++n) {
            inputs += " (" + std::to_string(points[2 * n]) + "," + std::to_string(points[2 * n + 1]) + ")";
        }
        ctx.SetInputs(inputs);

        uint32_t original = 0;
        ctx.CallOriginal([&] {
            Put<int32_t>(block + 0xE6, width);
            Put<int32_t>(block + 0xEA, height);
            original = reinterpret_cast<DoorBlockerFn>(kDoorBlocker)(block, nullptr, pt, space, points.data(), count);
        });
        ours->m_GridSquareDimensions.cx = width;
        ours->m_GridSquareDimensions.cy = height;
        std::vector<CPoint> ourPoints;
        for (uint32_t n = 0; n < count; ++n) {
            ourPoints.push_back(CPoint(points[2 * n], points[2 * n + 1]));
        }
        const uint32_t answer = ours->sub_54A210(CPoint(pt[0], pt[1]), static_cast<BYTE>(space),
            ourPoints.empty() ? NULL : ourPoints.data(), static_cast<USHORT>(count));
        ctx.CountInputs(1);
        oracle::Compare(ctx, original & 0xFF, answer);
    }
}

// ---------------------------------------------------------------------------
// ai/decode_spell

// CGameAIBase::DecodeSpell(LONG nSpellId, CString& sResRef) (0x45D3E0),
// `ret 8` at 0x45D552; it reads the base's marked spell (field_588, 0x588).
using DecodeSpellFn = void(__fastcall*)(void* self, void* edx, int32_t id, void* out);
constexpr uintptr_t kDecodeSpell = 0x45D3E0;
constexpr size_t kMarkedSpellOffset = 0x588;

int32_t SpellId(std::mt19937& rng)
{
    switch (rng() % 6) {
    case 0:
        return 0;
    case 1:
        return static_cast<int32_t>(rng() % 5000);
    case 2:
        return static_cast<int32_t>(1000 * (1 + rng() % 3) + rng() % 1000);
    case 3:
        return -static_cast<int32_t>(rng() % 5000);
    case 4:
        return static_cast<int32_t>(rng());
    default:
        return static_cast<int32_t>(999 + rng() % 3003);
    }
}

void DecodeSpellCase(CaseContext& ctx)
{
    OurChitinReset reset;
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed));

    std::vector<std::pair<int32_t, int32_t>> inputs;
    for (int i = 0; i < 2000; ++i) {
        inputs.push_back({ SpellId(rng), rng() % 2 == 0 ? 0 : SpellId(rng) });
    }

    std::vector<std::string> original;
    ctx.SetInputs("building the original's base");
    ctx.CallOriginal([&] {
        OriginalGame();
        uint8_t* base = OriginalBlock(kAIBaseSize);
        reinterpret_cast<AIBaseCtorFn>(kAIBaseCtor)(base, nullptr);
        for (const auto& in : inputs) {
            Put<int32_t>(base + kMarkedSpellOffset, in.second);
            void* out = const_cast<void*>(OriginalString("unchanged"));
            reinterpret_cast<DecodeSpellFn>(kDecodeSpell)(base, nullptr, in.first, out);
            original.push_back(*reinterpret_cast<const char* const*>(out));
        }
    });

    OursGame();
    CGameAIBase* base = new CGameAIBase();
    for (size_t i = 0; i < inputs.size(); ++i) {
        ctx.SetInputs("id " + std::to_string(inputs[i].first) + ", marked spell " + std::to_string(inputs[i].second));
        base->field_588 = inputs[i].second;
        CString out("unchanged");
        base->DecodeSpell(inputs[i].first, out);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original[i], std::string((LPCSTR)out));
    }
}

// ---------------------------------------------------------------------------
// ai/of_type

// CAIObjectType::OfType(const CAIObjectType& type, BOOL bCheckForNonSprites,
// BOOL bNoNonSprites) (0x40AFE0), `ret 0xC` at 0x40B5CF: __thiscall, the BOOL
// answer in al. It reads only the name CString (+0), the bytes +4..+8, the
// instance +0xA, the specific +0x13, the gender +0x14, the alignment +0x15 and
// the class mask +0x18. `this` is either a hand-built block or one of the
// original's four static types in .data (NOONE 0x8C7708, ANYONE 0x8C7748,
// NOT_SPRITE 0x8C76C8, ANYTHING 0x8C7688); the runner restores .data before
// every case and OfType is const, so the statics are only read. Every block
// comes from the original's operator new with its name built by the original
// CString constructor (0x7FCC88), because the tail copies and strips it.
//
// The sweep pins the arms where the two bodies had diverged and the fix
// brought them together: the early arm at 0x40B173 (type.Equal(ANYONE) with
// this matching NOT_SPRITE except m_nInstance and no check for non-sprites
// answers FALSE; CGameContainer overwrites the instance with its own id), the name
// comparisons at 0x40B461 and 0x40B559 through CompareStrings 0x7E8182
// (lstrcmpi, case-insensitive), a request alignment outside the six partial
// nibbles (0x40B444 answers FALSE), and the class dispatch table at 0x40B60C,
// which also maps the CLASS.IDS values 202..209 to class masks. Those inputs
// are the regression test for the fix and are recorded in
// docs/evidence/40AFE0.md.
using OfTypeFn = int32_t(__fastcall*)(const void* self, void* edx, const void* type,
    int32_t bCheckForNonSprites, int32_t bNoNonSprites);
constexpr uintptr_t kOfType = 0x40AFE0;
constexpr size_t kTypeBlockSize = 0x40; // sizeof(CAIObjectType) is 0x3C
constexpr uintptr_t kTypeNOONE = 0x8C7708;
constexpr uintptr_t kTypeANYONE = 0x8C7748;
constexpr uintptr_t kTypeNOT_SPRITE = 0x8C76C8;
constexpr uintptr_t kTypeANYTHING = 0x8C7688;

struct TypeFields {
    std::string name;
    uint8_t enemyAlly = 0;
    uint8_t general = 0;
    uint8_t race = 0;
    uint8_t subRace = 0;
    uint8_t cls = 0;
    uint8_t specific = 0;
    uint8_t gender = 0;
    uint8_t alignment = 0;
    int32_t instance = -1;
    int32_t classMask = 0;
};

const char* StaticTypeName(uintptr_t address)
{
    switch (address) {
    case kTypeNOONE:
        return "NOONE";
    case kTypeANYONE:
        return "ANYONE";
    case kTypeNOT_SPRITE:
        return "NOT_SPRITE";
    default:
        return "ANYTHING";
    }
}

const CAIObjectType* OursStaticType(uintptr_t address)
{
    switch (address) {
    case kTypeNOONE:
        return &CAIObjectType::NOONE;
    case kTypeANYONE:
        return &CAIObjectType::ANYONE;
    case kTypeNOT_SPRITE:
        return &CAIObjectType::NOT_SPRITE;
    default:
        return &CAIObjectType::ANYTHING;
    }
}

uint8_t* OriginalTypeBlock(const TypeFields& fields)
{
    uint8_t* at = OriginalBlock(kTypeBlockSize);
    std::memcpy(at, OriginalString(fields.name), 4);
    at[4] = fields.enemyAlly;
    at[5] = fields.general;
    at[6] = fields.race;
    at[7] = fields.subRace;
    at[8] = fields.cls;
    Put<int32_t>(at + 0xA, fields.instance);
    at[0x13] = fields.specific;
    at[0x14] = fields.gender;
    at[0x15] = fields.alignment;
    Put<int32_t>(at + 0x18, fields.classMask);
    return at;
}

// Ours in storage zeroed before the constructor runs, so the bytes the original
// reads but OfType never writes (nothing) and the struct's padding match the
// original's zeroed block byte for byte.
CAIObjectType* OursTypeBlock(const TypeFields& fields)
{
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CAIObjectType)));
    std::memset(storage, 0, sizeof(CAIObjectType));
    CAIObjectType* type = new (storage) CAIObjectType();
    type->m_sName = fields.name.c_str();
    type->m_nEnemyAlly = fields.enemyAlly;
    type->m_nGeneral = fields.general;
    type->m_nRace = fields.race;
    type->m_nSubRace = fields.subRace;
    type->m_nClass = fields.cls;
    type->m_nInstance = fields.instance;
    type->m_nSpecific = fields.specific;
    type->m_nGender = fields.gender;
    type->m_nAlignment = fields.alignment;
    type->m_nClassMask = fields.classMask;
    return type;
}

std::string DescribeTypeFields(const TypeFields& fields)
{
    return "name \"" + fields.name + "\" ea " + std::to_string(fields.enemyAlly) + " general "
        + std::to_string(fields.general) + " race " + std::to_string(fields.race) + " subrace "
        + std::to_string(fields.subRace) + " class " + std::to_string(fields.cls) + " specific "
        + std::to_string(fields.specific) + " gender " + std::to_string(fields.gender) + " alignment "
        + std::to_string(fields.alignment) + " instance " + std::to_string(fields.instance) + " classmask "
        + std::to_string(fields.classMask);
}

void SetTypeField(TypeFields& fields, int field, uint8_t value)
{
    switch (field) {
    case 0:
        fields.general = value;
        break;
    case 1:
        fields.race = value;
        break;
    case 2:
        fields.subRace = value;
        break;
    case 3:
        fields.specific = value;
        break;
    default:
        fields.gender = value;
        break;
    }
}

struct OfTypeInput {
    TypeFields self;
    uintptr_t selfStatic = 0;
    TypeFields type;
    int32_t checkForNonSprites = 0;
    int32_t noNonSprites = 0;
};

std::string DescribeOfTypeInput(const OfTypeInput& in)
{
    std::string text = in.selfStatic != 0 ? std::string("self static ") + StaticTypeName(in.selfStatic)
                                          : "self " + DescribeTypeFields(in.self);
    text += ", type " + DescribeTypeFields(in.type) + ", bCheckForNonSprites "
        + std::to_string(in.checkForNonSprites) + ", bNoNonSprites " + std::to_string(in.noNonSprites);
    return text;
}

void OfType(CaseContext& ctx)
{
    std::vector<OfTypeInput> inputs;
    auto add = [&inputs](const TypeFields& self, const TypeFields& type, int32_t check, int32_t no) {
        inputs.push_back(OfTypeInput { self, 0, type, check, no });
    };

    // The four static `this` paths, the ANYONE/NOT_SPRITE early paths behind
    // both flags, and a hand-built block equal to NOONE for the Equal(type)
    // path.
    TypeFields anything;
    anything.enemyAlly = CAIOBJECTTYPE_EA_ANYTHING;
    TypeFields notSprite;
    notSprite.enemyAlly = CAIOBJECTTYPE_EA_INANIMATE;
    notSprite.general = 255;
    notSprite.race = 255;
    notSprite.subRace = 0; // the constructor folds 0xFF to 0
    notSprite.cls = 255;
    notSprite.specific = 255;
    notSprite.gender = 255;
    notSprite.alignment = 255;
    notSprite.instance = static_cast<int32_t>(0x80000000u);
    TypeFields noone;
    noone.enemyAlly = 255;
    noone.general = 255;
    noone.race = 255;
    noone.cls = 255;
    noone.specific = 255;
    noone.gender = 255;
    noone.alignment = 255;
    const TypeFields staticTypes[] = { TypeFields {}, anything, notSprite, noone };
    const uintptr_t staticThises[] = { kTypeNOONE, kTypeANYONE, kTypeNOT_SPRITE, kTypeANYTHING };
    for (uintptr_t selfStatic : staticThises) {
        for (const TypeFields& type : staticTypes) {
            for (int32_t check = 0; check <= 1; ++check) {
                for (int32_t no = 0; no <= 1; ++no) {
                    // 0x40B173: static NOT_SPRITE with an ANYONE-equal type
                    // and no non-sprite check answers FALSE (this is the
                    // regression input for the fixed `type.Equal(ANYONE)`
                    // test; it used to be skipped).
                    inputs.push_back(OfTypeInput { TypeFields {}, selfStatic, type, check, no });
                }
            }
        }
    }
    // NOT_SPRITE with its instance overwritten as CGameContainer does: the
    // NOT_SPRITE comparisons at 0x40B173 and 0x40B1D7 do not read +0xA, so
    // ANYONE still hits the early FALSE with bCheckForNonSprites 0 and the
    // bNoNonSprites FALSE when that flag is set.
    TypeFields containerLike = notSprite;
    containerLike.instance = 0x1234;
    for (int32_t check = 0; check <= 1; ++check) {
        for (int32_t no = 0; no <= 1; ++no) {
            add(containerLike, TypeFields {}, check, no);
        }
    }
    for (const TypeFields& type : staticTypes) {
        for (int32_t check = 0; check <= 1; ++check) {
            for (int32_t no = 0; no <= 1; ++no) {
                add(noone, type, check, no);
            }
        }
    }

    // The enemy/ally axis: EA_ALL and EA_ANYTHING skip the test, EA_ALLY and
    // EA_ENEMY are cutoffs, the four partial cutoffs are one-sided, and every
    // other value demands equality.
    const uint8_t typeEas[] = { 0, 2, 4, 5, 30, 31, 126, 127, 128, 199, 200, 253, 254, 255 };
    const uint8_t selfEas[] = { 0, 4, 15, 29, 30, 31, 126, 127, 128, 199, 200, 254, 255 };
    for (uint8_t typeEa : typeEas) {
        for (uint8_t selfEa : selfEas) {
            TypeFields self;
            self.enemyAlly = selfEa;
            TypeFields type;
            type.enemyAlly = typeEa;
            add(self, type, 0, 0);
        }
    }

    // general/race/subrace/specific/gender: a request of 0 is a wildcard,
    // anything else must match.
    const uint8_t typeValues[] = { 0, 1, 2, 3, 4, 5, 7, 101, 127, 200, 255 };
    const uint8_t selfValues[] = { 0, 1, 2, 3, 101, 127, 255 };
    for (int field = 0; field < 5; ++field) {
        for (uint8_t typeValue : typeValues) {
            for (uint8_t selfValue : selfValues) {
                TypeFields self;
                SetTypeField(self, field, selfValue);
                TypeFields type;
                SetTypeField(type, field, typeValue);
                add(self, type, 0, 0);
            }
        }
    }

    // class and class mask: a class request checks its own mask bit in `this`
    // when the classes differ, and a class-mask request must intersect.
    for (int cls = 1; cls <= 11; ++cls) {
        const int32_t mask = static_cast<int32_t>(1u << (cls - 1));
        const int32_t masks[] = { 0, mask, mask | static_cast<int32_t>(1u << cls),
            static_cast<int32_t>(1u << cls), 0x7FF, -1 };
        for (int32_t classMask : masks) {
            for (int selfClass = 0; selfClass <= 1; ++selfClass) {
                TypeFields self;
                self.cls = static_cast<uint8_t>(selfClass == 0 ? 0 : cls + 1);
                self.classMask = classMask;
                TypeFields type;
                type.cls = static_cast<uint8_t>(cls);
                add(self, type, 0, 0);
            }
        }
    }
    const int32_t typeClassMasks[] = { 1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80, 0x100, 0x200, 0x400, 0x7FF, 0x800, -1 };
    for (int32_t typeClassMask : typeClassMasks) {
        const int32_t selfClassMasks[] = { 0, typeClassMask, typeClassMask ^ 0x7FF, -1 };
        for (int32_t selfClassMask : selfClassMasks) {
            TypeFields self;
            self.classMask = selfClassMask;
            TypeFields type;
            type.classMask = typeClassMask;
            add(self, type, 0, 0);
        }
    }
    // Classes the original's table sends straight past the mask test: the
    // unset class and the values the table has no arm for.
    const int outsideClasses[] = { 12, 50, 201, 210, 255 };
    for (int cls : outsideClasses) {
        const int32_t masks[] = { 0, 1, 0x7FF };
        for (int32_t classMask : masks) {
            TypeFields self;
            self.classMask = classMask;
            TypeFields type;
            type.cls = static_cast<uint8_t>(cls);
            add(self, type, 0, 0);
        }
        TypeFields self;
        TypeFields type;
        type.cls = static_cast<uint8_t>(cls);
        type.classMask = 1;
        add(self, type, 0, 0);
    }
    // The CLASS.IDS values 202..209 (0x40B60C) take the same arms as their
    // base classes but accept a mask holding any of their bits: 202 BARD_ALL
    // 0x02, 203 CLERIC_ALL 0x04, 204 DRUID_ALL 0x08, 205 FIGHTER_ALL 0x31
    // (barbarian|fighter|monk), 206 PALADIN_ALL 0x40, 207 RANGER_ALL 0x80,
    // 208 THIEF_ALL 0x100 (rogue) and 209 MAGE_ALL 0x600
    // (sorcerer|wizard). The empty mask was the reported finding.
    const int allClasses[] = { 202, 203, 204, 205, 206, 207, 208, 209 };
    const int32_t allClassMasks[] = { 0, 0x02, 0x04, 0x08, 0x31, 0x40, 0x80, 0x100,
        0x200, 0x400, 0x600, 0x7FF, -1 };
    for (int cls : allClasses) {
        for (int32_t classMask : allClassMasks) {
            TypeFields self;
            self.classMask = classMask;
            TypeFields type;
            type.cls = static_cast<uint8_t>(cls);
            add(self, type, 0, 0);
        }
    }

    // alignment: the request values 1/2/3 match the low nibble and
    // 0x10/0x20/0x30 the high one; a request outside those six never matches
    // (0x40B444) unless `this` holds exactly the same value.
    const uint8_t requestAligns[] = { 0, 1, 2, 3, 0x10, 0x20, 0x30 };
    const uint8_t selfAligns[] = { 0, 1, 2, 3, 0x10, 0x20, 0x30, 0x11, 0x12, 0x13, 0x21, 0x22, 0x23,
        0x31, 0x32, 0x33, 0x99, 0xFF, 0xF1, 0x1F, 0x0F, 0xF0 };
    for (uint8_t requestAlign : requestAligns) {
        for (uint8_t selfAlign : selfAligns) {
            TypeFields self;
            self.alignment = selfAlign;
            TypeFields type;
            type.alignment = requestAlign;
            add(self, type, 0, 0);
        }
    }
    const uint8_t fullAligns[] = { 0x11, 0x12, 0x13, 0x21, 0x22, 0x23, 0x31, 0x32, 0x33 };
    for (uint8_t align : fullAligns) {
        TypeFields self;
        self.alignment = align;
        TypeFields type;
        type.alignment = align;
        add(self, type, 0, 0);
    }
    // A request outside the six partial nibbles falls through to the FALSE
    // tail at 0x40B444 unless `this` holds exactly the request: this was the
    // reported finding (`this` 0x11 with a 0x12 request, 0x00 vs 0x11, 0x11
    // vs 0x99, 0x01 vs 0xF1, and every full alignment against every other
    // `this` value).
    const uint8_t otherAligns[] = { 0x11, 0x12, 0x13, 0x21, 0x22, 0x23, 0x31, 0x32, 0x33,
        0x99, 0xFF, 0xF1 };
    for (uint8_t requestAlign : otherAligns) {
        for (uint8_t selfAlign : selfAligns) {
            TypeFields self;
            self.alignment = selfAlign;
            TypeFields type;
            type.alignment = requestAlign;
            add(self, type, 0, 0);
        }
    }

    // instance and name: a type instance of -1 skips the first test; the names
    // are compared case-insensitively (CompareStrings 0x7E8182) after their
    // spaces are stripped, and the second test is skipped when the request's
    // name is empty.
    const int32_t instances[] = { -1, 0, 1, 2, static_cast<int32_t>(0x80000000u) };
    const struct NamePair {
        const char* self;
        const char* type;
    } namePairs[] = {
        { "", "" },
        { "Fighter", "" },
        { "", "Fighter" },
        { "Fighter", "Fighter" },
        { "A B", "AB" },
        { " AB ", "AB" },
        { "A  B", "A B" },
        { "Fighter", "Bard" },
        { "The Fighter", "TheFighter" },
        // 0x40B461 and 0x40B559 are case-insensitive: these differ only in
        // case, including across the instance test (1 vs 2).
        { "Fighter", "fighter" },
        { "A B", "a b" },
    };
    for (int32_t selfInstance : instances) {
        for (int32_t typeInstance : instances) {
            for (const NamePair& pair : namePairs) {
                TypeFields self;
                self.instance = selfInstance;
                self.name = pair.self;
                TypeFields type;
                type.instance = typeInstance;
                type.name = pair.type;
                add(self, type, 0, 0);
            }
        }
    }

    std::vector<int32_t> original;
    ctx.SetInputs("building the original's types");
    ctx.CallOriginal([&] {
        for (const OfTypeInput& in : inputs) {
            const uint8_t* self = in.selfStatic != 0 ? reinterpret_cast<const uint8_t*>(in.selfStatic)
                                                     : OriginalTypeBlock(in.self);
            const uint8_t* type = OriginalTypeBlock(in.type);
            original.push_back(reinterpret_cast<OfTypeFn>(kOfType)(self, nullptr, type,
                                   in.checkForNonSprites, in.noNonSprites)
                & 0xFF);
        }
    });

    for (size_t i = 0; i < inputs.size(); ++i) {
        ctx.SetInputs(DescribeOfTypeInput(inputs[i]));
        const CAIObjectType* self = inputs[i].selfStatic != 0 ? OursStaticType(inputs[i].selfStatic)
                                                              : OursTypeBlock(inputs[i].self);
        CAIObjectType* type = OursTypeBlock(inputs[i].type);
        const int32_t ours = self->OfType(*type, inputs[i].checkForNonSprites, inputs[i].noNonSprites) ? 1 : 0;
        ctx.CountInputs(1);
        oracle::Compare(ctx, original[i], ours);
    }
}

// ---------------------------------------------------------------------------
// ai/read_type

// CAIObjectType::Read(CString sData) (0x40D450), `ret 4` at 0x40D6F4:
// __thiscall; the CString by value is the 4-byte data pointer the callee also
// hands to CAIUtil::ReadBetween (0x421390) by reference, so the case passes
// the data pointer of a fresh original CString (0x7FCC88) it then leaks. The
// body runs _sscanf with the original's format strings 0x8A6534 ("%ld" x13 and
// a literal " [%d.%d.%d.%d]") and 0x8A652C ("%d %d"), CRect::NormalizeRect
// 0x802641, and only writes CAIObjectType fields. Both sides start as a zeroed
// block with a constructed name CString at +0; ours is a CAIObjectType built
// in zeroed storage so the location members the function does not write stay
// zero like the original's block.
//
// Ours is compared through its members, not as raw bytes: our CAIObjectType is
// not byte-identical to the original's (the exe's instance sits at +0xA, i.e.
// its header is 2-byte packed, while ours follows the default 4-byte alignment
// and puts it at +0xC), and the case cares about the values, not the layout.
// Every spec carries all thirteen leading numbers: with fewer, both bodies read
// an uninitialized local. A quoted name always carries its two trailing
// numbers, because with none the second _sscanf leaves those locals
// uninitialized. The geometry tails that used to differ (height 0 is a rect in
// both bodies now; a point with x == 0 or y == 0 is a point in both now) are
// the regression test for the fix and are recorded in docs/evidence/40D450.md.
using ReadTypeFn = void(__fastcall*)(void* self, void* edx, const char* data);
constexpr uintptr_t kReadType = 0x40D450;

uint8_t* OriginalReadTypeBlock()
{
    uint8_t* at = OriginalBlock(kTypeBlockSize);
    std::memcpy(at, OriginalString(""), 4);
    return at;
}

// The same fields read through our members, so the comparison is of the values
// the port's code sees rather than of a second copy of the layout.
std::string DescribeOursReadTypeFields(const CAIObjectType& type)
{
    std::string text = "ea " + std::to_string(type.m_nEnemyAlly) + " general " + std::to_string(type.m_nGeneral)
        + " race " + std::to_string(type.m_nRace) + " subrace " + std::to_string(type.m_nSubRace) + " class "
        + std::to_string(type.m_nClass) + " instance " + std::to_string(type.m_nInstance) + " special";
    for (int i = 0; i < 5; ++i) {
        text += " " + std::to_string(type.m_SpecialCase[i]);
    }
    text += " specific " + std::to_string(type.m_nSpecific) + " gender " + std::to_string(type.m_nGender)
        + " alignment " + std::to_string(type.m_nAlignment) + " avclass " + std::to_string(type.m_nAvClass)
        + " classmask " + std::to_string(type.m_nClassMask) + " location "
        + std::to_string(type.m_nLocationType);
    if (type.m_nLocationType == CAIOBJECTTYPE_LOCATION_TYPE_POINT) {
        text += " point (" + std::to_string(type.m_ptCenter.x) + "," + std::to_string(type.m_ptCenter.y)
            + ") radius " + std::to_string(type.m_nRadius);
    } else if (type.m_nLocationType == CAIOBJECTTYPE_LOCATION_TYPE_RECT) {
        text += " rect (" + std::to_string(type.m_rect.left) + "," + std::to_string(type.m_rect.top) + ","
            + std::to_string(type.m_rect.right) + "," + std::to_string(type.m_rect.bottom) + ")";
    }
    return text;
}

std::string DescribeReadTypeFields(const uint8_t* at)
{
    std::string text = "ea " + std::to_string(at[4]) + " general " + std::to_string(at[5]) + " race "
        + std::to_string(at[6]) + " subrace " + std::to_string(at[7]) + " class " + std::to_string(at[8])
        + " instance " + std::to_string(Get<int32_t>(at + 0xA)) + " special";
    for (int i = 0; i < 5; ++i) {
        text += " " + std::to_string(at[0xE + i]);
    }
    text += " specific " + std::to_string(at[0x13]) + " gender " + std::to_string(at[0x14]) + " alignment "
        + std::to_string(at[0x15]) + " avclass " + std::to_string(at[0x16]) + " classmask "
        + std::to_string(Get<int32_t>(at + 0x18)) + " location "
        + std::to_string(Get<int32_t>(at + 0x1C));
    const int32_t location = Get<int32_t>(at + 0x1C);
    if (location == CAIOBJECTTYPE_LOCATION_TYPE_POINT) {
        text += " point (" + std::to_string(Get<int32_t>(at + 0x20)) + ","
            + std::to_string(Get<int32_t>(at + 0x24)) + ") radius " + std::to_string(Get<int32_t>(at + 0x28));
    } else if (location == CAIOBJECTTYPE_LOCATION_TYPE_RECT) {
        text += " rect (" + std::to_string(Get<int32_t>(at + 0x2C)) + ","
            + std::to_string(Get<int32_t>(at + 0x30)) + "," + std::to_string(Get<int32_t>(at + 0x34))
            + "," + std::to_string(Get<int32_t>(at + 0x38)) + ")";
    }
    return text;
}

// The thirteen leading numbers in the format's order: enemy/ally, general,
// race, class, specific, gender, alignment, subrace, then the five special
// cases.
std::string TypeNumbers(int32_t enemyAlly, int32_t general, int32_t race, int32_t cls, int32_t specific,
    int32_t gender, int32_t alignment, int32_t subRace, int32_t sc0, int32_t sc1, int32_t sc2, int32_t sc3,
    int32_t sc4)
{
    return std::to_string(enemyAlly) + " " + std::to_string(general) + " " + std::to_string(race) + " "
        + std::to_string(cls) + " " + std::to_string(specific) + " " + std::to_string(gender) + " "
        + std::to_string(alignment) + " " + std::to_string(subRace) + " " + std::to_string(sc0) + " "
        + std::to_string(sc1) + " " + std::to_string(sc2) + " " + std::to_string(sc3) + " "
        + std::to_string(sc4);
}

void ReadType(CaseContext& ctx)
{
    const std::string zero13 = TypeNumbers(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    std::vector<std::string> specs;
    // No geometry: the four geometry locals stay at their -1 sentinels.
    specs.push_back(zero13);
    // A point: x and y are parsed, y is scaled by 4/3, width is the radius.
    specs.push_back(zero13 + " [30.40]");
    specs.push_back(zero13 + " [1000.2000.-5.-6]");
    // 0x40D5FA accepts x >= 0 && y >= 0, so an axis of 0 is a point.
    specs.push_back(zero13 + " [0.40]");
    specs.push_back(zero13 + " [30.0]");
    specs.push_back(zero13 + " [0.0]");
    // Rectangles: y and height scale by 4/3, NormalizeRect orders both axes.
    specs.push_back(zero13 + " [10.20.30.40]");
    specs.push_back(zero13 + " [30.40.10.20]");
    specs.push_back(zero13 + " [10.20.10.40]");
    specs.push_back(zero13 + " [-10.20.30.40]");
    specs.push_back(zero13 + " [10.-20.30.40]");
    specs.push_back(zero13 + " [-30.40.10.20]");
    specs.push_back(zero13 + " [1000.2000.3000.4000]");
    // 0x40D575 accepts height >= 0, so a zero height is a rect, not a point.
    specs.push_back(zero13 + " [0.0.0.0]");
    specs.push_back(zero13 + " [10.20.30.0]");
    specs.push_back(zero13 + " [-10.20.5.0]");
    // Short and malformed geometry tails: three bracket numbers, a missing
    // closing bracket, a missing opening bracket, and trailing junk.
    specs.push_back(zero13 + " [1.2.3]");
    specs.push_back(zero13 + " [1.2.3.4");
    specs.push_back(zero13 + " [30.40");
    specs.push_back(zero13 + " [1.2.3.4.5]");
    specs.push_back(zero13 + "30.40");
    specs.push_back(zero13 + " junk");
    // BYTE truncation of the thirteen values.
    specs.push_back(TypeNumbers(-1, 300, 256, 255, -1, 0, 300, 256, 255, -1, 0, 0, 0));
    specs.push_back(TypeNumbers(255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255));
    specs.push_back(TypeNumbers(256, 256, 256, 256, 256, 256, 256, 256, 256, 256, 256, 256, 256));
    specs.push_back(TypeNumbers(-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1));
    specs.push_back(TypeNumbers(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13));
    // Subrace: 0xFF (and the values whose low byte is 0xFF) fold to 0.
    specs.push_back(TypeNumbers(0, 0, 0, 0, 0, 0, 0, 255, 0, 0, 0, 0, 0));
    specs.push_back(TypeNumbers(0, 0, 0, 0, 0, 0, 0, 511, 0, 0, 0, 0, 0));
    specs.push_back(TypeNumbers(0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 0, 0, 0));
    specs.push_back(TypeNumbers(0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0));
    // Quoted names, with the avclass and class mask read from the remainder
    // after the closing quote.
    specs.push_back(zero13 + " [30.40] \"Fighter\" 0 0");
    specs.push_back(zero13 + " [10.20.30.40] \"The Fighter\" 1 2");
    specs.push_back(zero13 + " [30.40] \"\" 0 0");
    specs.push_back(zero13 + " [30.40] \"Fighter\" 300 -1");
    specs.push_back(zero13 + " [30.40] \"Fighter\" -1 300");
    specs.push_back(zero13 + " [30.40] \"Fighter\" 4096 -4096");
    specs.push_back(zero13 + " [30.40] \"Fighter\" 2147483647 -2147483647");
    specs.push_back(zero13 + " [30.40] \"A name with many spaces in it\" 0 0");
    // A quote without its closing one: ReadBetween returns early without
    // rewriting the string, so the second _sscanf re-reads the first two
    // numbers.
    specs.push_back(zero13 + " [30.40] \"Fighter 0 0");
    // Name absent: the second _sscanf reads the first two of the thirteen
    // numbers, not the trailing ones.
    specs.push_back(TypeNumbers(4, 1, 2, 0, 3, 0, 9, 0, 0, 0, 0, 0, 0));
    specs.push_back(zero13 + " [30.40] 5 6");
    // Odd whitespace: extra and leading spaces and tabs all match the format's
    // blanks.
    specs.push_back("   0   0 0 0 0 0 0 0 0 0 0 0 0");
    specs.push_back("0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0 [30.40]\t\"Fighter\"\t0\t0");
    specs.push_back(zero13 + "   [30.40]   \"Fighter\"   0   0");

    std::vector<std::string> original;
    ctx.SetInputs("building the original's types");
    ctx.CallOriginal([&] {
        for (const std::string& spec : specs) {
            uint8_t* block = OriginalReadTypeBlock();
            const void* cstring = OriginalString(spec);
            reinterpret_cast<ReadTypeFn>(kReadType)(block, nullptr,
                *reinterpret_cast<const char* const*>(cstring));
            original.push_back(DescribeReadTypeFields(block) + " name \""
                + std::string(*reinterpret_cast<const char* const*>(block)) + "\"");
        }
    });

    for (size_t i = 0; i < specs.size(); ++i) {
        ctx.SetInputs("spec \"" + specs[i] + "\"");
        CAIObjectType* ours = OursTypeBlock(TypeFields {});
        ours->Read(CString(specs[i].c_str()));
        const std::string text = DescribeOursReadTypeFields(*ours) + " name \""
            + std::string((LPCSTR)ours->m_sName) + "\"";
        ctx.CountInputs(1);
        oracle::Compare(ctx, original[i], text);
    }
}

// ---------------------------------------------------------------------------
// ai/can_speak

// CGameSprite::CanSpeak(BOOL ignoreDeath, BOOL ignoreSilence) (0x7010A0):
// __thiscall, `ret 8`. Reads the three active flags (+0x50A6/+0x50AA/+0x50AE),
// the general state (+0x920), the animation id (m_animation.m_animation at
// +0x50F0, the id at +4), 0x724C, the id (+0x5C) and the spell-states bitset at
// +0xA0C (0x4C4BF0 is std::bitset<256>::test; SPLSTATE_HOPELESSNESS 0,
// SPLSTATE_HELD 7 and SPLSTATE_OTILUKES_RESILIENT_SPHERE 21 all live in its
// low dword), and the game's cutScene (+0x43E6), m_nTimeStop (+0x4B40) and
// m_nTimeStopCaster (+0x4B44). The body writes nothing. Ours is zeroed
// CGameSprite storage with the same members set.
using CanSpeakFn = int32_t(__fastcall*)(void* self, void* edx, int32_t ignoreDeath, int32_t ignoreSilence);
constexpr uintptr_t kCanSpeak = 0x7010A0;
constexpr size_t kCanSpeakSpriteSize = 0x7260;
constexpr size_t kCanSpeakGameSize = 0x4B50;
constexpr size_t kSpeakActiveOffset = 0x50A6;
constexpr size_t kSpeakActiveAIOffset = 0x50AA;
constexpr size_t kSpeakActiveImprisonmentOffset = 0x50AE;
constexpr size_t kSpeakGeneralStateOffset = 0x920;
constexpr size_t kSpeakSpellStatesOffset = 0xA0C;
constexpr size_t kSpeakAnimationPointerOffset = 0x50F0;
constexpr size_t kSpeakAllowDialogInterruptOffset = 0x724C;
constexpr size_t kSpeakSpriteIdOffset = 0x5C;
constexpr size_t kSpeakCutSceneOffset = 0x43E6;
constexpr size_t kSpeakTimeStopOffset = 0x4B40;
constexpr size_t kSpeakTimeStopCasterOffset = 0x4B44;

struct SpeakInput {
    int32_t active;
    int32_t activeAI;
    int32_t activeImprisonment;
    uint32_t generalState;
    uint32_t spellStates; // low dword of the bitset: bits 0, 7 and 21
    uint32_t animationId;
    int32_t cutScene;
    int32_t timeStop;
    int32_t timeStopCaster;
    int32_t spriteId;
    int32_t allowDialogInterrupt;
    int32_t ignoreDeath;
    int32_t ignoreSilence;
};

// An input that passes every gate.
SpeakInput BaseSpeak()
{
    SpeakInput in = {};
    in.active = 1;
    in.activeAI = 1;
    in.activeImprisonment = 1;
    in.allowDialogInterrupt = 1;
    return in;
}

// Each gate in turn (the active trio, cutScene, silence, sleep against the
// animation id, the three death bits, helplessness, the three spell states,
// time stop against the id, the dialog-interrupt flag and charmed), then
// --iterations random inputs over the same fields. The returned BOOL is
// compared, and the body writes nothing, so the seeded sprite and game blocks
// must come back byte for byte (the cut scene short-circuits every later gate
// to TRUE; charmed sits last).
void CanSpeakCase(CaseContext& ctx)
{
    OurChitinReset reset;

    uint8_t* sprite = nullptr;
    uint8_t* originalAnimation = nullptr;
    uint8_t* game = nullptr;
    ctx.SetInputs("allocating the original's sprite, animation and game");
    ctx.CallOriginal([&] {
        sprite = OriginalBlock(kCanSpeakSpriteSize);
        originalAnimation = OriginalBlock(8);
        game = OriginalGame(kCanSpeakGameSize);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);
    auto* oursAnimation = static_cast<unsigned char*>(::operator new(8));
    std::memset(oursAnimation, 0, 8);
    ours->m_animation.m_animation = reinterpret_cast<CGameAnimationType*>(oursAnimation);
    CInfGame* oursGame = OursGame();
    // The body writes nothing: the seeded sprite and game blocks must come
    // back byte for byte.
    std::vector<uint8_t> spriteBefore(kCanSpeakSpriteSize);
    std::vector<uint8_t> gameBefore(kCanSpeakGameSize);

    auto check = [&](const SpeakInput& in) {
        ctx.SetInputs("CanSpeak(ignoreDeath " + std::to_string(in.ignoreDeath) + ", ignoreSilence "
            + std::to_string(in.ignoreSilence) + "): active " + std::to_string(in.active) + "/"
            + std::to_string(in.activeAI) + "/" + std::to_string(in.activeImprisonment) + ", state "
            + std::to_string(in.generalState) + ", spell states " + std::to_string(in.spellStates) + ", animation "
            + std::to_string(in.animationId) + ", cut scene " + std::to_string(in.cutScene) + ", time stop "
            + std::to_string(in.timeStop) + "/" + std::to_string(in.timeStopCaster) + ", id "
            + std::to_string(in.spriteId) + ", dialog interrupt " + std::to_string(in.allowDialogInterrupt));

        std::memset(sprite, 0, kCanSpeakSpriteSize);
        Put<int32_t>(sprite + kSpeakActiveOffset, in.active);
        Put<int32_t>(sprite + kSpeakActiveAIOffset, in.activeAI);
        Put<int32_t>(sprite + kSpeakActiveImprisonmentOffset, in.activeImprisonment);
        Put<uint32_t>(sprite + kSpeakGeneralStateOffset, in.generalState);
        Put<uint32_t>(sprite + kSpeakSpellStatesOffset, in.spellStates);
        Put<int32_t>(sprite + kSpeakSpriteIdOffset, in.spriteId);
        Put<uint8_t>(sprite + kSpeakAllowDialogInterruptOffset, static_cast<uint8_t>(in.allowDialogInterrupt));
        std::memset(originalAnimation, 0, 8);
        Put<uint16_t>(originalAnimation + 4, static_cast<uint16_t>(in.animationId));
        Put<uint32_t>(sprite + kSpeakAnimationPointerOffset, Address(originalAnimation));
        Put<int32_t>(game + kSpeakCutSceneOffset, in.cutScene);
        Put<int32_t>(game + kSpeakTimeStopOffset, in.timeStop);
        Put<int32_t>(game + kSpeakTimeStopCasterOffset, in.timeStopCaster);
        std::memcpy(spriteBefore.data(), sprite, kCanSpeakSpriteSize);
        std::memcpy(gameBefore.data(), game, kCanSpeakGameSize);
        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            originalResult = reinterpret_cast<CanSpeakFn>(kCanSpeak)(sprite, nullptr, in.ignoreDeath, in.ignoreSilence);
        });
        const bool nothingWritten = std::memcmp(spriteBefore.data(), sprite, kCanSpeakSpriteSize) == 0
            && std::memcmp(gameBefore.data(), game, kCanSpeakGameSize) == 0;

        ours->m_active = in.active;
        ours->m_activeAI = in.activeAI;
        ours->m_activeImprisonment = in.activeImprisonment;
        ours->m_derivedStats.m_generalState = in.generalState;
        ours->m_derivedStats.m_spellStates.reset();
        ours->m_derivedStats.m_spellStates.set(
            static_cast<size_t>(SPLSTATE_HOPELESSNESS), (in.spellStates & 0x1u) != 0);
        ours->m_derivedStats.m_spellStates.set(static_cast<size_t>(SPLSTATE_HELD), (in.spellStates & 0x80u) != 0);
        ours->m_derivedStats.m_spellStates.set(
            static_cast<size_t>(SPLSTATE_OTILUKES_RESILIENT_SPHERE), (in.spellStates & 0x200000u) != 0);
        Put<uint16_t>(oursAnimation + 4, static_cast<uint16_t>(in.animationId));
        ours->m_bAllowDialogInterrupt = static_cast<BOOLEAN>(in.allowDialogInterrupt != 0);
        ours->m_id = in.spriteId;
        oursGame->m_gameSave.m_cutScene = in.cutScene;
        oursGame->m_nTimeStop = in.timeStop;
        oursGame->m_nTimeStopCaster = in.timeStopCaster;
        const BOOL oursResult = ours->CanSpeak(in.ignoreDeath, in.ignoreSilence);
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, static_cast<int32_t>(oursResult));
        oracle::Compare(ctx, std::string("nothing written"),
            nothingWritten ? std::string("nothing written") : std::string("a byte changed"));
    };

    std::vector<SpeakInput> inputs;
    auto add = [&](const SpeakInput& in) { inputs.push_back(in); };

    // The active trio: any zero returns 0 before anything else.
    for (int32_t mask = 0; mask < 8; ++mask) {
        SpeakInput in = BaseSpeak();
        in.active = (mask & 1) != 0;
        in.activeAI = (mask & 2) != 0;
        in.activeImprisonment = (mask & 4) != 0;
        add(in);
    }

    // cutScene is compared to 1 exactly and short-circuits to TRUE; 2 does not.
    for (int32_t cutScene = 0; cutScene <= 2; ++cutScene) {
        SpeakInput in = BaseSpeak();
        in.cutScene = cutScene;
        add(in);
    }
    {
        SpeakInput in = BaseSpeak();
        in.cutScene = 1;
        in.generalState = STATE_SILENCED | STATE_DEAD;
        in.allowDialogInterrupt = 0;
        add(in);
    }

    // Silence and the sleeping gate against the animation id (only
    // 0x4000..0x4FFF with the id past 0x43FF passes).
    for (int32_t ignoreSilence = 0; ignoreSilence <= 1; ++ignoreSilence) {
        const uint32_t silencedStates[] = { 0, STATE_SILENCED, STATE_SILENCED | STATE_DEAD };
        for (uint32_t generalState : silencedStates) {
            SpeakInput in = BaseSpeak();
            in.ignoreSilence = ignoreSilence;
            in.ignoreDeath = 1;
            in.generalState = generalState;
            add(in);
        }
    }
    const uint32_t animationIds[] = { 0x0000, 0x3FFF, 0x4000, 0x43FF, 0x4400, 0x4FFF, 0x5000, 0xFFFF };
    const uint32_t sleepingStates[] = { 0, STATE_SLEEPING, STATE_SLEEPING | STATE_SILENCED };
    for (uint32_t animationId : animationIds) {
        for (uint32_t generalState : sleepingStates) {
            SpeakInput in = BaseSpeak();
            in.ignoreSilence = 1;
            in.generalState = generalState;
            in.animationId = animationId;
            add(in);
        }
    }

    // The three death bits, helplessness and charmed, with and without the
    // matching ignore flag.
    const uint32_t combatStates[] = { 0, STATE_DEAD, STATE_STONE_DEATH, STATE_FROZEN_DEATH, STATE_DEAD | STATE_STONE_DEATH,
        STATE_DEAD | STATE_FROZEN_DEATH, STATE_HELPLESS, STATE_CHARMED, STATE_HELPLESS | STATE_CHARMED };
    for (int32_t ignoreDeath = 0; ignoreDeath <= 1; ++ignoreDeath) {
        for (uint32_t generalState : combatStates) {
            SpeakInput in = BaseSpeak();
            in.ignoreDeath = ignoreDeath;
            in.generalState = generalState;
            add(in);
        }
    }

    // The three spell states the body tests, alone and combined.
    for (int32_t mask = 0; mask < 8; ++mask) {
        SpeakInput in = BaseSpeak();
        if ((mask & 1) != 0) {
            in.spellStates |= 0x1u;
        }
        if ((mask & 2) != 0) {
            in.spellStates |= 0x80u;
        }
        if ((mask & 4) != 0) {
            in.spellStates |= 0x200000u;
        }
        add(in);
    }

    // Time stop: only a non-zero timer whose caster is another sprite blocks.
    const int32_t casters[] = { 0, 5, 6 };
    for (int32_t timeStop = 0; timeStop <= 2; ++timeStop) {
        for (int32_t timeStopCaster : casters) {
            SpeakInput in = BaseSpeak();
            in.spriteId = 5;
            in.timeStop = timeStop;
            in.timeStopCaster = timeStopCaster;
            add(in);
        }
    }

    // The dialog-interrupt flag and charmed returning !charmed.
    for (int32_t allowDialogInterrupt = 0; allowDialogInterrupt <= 1; ++allowDialogInterrupt) {
        SpeakInput in = BaseSpeak();
        in.allowDialogInterrupt = allowDialogInterrupt;
        add(in);
    }
    {
        SpeakInput in = BaseSpeak();
        in.generalState = STATE_CHARMED;
        add(in);
    }

    for (const SpeakInput& in : inputs) {
        check(in);
    }

    uint64_t state = ctx.seed ^ 0x7010A0ull;
    oracle::RandomGen<uint32_t> bits(oracle::SplitMix64(&state));
    auto between = [&](int32_t lo, int32_t hi) {
        return static_cast<int32_t>(lo + static_cast<int32_t>(*bits.Next() % static_cast<uint32_t>(hi - lo + 1)));
    };
    const uint32_t statePool[] = { 0, STATE_SILENCED, STATE_SLEEPING, STATE_DEAD, STATE_STONE_DEATH, STATE_FROZEN_DEATH,
        STATE_HELPLESS, STATE_CHARMED, STATE_SILENCED | STATE_SLEEPING, STATE_DEAD | STATE_STONE_DEATH | STATE_FROZEN_DEATH,
        0xFFFFFFFFu };
    const uint32_t spellPool[] = { 0, 0x1u, 0x80u, 0x200000u, 0x200081u, 0x200001u, 0x81u, 0x200000u | 0x81u };
    for (int i = 0; i < ctx.iterations; ++i) {
        SpeakInput in = BaseSpeak();
        in.active = between(0, 1);
        in.activeAI = between(0, 1);
        in.activeImprisonment = between(0, 1);
        in.generalState = statePool[between(0, static_cast<int32_t>(sizeof(statePool) / sizeof(statePool[0])) - 1)];
        in.spellStates = spellPool[between(0, static_cast<int32_t>(sizeof(spellPool) / sizeof(spellPool[0])) - 1)];
        in.animationId = animationIds[between(0, static_cast<int32_t>(sizeof(animationIds) / sizeof(animationIds[0])) - 1)];
        in.cutScene = between(0, 2);
        in.timeStop = between(0, 1);
        in.timeStopCaster = between(0, 6);
        in.spriteId = between(0, 6);
        in.allowDialogInterrupt = between(0, 1);
        in.ignoreDeath = between(0, 1);
        in.ignoreSilence = between(0, 1);
        check(in);
    }
}

}

ORACLE_CASE("ai/global_variable", GlobalVariable);
ORACLE_CASE("ai/closer_dest_pt", CloserDestPt);
ORACLE_CASE("ai/decode", Decode);
ORACLE_CASE("ai/named_add_key", NamedAddKey);
ORACLE_CASE("ai/door_blocker_points", DoorBlockerPoints);
ORACLE_CASE("ai/decode_spell", DecodeSpellCase);
ORACLE_CASE("ai/of_type", OfType);
ORACLE_CASE("ai/read_type", ReadType);
ORACLE_CASE("ai/can_speak", CanSpeakCase);

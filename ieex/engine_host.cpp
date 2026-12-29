// The IWD2EE rules runtime inside the engine (IWD2R_IWD2EE): the seam
// handlers src/Iwd2eeSeam.h declares, the engine functions the Lua may call
// by exe address, and the exe globals it reads.
//
// The start-up order, the two Lua states and the opcode are IEex's
// (IEex_Core_Patch.lua, IEex_Opcode_Patch.lua, by Bubb and the IWD2EE team;
// docs/THIRD_PARTY.md); no code is copied.
#include <bitset>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <set>
#include <string>
#include <vector>

#include <SDL3/SDL_filesystem.h>

#include "Iwd2eeSeam.h"
#include "Iwd2eeUi.h"

#include "C2DArray.h"
#include "CAIAction.h"
#include "CAIScriptFile.h"
#include "CBaldurChitin.h"
#include "CBaldurEngine.h"
#include "CDerivedStats.h"
#include "CDimm.h"
#include "CGameArea.h"
#include "CGameEffect.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CGameStatic.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CResItem.h"
#include "CResUI.h"
#include "CScreenCharacter.h"
#include "CScreenCreateChar.h"
#include "CVariableHash.h"
#include "CtrlAltDelete.h"
#include "IcewindMisc.h"
#include "ieex/engine_host.h"
#include "ieex/runtime.h"
#include "platform/script.h"

namespace iwd2ee {

thread_local bool t_originalUsable = false;
thread_local bool t_originalFeat = false;

namespace {

    using iwd2r::ieex::Addr;
    using iwd2r::ieex::find_class;
    using iwd2r::ieex::LogEntry;
    using iwd2r::ieex::Options;
    using iwd2r::ieex::Runtime;
    using iwd2r::ieex::type_desc;
    using iwd2r::ieex::TypeKey;
    using Args = Runtime::Args;

    Options g_options;
    // Never destroyed: the game thread may still be in a seam when the
    // process ends, and the objects the Lua made need the engine to go.
    Runtime* g_runtime = nullptr;
    bool g_asyncReady = false;
    // The functions of opcodes 500 and 502, and the rules run on every tick
    // or new effect, whose results were compared in the engine's own state
    // (tools/iwd2ee_rules.py has a case for each); the others stay inert.
    // IWD2R_IWD2EE_OPCODES=all runs every one (to find what is missing),
    // none keeps all of them inert.
    const char* const kReadyFunctions[] = {
        "B3FEAT",
        "EXAPPLSP",
        "EXBUTTON",
        "EXCHARGE",
        "EXDAMAGE",
        "EXEFFMOD",
        "EXEMPSPL",
        "EXEXTSPL",
        "EXFORCDI",
        "EXITMFLG",
        "EXLNGAOE",
        "EXMASSPL",
        "EXMAXSPL",
        "EXMETALV",
        "EXMETAMA",
        "EXMODMEM",
        "EXPERSPL",
        "EXPRINTO",
        "EXQUISPL",
        "EXSAFSPL",
        "EXSEARCH",
        "EXSPLDEF",
        "EXVISEFF",
        "EXWIDSPL",
        "IEex_EvaluatePermanentRepeatingEffects",
        "IEex_ExtraAttacks",
        "IEex_HeightMod",
        "MEACTIVA",
        "MEACTSPL",
        "MEACVTYP",
        "MEAILCO2",
        "MEAILCON",
        "MEAMBIDE",
        "MEAOESP2",
        "MEAPRBON",
        "MEARCAEV",
        "MEAREAGL",
        "MEARMARC",
        "MEARMMA2",
        "MEARMMAS",
        "MEATKSAV",
        "MEBARBDR",
        "MEBARBMV",
        "MEBARCAS",
        "MEBARRA2",
        "MEBARRAG",
        "MEBASEAM",
        "MEBASEAN",
        "MEBATSNG",
        "MEBLARV",
        "MEBLEED",
        "MEBLEEDW",
        "MEBLINK",
        "MEBOULDR",
        "MEBOULSH",
        "MEBRDSE2",
        "MEBRDSEQ",
        "MEBUFFCA",
        "MEBUFFRC",
        "MECHAIN2",
        "MECHAOCA",
        "MECIRCLE",
        "MECLEARA",
        "MECLONE",
        "MECLONE2",
        "MECLONE3",
        "MECLSCAS",
        "MECLSNAM",
        "MECOFOR2",
        "MECOFORC",
        "MECOPYEQ",
        "MECOPYS2",
        "MECOPYSP",
        "MECOUNTE",
        "MECRIT",
        "MECRITIM",
        "MECRWEAP",
        "MECSCORC",
        "MECURERM",
        "MEDAMPRC",
        "MEDAMSLV",
        "MEDARKNE",
        "MEDARKSP",
        "MEDEATYP",
        "MEDEFLEC",
        "MEDLGTOK",
        "MEDRAGPA",
        "MEDRAGPR",
        "MEDUELCT",
        "MEEAFIEN",
        "MEENLARG",
        "MEERASEW",
        "MEERUPT",
        "MEETHERE",
        "MEEXHIT",
        "MEEXPERT",
        "MEFACE",
        "MEFEATSC",
        "MEFEINT",
        "MEFINDTR",
        "MEFISTWP",
        "MEFOOLSM",
        "MEFORCND",
        "MEGARGOS",
        "MEGARGOY",
        "MEGENTOE",
        "MEGENTOK",
        "MEGHOSTW",
        "MEGLOBEF",
        "MEGRAPPL",
        "MEGRVGLB",
        "MEHALFTH",
        "MEHARPYW",
        "MEHEALIN",
        "MEHFMDHP",
        "MEHGTMOD",
        "MEHGTST",
        "MEHIDDEN",
        "MEHIDECR",
        "MEHIDEPS",
        "MEIMBUAR",
        "MEIMBUEL",
        "MEIMBUS2",
        "MEIMBUSP",
        "MEIMPALA",
        "MEIMPTWF",
        "MEINTERA",
        "MEINTERI",
        "MEITMUSE",
        "MEJUMPST",
        "MEKAERVA",
        "MEKEEPHP",
        "MEKENSE2",
        "MEKENSEI",
        "MEKILLSP",
        "MEKITSPL",
        "MEKNOCKD",
        "MEKNOCKF",
        "MELIGROD",
        "MELINESP",
        "MELINKST",
        "MELRNALL",
        "MEMAGOCR",
        "MEMARKCR",
        "MEMENDIN",
        "MEMETAGL",
        "MEMIRRIM",
        "MEMODDTP",
        "MEMODDUR",
        "MEMODFEA",
        "MEMODOFF",
        "MEMODSKL",
        "MEMODSTA",
        "MEMONKAN",
        "MEMOONBL",
        "MEMOVSPL",
        "MENOINID",
        "MENOTEL",
        "MENOTHIN",
        "MENPCXP",
        "MEOFFANI",
        "MEONCAST",
        "MEONHIT",
        "MEONREST",
        "MEONSONG",
        "MEOP130",
        "MEOP16",
        "MEOP40",
        "MEOP408",
        "MEOP415",
        "MEOP427",
        "MEOPCSPL",
        "MEPALSPL",
        "MEPANIC",
        "MEPERFEC",
        "MEPICKP2",
        "MEPOLYBA",
        "MEPOLYBL",
        "MEPOLYMO",
        "MEPRISWL",
        "MEPROJCS",
        "MEPROJI2",
        "MEPROJIE",
        "MEPROJIM",
        "MEPROJIS",
        "MEPSTACK",
        "MEPSTAIR",
        "MEQUABIL",
        "MEQUIPLE",
        "MEQUIVNO",
        "MEQUIVPA",
        "MERACESP",
        "MERAGE",
        "MERAGEST",
        "MERAISED",
        "MERAPREL",
        "MEREANIM",
        "MERECACT",
        "MERECALL",
        "MERECTSP",
        "MEREMOPC",
        "MEREMSSE",
        "MEREND",
        "MEREPERM",
        "MEREPLIT",
        "MERESCON",
        "MERESTOR",
        "MERESTRE",
        "MEREVGRV",
        "MERNWEAP",
        "MEROTATE",
        "MESAFESP",
        "MESANCTI",
        "MESANCTU",
        "MESETAPR",
        "MESETGLB",
        "MESETTRP",
        "MESHLDF2",
        "MESHLDFO",
        "MESIMUL2",
        "MESIMULA",
        "MESKLPTC",
        "MESMITE",
        "MESMITEH",
        "MESOULB2",
        "MESOULBI",
        "MESPELL",
        "MESPIN",
        "MESPLAP2",
        "MESPLATK",
        "MESPLOPP",
        "MESPLPR2",
        "MESPLPRT",
        "MESPLSAV",
        "MESPLSE2",
        "MESPLSEQ",
        "MESPLSTF",
        "MESPLSTS",
        "MESTATEI",
        "MESTATES",
        "MESTATPR",
        "MESTATRO",
        "MESTATSC",
        "MESTATSP",
        "MESTEALE",
        "MESTOV1",
        "MESUCREA",
        "MESUMCAS",
        "MESUMDLG",
        "MESUMMOD",
        "MESVVTYP",
        "MESWTARG",
        "MESYMPAT",
        "METELATO",
        "METELEBL",
        "METELEFI",
        "METELGWK",
        "METELMOA",
        "METELMOV",
        "METIMELG",
        "METIMESL",
        "METIMETR",
        "METIRELE",
        "METORNAD",
        "METORNAT",
        "METOUGHN",
        "METRANST",
        "METRPCAS",
        "METSTOPA",
        "METURNUN",
        "METWDEF2",
        "METWDEFE",
        "MEUNSTUC",
        "MEWEPENC",
        "MEWEPFLG",
        "MEWHIRLA",
        "MEWINGBU",
        "MEWOFOR2",
        "MEWOFORC",
        "MEWOFOST",
        "MEXPBALA",
        "USDLVMOD",
        "USES025",
        "USWI252",
        "USWI706",
        "USWI858",
    };

    // ready, all or none (IWD2R_IWD2EE_OPCODES); none also stops the rules'
    // seams, so a save goes through the engine as in the vanilla game.
    const std::string& Mode()
    {
        static const char* const env = std::getenv("IWD2R_IWD2EE_OPCODES");
        // Never destroyed, as g_runtime.
        static const std::string& mode = *new std::string(env == nullptr ? "ready" : env);
        return mode;
    }

    std::string Lower(std::string s)
    {
        for (char& c : s)
            c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        return s;
    }

    // The entry of `folder` with that name in any case; empty when none.
    std::string FindEntry(const std::string& folder, const std::string& name)
    {
        std::error_code ec;
        for (const auto& e : std::filesystem::directory_iterator(folder, ec)) {
            if (Lower(e.path().filename().string()) == Lower(name)) {
                return e.path().string();
            }
        }
        return std::string();
    }

    std::uint32_t Arg(const Args& a, std::size_t i) { return i < a.size() ? a[i] : 0u; }

    // The live T a view address stands for (Vas::object_at). nullptr, logged,
    // when the address is no view, or names something that is not a T.
    template <class T>
    T* Object(Runtime& r, Addr a, const char* what)
    {
        T* p = r.vas().object_at<T>(a);
        if (p == nullptr) {
            r.log().note("call-argument", what, "not the address of a live object of that class", r.site());
        }
        return p;
    }

    // Where the creature file keeps the ranks of a feat that has several
    // (the switches of 0x762890 and 0x762E20); 0 for the others.
    Addr FeatCountOffset(Addr feat)
    {
        static_assert(offsetof(CCreatureFileHeader, m_featBow) == 0x1D0 && offsetof(CCreatureFileHeader, m_featBastardSword) == 0x1E9,
            "the feats' ranks");
        static const std::map<Addr, Addr>& offsets = *new std::map<Addr, Addr> {
            { CGAMESPRITE_FEAT_ARMOR_PROF, 0x1DF }, { CGAMESPRITE_FEAT_ARMORED_ARCANA, 0x1DD },
            { CGAMESPRITE_FEAT_CLEAVE, 0x1DE }, { CGAMESPRITE_FEAT_EXOTIC_BASTARD, 0x1E9 },
            { CGAMESPRITE_FEAT_EXTRA_RAGE, 0x1E5 }, { CGAMESPRITE_FEAT_EXTRA_SHAPESHIFTING, 0x1E6 },
            { CGAMESPRITE_FEAT_EXTRA_SMITING, 0x1E7 }, { CGAMESPRITE_FEAT_EXTRA_TURNING, 0x1E8 },
            { CGAMESPRITE_FEAT_MARTIAL_AXE, 0x1D3 }, { CGAMESPRITE_FEAT_MARTIAL_BOW, 0x1D0 },
            { CGAMESPRITE_FEAT_MARTIAL_FLAIL, 0x1D5 }, { CGAMESPRITE_FEAT_MARTIAL_GREATSWORD, 0x1D9 },
            { CGAMESPRITE_FEAT_MARTIAL_HAMMER, 0x1D7 }, { CGAMESPRITE_FEAT_MARTIAL_LARGESWORD, 0x1DA },
            { CGAMESPRITE_FEAT_MARTIAL_POLEARM, 0x1D6 }, { CGAMESPRITE_FEAT_SIMPLE_CROSSBOW, 0x1D1 },
            { CGAMESPRITE_FEAT_SIMPLE_MACE, 0x1D4 }, { CGAMESPRITE_FEAT_SIMPLE_MISSILE, 0x1D2 },
            { CGAMESPRITE_FEAT_SIMPLE_QUARTERSTAFF, 0x1D8 }, { CGAMESPRITE_FEAT_SIMPLE_SMALLBLADE, 0x1DB },
            { CGAMESPRITE_FEAT_SPELL_FOCUS_ENCHANTMENT, 0x1E0 }, { CGAMESPRITE_FEAT_SPELL_FOCUS_EVOCATION, 0x1E1 },
            { CGAMESPRITE_FEAT_SPELL_FOCUS_NECROMANCY, 0x1E2 }, { CGAMESPRITE_FEAT_SPELL_FOCUS_TRANSMUTE, 0x1E3 },
            { CGAMESPRITE_FEAT_SPELL_PENETRATION, 0x1E4 }, { CGAMESPRITE_FEAT_TOUGHNESS, 0x1DC }
        };
        auto it = offsets.find(feat);
        return it == offsets.end() ? 0 : it->second;
    }

    CGameSprite* Sprite(Runtime& r, Addr a, const char* what)
    {
        CGameObject* pObject = Object<CGameObject>(r, a, what);
        CGameSprite* pSprite = nullptr;
        if (pObject != nullptr) {
            pSprite = dynamic_cast<CGameSprite*>(pObject);
            if (pSprite == nullptr) {
                r.log().note("call-argument", what, "the object is no creature", r.site());
            }
        }
        return pSprite;
    }

    CResRef ReadResRef(Runtime& r, Addr a)
    {
        // The Lua's block may end at a shorter name's terminator.
        RESREF res = {};
        for (int i = 0; i < RESREF_SIZE; i++) {
            res[i] = static_cast<BYTE>(r.vas().read8(a + i));
            if (res[i] == 0) {
                break;
            }
        }
        return CResRef(res);
    }

    CPoint ReadPoint(Runtime& r, Addr a)
    {
        return CPoint(static_cast<int>(r.vas().read32(a)), static_cast<int>(r.vas().read32(a + 4)));
    }

    // A CString passed by value: the Lua pushes its one dword, the text.
    CString TextArg(Runtime& r, Addr text) { return CString(r.vas().read_cstring(text).c_str()); }

    // `p`, made for the Lua's block at `at`, which becomes a view of it. The
    // block's end or the destructor call deletes it.
    template <class T>
    Addr Place(Runtime& r, Addr at, T* p, const char* what)
    {
        if (!r.vas().adopt(at, p, find_class(&TypeKey<T>::id), [p] { delete p; })) {
            delete p;
            r.log().note("call-argument", what, "not a block the Lua allocated", r.site());
            return 0;
        }
        return at;
    }

    // Constructs a CString in the Lua's four bytes at `at`
    // (~CString 0x7FCC1A or IEex_Free ends it).
    void PlaceString(Runtime& r, Addr at, const CString& s)
    {
        CString* p = new CString(s);
        if (!r.vas().adopt_typed(at, p, type_desc<CString>(), [p] { delete p; })) {
            delete p;
            r.log().note("call-argument", "CString result", "not a block the Lua allocated", r.site());
        }
    }

    Addr CheckItemUsable(Runtime& r, const Args& a, Addr ecx)
    {
        auto* pGame = Object<CInfGame>(r, ecx, "CInfGame::CheckIfSpriteCanUseItem");
        CGameSprite* pSprite = Sprite(r, Arg(a, 0), "CInfGame::CheckIfSpriteCanUseItem");
        auto* pItem = Object<CItem>(r, Arg(a, 1), "CInfGame::CheckIfSpriteCanUseItem");
        if (pGame == nullptr || pSprite == nullptr || pItem == nullptr) {
            return 0;
        }
        STRREF strError = r.vas().read32(Arg(a, 2));
        const BOOL bUsable = pGame->CheckIfSpriteCanUseItem(pSprite, pItem, &strError, static_cast<BOOL>(Arg(a, 3)));
        r.vas().write32(Arg(a, 2), strError);
        return static_cast<Addr>(bUsable);
    }

    // The engine functions the Lua calls by exe address. Arguments in C
    // order; `ecx` is `this`.
    void BindCalls(Runtime& rt)
    {
        // -- game objects

        rt.bind_call(0x599A50, "CGameObjectArray::GetShare", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pArray = Object<CGameObjectArray>(r, ecx, "CGameObjectArray::GetShare");
            if (pArray == nullptr) {
                return CGameObjectArray::BAD_INDEX;
            }
            CGameObject* pObject = nullptr;
            const BYTE rc = pArray->GetShare(static_cast<LONG>(static_cast<int>(Arg(a, 0))),
                static_cast<BYTE>(Arg(a, 1)), &pObject, Arg(a, 3));
            r.vas().write32(Arg(a, 2), r.vas().view_of(pObject));
            return rc;
        });
        rt.bind_call(0x599E70, "CGameObjectArray::ReleaseShare", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pArray = Object<CGameObjectArray>(r, ecx, "CGameObjectArray::ReleaseShare");
            return pArray == nullptr ? Addr(CGameObjectArray::BAD_INDEX)
                                     : pArray->ReleaseShare(static_cast<LONG>(static_cast<int>(Arg(a, 0))),
                                           static_cast<BYTE>(Arg(a, 1)), Arg(a, 2));
        });

        // -- resources

        rt.bind_call(0x786DF0, "CDimm::GetResObject", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pDimm = Object<CDimm>(r, ecx, "CDimm::GetResObject");
            return pDimm == nullptr ? 0
                                    : r.vas().view_of(pDimm->GetResObject(ReadResRef(r, Arg(a, 0)),
                                          static_cast<USHORT>(Arg(a, 1)), static_cast<BOOL>(Arg(a, 2))));
        });
        rt.bind_call(0x787CE0, "CDimm::ReleaseResObject", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pDimm = Object<CDimm>(r, ecx, "CDimm::ReleaseResObject");
            auto* pRes = Object<CRes>(r, Arg(a, 0), "CDimm::ReleaseResObject");
            if (pDimm != nullptr && pRes != nullptr) {
                pDimm->ReleaseResObject(pRes);
            }
            return 0;
        });
        rt.bind_call(0x77E610, "CRes::Request", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = Object<CRes>(r, ecx, "CRes::Request");
            return pRes == nullptr ? 0 : static_cast<Addr>(pRes->Request());
        });
        rt.bind_call(0x77E370, "CRes::CancelRequest", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = Object<CRes>(r, ecx, "CRes::CancelRequest");
            return pRes == nullptr ? 0 : static_cast<Addr>(pRes->CancelRequest());
        });
        rt.bind_call(0x77E5F0, "CRes::Release", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = Object<CRes>(r, ecx, "CRes::Release");
            return pRes == nullptr ? 0 : static_cast<Addr>(pRes->Release());
        });
        // The Lua ignores what Demand returns and reads m_pData.
        rt.bind_call(0x77E390, "CRes::Demand", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = Object<CRes>(r, ecx, "CRes::Demand");
            return pRes != nullptr && pRes->CRes::Demand() != nullptr ? 1u : 0u;
        });
        rt.bind_call(0x401400, "CResUI::Demand", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = dynamic_cast<CResUI*>(Object<CRes>(r, ecx, "CResUI::Demand"));
            return pRes != nullptr && pRes->Demand() != nullptr ? 1u : 0u;
        });
        rt.bind_call(0x4015B0, "CResItem::Demand", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = dynamic_cast<CResItem*>(Object<CRes>(r, ecx, "CResItem::Demand"));
            return pRes != nullptr && pRes->Demand() != nullptr ? 1u : 0u;
        });
        // IEex_2DALoad writes a C2DArray's 0x24 bytes itself and calls Load
        // on them: the block becomes a view of a real one.
        rt.bind_call(0x402B70, "C2DArray::Load", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pArray = new C2DArray();
            if (Place(r, ecx, pArray, "C2DArray::Load") != 0) {
                pArray->Load(ReadResRef(r, Arg(a, 0)));
            }
            return 0;
        });

        rt.bind_call(0x401BA0, "CResItem::Release", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            // CResSpell's in our source; the exe folded the two (same code).
            auto* pRes = dynamic_cast<CResItem*>(Object<CRes>(r, ecx, "CResItem::Release"));
            return pRes == nullptr ? 0 : static_cast<Addr>(pRes->Release());
        });

        // -- items

        rt.bind_call(0x4E7E90, "CItem::CItem", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            RESREF res;
            for (int i = 0; i < RESREF_SIZE; i++) {
                res[i] = static_cast<BYTE>(Arg(a, i / 4) >> (8 * (i % 4)));
            }
            return Place(r, ecx, new CItem(CResRef(res), static_cast<WORD>(Arg(a, 2)), static_cast<WORD>(Arg(a, 3)), static_cast<WORD>(Arg(a, 4)), static_cast<int>(Arg(a, 5)), Arg(a, 6)), "CItem::CItem");
        });
        rt.bind_call(0x4E8180, "CItem::~CItem", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            if (!r.vas().release_adopted(ecx)) {
                r.log().note("call-argument", "CItem::~CItem", "not an item made for the Lua", r.site());
            }
            return 0;
        });
        rt.bind_call(0x4E82B0, "CItem::Demand", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pItem = Object<CItem>(r, ecx, "CItem::Demand");
            return pItem == nullptr ? 0 : static_cast<Addr>(pItem->Demand());
        });
        rt.bind_call(0x4E82F0, "CItem::Release", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pItem = Object<CItem>(r, ecx, "CItem::Release");
            return pItem == nullptr ? 0 : static_cast<Addr>(pItem->Release());
        });
        rt.bind_call(0x4D4000, "CUIManager::GetPanel", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pManager = Object<CUIManager>(r, ecx, "CUIManager::GetPanel");
            CUIPanel* pPanel = pManager == nullptr ? nullptr : pManager->GetPanel(Arg(a, 0));
            return pPanel == nullptr ? 0 : r.vas().view_of(pPanel);
        });
        rt.bind_call(0x4E9610, "CItem::GetAbility", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pItem = Object<CItem>(r, ecx, "CItem::GetAbility");
            ITEM_ABILITY* pAbility = pItem == nullptr ? nullptr : pItem->GetAbility(static_cast<INT>(Arg(a, 0)));
            return pAbility == nullptr ? 0 : r.vas().map_flat(pAbility, sizeof(ITEM_ABILITY), "ITEM_ABILITY");
        });
        rt.bind_call(0x4E97E0, "CItem::GetItemType", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pItem = Object<CItem>(r, ecx, "CItem::GetItemType");
            return pItem == nullptr ? 0 : pItem->GetItemType();
        });
        rt.bind_call(0x5B9D20, "CInfGame::CheckIfSpriteCanUseItem", CheckItemUsable);
        // The name IEex keeps the unhooked function under.
        rt.native_label("CInfGame::CheckItemUsable", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            t_originalUsable = true;
            const Addr usable = CheckItemUsable(r, a, ecx);
            t_originalUsable = false;
            return usable;
        });

        // -- strings

        rt.bind_call(0x7FCC88, "CString::CString(char const*)", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            PlaceString(r, ecx, TextArg(r, Arg(a, 0)));
            return ecx;
        });
        rt.bind_call(0x7FCD57, "CString::operator=(char const*)", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            if (auto* pString = Object<CString>(r, ecx, "CString::operator=")) {
                *pString = TextArg(r, Arg(a, 0));
            }
            return ecx;
        });
        rt.bind_call(0x78AA30, "CResRef::GetResRefStr", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            PlaceString(r, Arg(a, 0), ReadResRef(r, ecx).GetResRefStr());
            return Arg(a, 0);
        });
        // CMapStringToString::operator[]; the Lua's one map is the tokens
        // (IEex_SetToken), which our CTlkTable keeps at another offset.
        rt.bind_call(0x7FC1A5, "CMapStringToString::operator[]", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            if (ecx != r.vas().view_of(g_pBaldurChitin) + 0x1CC8) {
                r.log().note("call-argument", "CMapStringToString::operator[]", "not the token map", r.site());
                return 0;
            }
            return r.vas().view_of(&g_pBaldurChitin->GetTlkTable().m_mapTokens[TextArg(r, Arg(a, 0))]);
        });

        rt.bind_call(0x427B60, "CBaldurEngine::FetchString", [](Runtime& r, const Args& a, Addr) -> Addr {
            PlaceString(r, Arg(a, 0), CBaldurEngine::FetchString(Arg(a, 1)));
            return Arg(a, 0);
        });
        rt.bind_call(0x7FCC1A, "CString::~CString", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            if (!r.vas().release_adopted(ecx)) {
                r.log().note("call-argument", "CString::~CString", "not a CString made for the Lua", r.site());
            }
            return 0;
        });

        // -- variables

        rt.bind_call(0x452BD0, "CVariable::CVariable", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            return Place(r, ecx, new CVariable(), "CVariable::CVariable");
        });

        // -- the world

        rt.bind_call(0x46A820, "CGameArea::CheckLOS", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pArea = Object<CGameArea>(r, ecx, "CGameArea::CheckLOS");
            const auto* pTable = static_cast<const BYTE*>(r.vas().to_host(Arg(a, 2)));
            if (pArea == nullptr || pTable == nullptr) {
                return 0;
            }
            const CPoint start = ReadPoint(r, Arg(a, 0));
            const CPoint goal = ReadPoint(r, Arg(a, 1));
            return static_cast<Addr>(pArea->CheckLOS(start, goal, pTable, static_cast<BOOLEAN>(Arg(a, 3))));
        });
        // The new object joins the area; the engine deletes it.
        rt.bind_call(0x4CA530, "CGameStatic::CGameStatic", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            static_assert(sizeof(CAreaFileStaticObject) == 0x4C, "the file's record");
            auto* pArea = Object<CGameArea>(r, Arg(a, 0), "CGameStatic::CGameStatic");
            if (pArea == nullptr) {
                return 0;
            }
            CAreaFileStaticObject record;
            unsigned char* p = reinterpret_cast<unsigned char*>(&record);
            for (Addr i = 0; i < sizeof(record); i++) {
                p[i] = r.vas().read8(Arg(a, 1) + i);
            }
            auto* pStatic = new CGameStatic(pArea, &record);
            if (!r.vas().adopt(ecx, pStatic, find_class(&TypeKey<CGameStatic>::id), nullptr)) {
                r.log().note("call-argument", "CGameStatic::CGameStatic", "not a block the Lua allocated", r.site());
            }
            return ecx;
        });
        rt.bind_call(0x4EC390, "CtrlAltDelete_CreateCreature", [](Runtime& r, const Args& a, Addr) -> Addr {
            CtrlAltDelete_CreateCreature(TextArg(r, Arg(a, 0)));
            return 0;
        });
        rt.bind_call(0x4EC1C0, "CtrlAltDelete_DisplayText", [](Runtime& r, const Args& a, Addr) -> Addr {
            CtrlAltDelete_DisplayText(TextArg(r, Arg(a, 0)));
            return 0;
        });
        rt.bind_call(0x5B75C0, "CInfGame::GetGroundPile", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pGame = Object<CInfGame>(r, ecx, "CInfGame::GetGroundPile");
            return pGame == nullptr ? Addr(-1) : static_cast<Addr>(pGame->GetGroundPile(static_cast<int>(Arg(a, 0))));
        });
        rt.bind_call(0x5C0BB0, "CInfGame::AddExperienceParty", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pGame = Object<CInfGame>(r, ecx, "CInfGame::AddExperienceParty");
            return pGame == nullptr ? 0
                                    : static_cast<Addr>(pGame->AddExperienceParty(Arg(a, 0),
                                          static_cast<BOOLEAN>(Arg(a, 1)), static_cast<BOOLEAN>(Arg(a, 2))));
        });
        rt.bind_call(0x5C1160, "CInfGame::RestParty", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pGame = Object<CInfGame>(r, ecx, "CInfGame::RestParty");
            return pGame == nullptr ? 0
                                    : pGame->RestParty(static_cast<INT>(Arg(a, 0)), static_cast<BOOLEAN>(Arg(a, 1)));
        });
        rt.bind_call(0x5ADAE0, "CInfGame::SelectToolbar", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            if (auto* pGame = Object<CInfGame>(r, ecx, "CInfGame::SelectToolbar")) {
                pGame->SelectToolbar();
            }
            return 0;
        });
        rt.bind_call(0x589110, "CInfButtonArray::SetState", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pButtons = Object<CInfButtonArray>(r, ecx, "CInfButtonArray::SetState");
            return pButtons == nullptr ? 0
                                       : static_cast<Addr>(pButtons->SetState(static_cast<INT>(Arg(a, 0)),
                                             static_cast<BYTE>(Arg(a, 1))));
        });
        rt.bind_call(0x5E0B20, "CScreenCharacter::UpdatePopupPanel", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pScreen = Object<CScreenCharacter>(r, ecx, "CScreenCharacter::UpdatePopupPanel");
            CGameSprite* pSprite = Sprite(r, Arg(a, 1), "CScreenCharacter::UpdatePopupPanel");
            if (pScreen != nullptr && pSprite != nullptr) {
                pScreen->UpdatePopupPanel(Arg(a, 0), pSprite);
            }
            return 0;
        });
        rt.bind_call(0x60CEB0, "CScreenCreateChar::UpdatePopupPanel", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pScreen = Object<CScreenCreateChar>(r, ecx, "CScreenCreateChar::UpdatePopupPanel");
            CGameSprite* pSprite = Sprite(r, Arg(a, 1), "CScreenCreateChar::UpdatePopupPanel");
            if (pScreen != nullptr && pSprite != nullptr) {
                pScreen->UpdatePopupPanel(Arg(a, 0), pSprite);
            }
            return 0;
        });

        // -- scripts

        rt.bind_call(0x40FDC0, "CAIScriptFile::CAIScriptFile", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            return Place(r, ecx, new CAIScriptFile(), "CAIScriptFile::CAIScriptFile");
        });
        rt.bind_call(0x40FEB0, "CAIScriptFile::~CAIScriptFile", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            if (!r.vas().release_adopted(ecx)) {
                r.log().note("call-argument", "CAIScriptFile::~CAIScriptFile", "not one made for the Lua", r.site());
            }
            return 0;
        });
        rt.bind_call(0x410120, "CAIScriptFile::ParseResponseString", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            if (auto* pFile = Object<CAIScriptFile>(r, ecx, "CAIScriptFile::ParseResponseString")) {
                pFile->ParseResponseString(TextArg(r, Arg(a, 0)));
            }
            return 0;
        });

        // -- creatures

        rt.bind_call(0x72DE60, "CGameSprite::ProcessEffectList", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::ProcessEffectList");
            return pSprite == nullptr ? 0 : static_cast<Addr>(ProcessEffectListForLua(pSprite));
        });
        rt.bind_call(0x726800, "CGameSprite::sub_726800", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::sub_726800");
            return pSprite == nullptr ? 0 : static_cast<Addr>(pSprite->sub_726800());
        });
        rt.bind_call(0x745950, "CGameSprite::JumpToPoint", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::JumpToPoint");
            return pSprite == nullptr ? 0
                                      : static_cast<Addr>(pSprite->JumpToPoint(CPoint(static_cast<int>(Arg(a, 0)), static_cast<int>(Arg(a, 1))), static_cast<BOOL>(Arg(a, 2))));
        });
        rt.bind_call(0x763150, "CGameSprite::sub_763150", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::sub_763150");
            return pSprite == nullptr || Arg(a, 0) >= CGAMESPRITE_FEAT_NUMFEATS ? 0 : static_cast<Addr>(pSprite->sub_763150(Arg(a, 0)));
        });
        rt.bind_call(0x725950, "CGameSpriteSpellList::Add", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pList = Object<CGameSpriteSpellList>(r, ecx, "CGameSpriteSpellList::Add");
            return pList == nullptr ? 0
                                    : pList->Add(r.vas().read32(Arg(a, 0)), r.vas().read32(Arg(a, 1)),
                                          r.vas().read32(Arg(a, 2)), r.vas().read32(Arg(a, 3)));
        });
        rt.bind_call(0x71F760, "CGameSprite::GetName", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::GetName");
            return pSprite == nullptr ? 0 : r.vas().view_of(&pSprite->GetName());
        });
        rt.bind_call(0x4531A0, "CGameSprite::GetDerivedStats", [](Runtime&, const Args&, Addr ecx) -> Addr {
            return ecx + 0x920; // 0x4531A0: lea eax,[ecx+0x920]
        });
        rt.bind_call(0x446DD0, "CDerivedStats::GetAtOffset", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pStats = Object<CDerivedStats>(r, ecx, "CDerivedStats::GetAtOffset");
            return pStats == nullptr ? 0 : static_cast<Addr>(pStats->GetAtOffset(static_cast<SHORT>(Arg(a, 0))));
        });
        // std::bitset<256>::operator[] (0x45E380) makes a reference, two
        // dwords in the Lua's block; 0x45E390 is its operator bool.
        rt.bind_call(0x45E380, "std::bitset<256>::operator[]", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            r.vas().write32(Arg(a, 0), ecx);
            r.vas().write32(Arg(a, 0) + 4, Arg(a, 1));
            return Arg(a, 0);
        });
        rt.bind_call(0x45E390, "std::bitset<256>::reference::operator bool", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pBits = Object<std::bitset<256>>(r, r.vas().read32(ecx), "std::bitset<256>");
            const Addr nBit = r.vas().read32(ecx + 4);
            return pBits != nullptr && nBit < pBits->size() && pBits->test(nBit) ? 1u : 0u;
        });
        // The engine's own feat functions, for the feats IWD2EE leaves alone.
        rt.bind_call(0x762E20, "CGameSprite::GetFeatValue", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            // IEex_GetFeatCountFromBaseStats passes base stats - 0x5A4 as
            // `this`: the creature, or the old stats of a level-up, which
            // are in no creature. The function reads nothing but them.
            const Addr feat = Arg(a, 0);
            if (feat >= 75 || (r.vas().read32(ecx + 0x75C + feat / 32 * 4) >> (feat % 32) & 1) == 0) {
                return 0;
            }
            const Addr offset = FeatCountOffset(feat);
            return offset == 0 ? 1 : r.vas().read8(ecx + 0x5A4 + offset);
        });
        rt.bind_call(0x762890, "CGameSprite::SetFeatValue", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::SetFeatValue");
            const Addr feat = Arg(a, 0);
            const INT count = static_cast<INT>(Arg(a, 1));
            if (pSprite != nullptr && feat < 75) {
                // IEex takes the assertions of the most ranks out
                // (IEex_Core_State.lua:857): a weapon has up to five.
                const Addr offset = FeatCountOffset(feat);
                t_originalFeat = true;
                pSprite->SetFeatValue(feat, offset == 0 || count < 2 ? count : 2);
                t_originalFeat = false;
                if (offset != 0) {
                    r.vas().write8(ecx + 0x5A4 + offset, static_cast<std::uint8_t>(count));
                }
            }
            return 0;
        });
        rt.bind_call(0x763200, "CGameSprite::MeetsFeatRequirements", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::MeetsFeatRequirements");
            if (pSprite == nullptr || Arg(a, 0) >= 75) {
                return 0;
            }
            t_originalFeat = true;
            const BOOL bMeets = pSprite->sub_763200(Arg(a, 0), static_cast<INT>(Arg(a, 1)));
            t_originalFeat = false;
            return bMeets ? 1 : 0;
        });

        // -- effects

        rt.bind_call(0x48C800, "CGameEffect::DecodeEffect", [](Runtime& r, const Args& a, Addr) -> Addr {
            static_assert(sizeof(ITEM_EFFECT) == 0x30, "the file's effect record");
            ITEM_EFFECT effect;
            unsigned char* p = reinterpret_cast<unsigned char*>(&effect);
            for (Addr i = 0; i < sizeof(effect); i++) {
                p[i] = r.vas().read8(Arg(a, 0) + i);
            }
            return r.vas().view_of(CGameEffect::DecodeEffect(&effect, ReadPoint(r, Arg(a, 1)),
                static_cast<LONG>(static_cast<int>(Arg(a, 2))), ReadPoint(r, Arg(a, 3))));
        });

        // IEex's own routine (IEex_Core_Patch.lua:16): every effect of a
        // spell at caster level 1 goes on the creature's timed list.
        rt.native_label("IEex_ApplyResref", [](Runtime& r, const Args& a, Addr) -> Addr {
            CGameSprite* pSprite = Sprite(r, Arg(a, 0), "IEex_ApplyResref");
            if (pSprite == nullptr) {
                return 0;
            }
            BYTE res[RESREF_SIZE + 1] = {};
            ReadResRef(r, Arg(a, 1)).GetResRef(res);
            for (CGameEffect* pEffect : IcewindMisc::GetSpellResrefEffects(pSprite, res, 1)) {
                pSprite->AddEffect(pEffect, 1, FALSE, TRUE);
            }
            return 0;
        });

        rt.bind_vcall([](Runtime& r, std::uint32_t slot, const Args& a, Addr ecx) -> Addr {
            char key[48];
            std::snprintf(key, sizeof(key), "vtable +0x%X", static_cast<unsigned>(slot));
            if (auto* pHash = r.vas().object_at<CVariableHash>(ecx)) {
                switch (slot) {
                case 0x0:
                    if (auto* pVariable = Object<CVariable>(r, Arg(a, 0), "CVariableHash::AddKey")) {
                        return static_cast<Addr>(pHash->AddKey(*pVariable));
                    }
                    return 0;
                case 0x4:
                    return r.vas().view_of(pHash->FindKey(TextArg(r, Arg(a, 0))));
                }
                r.log().note("vcall-unbound", std::string("CVariableHash ") + key, std::to_string(a.size()) + " args", r.site());
                return 0;
            }
            CGameAIBase* pBase = slot == 0x88 ? r.vas().object_at<CGameAIBase>(ecx) : nullptr;
            if (pBase != nullptr) {
                if (auto* pAction = Object<CAIAction>(r, Arg(a, 0), "CGameAIBase::InsertAction")) {
                    pBase->InsertAction(*pAction);
                }
                return 0;
            }
            CGameSprite* pSprite = Sprite(r, ecx, key);
            if (pSprite == nullptr) {
                return 0;
            }
            switch (slot) {
            case 0x78:
                if (CGameEffect* pEffect = Object<CGameEffect>(r, Arg(a, 0), "CGameSprite::AddEffect")) {
                    pSprite->AddEffect(pEffect, static_cast<BYTE>(Arg(a, 1)), static_cast<BOOL>(Arg(a, 2)),
                        static_cast<BOOL>(Arg(a, 3)));
                }
                return 0;
            case 0x9C:
                return r.vas().map_flat(const_cast<BYTE*>(pSprite->GetVisibleTerrainTable()), 16, "terrain table");
            case 0xB0:
                pSprite->AutoPause(Arg(a, 0));
                return 0;
            }
            r.log().note("vcall-unbound", key, std::to_string(a.size()) + " args", r.site());
            return 0;
        });
    }

    void BindGlobals(Runtime& rt)
    {
        auto& v = rt.vas();
        // Both name the one CBaldurChitin.
        for (Addr g : { Addr(0x8CF6D8), Addr(0x8CF6DC) }) {
            v.bind_global(
                g, g == 0x8CF6D8 ? "g_pChitin" : "g_pBaldurChitin", [&v] { return v.view_of(g_pBaldurChitin); },
                nullptr);
        }
        // afxPchNil: the empty string every empty CString points to.
        const Addr nil = v.alloc(1, iwd2r::ieex::RegionKind::Data, "afxPchNil");
        v.bind_global(0x8C1758, "afxPchNil", [nil] { return nil; }, nullptr);
    }

    // IWD2R_IWD2EE_EVAL names a text file of lines `CHECKPOINT EXPRESSION`:
    // when a scenario (IWD2R_SCRIPT) reaches that checkpoint, the
    // expression is evaluated in the sync state (after `@async ` in the
    // async one) and printed. tools/iwd2ee_boot.py uses it. A line
    // `CHECKPOINT @holds OBJECT ;; CONDITION` asks the engine whether the
    // condition, written as in a dialog, holds for the object whose number
    // the expression OBJECT is; `@does OBJECT ;; ACTIONS` gives the object
    // these actions as a dialog's reply does.
    std::vector<std::pair<std::string, std::string>> g_evals;

    void ReadEvals()
    {
        const char* path = std::getenv("IWD2R_IWD2EE_EVAL");
        if (path == nullptr || *path == '\0') {
            return;
        }
        std::ifstream in(path);
        std::string line;
        while (std::getline(in, line)) {
            const auto space = line.find(' ');
            if (space != std::string::npos && line[0] != '#') {
                g_evals.emplace_back(line.substr(0, space), line.substr(space + 1));
            }
        }
    }

    // IWD2R_IWD2EE_LOG names the file the gap list goes to (JSON lines,
    // tools/ieex/boot_report.py), rewritten at each checkpoint.
    void WriteLog()
    {
        const char* path = std::getenv("IWD2R_IWD2EE_LOG");
        if (path == nullptr || *path == '\0' || g_runtime == nullptr) {
            return;
        }
        std::ofstream out(path);
        g_runtime->log().write_jsonl(out);
    }

    void OnCheckpoint(const std::string& name)
    {
        // IWD2R_IWD2EE_DUMP names a folder for DumpCreatures' files.
        if (const char* folder = std::getenv("IWD2R_IWD2EE_DUMP")) {
            DumpCreatures(std::string(folder) + "/creatures-" + name + ".json");
        }
        bool evaluated = false;
        for (const auto& e : g_evals) {
            if (e.first != name || g_runtime == nullptr) {
                continue;
            }
            std::string expr = e.second;
            int state = 0;
            if (expr.rfind("@async ", 0) == 0) {
                expr = expr.substr(7);
                state = 1;
            }
            std::string value;
            bool ok = false;
            const bool asks = expr.rfind("@holds ", 0) == 0;
            const auto split = expr.find(" ;; ");
            if ((asks || expr.rfind("@does ", 0) == 0) && split != std::string::npos) {
                const auto start = expr.find(' ') + 1;
                ok = g_runtime->eval(1, expr.substr(start, split - start), &value)
                    && (asks ? ConditionHolds : GiveActions)(std::atoi(value.c_str()), expr.substr(split + 4), &value);
            } else {
                ok = g_runtime->eval(state, expr, &value);
            }
            evaluated = true;
            std::printf("iwd2ee-eval: %s: %s %s %s\n", name.c_str(), e.second.c_str(), ok ? "=" : "ERROR", value.c_str());
        }
        // Once more when the lines above may have changed something: an
        // effect of no duration is gone again by the next checkpoint.
        if (const char* folder = std::getenv("IWD2R_IWD2EE_DUMP"); folder != nullptr && evaluated) {
            DumpCreatures(std::string(folder) + "/creatures-" + name + "-evaluated.json");
        }
        std::fflush(stdout);
        WriteLog();
    }

    // `name = N` in one of the install's own files, which the installer
    // filled in.
    INT InstalledNumber(const char* file, const std::string& name, INT nDefault)
    {
        std::ifstream in(FindEntry(g_options.install_dir, file));
        std::string line;
        while (std::getline(in, line)) {
            if (line.rfind(name + " = ", 0) == 0) {
                return std::atoi(line.c_str() + name.size() + 3);
            }
        }
        return nDefault;
    }

    void ReadInstallOptions()
    {
        const auto chosen = [](const char* module) {
            std::string value;
            return g_runtime->eval(0, std::string("IEex_Modules[\"") + module + "\"]", &value) && value == "true";
        };
        InstallOptions o;
        if (chosen("EX_XPCAP")) {
            o.nLevelCap = InstalledNumber("EX_XPCAP.lua", "level_cap", o.nLevelCap);
            // -1 is the largest number: no cap.
            o.nXPCap = static_cast<DWORD>(InstalledNumber("EX_XPCAP.lua", "xp_cap", static_cast<INT>(o.nXPCap)));
        }
        if (chosen("EX_SKLPT")) {
            o.nSavedSkillPoints = InstalledNumber("IEex_WEIDU.LUA", "ex_max_skill_points_saved_for_next_level", o.nSavedSkillPoints);
        }
        o.bNoLevelAdjustment = chosen("EX_LVADJ");
        o.bNoFavoredClass = chosen("EX_FAVCL");
        o.strOtherRace = static_cast<STRREF>(InstalledNumber("IEex_TRA.LUA", "ex_tra_5000", -1));
        std::string value;
        o.bDruidSummons = g_runtime->eval(0, "ex_enable_druid_spontaneous_casting", &value) && value == "true"
            && g_pBaldurChitin->GetObjectGame()->GetRuleTables().m_tSpontaneousCasting.GetWidth() > kSummonColumn;
        g_installOptions = o;
        std::printf("iwd2ee-options: level cap %d, experience cap %d, saved skill points %d, no level adjustment %d, no favoured class %d\n",
            static_cast<int>(o.nLevelCap), static_cast<int>(o.nXPCap), static_cast<int>(o.nSavedSkillPoints), o.bNoLevelAdjustment, o.bNoFavoredClass);
    }

    // No file of the mod names its version. METRPCAS came with the final
    // release (3.3.3 does not have it).
    bool IsFinalRelease(const std::string& override_dir)
    {
        const std::string file = FindEntry(override_dir, "IEex_IWD2_State.lua");
        std::ifstream in(file, std::ios::binary);
        const std::string text((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
        return text.find("function METRPCAS") != std::string::npos;
    }

} // namespace

void DetectInstall()
{
    g_iwd2eeActive = false;
    const std::string override_dir = FindEntry(".", "override");
    if (override_dir.empty() || FindEntry(override_dir, "M__IEex.lua").empty()) {
        return; // the vanilla game: no Lua starts
    }
    const char* mode = std::getenv("IWD2R_IWD2EE_LUA");
    if (mode != nullptr && std::string(mode) == "off") {
        std::fprintf(stderr, "iwd2r: IWD2EE install, rules switched off (IWD2R_IWD2EE_LUA=off)\n");
        return;
    }
    // iwd2r's Lua: IWD2R_IWD2EE_DIR, else iwd2ee/ beside the executable,
    // where the build puts a copy of mod/iwd2ee.
    std::string dir;
    if (const char* env = std::getenv("IWD2R_IWD2EE_DIR")) {
        dir = env;
    } else if (const char* base = SDL_GetBasePath()) {
        dir = std::string(base) + "iwd2ee";
    }
    g_options.engine = true;
    g_options.override_dir = dir + "/ieex_override";
    g_options.boot_dir = dir + "/iwd2r";
    g_options.install_dir = override_dir;
    // IEex_Helper_GetGameDirectory: absolute, with a separator at the end.
    g_options.game_dir = (std::filesystem::current_path() / "").string();
    g_options.echo = std::getenv("IWD2R_IWD2EE_ECHO") != nullptr;
    if (FindEntry(g_options.boot_dir, "iwd2r_Boot.lua").empty()) {
        std::fprintf(stderr, "iwd2r: IWD2EE install, but iwd2r's IWD2EE Lua is not in %s; rules not active\n", dir.c_str());
        return;
    }
    if (!IsFinalRelease(override_dir)) {
        std::fprintf(stderr, "iwd2r: this IWD2EE install is older than the final release; iwd2r uses the final release's Lua with it, so some of its spells and items follow newer rules\n");
    }
    g_options.all_ready = Mode() == "all";
    g_options.ready.assign(std::begin(kReadyFunctions), std::end(kReadyFunctions));
    ReadEvals();
    platform::script::SetCheckpointListener(OnCheckpoint);
    g_iwd2eeActive = true;
    g_nVisibleDelay = 1;
}

void OnBeforeGameObject()
{
    Runtime::set_thread(1);
    g_runtime = new Runtime(g_options);
    g_runtime->log().on_first = [](const LogEntry& e) {
        // What stops a rule is said once; the full list is the log file.
        if (e.kind == "lua-error" || e.kind == "lua-syntax" || e.kind == "file-missing") {
            std::fprintf(stderr, "iwd2r: IWD2EE %s: %s (%s)\n", e.kind.c_str(), e.key.c_str(), e.site.c_str());
        }
    };
    BindCalls(*g_runtime);
    BindGlobals(*g_runtime);
    if (!g_runtime->boot_engine()) {
        std::fprintf(stderr, "iwd2r: IWD2EE's Lua did not start; rules not active\n");
        g_iwd2eeActive = false;
        WriteLog();
        return;
    }
    // 0x421E40, before the CBaldurChitin constructor on vanilla: it only
    // tells the bridge which thread is the sync one.
    g_runtime->call_global(0, "IEex_Extern_Stage0Startup", {});
    g_runtime->call_global(0, "IEex_Extern_Stage1Startup", {});
    // What IEex_WriteDelayedPatches writes into the engine's loops.
    std::vector<Addr> feats(1);
    if (Mode() != "none" && g_runtime->call_global(0, "iwd2r_NumFeats", {}, &feats)) {
        g_nFeats = std::max<UINT>(75, std::min<UINT>(feats[0], MAX_FEATS));
    }
}

void OnInitDone()
{
    g_runtime->call_global(0, "IEex_Extern_Stage2Startup", {});
    ReadInstallOptions();
    // The texts the installer added to dialog.tlk.
    const auto text = [](const char* name) { return static_cast<STRREF>(InstalledNumber("IEex_TRA.LUA", name, -1)); };
    ReadUiOptions(text);
    ReadLevelUpRules([](const std::string& expr) {
        std::string value;
        return g_runtime->eval(0, expr, &value) ? std::atoi(value.c_str()) : 0;
    });
    ReadAbilityRules([](const std::string& expr) {
        std::string value;
        return g_runtime->eval(0, expr, &value) ? value : std::string();
    });
}

// On vanilla the async state loads its files on the game thread while the
// sync thread spins until it is done (IEex_Core_Patch.lua:134-200). Here
// this thread does it before the game thread exists: the same order, and
// nothing waits. For the length of it IEex_GetCurrentThread answers with
// the game thread's number, which the bridge then keeps.
void OnGameThreadCreate()
{
    Runtime::set_thread(2);
    g_asyncReady = g_runtime->boot_engine_async();
    TellRules();
    Runtime::set_thread(1);
    std::fprintf(stderr, "iwd2r: IWD2EE rules runtime %s\n", g_asyncReady ? "started" : "failed in the game thread's state");
    WriteLog();
}

void OnGameThreadStart()
{
    Runtime::set_thread(2);
}

Runtime* EngineRuntime() { return g_runtime; }

bool AsyncReady() { return g_asyncReady; }

bool RulesOn() { return g_iwd2eeActive && Mode() != "none"; }

bool FunctionReady(const std::string& name, const char* opcode)
{
    if (!g_asyncReady) {
        return false;
    }
    bool ready = Mode() == "all";
    for (const char* f : kReadyFunctions) {
        ready = ready || (Mode() == "ready" && name == f);
    }
    g_runtime->log().note(ready ? "opcode-called" : "opcode-inert", name, opcode, "");
    return ready;
}

void InvokeLua(CGameEffect* pEffect, CGameSprite* pSprite)
{
    BYTE res[RESREF_SIZE + 1] = {};
    pEffect->m_res.GetResRef(res);
    const std::string name = reinterpret_cast<const char*>(res);
    if (!FunctionReady(name, "opcode 500")) {
        return;
    }
    g_runtime->call_effect(name, [&](std::vector<std::uint32_t>& args) {
        args.push_back(g_runtime->vas().view_of(pEffect));
        args.push_back(g_runtime->vas().view_of(static_cast<CGameObject*>(pSprite)));
    });
}

} // namespace iwd2ee

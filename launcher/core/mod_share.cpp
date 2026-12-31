#include "launcher/core/mod_share.h"

#include "launcher/core/github.h"
#include "launcher/core/launcher.h"

#include <algorithm>

namespace launcher {

namespace {

    constexpr char kKey[] = "iwd2r_mods";

    // "v1.10b" is 1, 10; empty when there is no number at its start.
    std::vector<long> Numbers(const std::string& version)
    {
        std::vector<long> numbers;
        size_t i = 0;
        for (const std::string start : { "version", "ver.", "ver", "v.", "v" }) {
            if (LowerAscii(version).compare(0, start.size(), start) == 0) {
                i = start.size();
                break;
            }
        }
        while (i < version.size() && (version[i] == ' ' || version[i] == '-' || version[i] == '_'))
            ++i;
        while (i < version.size() && version[i] >= '0' && version[i] <= '9') {
            long number = 0;
            for (; i < version.size() && version[i] >= '0' && version[i] <= '9'; ++i)
                number = std::min(100000000L, number * 10 + (version[i] - '0'));
            numbers.push_back(number);
            if (i >= version.size() || version[i] != '.')
                break;
            ++i;
        }
        while (!numbers.empty() && numbers.back() == 0 && numbers.size() > 1)
            numbers.pop_back();
        return numbers;
    }

    std::string PageOf(const Mod& mod)
    {
        for (const std::string& address : { mod.from, mod.address }) {
            if (ReadGitHub(address))
                return ReadGitHub(address)->Page();
        }
        return {};
    }

}

std::optional<bool> IsNewer(const Mod& mod, const std::string& release)
{
    if (!mod.release.empty() && !release.empty())
        return mod.release != release;
    // It came as a file, so its own version has to do. A page without
    // releases only has a day.
    if (release.size() > 10 && release[4] == '-' && release[7] == '-')
        return std::nullopt;
    const std::vector<long> here = Numbers(mod.version);
    const std::vector<long> there = Numbers(release);
    if (here.empty() || there.empty())
        return std::nullopt;
    return here < there;
}

std::string WriteShared(const ModShelf& shelf, bool enhanced)
{
    Json mods = Json::List();
    const Json list = ListToJson(shelf.List(enhanced));
    for (const Json& listed : list.Items()) {
        const Mod* const mod = shelf.Find(listed["id"].AsText());
        if (mod == nullptr)
            continue;
        Json one = Json::Object().Set("id", mod->id).Set("name", mod->name).Set("version", mod->version);
        const std::string page = PageOf(*mod);
        const std::string address = !page.empty() ? page : !mod->address.empty() ? mod->address
                                                                                 : mod->page;
        if (!address.empty())
            one.Set("address", address);
        if (!mod->release.empty())
            one.Set("release", mod->release);
        if (mod->languages.size() > 1 && static_cast<size_t>(mod->language) < mod->languages.size())
            one.Set("language", mod->languages[static_cast<size_t>(mod->language)].name);
        for (const auto& member : listed.Members()) {
            if (member.first != "id")
                one.Set(member.first, member.second);
        }
        // So that people can read it too.
        Json names = Json::List();
        for (const Json& number : listed["choices"].Items()) {
            if (const ModChoice* const choice = mod->Find(static_cast<int>(number.AsInt())))
                names.Append(choice->FullName());
        }
        one.Set("chosen", names);
        mods.Append(one);
    }
    return Json::Object().Set(kKey, 1).Set("game", enhanced ? "Enhanced Edition" : "Icewind Dale II").Set("mods", mods).Write();
}

bool ReadShared(const std::string& text, SharedList& list)
{
    list = SharedList();
    const std::optional<Json> json = Json::Parse(text);
    if (!json || (*json)[kKey].AsInt() < 1)
        return false;
    list.enhanced = (*json)["game"].AsText() == "Enhanced Edition";
    for (const Json& one : (*json)["mods"].Items()) {
        SharedMod mod;
        Json alone = Json::List();
        alone.Append(one);
        const ModList listed = ListFromJson(alone);
        if (listed.empty())
            continue;
        mod.listed = listed.front();
        mod.name = ShownLine(one["name"].AsText());
        if (mod.name.empty())
            mod.name = ShownLine(mod.listed.id);
        mod.version = ShownLine(one["version"].AsText());
        const std::string address = one["address"].AsText();
        if (address.compare(0, 8, "https://") == 0 || address.compare(0, 7, "http://") == 0)
            mod.address = ShownLine(address);
        mod.release = one["release"].AsText();
        mod.language = one["language"].AsText();
        list.mods.push_back(std::move(mod));
    }
    return true;
}

Result Launcher::LoadModList(const SharedList& shared, Job& job, SharedReport& report)
{
    report = SharedReport();
    ModList list;
    for (const SharedMod& mod : shared.mods) {
        std::optional<GitHubPlace> place = ReadGitHub(mod.address);
        if (m_shelf.Find(mod.listed.id) == nullptr && place) {
            // The same version first, and the newest where that is gone.
            std::vector<std::string> added;
            Result result;
            if (!mod.release.empty()) {
                result = AddModFrom(place->Page() + "/releases/tag/" + mod.release, job, added);
                if (result.code == Code::Stopped)
                    return result;
            }
            if (m_shelf.Find(mod.listed.id) == nullptr && (mod.release.empty() || !result.Good()))
                result = AddModFrom(place->Page(), job, added);
            if (result.code == Code::Stopped || result.code == Code::NoSpace || result.code == Code::WriteFailed)
                return result;
        }
        const Mod* const here = m_shelf.Find(mod.listed.id);
        if (here == nullptr) {
            report.missing.push_back(mod);
            continue;
        }
        if (!mod.version.empty() && here->version != mod.version)
            report.others.push_back(here->name + " " + here->version + " instead of " + mod.version);
        for (size_t i = 0; i < here->languages.size(); ++i) {
            if (here->languages[i].name == mod.language && static_cast<int>(i) != here->language) {
                if (const Result result = m_shelf.SetLanguage(here->id, static_cast<int>(i), ModLister(), job); result.code == Code::Stopped)
                    return result;
                break;
            }
        }
        list.push_back(mod.listed);
    }
    // Without a connection, say: an empty list would take the player's away.
    if (list.empty())
        return { Code::NoNetwork, "None of the mods of the list is here. Your own list stays as it was." };
    return m_shelf.SetList(shared.enhanced, std::move(list));
}

Result Launcher::LookForNewerMods(Job& job, NewerReport& report)
{
    report = NewerReport();
    Result trouble;
    size_t answered = 0;
    for (const Mod& mod : m_shelf.All()) {
        const std::string page = PageOf(mod);
        if (page.empty()) {
            report.unknown.push_back(mod.name);
            continue;
        }
        GitHubRelease release;
        if (const Result result = FindOnGitHub(*ReadGitHub(page), m_github, m_system, job, release); !result.Good()) {
            if (result.code == Code::Stopped)
                return result;
            // A page that is gone says nothing about the other mods.
            trouble = result;
            ++report.asked;
            report.unsure.push_back({ mod.id, mod.name, page, {} });
            continue;
        }
        ++answered;
        ++report.asked;
        const std::optional<bool> newer = IsNewer(mod, release.name);
        if (!newer || *newer)
            (newer ? report.newer : report.unsure).push_back({ mod.id, mod.name, page, release.name });
    }
    return answered == 0 ? trouble : Result();
}

}

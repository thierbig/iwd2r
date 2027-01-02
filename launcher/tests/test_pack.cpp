#include "launcher/core/ini.h"
#include "launcher/core/launcher.h"
#include "launcher/core/sha256.h"
#include "launcher/tests/fake_game.h"
#include "launcher/tests/fake_key.h"
#include "launcher/tests/fake_server.h"

#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>

#include <algorithm>
#include <chrono>
#include <set>

using namespace launcher;
using namespace launcher_tests;

namespace {

// A file's content; the same words give the same bytes.
std::string Art(const std::string& words, size_t size)
{
    std::string data;
    for (size_t i = 0; data.size() < size; ++i)
        data += Sha256Of(words + std::to_string(i));
    return data.substr(0, size);
}

// A pack as pipeline/pack_release.py makes one: each Publish puts only what
// is new into new bundles.
struct FakePack {
    struct Place {
        std::string bundle;
        uint64_t at = 0;
        uint64_t size = 0;
    };
    struct Part {
        std::string folder;
        std::map<std::string, std::string> files;
        std::map<std::string, std::string> before; // when it was published last
        std::map<std::string, Place> places; // by hash
        int version = 0;
        Json entry;
        std::string game = "0.0.1";
    };

    explicit FakePack(FakeServer& web)
        : server(web)
    {
        Part& maps = parts["maps"];
        maps.folder = "hd/areas";
        maps.files["AR1000.HDT"] = Art("one", 90000);
        maps.files["AR1100.HDT"] = Art("two", 40000);
        maps.files["AR1200.HDT"] = Art("three", 200000);
        Part& creatures = parts["creatures"];
        creatures.folder = "creatures";
        for (int i = 0; i < 40; ++i)
            creatures.files["CHMB" + std::to_string(i) + ".I2C"] = Art("creature" + std::to_string(i), 3000 + static_cast<size_t>(i) * 100);
        creatures.files["TWIN.I2C"] = creatures.files["CHMB3.I2C"];
        Part& movies = parts["movies"];
        movies.folder = "hd/movies";
        movies.files["INTRO.mpg"] = Art("movie", 60000);
    }

    void Serve(const std::string& name, const Served& served) const { server.Serve("/releases/" + name, served); }

    void Publish()
    {
        ++number;
        const std::string tag = "download/hd-" + std::to_string(number) + "/";
        for (auto& [id, part] : parts) {
            if (part.files == part.before)
                continue;
            part.before = part.files;
            part.version = number;
            const std::string bundle = tag + id + ".pack";
            std::string data;
            uint64_t bytes = 0;
            uint64_t download = 0;
            std::set<std::string> hashes;
            for (const auto& [name, content] : part.files) {
                const std::string hash = Sha256Of(content);
                if (part.places.count(hash) == 0) {
                    part.places[hash] = { bundle, data.size(), content.size() };
                    data += content;
                }
                bytes += content.size();
                download += hashes.insert(hash).second ? content.size() : 0;
            }
            if (!data.empty())
                bundles[bundle] = data;
            std::vector<std::string> names;
            for (const auto& item : bundles)
                names.push_back(item.first);
            std::string list = "{ \"bundles\": [";
            for (size_t i = 0; i < names.size(); ++i)
                list += (i == 0 ? "" : ",") + ("[\"" + names[i] + "\"," + std::to_string(bundles[names[i]].size())) + "]";
            list += "], \"files\": [";
            for (const auto& [name, content] : part.files) {
                const Place& place = part.places[Sha256Of(content)];
                const auto at = std::find(names.begin(), names.end(), place.bundle) - names.begin();
                list += (name == part.files.begin()->first ? "" : ",") + ("[\"" + name + "\"," + std::to_string(content.size())) + ",\"" + Sha256Of(content) + "\"," + std::to_string(at) + "," + std::to_string(place.at) + "]";
            }
            list += "] }";
            const std::string listName = tag + id + ".json";
            Serve(listName, { list });
            if (!data.empty())
                Serve(bundle, { data });
            part.entry = Json::Object();
            part.entry.Set("id", id).Set("name", "The " + id).Set("about", "About them").Set("folder", part.folder);
            part.entry.Set("version", part.version).Set("game", part.game).Set("files", static_cast<uint64_t>(part.files.size())).Set("bytes", bytes).Set("download", download);
            part.entry.Set("list", Json::Object().Set("name", listName).Set("size", static_cast<uint64_t>(list.size())).Set("sha256", Sha256Of(list)));
        }
        Send(key.Sign(Index()));
    }

    std::string Index() const
    {
        Json list = Json::List();
        for (const auto& item : parts)
            list.Append(item.second.entry);
        Json notes = Json::List();
        notes.Append("New maps");
        return Json::Object().Set("what", "iwd2r hd pack").Set("format", 1).Set("number", number).Set("launcher", "0.0.1").Set("notes", notes).Set("parts", list).Write();
    }

    void Send(const std::string& index) const { Serve(std::string("latest/download/") + kPackIndex, { index }); }

    // How a bundle misbehaves.
    void Spoil(const std::string& bundle, Served served) const
    {
        served.data = bundles.at(bundle);
        Serve(bundle, served);
    }

    FakeServer& server;
    Key key { 9 };
    int number = 0;
    std::map<std::string, Part> parts;
    std::map<std::string, std::string> bundles;
};

const std::vector<std::string> kAll = { "maps", "creatures", "movies" };

struct World {
    TempFolder temp;
    FakeServer server;
    FakeSystem system;
    FakePack pack { server };
    stdfs::path root = temp.Path() / "iwd2r";
    std::unique_ptr<Launcher> launcher;
    PackSource source;

    World()
    {
        source.page = "example.org/pack";
        source.url = server.Url("/releases");
        source.key = pack.key.Public();
        source.waits = { 20, 20 };
        MakeGame(temp.Path() / "game");
        Write(temp.Path() / "bundle" / kProgramName, Read(FromUtf8(FAKE_PROGRAM)));
        stdfs::permissions(temp.Path() / "bundle" / kProgramName, stdfs::perms::owner_all);
        Open();
        InstallRequest request;
        request.source = ToUtf8(temp.Path() / "game");
        request.allowMods = true;
        Job job;
        REQUIRE(launcher->Install(request, job).Good());
        pack.Publish();
    }

    void Open()
    {
        launcher.reset();
        launcher = std::make_unique<Launcher>(root, system);
        REQUIRE(launcher->Open().Good());
        launcher->SetBundledProgram(temp.Path() / "bundle" / kProgramName);
        launcher->SetDesktop({ 2560, 1440 });
        launcher->SetPackSource(source);
    }

    PackOffer Look()
    {
        PackOffer offer;
        Job job;
        const Result result = launcher->LookForPack(job, offer);
        INFO(result.message);
        REQUIRE(result.Good());
        return offer;
    }

    Result Fetch(const std::vector<std::string>& parts, Job& job) { return launcher->FetchPack(Look().index, parts, job); }
    Result Fetch(const std::vector<std::string>& parts)
    {
        Job job;
        return Fetch(parts, job);
    }
    Result Place()
    {
        Job job;
        return launcher->PlacePack(job);
    }
    Result Get(const std::vector<std::string>& parts)
    {
        const Result result = Fetch(parts);
        return result.Good() ? Place() : result;
    }

    stdfs::path Folder(const std::string& part) const { return root / "packs" / FromUtf8(pack.parts.at(part).folder); }
    std::map<std::string, std::string> Files(const std::string& part) const
    {
        std::map<std::string, std::string> files;
        for (const std::string& name : ListNames(Folder(part)))
            files[name] = Read(Folder(part) / FromUtf8(name));
        return files;
    }
    bool There(const std::string& part) const { return Files(part) == pack.parts.at(part).files; }

    std::optional<std::string> Ini(const char* key) const
    {
        IniFile ini;
        ini.Load(*FindChild(launcher->GameFolder(), "icewind2.ini"));
        return ini.Get("Program Options", key);
    }

    // What was asked for below download/, and the bytes of it.
    std::vector<std::string> Asked(size_t since = 0)
    {
        const std::vector<std::string> all = server.Asked();
        std::vector<std::string> asked;
        for (size_t i = since; i < all.size(); ++i) {
            if (all[i].find(".pack") != std::string::npos)
                asked.push_back(all[i].substr(std::string("/releases/download/").size()));
        }
        return asked;
    }
};

}

TEST_CASE("the HD pack comes in parts, and the game is told about it")
{
    World world;
    CHECK_FALSE(world.Ini("HD Pack"));
    const PackOffer offer = world.Look();
    REQUIRE(offer.index.parts.size() == 3);
    CHECK(offer.bytes.at("maps") == 330000);
    REQUIRE(world.Get({ "maps" }).Good());
    CHECK(world.There("maps"));
    CHECK(world.Files("movies").empty());
    CHECK(world.Ini("HD Pack") == ToGamePath(world.root / "packs" / "hd"));
    CHECK_FALSE(world.Ini("Creature Pack"));

    REQUIRE(world.Get({ "creatures", "movies" }).Good());
    CHECK(world.There("maps"));
    CHECK(world.There("creatures"));
    CHECK(world.There("movies"));
    CHECK(world.Ini("Creature Pack") == ToGamePath(world.root / "packs" / "creatures"));
    CHECK(world.Ini("Smooth Creatures") == "1");
    CHECK(world.Ini("World Scale") == "2");
    CHECK(world.Ini("Scale") == "auto");
    CHECK(world.Ini("Zoom") == "on");
    // One request for each bundle, and the file that is there twice once.
    const std::vector<std::string> asked = world.Asked();
    REQUIRE(asked.size() == 3);
    CHECK(asked[0] == "hd-1/maps.pack from 0 to 329999");
    CHECK(asked[1] == "hd-1/creatures.pack from 0 to " + std::to_string(world.pack.bundles["download/hd-1/creatures.pack"].size() - 1));
    // Nothing is left behind, and nothing more is needed.
    CHECK(ListNames(world.root / "packs" / "new").empty());
    CHECK(ListNames(world.root / "packs" / "changing").empty());
    for (const auto& part : world.Look().bytes)
        CHECK(part.second == 0);
    REQUIRE(world.Get(kAll).Good());
    CHECK(world.Asked().size() == 3);
    // The request says nothing about the player.
    CHECK(world.server.LastHead().find("User-Agent: game-launcher\r\n") != std::string::npos);
    CHECK(world.server.LastHead().find("iwd2r/") == std::string::npos);

    world.Open();
    CHECK(world.launcher->Pack().Installed().size() == 3);
    CHECK_FALSE(world.launcher->PackWaits());
}

TEST_CASE("a part of the HD pack may be for those who ask for it")
{
    World world;
    world.pack.parts.at("movies").entry.Set("optional", true);
    world.pack.Send(world.pack.key.Sign(world.pack.Index()));
    for (const PackPart& part : world.Look().index.parts)
        CHECK(part.optional == (part.id == "movies"));
    REQUIRE(world.Get({ "maps", "movies" }).Good());
    world.Open();
    for (const InstalledPart& there : world.launcher->Pack().Installed())
        CHECK(there.part.optional == (there.part.id == "movies"));
}

TEST_CASE("without a key or an address nobody is asked for the HD pack")
{
    World world;
    const size_t asked = world.server.Asked().size();
    // As it is built: the placeholder counts as no address.
    CHECK(OurPack().url.find(".invalid") == std::string::npos);
    PackOffer offer;
    Job job;
    for (PackSource source : { PackSource { "a", world.source.url, "" }, PackSource { "a", "", world.source.key } }) {
        world.launcher->SetPackSource(source);
        CHECK_FALSE(world.launcher->HasPack());
        CHECK(world.launcher->LookForPack(job, offer).code == Code::NoUpdate);
    }
    CHECK(world.server.Asked().size() == asked);
    CHECK_FALSE(stdfs::exists(world.root / "packs"));
    // A game without the pack keeps its INI as it is.
    const std::string ini = Read(*FindChild(world.launcher->GameFolder(), "icewind2.ini"));
    REQUIRE(world.launcher->Play(job).Good());
    CHECK(Read(*FindChild(world.launcher->GameFolder(), "icewind2.ini")) == ini);
}

TEST_CASE("an update of the HD pack fetches what changed and nothing else")
{
    World world;
    REQUIRE(world.Get(kAll).Good());
    const auto untouched = stdfs::last_write_time(world.Folder("creatures") / "CHMB20.I2C");
    FakePack::Part& creatures = world.pack.parts["creatures"];
    creatures.files["CHMB7.I2C"] = Art("better", 3300);
    creatures.files["CHMB8.I2C"] = Art("better still", 3900);
    creatures.files["NEW.I2C"] = Art("new", 100);
    creatures.files["RENAMED.I2C"] = creatures.files["CHMB9.I2C"];
    creatures.files.erase("CHMB9.I2C");
    world.pack.Publish();

    const size_t before = world.server.Asked().size();
    const PackOffer offer = world.Look();
    CHECK(offer.bytes.at("creatures") == 7300);
    CHECK(offer.bytes.at("maps") == 0);
    REQUIRE(world.Get(kAll).Good());
    const std::vector<std::string> asked = world.Asked(before);
    REQUIRE(asked.size() == 1);
    CHECK(asked[0] == "hd-2/creatures.pack from 0 to 7299");
    CHECK(world.There("creatures"));
    CHECK(world.There("maps"));
    CHECK((stdfs::last_write_time(world.Folder("creatures") / "CHMB20.I2C") == untouched)); // as in test_install.cpp

    // A part whose files only went away changes too, without a byte.
    creatures.files.erase("NEW.I2C");
    world.pack.Publish();
    const size_t again = world.server.Asked().size();
    CHECK(world.Look().bytes.at("creatures") == 1);
    REQUIRE(world.Get(kAll).Good());
    CHECK(world.Asked(again).empty());
    CHECK(world.There("creatures"));
}

TEST_CASE("a new player skips what is outdated in old bundles")
{
    World world;
    FakePack::Part& maps = world.pack.parts["maps"];
    maps.files["AR1000.HDT"] = Art("better map", 90000);
    maps.files["AR1200.HDT"] = Art("another", 1000);
    world.pack.Publish();
    REQUIRE(world.Get({ "maps" }).Good());
    CHECK(world.There("maps"));
    const std::vector<std::string> asked = world.Asked();
    REQUIRE(asked.size() == 2);
    CHECK(asked[0] == "hd-1/maps.pack from 90000 to 129999");
    CHECK(asked[1] == "hd-2/maps.pack from 0 to 90999");
}

TEST_CASE("the HD pack goes on where a broken connection left it")
{
    World world;
    SECTION("again and again")
    {
        world.pack.Spoil("download/hd-1/maps.pack", { "", 200, true, true, 70000 });
        REQUIRE(world.Get({ "maps" }).Good());
        CHECK(world.There("maps"));
        const std::vector<std::string> asked = world.Asked();
        REQUIRE(asked.size() == 5);
        CHECK(asked[1] == "hd-1/maps.pack from 70000 to 329999");
        CHECK(asked[4] == "hd-1/maps.pack from 280000 to 329999");
    }
    SECTION("from a server that only sends whole files")
    {
        world.pack.Spoil("download/hd-1/maps.pack", { "", 200, false, true, 150000, 1 });
        REQUIRE(world.Get({ "maps" }).Good());
        CHECK(world.There("maps"));
    }
    SECTION("later, when nothing comes any more")
    {
        world.pack.Spoil("download/hd-1/maps.pack", { "", 200, true, true, 100000, 1 });
        world.pack.Spoil("download/hd-1/maps.pack", { "", 503 });
        const Result result = world.Fetch({ "movies", "maps" });
        CHECK(result.code == Code::NoNetwork);
        CHECK(result.message.find("the server answered 503") != std::string::npos);
        CHECK(world.Asked().size() == 3); // the first try and two more
        CHECK(world.launcher->Pack().Unfinished() == std::vector<std::string> { "movies", "maps" });
        CHECK(world.Files("maps").empty());
        world.pack.Spoil("download/hd-1/maps.pack", {});
        REQUIRE(world.Get({ "movies", "maps" }).Good());
        CHECK(world.There("maps"));
        CHECK(world.launcher->Pack().Unfinished().empty());
    }
    SECTION("a file that isn't on the server is no reason to wait")
    {
        world.pack.Spoil("download/hd-1/maps.pack", { "", 404 });
        CHECK(world.Fetch({ "maps" }).code == Code::NoNetwork);
        CHECK(world.Asked().size() == 1);
    }
}

TEST_CASE("a stopped download of the HD pack goes on after a restart")
{
    World world;
    const uint64_t stop = GENERATE(1, 95000, 135000, 329000, 335000);
    Job job;
    job.onChange = [&](const Progress& progress) {
        if (progress.doing == "Downloading the HD pack" && progress.done >= stop)
            job.Stop();
    };
    const Result result = world.Fetch(kAll, job);
    CHECK(result.code == Code::Stopped);
    CHECK(world.launcher->Pack().UnfinishedBytes() > 0);
    // The game reads nothing of it.
    CHECK_FALSE(stdfs::exists(world.root / "packs" / "hd"));
    CHECK_FALSE(stdfs::exists(world.root / "packs" / "creatures"));

    world.Open();
    CHECK(world.launcher->Pack().Unfinished() == kAll);
    const size_t before = world.server.Asked().size();
    uint64_t start = 0;
    Job again;
    again.onChange = [&](const Progress& progress) {
        if (progress.doing == "Downloading the HD pack" && start == 0)
            start = progress.done;
    };
    REQUIRE(world.Fetch(kAll, again).Good());
    REQUIRE(world.Place().Good());
    for (const std::string& part : kAll)
        CHECK(world.There(part));
    // The creatures come first; what was there of them isn't asked for again.
    CHECK(start > 0);
    CHECK(world.Asked(before)[0].find("creatures.pack from 0 ") == std::string::npos);
}

TEST_CASE("what lies there from an earlier try is only used when it is right")
{
    World world;
    const stdfs::path folder = world.root / "packs" / "new" / "maps";
    const std::string right = world.pack.parts["maps"].files["AR1000.HDT"];
    std::string wrong = right;
    wrong[5] ^= 1;
    Write(folder / "AR1000.HDT", wrong); // a power cut can do this
    Write(folder / "AR1100.HDT", world.pack.parts["maps"].files["AR1100.HDT"]);
    Write(folder / "OLD.HDT", "of a list that isn't any more");
    const std::string half = Sha256Of(world.pack.parts["maps"].files["AR1200.HDT"]) + ".part";
    Write(folder / half, std::string(50000, 'x')); // half a file of something else
    REQUIRE(world.Get({ "maps" }).Good());
    CHECK(world.There("maps"));
}

TEST_CASE("a file that comes damaged")
{
    World world;
    Served damaged;
    damaged.damageAt = 100000; // in the second map
    SECTION("once, is fetched once more")
    {
        damaged.damages = 1;
        world.pack.Spoil("download/hd-1/maps.pack", damaged);
        REQUIRE(world.Get({ "maps" }).Good());
        CHECK(world.There("maps"));
        CHECK(world.Asked()[1] == "hd-1/maps.pack from 90000 to 129999");
    }
    SECTION("every time, leaves its part as it is and the others go on")
    {
        damaged.damages = 1000;
        world.pack.Spoil("download/hd-1/maps.pack", damaged);
        const Result result = world.Fetch(kAll);
        CHECK(result.code == Code::Refused);
        CHECK(result.message.find("AR1100.HDT") != std::string::npos);
        REQUIRE(world.Place().Good());
        CHECK_FALSE(stdfs::exists(world.Folder("maps")));
        CHECK(world.There("creatures"));
        CHECK(world.There("movies"));
        // Only the bad file is fetched the next time.
        const size_t before = world.server.Asked().size();
        world.pack.Spoil("download/hd-1/maps.pack", {});
        REQUIRE(world.Get({ "maps" }).Good());
        CHECK(world.Asked(before) == std::vector<std::string> { "hd-1/maps.pack from 90000 to 129999" });
        CHECK(world.There("maps"));
    }
}

TEST_CASE("only a signed and newer index of the HD pack is used")
{
    World world;
    REQUIRE(world.Get({ "movies" }).Good());
    const std::string first = world.pack.key.Sign(world.pack.Index());
    world.pack.parts["movies"].files["END.mpg"] = Art("end", 5000);
    world.pack.Publish();
    const std::string second = world.pack.key.Sign(world.pack.Index());
    const auto look = [&](const std::string& index) {
        world.pack.Send(index);
        Job job;
        PackOffer offer;
        const Result result = world.launcher->LookForPack(job, offer);
        CHECK((result.Good() || offer.index.parts.empty()));
        return result.code;
    };
    CHECK(look(second) == Code::Ok);
    CHECK(look(world.pack.Index()) == Code::Refused);
    CHECK(look(Key(8).Sign(world.pack.Index())) == Code::Refused);
    std::string changed = second;
    changed[changed.find("New maps")] = 'F';
    CHECK(look(changed) == Code::Refused);
    CHECK(look(second.substr(0, second.size() - 1)) == Code::Refused);
    CHECK(look("") == Code::Refused);
    CHECK(look(std::string(2000000, 'x')) == Code::Refused);
    // The list of a release has another kind of content.
    CHECK(look(world.pack.key.Sign("{ \"what\": \"iwd2r release\", \"format\": 1 }")) == Code::Refused);
    // One for launchers to come.
    CHECK(look(world.pack.key.Sign("{ \"what\": \"iwd2r hd pack\", \"format\": 2, \"launcher\": \"0.0.1\" }")) == Code::OldLauncher);
    CHECK(look(world.pack.key.Sign("{ \"what\": \"iwd2r hd pack\", \"format\": 1, \"launcher\": \"99.0.0\" }")) == Code::OldLauncher);

    world.pack.Send(second);
    REQUIRE(world.Get({ "movies" }).Good());
    CHECK(look(first) == Code::Refused); // signed, but older
    // Also when nothing of it is here any more.
    Job job;
    REQUIRE(world.launcher->RemovePack({ "movies" }, job).Good());
    world.Open();
    CHECK(look(first) == Code::Refused);
    CHECK(look(second) == Code::Ok);
}

TEST_CASE("a list that isn't the signed one is not used")
{
    World world;
    const std::string name = world.pack.parts["maps"].entry["list"]["name"].AsText();
    const PackOffer offer = world.Look();
    world.pack.Serve(name, { "{ \"bundles\": [], \"files\": [] }" });
    Job job;
    CHECK(world.launcher->FetchPack(offer.index, { "maps" }, job).code == Code::Refused);
    world.pack.Serve(name, { std::string(static_cast<size_t>(offer.index.Find("maps")->list.size) + 5000, 'x') });
    CHECK(world.launcher->FetchPack(offer.index, { "maps" }, job).code == Code::Refused);
    CHECK_FALSE(stdfs::exists(world.root / "packs" / "hd"));
}

TEST_CASE("signed names that lead elsewhere are refused all the same")
{
    const Key key(3);
    PackSource source;
    source.key = key.Public();
    const auto index = [&](const std::string& id, const std::string& folder, const std::string& list) {
        const std::string part = "{ \"id\": \"" + id + "\", \"name\": \"x\", \"folder\": \"" + folder + "\", \"version\": 1, \"game\": \"0.1.0\", \"files\": 1, \"bytes\": 1, \"download\": 1, \"list\": { \"name\": \"" + list + "\", \"size\": 10, \"sha256\": \"" + Sha256Of("") + "\" } }";
        PackIndex read;
        return ReadPackIndex(key.Sign("{ \"what\": \"iwd2r hd pack\", \"format\": 1, \"number\": 1, \"launcher\": \"0.0.1\", \"parts\": [ " + part + " ] }"), source, read).Good();
    };
    CHECK(index("maps", "hd/areas", "download/hd-1/maps.json"));
    for (const char* id : { "", "../x", "a/b", "Maps", "a.b" })
        CHECK_FALSE(index(id, "hd/areas", "download/maps.json"));
    for (const char* folder : { "", "hd", "hd/", "hd/..", "hd/../x", "hd/a/b", "games", "/hd/areas", "C:/hd", "new/maps" })
        CHECK_FALSE(index("maps", folder, "download/maps.json"));
    for (const char* list : { "", "../maps.json", "/maps.json", "http://elsewhere/maps.json", "a/../../maps.json", "a?b", "a#b", "a%2e%2e/b" })
        CHECK_FALSE(index("maps", "hd/areas", list));

    const auto file = [&](const std::string& name, const std::string& at, const std::string& more = "") {
        const std::string text = "{ \"bundles\": [ [ \"a.pack\", 100 ] ], \"files\": [ [ \"" + name + "\", 10, \"" + Sha256Of("") + "\", " + at + " ]" + more + " ] }";
        PackPart part;
        part.list.size = text.size();
        part.list.sha256 = Sha256Of(text);
        PackList list;
        return ReadPackList(text, part, list).Good();
    };
    CHECK(file("AR1000.HDT", "0, 90"));
    for (const char* name : { "", "../AR1000.HDT", "a/b", "a\\\\b", "C:x", "nul", "con.HDT", "x.part", "x " })
        CHECK_FALSE(file(name, "0, 0"));
    CHECK_FALSE(file("A", "0, 91"));
    CHECK_FALSE(file("A", "1, 0"));
    CHECK_FALSE(file("A", "0, -1"));
    CHECK_FALSE(file("A", "0, 0", ", [ \"a\", 10, \"" + Sha256Of("") + "\", 0, 0 ]"));
}

TEST_CASE("without room the HD pack isn't begun")
{
    World world;
    world.system.room = kSpareRoom + 329999;
    const Result result = world.Fetch({ "maps" });
    CHECK(result.code == Code::NoSpace);
    CHECK(result.message.find("are needed") != std::string::npos);
    CHECK(world.Asked().empty());
    world.system.room = kSpareRoom + 330000;
    REQUIRE(world.Get({ "maps" }).Good());
    // An update needs the room of what is new, not of the whole part.
    world.pack.parts["maps"].files["AR1100.HDT"] = Art("two again", 40000);
    world.pack.Publish();
    world.system.room = kSpareRoom + 40000;
    REQUIRE(world.Get({ "maps" }).Good());
    CHECK(world.There("maps"));
}

TEST_CASE("a power cut while the HD pack changes never leaves a mixture for the game")
{
    World world;
    const bool update = GENERATE(false, true);
    std::map<std::string, std::string> before;
    if (update) {
        REQUIRE(world.Get({ "maps" }).Good());
        before = world.pack.parts["maps"].files;
        world.pack.parts["maps"].files["AR1000.HDT"] = Art("better", 80000);
        world.pack.parts["maps"].files["AR1300.HDT"] = Art("new", 5000);
        world.pack.parts["maps"].files["AR1400.HDT"] = before["AR1200.HDT"];
        world.pack.parts["maps"].files.erase("AR1100.HDT");
        world.pack.Publish();
    }
    struct PowerCut { };
    const stdfs::path saved = world.temp.Path() / "saved";
    REQUIRE(world.Fetch({ "maps" }).Good());
    stdfs::copy(world.root / "packs", saved, stdfs::copy_options::recursive);
    const std::string settings = Read(world.root / "settings.json");
    int steps = 0;
    for (int last = 1;; ++last) {
        stdfs::remove_all(world.root / "packs");
        stdfs::copy(saved, world.root / "packs", stdfs::copy_options::recursive);
        Write(world.root / "settings.json", settings);
        world.Open();
        bool cut = false;
        Result placed;
        Job job;
        int step = 0;
        job.onChange = [&](const Progress&) {
            if (++step == last)
                throw PowerCut();
        };
        try {
            placed = world.launcher->PlacePack(job);
        } catch (const PowerCut&) {
            cut = true;
        }
        const std::map<std::string, std::string> files = world.Files("maps");
        INFO("step " << last);
        CHECK(placed.Good());
        CHECK((files.empty() || files == before || world.There("maps")));
        if (!cut)
            break;
        ++steps;
        world.Open();
        // Play brings it to its end by itself.
        CHECK((world.launcher->PackWaits() || world.There("maps")));
        Job play;
        REQUIRE(world.launcher->Play(play).Good());
        CHECK(world.There("maps"));
        CHECK(world.Ini("HD Pack") == ToGamePath(world.root / "packs" / "hd"));
        CHECK_FALSE(world.launcher->PackWaits());
        CHECK(world.launcher->Pack().Installed().size() == 1);
    }
    CHECK(steps >= 5);
}

TEST_CASE("the HD pack waits until the game has ended")
{
    World world;
    REQUIRE(world.Fetch({ "maps" }).Good());
    FileLock game;
    REQUIRE(game.Take(world.root / "games" / "vanilla.lock") == FileLock::Answer::Taken);
    CHECK(world.Place().code == Code::GameRunning);
    Job job;
    CHECK(world.launcher->RemovePack({ "maps" }, job).code == Code::GameRunning);
    CHECK_FALSE(stdfs::exists(world.root / "packs" / "hd"));
    game.Release();
    REQUIRE(world.Place().Good());
    CHECK(world.There("maps"));
}

TEST_CASE("parts of the HD pack can be removed again")
{
    World world;
    REQUIRE(world.Get(kAll).Good());
    Job job;
    REQUIRE(world.launcher->RemovePack({ "creatures" }, job).Good());
    CHECK_FALSE(stdfs::exists(world.Folder("creatures")));
    CHECK_FALSE(world.Ini("Creature Pack"));
    CHECK(world.Ini("HD Pack"));
    CHECK(world.There("maps"));
    REQUIRE(world.launcher->RemovePack({ "maps", "movies", "nothing" }, job).Good());
    CHECK_FALSE(world.Ini("HD Pack"));
    CHECK(ListNames(world.root / "packs" / "gone").empty());
    world.Open();
    CHECK(world.launcher->Pack().Installed().empty());
    CHECK(world.Look().bytes.at("maps") == 330000);
    REQUIRE(world.Get({ "maps" }).Good());
    CHECK(world.There("maps"));

    // Thrown away by hand: the game isn't sent to a folder that is gone.
    stdfs::remove_all(world.root / "packs");
    world.Open();
    REQUIRE(world.launcher->Play(job).Good());
    CHECK_FALSE(world.Ini("HD Pack"));
}

TEST_CASE("the settings around the HD pack")
{
    World world;
    Settings settings = world.launcher->CurrentSettings();
    settings.worldSize = 1;
    settings.uiSize = 1;
    settings.smoothCreatures = false;
    settings.zoom = false;
    REQUIRE(world.launcher->SaveSettings(settings).Good());
    CHECK(world.Ini("Zoom") == "off");
    REQUIRE(world.Get({ "maps" }).Good());
    // With those it would never be seen.
    CHECK(world.Ini("World Scale") == "2");
    CHECK(world.Ini("Smooth Creatures") == "1");
    CHECK(world.Ini("Zoom") == "on");
    // From then on the player's choice counts, also after an update.
    settings = world.launcher->CurrentSettings();
    CHECK(settings.hdPack.empty());
    CHECK(settings.usePack);
    settings.zoom = false;
    settings.usePack = false;
    REQUIRE(world.launcher->SaveSettings(settings).Good());
    CHECK_FALSE(world.Ini("HD Pack"));
    world.Open();
    REQUIRE(world.Get({ "movies" }).Good());
    CHECK_FALSE(world.Ini("HD Pack"));
    CHECK(world.Ini("Zoom") == "off");
    // A folder of the player's own stays his.
    Write(world.temp.Path() / "mine" / "movies" / "INTRO.mpg", "x");
    settings.usePack = true;
    settings.hdPack = ToUtf8(world.temp.Path() / "mine");
    REQUIRE(world.launcher->SaveSettings(settings).Good());
    CHECK(world.Ini("HD Pack") == ToGamePath(world.temp.Path() / "mine"));
    CHECK(world.launcher->CurrentSettings().hdPack == settings.hdPack);
    Job job;
    REQUIRE(world.launcher->Play(job).Good());
    REQUIRE(world.launcher->RemovePack({ "maps", "movies" }, job).Good());
    CHECK(world.Ini("HD Pack") == ToGamePath(world.temp.Path() / "mine"));
}

TEST_CASE("which screens have room for HD maps and creatures")
{
    Settings settings;
    CHECK(settings.ShowsHd({ 2560, 1440 }));
    CHECK(settings.ShowsHd({ 0, 0 }));
    CHECK_FALSE(settings.ShowsHd({ 1920, 1080 }));
    CHECK_FALSE(settings.ShowsHd({ 1920, 1200 }));
    settings.TurnOnHd({ 1920, 1200 });
    CHECK(settings.uiSize == 2);
    CHECK(settings.ShowsHd({ 1920, 1200 }));
    settings.uiSize = 0;
    settings.TurnOnHd({ 1920, 1080 });
    CHECK(settings.uiSize == 0);
}

TEST_CASE("a file of the HD pack that is damaged on the disk")
{
    World world;
    REQUIRE(world.Get(kAll).Good());
    std::string data = Read(world.Folder("creatures") / "CHMB5.I2C");
    data[7] ^= 1;
    Write(world.Folder("creatures") / "CHMB5.I2C", data);
    Job job;
    SECTION("is found, taken away and fetched again")
    {
        RepairReport report;
        const Result result = world.launcher->CheckPack(job, report);
        CHECK(result.code == Code::Damaged);
        CHECK(report.checked == 45);
        CHECK(report.lost == std::vector<std::string> { "HD pack: The creatures, CHMB5.I2C" });
        CHECK_FALSE(stdfs::exists(world.Folder("creatures") / "CHMB5.I2C"));
        CHECK(world.Look().bytes.at("creatures") == 3500);
        REQUIRE(world.Get({ "creatures" }).Good());
        CHECK(world.There("creatures"));
        CHECK(world.launcher->CheckPack(job, report).Good());
    }
    SECTION("isn't copied into an update")
    {
        world.pack.parts["creatures"].files["OTHER.I2C"] = world.pack.parts["creatures"].files["CHMB5.I2C"];
        world.pack.Publish();
        REQUIRE(world.Get({ "creatures" }).Good());
        CHECK(Read(world.Folder("creatures") / "OTHER.I2C") == world.pack.parts["creatures"].files["OTHER.I2C"]);
    }
}

TEST_CASE("a part of the HD pack for a newer iwd2r waits for it")
{
    World world;
    world.pack.parts["maps"].game = "99.0.0";
    world.pack.parts["maps"].files["AR1300.HDT"] = Art("new kind", 100);
    world.pack.Publish();
    const Result result = world.Fetch(kAll);
    CHECK(result.code == Code::OldLauncher);
    CHECK(result.message.find("99.0.0") != std::string::npos);
    CHECK(world.Get({ "movies" }).Good());
}

TEST_CASE("a part that this launcher was never told about goes where the pack says")
{
    World world;
    REQUIRE(world.Get(kAll).Good());
    FakePack::Part& limbs = world.pack.parts["limbs"];
    limbs.folder = "hd/limbs";
    limbs.files["CHMB1.I2M"] = Art("way", 2000);
    world.pack.Publish();
    // Nobody gets it unasked, and what is there stays as it is.
    for (const auto& part : world.Look().bytes)
        CHECK(part.second == (part.first == "limbs" ? 2000 : 0));
    REQUIRE(world.Get({ "limbs" }).Good());
    CHECK(world.There("limbs"));
    for (const std::string& part : kAll)
        CHECK(world.There(part));
    CHECK(world.Ini("HD Pack") == ToGamePath(world.root / "packs" / "hd"));
    CHECK(IsFile(world.root / "packs" / "hd" / "limbs" / "CHMB1.I2M"));
}

TEST_CASE("an unfinished download can be thrown away")
{
    World world;
    // Slow enough for the stop to come in the middle.
    world.pack.Spoil("download/hd-1/maps.pack", { "", 200, true, true, -1, 1000, 10 });
    Job job;
    job.onChange = [&](const Progress& progress) {
        if (progress.doing == "Downloading the HD pack" && progress.done > 50000)
            job.Stop();
    };
    CHECK(world.Fetch({ "maps" }, job).code == Code::Stopped);
    CHECK(world.launcher->Pack().UnfinishedBytes() > 50000);
    // It counts for the room as well.
    world.system.room = kSpareRoom + 330000 - 50000;
    Job stopped;
    stopped.onChange = [&](const Progress& progress) {
        if (progress.doing == "Downloading the HD pack")
            stopped.Stop();
    };
    CHECK(world.Fetch({ "maps" }, stopped).code == Code::Stopped);
    world.launcher->DropPackDownload();
    CHECK(world.launcher->Pack().UnfinishedBytes() == 0);
    CHECK(world.launcher->Pack().Unfinished().empty());
}

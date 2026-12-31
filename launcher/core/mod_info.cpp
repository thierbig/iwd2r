#include "launcher/core/mod_info.h"

#include "launcher/core/ini.h"

#include <algorithm>
#include <cstdlib>
#include <cstring>

namespace launcher {

namespace {

    void AppendUtf8(std::string& text, unsigned code)
    {
        if (code < 0x80) {
            text += static_cast<char>(code);
        } else if (code < 0x800) {
            text += static_cast<char>(0xC0 | (code >> 6));
            text += static_cast<char>(0x80 | (code & 63));
        } else {
            text += static_cast<char>(0xE0 | (code >> 12));
            text += static_cast<char>(0x80 | ((code >> 6) & 63));
            text += static_cast<char>(0x80 | (code & 63));
        }
    }

    // The length of the UTF-8 character at this place; 0 when there is none.
    size_t CharacterAt(const std::string& text, size_t at)
    {
        const unsigned char first = static_cast<unsigned char>(text[at]);
        const size_t length = first < 0x80 ? 1u : first >= 0xC2 && first < 0xE0 ? 2u
            : first >= 0xE0 && first < 0xF0                                     ? 3u
            : first >= 0xF0 && first < 0xF5                                     ? 4u
                                                                                : 0u;
        if (length == 0 || at + length > text.size())
            return 0;
        for (size_t i = 1; i < length; ++i) {
            if ((static_cast<unsigned char>(text[at + i]) & 0xC0) != 0x80)
                return 0;
        }
        return length;
    }

    // One piece of a script.
    struct Token {
        enum class Kind { Text, // between ~, " or %
            Line, // @12
            Word, // also numbers
            Sign } // ( ) ! = && ...
        kind
            = Kind::Word;
        std::string text;
        bool Is(const char* word) const { return kind == Kind::Word && EqualsNoCase(text, word); }
        bool IsSign(const char* sign) const { return kind == Kind::Sign && text == sign; }
        bool IsText() const { return kind == Kind::Text || kind == Kind::Line; }
    };

    std::vector<Token> Tokens(const std::string& text)
    {
        std::vector<Token> tokens;
        const auto word = [](char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '#' || c == '.' || c == '\'' || static_cast<unsigned char>(c) >= 0x80; };
        size_t at = 0;
        while (at < text.size()) {
            const char c = text[at];
            if (std::strchr(" \t\r\n\v\f", c) != nullptr) {
                ++at;
            } else if (text.compare(at, 2, "//") == 0) {
                at = std::min(text.find('\n', at), text.size());
            } else if (text.compare(at, 2, "/*") == 0) {
                const size_t end = text.find("*/", at + 2);
                at = end == std::string::npos ? text.size() : end + 2;
            } else if (text.compare(at, 5, "~~~~~") == 0) {
                const size_t end = std::min(text.find("~~~~~", at + 5), text.size());
                tokens.push_back({ Token::Kind::Text, text.substr(at + 5, end - at - 5) });
                at = std::min(end + 5, text.size());
            } else if (c == '~' || c == '"' || c == '%') {
                const size_t end = std::min(text.find(c, at + 1), text.size());
                tokens.push_back({ Token::Kind::Text, text.substr(at + 1, end - at - 1) });
                at = std::min(end + 1, text.size());
            } else if (c == '@' || word(c) || (c == '-' && at + 1 < text.size() && text[at + 1] >= '0' && text[at + 1] <= '9')) {
                size_t end = at + 1;
                while (end < text.size() && word(text[end]))
                    ++end;
                tokens.push_back({ c == '@' ? Token::Kind::Line : Token::Kind::Word, text.substr(at, end - at) });
                at = end;
            } else {
                const bool two = text.compare(at, 2, "&&") == 0 || text.compare(at, 2, "||") == 0 || text.compare(at, 2, "==") == 0 || text.compare(at, 2, "!=") == 0 || text.compare(at, 2, "=>") == 0;
                tokens.push_back({ Token::Kind::Sign, text.substr(at, two ? 2 : 1) });
                at += two ? 2 : 1;
            }
        }
        return tokens;
    }

    std::string Joined(const std::vector<Token>& tokens, size_t from, size_t to)
    {
        std::string text;
        for (size_t i = from; i < to && i < tokens.size(); ++i) {
            const std::string& part = tokens[i].text;
            const char* const mark = tokens[i].kind != Token::Kind::Text ? "" : part.find('~') == std::string::npos ? "~"
                : part.find('"') == std::string::npos                                                               ? "\""
                                                                                                                    : "%";
            text += (text.empty() ? "" : " ") + (mark + part) + mark;
        }
        return text;
    }

    bool HasWord(const std::string& list, const std::string& wanted)
    {
        for (size_t pos = 0; pos < list.size();) {
            const size_t start = list.find_first_not_of(" \t\r\n", pos);
            if (start == std::string::npos)
                return false;
            const size_t end = std::min(list.find_first_of(" \t\r\n", start), list.size());
            if (EqualsNoCase(list.substr(start, end - start), wanted))
                return true;
            pos = end;
        }
        return false;
    }

    enum class Truth { No,
        Unknown,
        Yes };

    Truth Not(Truth truth) { return truth == Truth::Yes ? Truth::No : truth == Truth::No ? Truth::Yes
                                                                                         : Truth::Unknown; }

    // Works out a condition. What it doesn't know is Unknown, and stays so
    // through "not", "and" and "or" unless the other side decides.
    class Condition {
    public:
        Condition(const std::vector<Token>& tokens, size_t at)
            : m_tokens(tokens)
            , m_at(at)
        {
        }

        // Not set: not known.
        const std::vector<GameFacts::Part>* parts = nullptr;
        const std::set<std::string>* files = nullptr;
        // Taken for not known, whether it is there or not.
        GameFacts::Part ignored { {}, -1 };
        // Every part it asks for.
        std::vector<GameFacts::Part> asked;

        Truth Value() { return Or(0); }
        size_t End() const { return m_at; }

        static bool Begins(const Token& token)
        {
            if (token.IsSign("(") || token.IsSign("!"))
                return true;
            for (const char* word : { "NOT", "GAME_IS", "ENGINE_IS", "GAME_INCLUDES", "FILE_EXISTS", "FILE_EXISTS_IN_GAME", "MOD_IS_INSTALLED", "VARIABLE_IS_SET", "FILE_CONTAINS", "FILE_CONTAINS_EVALUATED", "FILE_SIZE", "VALID_SCRIPT_TRIGGERS", "VALID_SCRIPT_ACTIONS", "RESOURCE_CONTAINS", "IS_AN_INT" }) {
                if (token.Is(word))
                    return true;
            }
            return false;
        }

    private:
        bool There() const { return m_at < m_tokens.size(); }
        const Token& Here() const { return m_tokens[m_at]; }
        bool Take(const char* word, const char* sign)
        {
            if (!There() || !(Here().Is(word) || Here().IsSign(sign)))
                return false;
            ++m_at;
            return true;
        }

        Truth Or(int depth)
        {
            Truth left = And(depth);
            while (Take("OR", "||")) {
                const Truth right = And(depth);
                left = std::max(left, right);
            }
            return left;
        }

        Truth And(int depth)
        {
            Truth left = Compared(depth);
            while (Take("AND", "&&")) {
                const Truth right = Compared(depth);
                left = std::min(left, right);
            }
            return left;
        }

        Truth Compared(int depth)
        {
            Truth value = One(depth);
            static const char* const signs[] = { "=", "==", "!=", "<", ">", "+", "-", "*", "/" };
            static const char* const words[] = { "STRING_EQUAL", "STRING_EQUAL_CASE", "STRING_COMPARE", "STRING_COMPARE_CASE", "STR_EQ", "STR_CMP", "STRING_MATCHES_REGEXP", "STRING_CONTAINS_REGEXP", "EQUALS", "NOT_EQUAL_TO", "GT", "GTE", "LT", "LTE", "BAND", "BOR", "MODULO" };
            while (There() && (std::any_of(std::begin(signs), std::end(signs), [&](const char* sign) { return Here().IsSign(sign); }) || std::any_of(std::begin(words), std::end(words), [&](const char* word) { return Here().Is(word); }))) {
                ++m_at;
                if (There() && Here().IsSign("="))
                    ++m_at; // ">=" comes in two pieces
                One(depth);
                value = Truth::Unknown;
            }
            return value;
        }

        std::string Argument()
        {
            return There() && (Here().IsText() || Here().kind == Token::Kind::Word) ? m_tokens[m_at++].text : std::string();
        }

        Truth One(int depth)
        {
            if (!There() || depth > 60)
                return Truth::Unknown;
            if (Take("NOT", "!"))
                return Not(One(depth + 1));
            if (Take("", "(")) {
                const Truth value = Or(depth + 1);
                // Whatever wasn't understood in there.
                for (int open = 1; There() && open > 0; ++m_at)
                    open += Here().IsSign("(") ? 1 : Here().IsSign(")") ? -1
                                                                        : 0;
                return value;
            }
            if (Here().kind != Token::Kind::Word) {
                ++m_at;
                return Truth::Unknown;
            }
            const Token word = m_tokens[m_at++];
            if (word.Is("GAME_IS") || word.Is("ENGINE_IS"))
                return HasWord(Argument(), "iwd2") ? Truth::Yes : Truth::No;
            if (word.Is("GAME_INCLUDES"))
                return EqualsNoCase(Trim(Argument()), "iwd2") ? Truth::Yes : Truth::No;
            if (word.Is("FILE_EXISTS_IN_GAME")) {
                const std::string file = LowerAscii(Argument());
                return files == nullptr || files->empty() || file.find('%') != std::string::npos ? Truth::Unknown : files->count(file) != 0 ? Truth::Yes
                                                                                                                                            : Truth::No;
            }
            if (word.Is("MOD_IS_INSTALLED")) {
                const std::string mod = ModId(Argument());
                const std::string number = Argument();
                return Installed({ mod, std::atoi(number.c_str()) });
            }
            if (word.text.find_first_not_of("0123456789") == std::string::npos)
                return std::atoi(word.text.c_str()) != 0 ? Truth::Yes : Truth::No;
            // Something else, with what belongs to it.
            while (There() && Here().IsText())
                ++m_at;
            return Truth::Unknown;
        }

        Truth Installed(const GameFacts::Part& part)
        {
            asked.push_back(part);
            if (parts == nullptr || (part.mod == ignored.mod && part.number == ignored.number))
                return Truth::Unknown;
            return std::any_of(parts->begin(), parts->end(), [&](const GameFacts::Part& one) { return one.mod == part.mod && one.number == part.number; }) ? Truth::Yes : Truth::No;
        }

        const std::vector<Token>& m_tokens;
        size_t m_at;
    };

    // The lines "@12 = ~text~" of a mod's texts.
    std::string TextLine(const std::string& data, const std::string& line)
    {
        const std::vector<Token> tokens = Tokens(data);
        std::string found;
        for (size_t i = 0; i + 2 < tokens.size(); ++i) {
            if (tokens[i].kind == Token::Kind::Line && tokens[i].text == line && tokens[i + 1].IsSign("=") && tokens[i + 2].kind == Token::Kind::Text)
                found = tokens[i + 2].text;
        }
        return found;
    }

    // A path of the script below the mod's folder, whatever the case.
    std::optional<stdfs::path> Below(const stdfs::path& folder, std::string name)
    {
        std::replace(name.begin(), name.end(), '\\', '/');
        stdfs::path path = folder;
        for (size_t pos = 0; pos <= name.size();) {
            const size_t end = std::min(name.find('/', pos), name.size());
            const std::string part = name.substr(pos, end - pos);
            pos = end + 1;
            if (part.empty() || part == ".")
                continue;
            if (part == "..")
                return std::nullopt;
            const std::optional<stdfs::path> child = FindChild(path, part);
            if (!child)
                return std::nullopt;
            path = *child;
        }
        return path;
    }

    std::vector<std::string> Ids(const std::string& list)
    {
        std::vector<std::string> ids;
        for (size_t pos = 0; pos < list.size();) {
            const size_t end = std::min(list.find(',', pos), list.size());
            const std::string id = ModId(Trim(list.substr(pos, end - pos)));
            pos = end + 1;
            if (!id.empty())
                ids.push_back(id);
        }
        return ids;
    }

    Json TextList(const std::vector<std::string>& texts)
    {
        Json list = Json::List();
        for (const std::string& text : texts)
            list.Append(text);
        return list;
    }

    std::vector<std::string> TextsOf(const Json& json)
    {
        std::vector<std::string> texts;
        for (const Json& item : json.Items())
            texts.push_back(item.AsText());
        return texts;
    }

}

std::string Shown(const std::string& text)
{
    // 0x80 to 0x9F of code page 1252; the rest is as in Unicode.
    static const unsigned kUpper[32] = { 0x20AC, 0x2022, 0x201A, 0x0192, 0x201E, 0x2026, 0x2020, 0x2021, 0x02C6, 0x2030, 0x0160, 0x2039, 0x0152, 0x2022, 0x017D, 0x2022,
        0x2022, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2013, 0x2014, 0x02DC, 0x2122, 0x0161, 0x203A, 0x0153, 0x2022, 0x017E, 0x0178 };
    // One wrong byte, and the whole of it is in the older code.
    bool utf8 = true;
    for (size_t at = 0; at < text.size() && utf8;) {
        const size_t length = CharacterAt(text, at);
        utf8 = length > 0;
        at += length;
    }
    std::string shown;
    for (size_t at = text.compare(0, 3, "\xEF\xBB\xBF") == 0 ? 3 : 0; at < text.size(); ++at) {
        const unsigned char c = static_cast<unsigned char>(text[at]);
        if (c == '\r')
            continue;
        if (c < 32 && c != '\n')
            shown += ' ';
        else if (c < 0x80 || utf8)
            shown += static_cast<char>(c);
        else
            AppendUtf8(shown, c < 0xA0 ? kUpper[c - 0x80] : c);
    }
    return shown;
}

std::string ShownLine(const std::string& text)
{
    std::string line;
    for (const char c : Shown(text)) {
        const bool blank = c == ' ' || c == '\n';
        if (!blank || (!line.empty() && line.back() != ' '))
            line += blank ? ' ' : c;
    }
    return Trim(line);
}

const ModChoice* Mod::Find(int number) const
{
    const auto it = std::find_if(choices.begin(), choices.end(), [&](const ModChoice& choice) { return choice.number == number; });
    return it == choices.end() ? nullptr : &*it;
}

std::string ModId(const std::string& script)
{
    std::string id = LowerAscii(script);
    const size_t slash = id.find_last_of("/\\");
    if (slash != std::string::npos)
        id = id.substr(slash + 1);
    if (EndsWithNoCase(id, ".tp2"))
        id.resize(id.size() - 4);
    if (id.compare(0, 6, "setup-") == 0)
        id = id.substr(6);
    return Trim(id);
}

Json ModToJson(const Mod& mod)
{
    Json json = Json::Object();
    json.Set("id", mod.id).Set("name", mod.name).Set("author", mod.author).Set("about", mod.about).Set("version", mod.version);
    json.Set("readme", mod.readme).Set("page", mod.page).Set("forum", mod.forum).Set("address", mod.address).Set("from", mod.from).Set("release", mod.release);
    json.Set("before", TextList(mod.before)).Set("after", TextList(mod.after));
    json.Set("script", mod.script);
    Json languages = Json::List();
    for (const ModLanguage& language : mod.languages)
        languages.Append(Json::Object().Set("name", language.name).Set("folder", language.folder));
    json.Set("languages", languages).Set("language", mod.language);
    Json choices = Json::List();
    for (const ModChoice& choice : mod.choices) {
        Json one = Json::Object();
        one.Set("number", choice.number).Set("name", choice.name);
        if (!choice.heading.empty())
            one.Set("heading", choice.heading);
        if (!choice.question.empty())
            one.Set("question", choice.question);
        if (!choice.needs.empty())
            one.Set("needs", TextList(choice.needs));
        choices.Append(one);
    }
    json.Set("choices", choices);
    json.Set("asks", mod.asks).Set("changes_program", mod.changesProgram);
    json.Set("hash", mod.hash).Set("bytes", mod.bytes);
    return json;
}

Mod ModFromJson(const Json& json)
{
    Mod mod;
    mod.id = json["id"].AsText();
    mod.name = json["name"].AsText();
    mod.author = json["author"].AsText();
    mod.about = json["about"].AsText();
    mod.version = json["version"].AsText();
    mod.readme = json["readme"].AsText();
    mod.page = json["page"].AsText();
    mod.forum = json["forum"].AsText();
    mod.address = json["address"].AsText();
    mod.from = json["from"].AsText();
    mod.release = json["release"].AsText();
    mod.before = TextsOf(json["before"]);
    mod.after = TextsOf(json["after"]);
    mod.script = json["script"].AsText();
    for (const Json& language : json["languages"].Items())
        mod.languages.push_back({ language["name"].AsText(), language["folder"].AsText() });
    mod.language = static_cast<int>(json["language"].AsInt());
    for (const Json& one : json["choices"].Items()) {
        ModChoice choice;
        choice.number = static_cast<int>(one["number"].AsInt());
        choice.name = one["name"].AsText();
        choice.heading = one["heading"].AsText();
        choice.question = one["question"].AsText();
        choice.needs = TextsOf(one["needs"]);
        mod.choices.push_back(std::move(choice));
    }
    mod.asks = json["asks"].AsBool();
    mod.changesProgram = json["changes_program"].AsBool();
    mod.hash = json["hash"].AsText();
    mod.bytes = static_cast<uint64_t>(json["bytes"].AsInt());
    return mod;
}

ModScript ReadScript(const std::string& text)
{
    const std::vector<Token> tokens = Tokens(text);
    ModScript script;
    int number = -1;
    bool choices = false;
    const auto textAt = [&](size_t at) { return at < tokens.size() && tokens[at].IsText(); };
    for (size_t i = 0; i < tokens.size(); ++i) {
        const Token& token = tokens[i];
        if (token.kind != Token::Kind::Word)
            continue;
        if (!choices && textAt(i + 1)) {
            if (token.Is("VERSION"))
                script.version = tokens[i + 1].text;
            else if (token.Is("AUTHOR") || (token.Is("SUPPORT") && script.author.empty() && tokens[i + 1].text.find("//") == std::string::npos))
                script.author = tokens[i + 1].text;
            else if (token.Is("README"))
                script.readme = tokens[i + 1].text;
            if (token.Is("LANGUAGE") && textAt(i + 2)) {
                script.languages.push_back({ ShownLine(tokens[i + 1].text), tokens[i + 2].text });
                script.texts.emplace_back();
                for (i += 3; textAt(i); ++i)
                    script.texts.back().push_back(tokens[i].text);
                --i;
                continue;
            }
        }
        // "BEGIN ~name~" starts a choice; a list of texts is written so too.
        if (!token.Is("BEGIN") || !textAt(i + 1) || (i >= 2 && LowerAscii(tokens[i - 2].text).find("array") != std::string::npos))
            continue;
        choices = true;
        ++number;
        std::vector<std::string> needs;
        size_t at = i + 2;
        const auto condition = [&](bool turned) {
            Condition value(tokens, at);
            value.Value();
            const std::string words = Joined(tokens, at, value.End());
            needs.push_back(turned ? "NOT ( " + words + " )" : words);
            at = value.End();
        };
        for (bool more = true; more && at < tokens.size();) {
            const Token& flag = tokens[at];
            if (flag.Is("DESIGNATED") && at + 1 < tokens.size()) {
                number = std::atoi(tokens[at + 1].text.c_str());
                at += 2;
            } else if (flag.Is("NO_LOG_RECORD") || flag.Is("INSTALL_BY_DEFAULT")) {
                ++at;
            } else if (flag.Is("DEPRECATED") || flag.Is("LABEL") || flag.Is("METADATA")) {
                at += 2;
            } else if (flag.Is("GROUP") || flag.Is("SUBCOMPONENT") || flag.Is("FORCED_SUBCOMPONENT")) {
                at += 2;
                if (at < tokens.size() && Condition::Begins(tokens[at]))
                    condition(false);
            } else if (flag.Is("REQUIRE_PREDICATE")) {
                ++at;
                condition(false);
                at += textAt(at) ? 1u : 0u;
            } else if ((flag.Is("REQUIRE_COMPONENT") || flag.Is("FORBID_COMPONENT")) && at + 2 < tokens.size()) {
                needs.push_back((flag.Is("REQUIRE_COMPONENT") ? "" : "NOT ") + ("MOD_IS_INSTALLED " + Joined(tokens, at + 1, at + 3)));
                at += 4;
            } else {
                more = false;
            }
        }
        script.needs[number] = std::move(needs);
        i = at - 1;
    }
    return script;
}

Mod ReadMod(const stdfs::path& folder, const std::string& scriptName)
{
    Mod mod;
    mod.id = ModId(scriptName);
    mod.script = scriptName;
    mod.name = ShownLine(mod.id);
    std::string text;
    const stdfs::path scriptPath = folder / FromUtf8(scriptName);
    ReadWholeFile(scriptPath, text);
    const ModScript script = ReadScript(text);
    mod.languages = script.languages;
    for (size_t i = 0; i < mod.languages.size(); ++i) {
        if (LowerAscii(mod.languages[i].name + " " + mod.languages[i].folder).find("english") != std::string::npos) {
            mod.language = static_cast<int>(i);
            break;
        }
    }
    const size_t language = static_cast<size_t>(mod.language);
    const auto said = [&](const std::string& words) {
        if (words.empty() || words[0] != '@')
            return ShownLine(words);
        std::string found;
        if (language < script.texts.size()) {
            for (const std::string& name : script.texts[language]) {
                std::string data;
                if (const std::optional<stdfs::path> path = Below(folder, name); path && ReadWholeFile(*path, data)) {
                    if (const std::string line = TextLine(data, words); !line.empty())
                        found = line;
                }
            }
        }
        return ShownLine(found);
    };
    mod.version = said(script.version);
    mod.author = said(script.author);
    std::string readme = script.readme;
    if (const size_t place = LowerAscii(readme).find("%language%"); place != std::string::npos)
        readme.replace(place, 10, language < mod.languages.size() ? mod.languages[language].folder : std::string());
    if (const std::optional<stdfs::path> path = Below(folder, readme); path && IsFile(*path))
        mod.readme = ToUtf8Generic(path->lexically_relative(folder));

    // <id>.ini lies beside the script, or in the mod's own folder.
    std::optional<stdfs::path> about = FindChild(scriptPath.parent_path(), mod.id + ".ini");
    if (const std::optional<stdfs::path> own = FindChild(folder, mod.id); !about && own)
        about = FindChild(*own, mod.id + ".ini");
    std::string data;
    if (about && ReadWholeFile(*about, data, 256u * 1024u)) {
        IniFile ini;
        ini.Parse(data.compare(0, 3, "\xEF\xBB\xBF") == 0 ? data.substr(3) : data);
        const auto value = [&](const char* key) {
            std::string line = ShownLine(ini.Get("Metadata", key).value_or(""));
            if (line.size() >= 2 && line.front() == '"' && line.back() == '"')
                line = Trim(line.substr(1, line.size() - 2));
            return line;
        };
        const auto take = [&](std::string& to, const char* key) {
            if (const std::string line = value(key); !line.empty())
                to = line;
        };
        const auto address = [&](std::string& to, const char* key) {
            // Only what a browser may be given.
            if (const std::string line = value(key); line.compare(0, 8, "https://") == 0 || line.compare(0, 7, "http://") == 0)
                to = line;
        };
        take(mod.name, "Name");
        take(mod.author, "Author");
        take(mod.about, "Description");
        if (mod.readme.empty())
            address(mod.readme, "Readme");
        address(mod.page, "Homepage");
        address(mod.forum, "Forum");
        address(mod.address, "Download");
        mod.before = Ids(value("Before"));
        mod.after = Ids(value("After"));
    }
    return mod;
}

bool ReadChoices(const std::string& output, const std::map<int, std::vector<std::string>>& needs, std::vector<ModChoice>& choices)
{
    choices.clear();
    for (size_t pos = 0; pos < output.size();) {
        const size_t end = std::min(output.find('\n', pos), output.size());
        const std::string line = Trim(output.substr(pos, end - pos));
        const size_t at = pos;
        pos = end + 1;
        if (line.compare(0, 2, "[{") != 0 && line != "[]")
            continue;
        // To the end of the output: a name may go over several lines.
        const std::optional<Json> json = Json::Parse(ShownLine(output.substr(at)));
        if (!json)
            continue;
        for (const Json& one : json->Items()) {
            ModChoice choice;
            choice.number = static_cast<int>(one["number"].AsInt(-1));
            choice.name = ShownLine(one["name"].AsText());
            choice.question = ShownLine(one["subgroup"].AsText());
            // Only what stands under one heading; the others are for all.
            if (one["group"].Items().size() == 1)
                choice.heading = ShownLine(one["group"].Items().front().AsText());
            if (const auto known = needs.find(choice.number); known != needs.end())
                choice.needs = known->second;
            if (choice.number >= 0)
                choices.push_back(std::move(choice));
        }
        return true;
    }
    return false;
}

std::vector<GameFacts::Part> PartsInLog(const std::string& log)
{
    std::vector<GameFacts::Part> parts;
    for (size_t pos = 0; pos < log.size();) {
        const size_t end = std::min(log.find('\n', pos), log.size());
        const std::string line = Trim(log.substr(pos, end - pos));
        pos = end + 1;
        // ~MOD/SETUP-MOD.TP2~ #0 #10 // Its name
        const size_t close = line.find('~', 1);
        if (line.empty() || line[0] != '~' || close == std::string::npos)
            continue;
        const size_t language = line.find('#', close);
        const size_t number = language == std::string::npos ? language : line.find('#', language + 1);
        if (number != std::string::npos)
            parts.push_back({ ModId(line.substr(1, close - 1)), std::atoi(line.c_str() + number + 1) });
    }
    return parts;
}

std::set<std::string> GameFiles(const stdfs::path& game)
{
    // The kinds a condition may ask for, by their number in CHITIN.KEY.
    static const std::map<unsigned, const char*> kKinds { { 0x001, "bmp" }, { 0x002, "mve" }, { 0x004, "wav" }, { 0x006, "plt" }, { 0x3E8, "bam" }, { 0x3E9, "wed" }, { 0x3EA, "chu" }, { 0x3EB, "tis" }, { 0x3EC, "mos" }, { 0x3ED, "itm" }, { 0x3EE, "spl" }, { 0x3EF, "bcs" }, { 0x3F0, "ids" }, { 0x3F1, "cre" }, { 0x3F2, "are" }, { 0x3F3, "dlg" }, { 0x3F4, "2da" }, { 0x3F5, "gam" }, { 0x3F6, "sto" }, { 0x3F7, "wmp" }, { 0x3F8, "eff" }, { 0x3F9, "bs" }, { 0x3FA, "chr" }, { 0x3FB, "vvc" }, { 0x3FC, "vef" }, { 0x3FD, "pro" }, { 0x3FE, "bio" }, { 0x802, "ini" }, { 0x803, "src" } };
    std::set<std::string> files;
    std::string key;
    const std::optional<stdfs::path> path = FindChild(game, "chitin.key");
    if (!path || !ReadWholeFile(*path, key) || key.compare(0, 8, "KEY V1  ") != 0 || key.size() < 24)
        return files;
    const auto number = [&](size_t at, size_t bytes) {
        size_t value = 0;
        for (size_t i = 0; i < bytes; ++i)
            value |= static_cast<size_t>(static_cast<unsigned char>(key[at + i])) << (8 * i);
        return value;
    };
    const size_t count = number(12, 4);
    const size_t table = number(20, 4);
    constexpr size_t kEntry = 14;
    for (size_t i = 0; i < count && table + (i + 1) * kEntry <= key.size(); ++i) {
        const size_t at = table + i * kEntry;
        const auto kind = kKinds.find(static_cast<unsigned>(number(at + 8, 2)));
        if (kind != kKinds.end())
            files.insert(LowerAscii(std::string(key.c_str() + at, std::min<size_t>(8, std::strlen(key.c_str() + at)))) + "." + kind->second);
    }
    if (const std::optional<stdfs::path> folder = FindChild(game, "override")) {
        for (const std::string& name : ListNames(*folder))
            files.insert(LowerAscii(name));
    }
    return files;
}

Fit CheckFit(const ModChoice& choice, const GameFacts& facts)
{
    for (const std::string& words : choice.needs) {
        const std::vector<Token> tokens = Tokens(words);
        const auto value = [&](const std::vector<GameFacts::Part>* parts, const std::set<std::string>* files, const GameFacts::Part* ignored, std::vector<GameFacts::Part>* asked) {
            Condition condition(tokens, 0);
            condition.parts = parts;
            condition.files = files;
            if (ignored != nullptr)
                condition.ignored = *ignored;
            const Truth truth = condition.Value();
            if (asked != nullptr)
                *asked = condition.asked;
            return truth;
        };
        if (value(nullptr, nullptr, nullptr, nullptr) == Truth::No)
            return { Fit::Kind::OtherGame, {} };
        std::vector<GameFacts::Part> asked;
        if (value(&facts.parts, nullptr, nullptr, &asked) == Truth::No) {
            for (const GameFacts::Part& part : asked) {
                if (value(&facts.parts, nullptr, &part, nullptr) == Truth::No)
                    continue;
                const bool there = std::any_of(facts.parts.begin(), facts.parts.end(), [&](const GameFacts::Part& one) { return one.mod == part.mod && one.number == part.number; });
                return { there ? Fit::Kind::NotWith : Fit::Kind::Needs, part };
            }
            return { Fit::Kind::Missing, {} };
        }
        if (value(&facts.parts, &facts.files, nullptr, nullptr) == Truth::No)
            return { Fit::Kind::Missing, {} };
    }
    return {};
}

}

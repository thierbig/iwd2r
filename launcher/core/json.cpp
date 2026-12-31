#include "launcher/core/json.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <locale>
#include <sstream>

namespace launcher {

namespace {

    class Reader {
    public:
        explicit Reader(const std::string& text)
            : m_text(text)
        {
        }

        std::optional<Json> Document(std::string* why)
        {
            // A byte order mark, as Notepad may write it.
            if (m_text.compare(0, 3, "\xEF\xBB\xBF") == 0)
                m_pos = 3;
            Json value;
            bool good = Value(value, 0);
            if (good) {
                Blanks();
                if (m_pos != m_text.size())
                    good = Fail("text after the end");
            }
            if (good)
                return value;
            if (why != nullptr)
                *why = m_why + " at character " + std::to_string(m_pos + 1);
            return std::nullopt;
        }

    private:
        bool Fail(const char* why)
        {
            if (m_why.empty())
                m_why = why;
            return false;
        }

        void Blanks()
        {
            while (m_pos < m_text.size() && std::strchr(" \t\r\n", m_text[m_pos]) != nullptr && m_text[m_pos] != '\0')
                ++m_pos;
        }

        bool Take(char c)
        {
            Blanks();
            if (m_pos >= m_text.size() || m_text[m_pos] != c)
                return false;
            ++m_pos;
            return true;
        }

        bool Word(const char* word)
        {
            const size_t length = std::strlen(word);
            if (m_text.compare(m_pos, length, word) != 0)
                return Fail("unknown word");
            m_pos += length;
            return true;
        }

        bool Value(Json& value, int depth)
        {
            if (depth > 64)
                return Fail("nested too deeply");
            Blanks();
            if (m_pos >= m_text.size())
                return Fail("the text ends too early");
            const char c = m_text[m_pos];
            if (c == '{')
                return ObjectValue(value, depth);
            if (c == '[')
                return ListValue(value, depth);
            if (c == '"') {
                std::string text;
                if (!Text(text))
                    return false;
                value = Json(std::move(text));
                return true;
            }
            if (c == 't') {
                value = Json(true);
                return Word("true");
            }
            if (c == 'f') {
                value = Json(false);
                return Word("false");
            }
            if (c == 'n') {
                value = Json();
                return Word("null");
            }
            return Number(value);
        }

        bool ObjectValue(Json& value, int depth)
        {
            value = Json::Object();
            ++m_pos;
            if (Take('}'))
                return true;
            do {
                Blanks();
                std::string key;
                if (m_pos >= m_text.size() || m_text[m_pos] != '"')
                    return Fail("expected a name in quotes");
                if (!Text(key))
                    return false;
                if (!Take(':'))
                    return Fail("expected ':'");
                Json member;
                if (!Value(member, depth + 1))
                    return false;
                value.Set(key, std::move(member));
            } while (Take(','));
            return Take('}') || Fail("expected ',' or '}'");
        }

        bool ListValue(Json& value, int depth)
        {
            value = Json::List();
            ++m_pos;
            if (Take(']'))
                return true;
            do {
                Json item;
                if (!Value(item, depth + 1))
                    return false;
                value.Append(std::move(item));
            } while (Take(','));
            return Take(']') || Fail("expected ',' or ']'");
        }

        bool Hex4(unsigned& code)
        {
            code = 0;
            for (int i = 0; i < 4; ++i, ++m_pos) {
                if (m_pos >= m_text.size())
                    return Fail("the text ends too early");
                const char c = m_text[m_pos];
                code <<= 4;
                if (c >= '0' && c <= '9')
                    code |= static_cast<unsigned>(c - '0');
                else if (c >= 'a' && c <= 'f')
                    code |= static_cast<unsigned>(c - 'a' + 10);
                else if (c >= 'A' && c <= 'F')
                    code |= static_cast<unsigned>(c - 'A' + 10);
                else
                    return Fail("bad \\u code");
            }
            return true;
        }

        static void AppendUtf8(std::string& text, unsigned code)
        {
            if (code < 0x80) {
                text += static_cast<char>(code);
            } else if (code < 0x800) {
                text += static_cast<char>(0xC0 | (code >> 6));
                text += static_cast<char>(0x80 | (code & 63));
            } else if (code < 0x10000) {
                text += static_cast<char>(0xE0 | (code >> 12));
                text += static_cast<char>(0x80 | ((code >> 6) & 63));
                text += static_cast<char>(0x80 | (code & 63));
            } else {
                text += static_cast<char>(0xF0 | (code >> 18));
                text += static_cast<char>(0x80 | ((code >> 12) & 63));
                text += static_cast<char>(0x80 | ((code >> 6) & 63));
                text += static_cast<char>(0x80 | (code & 63));
            }
        }

        bool Text(std::string& text)
        {
            ++m_pos;
            while (m_pos < m_text.size()) {
                const char c = m_text[m_pos++];
                if (c == '"')
                    return true;
                if (static_cast<unsigned char>(c) < 0x20)
                    return Fail("a line ends inside quotes");
                if (c != '\\') {
                    text += c;
                    continue;
                }
                if (m_pos >= m_text.size())
                    break;
                const char escape = m_text[m_pos++];
                unsigned code = 0;
                switch (escape) {
                case '"':
                case '\\':
                case '/':
                    text += escape;
                    break;
                case 'b':
                    text += '\b';
                    break;
                case 'f':
                    text += '\f';
                    break;
                case 'n':
                    text += '\n';
                    break;
                case 'r':
                    text += '\r';
                    break;
                case 't':
                    text += '\t';
                    break;
                case 'u':
                    if (!Hex4(code))
                        return false;
                    if (code >= 0xD800 && code < 0xDC00 && m_text.compare(m_pos, 2, "\\u") == 0) {
                        m_pos += 2;
                        unsigned low = 0;
                        if (!Hex4(low))
                            return false;
                        code = 0x10000 + ((code - 0xD800) << 10) + ((low - 0xDC00) & 0x3FF);
                    }
                    AppendUtf8(text, code);
                    break;
                default:
                    // A Windows path typed with single backslashes ends here.
                    return Fail("unknown \\ code (write \\\\ for a backslash)");
                }
            }
            return Fail("missing closing quote");
        }

        bool Number(Json& value)
        {
            size_t end = m_pos;
            while (end < m_text.size() && std::strchr("+-.eE0123456789", m_text[end]) != nullptr && m_text[end] != '\0')
                ++end;
            if (end == m_pos)
                return Fail("unexpected character");
            // Not strtod: it follows the user's locale (a decimal comma).
            std::istringstream in(m_text.substr(m_pos, end - m_pos));
            in.imbue(std::locale::classic());
            double number = 0;
            in >> number;
            if (in.fail() || !in.eof())
                return Fail("bad number");
            m_pos = end;
            value = Json(number);
            return true;
        }

        const std::string& m_text;
        size_t m_pos = 0;
        std::string m_why;
    };

    void WriteText(std::string& out, const std::string& text)
    {
        out += '"';
        for (const char c : text) {
            switch (c) {
            case '"':
                out += "\\\"";
                break;
            case '\\':
                out += "\\\\";
                break;
            case '\n':
                out += "\\n";
                break;
            case '\r':
                out += "\\r";
                break;
            case '\t':
                out += "\\t";
                break;
            default:
                if (static_cast<unsigned char>(c) < 0x20) {
                    char code[8];
                    std::snprintf(code, sizeof(code), "\\u%04x", static_cast<unsigned>(static_cast<unsigned char>(c)));
                    out += code;
                } else {
                    out += c;
                }
            }
        }
        out += '"';
    }

}

Json::Json(bool value)
    : m_kind(Kind::Bool)
    , m_bool(value)
{
}

Json::Json(int value)
    : m_kind(Kind::Number)
    , m_number(value)
{
}

Json::Json(int64_t value)
    : m_kind(Kind::Number)
    , m_number(static_cast<double>(value))
{
}

Json::Json(uint64_t value)
    : m_kind(Kind::Number)
    , m_number(static_cast<double>(value))
{
}

Json::Json(double value)
    : m_kind(Kind::Number)
    , m_number(value)
{
}

Json::Json(const char* value)
    : m_kind(Kind::Text)
    , m_text(value)
{
}

Json::Json(std::string value)
    : m_kind(Kind::Text)
    , m_text(std::move(value))
{
}

Json Json::List()
{
    Json value;
    value.m_kind = Kind::List;
    return value;
}

Json Json::Object()
{
    Json value;
    value.m_kind = Kind::Object;
    return value;
}

std::optional<Json> Json::Parse(const std::string& text, std::string* why)
{
    return Reader(text).Document(why);
}

bool Json::AsBool(bool fallback) const
{
    return m_kind == Kind::Bool ? m_bool : fallback;
}

double Json::AsNumber(double fallback) const
{
    return m_kind == Kind::Number ? m_number : fallback;
}

int64_t Json::AsInt(int64_t fallback) const
{
    if (m_kind != Kind::Number || !(std::fabs(m_number) < 9.0e15))
        return fallback;
    return static_cast<int64_t>(m_number);
}

std::string Json::AsText(const std::string& fallback) const
{
    return m_kind == Kind::Text ? m_text : fallback;
}

void Json::Append(Json value)
{
    m_kind = Kind::List;
    m_items.push_back(std::move(value));
}

const Json* Json::Find(const std::string& key) const
{
    for (const auto& member : m_members) {
        if (member.first == key)
            return &member.second;
    }
    return nullptr;
}

const Json& Json::operator[](const std::string& key) const
{
    static const Json none;
    const Json* found = Find(key);
    return found != nullptr ? *found : none;
}

Json& Json::Set(const std::string& key, Json value)
{
    m_kind = Kind::Object;
    for (auto& member : m_members) {
        if (member.first == key) {
            member.second = std::move(value);
            return *this;
        }
    }
    m_members.emplace_back(key, std::move(value));
    return *this;
}

void Json::WriteTo(std::string& out, int depth, bool tidy) const
{
    const auto plain = [](const Json& one) { return one.m_kind != Kind::List && one.m_kind != Kind::Object; };
    if (tidy && (m_kind == Kind::List || m_kind == Kind::Object) && std::all_of(m_items.begin(), m_items.end(), plain) && std::all_of(m_members.begin(), m_members.end(), [&](const auto& member) { return plain(member.second); })) {
        const bool list = m_kind == Kind::List;
        out += list ? "[" : "{";
        const char* between = " ";
        for (const Json& item : m_items) {
            out += between;
            item.WriteTo(out, depth, tidy);
            between = ", ";
        }
        for (const auto& member : m_members) {
            out += between;
            WriteText(out, member.first);
            out += ": ";
            member.second.WriteTo(out, depth, tidy);
            between = ", ";
        }
        out += m_items.empty() && m_members.empty() ? "" : " ";
        out += list ? "]" : "}";
        return;
    }
    const std::string indent(static_cast<size_t>(depth + 1) * 2, ' ');
    const std::string outdent(static_cast<size_t>(depth) * 2, ' ');
    switch (m_kind) {
    case Kind::Null:
        out += "null";
        break;
    case Kind::Bool:
        out += m_bool ? "true" : "false";
        break;
    case Kind::Number: {
        std::ostringstream text;
        text.imbue(std::locale::classic());
        text.precision(17);
        if (std::fabs(m_number) < 9.0e15 && m_number == std::floor(m_number))
            text << static_cast<int64_t>(m_number);
        else if (std::isfinite(m_number))
            text << m_number;
        else
            text << 0;
        out += text.str();
        break;
    }
    case Kind::Text:
        WriteText(out, m_text);
        break;
    case Kind::List:
        out += '[';
        for (size_t i = 0; i < m_items.size(); ++i) {
            out += (i == 0 ? "\n" : ",\n") + indent;
            m_items[i].WriteTo(out, depth + 1, tidy);
        }
        out += m_items.empty() ? "]" : "\n" + outdent + "]";
        break;
    case Kind::Object:
        out += '{';
        for (size_t i = 0; i < m_members.size(); ++i) {
            out += (i == 0 ? "\n" : ",\n") + indent;
            WriteText(out, m_members[i].first);
            out += ": ";
            m_members[i].second.WriteTo(out, depth + 1, tidy);
        }
        out += m_members.empty() ? "}" : "\n" + outdent + "}";
        break;
    }
}

std::string Json::Write(bool tidy) const
{
    std::string out;
    WriteTo(out, 0, tidy);
    out += '\n';
    return out;
}

}

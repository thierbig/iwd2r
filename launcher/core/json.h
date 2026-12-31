// A small JSON reader and writer for settings.json, state.json and the
// answers files. Objects keep the order of their keys, and keys the launcher
// does not know stay in the file.
#pragma once

#include <cstdint>
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace launcher {

class Json {
public:
    enum class Kind { Null,
        Bool,
        Number,
        Text,
        List,
        Object };

    Json() = default;
    Json(bool value);
    Json(int value);
    Json(int64_t value);
    Json(uint64_t value);
    Json(double value);
    Json(const char* value);
    Json(std::string value);
    static Json List();
    static Json Object();

    // Nothing, with why set, when text is not one JSON value.
    static std::optional<Json> Parse(const std::string& text, std::string* why = nullptr);
    // tidy: a list or an object without others in it stands on one line.
    std::string Write(bool tidy = false) const;

    Kind kind() const { return m_kind; }
    bool IsObject() const { return m_kind == Kind::Object; }

    // The value, or fallback when it is of another kind.
    bool AsBool(bool fallback = false) const;
    double AsNumber(double fallback = 0) const;
    int64_t AsInt(int64_t fallback = 0) const;
    std::string AsText(const std::string& fallback = {}) const;

    // A list's items; empty for another kind.
    const std::vector<Json>& Items() const { return m_items; }
    void Append(Json value);

    const std::vector<std::pair<std::string, Json>>& Members() const { return m_members; }
    // The member with this key, or null.
    const Json* Find(const std::string& key) const;
    // The member with this key, or a Null value.
    const Json& operator[](const std::string& key) const;
    // Replaces or adds a member; makes this an object.
    Json& Set(const std::string& key, Json value);

private:
    void WriteTo(std::string& out, int depth, bool tidy) const;

    Kind m_kind = Kind::Null;
    bool m_bool = false;
    double m_number = 0;
    std::string m_text;
    std::vector<Json> m_items;
    std::vector<std::pair<std::string, Json>> m_members;
};

}

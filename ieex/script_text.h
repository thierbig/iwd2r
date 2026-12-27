// How IWD2EE reads the text of a dialog's conditions and actions: what stands
// in quotes is one parameter, brackets and blanks in it included. The
// original stops at the first ')' and drops every blank. No engine types, so
// test_ieex.cpp tests it.
//
// The rules are IEex's (IEex_Extern_FindScriptingStringClosingParen and
// IEex_Extern_StripScriptingStringWhitespace in IEex_Action_State.lua, by
// Bubb; docs/THIRD_PARTY.md); no code is copied.
#ifndef IWD2R_IEEX_SCRIPT_TEXT_H
#define IWD2R_IEEX_SCRIPT_TEXT_H

#include <cstring>
#include <string>

namespace iwd2ee::script {

// Where the first ')' outside quotes is, -1 when there is none.
inline int ClosingParen(const std::string& text)
{
    bool quoted = false;
    for (std::size_t i = 0; i < text.size(); i++) {
        if (text[i] == '"') {
            quoted = !quoted;
        } else if (text[i] == ')' && !quoted) {
            return static_cast<int>(i);
        }
    }
    return -1;
}

// The line without what the script parser cannot use, up to a comment (two
// slashes). Text in quotes stays as it is. `isAlnum` says which characters
// are letters or digits.
template <class IsAlnum>
std::string Strip(const std::string& line, IsAlnum isAlnum)
{
    std::string out;
    bool quoted = false;
    char last = '\0';
    for (const char c : line) {
        if (c == '"') {
            quoted = !quoted;
        } else if (!quoted && c == '/' && last == '/') {
            break;
        }
        if (quoted || (c != '\0' && std::strchr("!\"#()*,-.[]_", c) != nullptr) || isAlnum(c)) {
            out += c;
        }
        last = c;
    }
    return out;
}

} // namespace iwd2ee::script

#endif

#include "platform/clipboard.h"

#include "platform/replay.h"
#include "platform/text_fonts.h"
#include "platform/win32_api.h"

#include <algorithm>
#include <cstdlib>
#include <cstring>
#include <mutex>

namespace platform::clipboard {

namespace {

    std::mutex g_mutex;
    std::string g_text; // the game's characters
    bool g_copied = false; // g_text waits to be handed over
    HGLOBAL g_lent = NULL; // what GetClipboardData gave out, until CloseClipboard

    // The plain letters of 0xC0 to 0xFF, in Windows-1252's order.
    const char* const kLetters[64] = {
        "A",
        "A",
        "A",
        "A",
        "A",
        "A",
        "AE",
        "C",
        "E",
        "E",
        "E",
        "E",
        "I",
        "I",
        "I",
        "I",
        "D",
        "N",
        "O",
        "O",
        "O",
        "O",
        "O",
        "",
        "O",
        "U",
        "U",
        "U",
        "U",
        "Y",
        "Th",
        "ss",
        "a",
        "a",
        "a",
        "a",
        "a",
        "a",
        "ae",
        "c",
        "e",
        "e",
        "e",
        "e",
        "i",
        "i",
        "i",
        "i",
        "d",
        "n",
        "o",
        "o",
        "o",
        "o",
        "o",
        "",
        "o",
        "u",
        "u",
        "u",
        "u",
        "y",
        "th",
        "y",
    };

    const char* Plain(unsigned char c)
    {
        if (c >= 0xC0)
            return kLetters[c - 0xC0];
        switch (c) {
        case 0x85:
            return "...";
        case 0x8A:
            return "S";
        case 0x8C:
            return "OE";
        case 0x8E:
            return "Z";
        case 0x91:
        case 0x92:
            return "'";
        case 0x93:
        case 0x94:
            return "\"";
        case 0x96:
        case 0x97:
            return "-";
        case 0x9A:
            return "s";
        case 0x9C:
            return "oe";
        case 0x9E:
            return "z";
        case 0x9F:
            return "Y";
        case 0xA0:
            return " ";
        default:
            return "";
        }
    }

    void Fetch()
    {
        char* const utf8 = SDL_GetClipboardText();
        if (!utf8)
            return;
        std::string text = ToGame(utf8);
        SDL_free(utf8);
        std::lock_guard<std::mutex> lock(g_mutex);
        if (!g_copied)
            g_text = std::move(text);
    }

}

std::string ToGame(const std::string& utf8)
{
    std::string out;
    const char* at = utf8.c_str();
    size_t left = utf8.size();
    while (left != 0 && out.size() < kLongest) {
        const Uint32 code = SDL_StepUTF8(&at, &left);
        if (code == 0)
            break;
        if (code == '\r') {
            // \r\n is one end of a line.
            if (left == 0 || *at != '\n')
                out += '\n';
        } else if (code == '\n') {
            out += '\n';
        } else if (code == '\t') {
            out += ' ';
        } else if (code >= 0x20 && code < 0x7F) {
            out += static_cast<char>(code);
        } else if (code >= 0xA0 && code <= 0xFF) {
            out += static_cast<char>(code);
        } else if (code > 0xFF) {
            for (int byte = 0x80; byte < 0xA0; byte++) {
                if (text::DecodeCp1252(static_cast<uint8_t>(byte)) == code) {
                    out += static_cast<char>(byte);
                    break;
                }
            }
        }
    }
    return out;
}

std::string FromGame(const std::string& text)
{
    std::string out;
    for (const char c : text) {
        if (c == '\r')
            continue;
        char utf8[4];
        const uint32_t code = static_cast<unsigned char>(c) < 0x80 ? static_cast<uint32_t>(c) : text::DecodeCp1252(static_cast<uint8_t>(c));
        out.append(utf8, static_cast<size_t>(SDL_UCS4ToUTF8(code, utf8) - utf8));
    }
    return out;
}

std::string Typed(const std::string& text, size_t room, bool digits)
{
    std::string out;
    for (const char c : text) {
        const unsigned char u = static_cast<unsigned char>(c);
        if (digits) {
            if (c >= '0' && c <= '9')
                out += c;
        } else if (c == '\n' || c == '\r') {
            out += ' ';
        } else if (u >= 0x20 && u < 0x7F) {
            out += c;
        } else {
            out += Plain(u);
        }
        if (out.size() >= room)
            break;
    }
    // A name copied with its line's end has none here.
    if (!text.empty() && (text.back() == '\n' || text.back() == '\r')) {
        while (!out.empty() && out.back() == ' ')
            out.pop_back();
    }
    return out.substr(0, room);
}

void KeyPressed(const SDL_KeyboardEvent& key)
{
    if (key.repeat || platform::replay::Active())
        return;
    const bool ctrl = key.scancode == SDL_SCANCODE_LCTRL || key.scancode == SDL_SCANCODE_RCTRL;
    const bool pastes = (key.scancode == SDL_SCANCODE_V && (key.mod & SDL_KMOD_CTRL) != 0)
        || (key.scancode == SDL_SCANCODE_INSERT && (key.mod & SDL_KMOD_SHIFT) != 0);
    if (ctrl || pastes)
        Fetch();
}

void Serve()
{
    std::string text;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        if (!g_copied)
            return;
        g_copied = false;
        text = FromGame(g_text);
    }
    SDL_SetClipboardText(text.c_str());
}

}

using namespace platform::clipboard;

BOOL OpenClipboard(HWND) { return platform::replay::Active() ? FALSE : TRUE; }

BOOL CloseClipboard()
{
    std::lock_guard<std::mutex> lock(g_mutex);
    std::free(g_lent);
    g_lent = NULL;
    return TRUE;
}

BOOL EmptyClipboard()
{
    std::lock_guard<std::mutex> lock(g_mutex);
    g_text.clear();
    return TRUE;
}

HANDLE GetClipboardData(UINT format)
{
    std::lock_guard<std::mutex> lock(g_mutex);
    if (format != CF_TEXT || g_text.empty() || platform::replay::Active())
        return NULL;
    std::free(g_lent);
    g_lent = std::malloc(g_text.size() + 1);
    if (g_lent != NULL)
        std::memcpy(g_lent, g_text.c_str(), g_text.size() + 1);
    return g_lent;
}

HANDLE SetClipboardData(UINT format, HANDLE memory)
{
    if (format != CF_TEXT || memory == NULL || platform::replay::Active())
        return NULL;
    std::lock_guard<std::mutex> lock(g_mutex);
    g_text = static_cast<const char*>(memory);
    g_text.erase(std::remove(g_text.begin(), g_text.end(), '\r'), g_text.end()); // soft breaks
    g_copied = true;
    // The clipboard owns the block from here on.
    if (g_lent != memory)
        std::free(g_lent);
    g_lent = memory;
    return memory;
}

BOOL IsClipboardFormatAvailable(UINT format)
{
    std::lock_guard<std::mutex> lock(g_mutex);
    return format == CF_TEXT && !g_text.empty() ? TRUE : FALSE;
}

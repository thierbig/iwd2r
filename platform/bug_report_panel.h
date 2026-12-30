// The bug report's panel (platform/bug_report.h): dark stone with the game's
// kind of lettering, drawn over the picture the game stopped at, at the
// window's resolution. Its size follows the window, not the INI's scales.
#pragma once

#include "platform/text_atlas.h"
#include "platform/text_overlay.h"

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace platform::bug_report {

// A text and where the next letter goes, in UTF-8.
class TextBox {
public:
    void Insert(const std::string& utf8);
    void Backspace();
    void Delete();
    void Left();
    void Right();
    void MoveTo(size_t caret);
    void Clear();
    const std::string& Text() const { return m_text; }
    size_t Caret() const { return m_caret; }

    static constexpr size_t kMost = 4000; // bytes

private:
    std::string m_text;
    size_t m_caret = 0;
};

// What the panel shows.
struct View {
    std::string title;
    bool field = false; // the text field, under this question
    std::string question;
    std::string hint; // small, at its right
    std::vector<std::string> lines; // paragraphs
    std::vector<std::string> buttons;
    // The button the keyboard is on; -1 for the text field.
    int focus = -1;
    int hover = -1;
    bool caret = false; // shown at this moment
};

class Panel {
public:
    // The panel over the darkened picture, in an output of width x height.
    const text::Overlay& Compose(const View& view, const TextBox& box, int width, int height);

    // What is under an output pixel, as last composed: a button, kField or
    // kNothing.
    static constexpr int kNothing = -2;
    static constexpr int kField = -1;
    int At(float x, float y) const;
    // The caret for a click in the field, and for a move by lines or to the
    // end or start of one.
    size_t CaretAt(float x, float y, const TextBox& box) const;
    size_t CaretByLines(int lines, const TextBox& box) const;
    size_t LineStart(const TextBox& box) const;
    size_t LineEnd(const TextBox& box) const;

private:
    struct Line {
        size_t begin = 0;
        size_t end = 0; // without the space or line end that broke it
    };
    struct Box {
        float x = 0;
        float y = 0;
        float w = 0;
        float h = 0;
    };
    struct Style {
        int face = 0;
        float cap = 0;
        uint32_t color = 0;
    };

    std::vector<Line> Wrap(const std::string& text, const Style& style, float width);
    float Advance(uint16_t code, const Style& style);
    float Width(const std::string& text, const Style& style);
    void Write(const std::string& text, float x, float baseline, const Style& style, const Box& clip);
    void Fill(const Box& box, uint32_t rgb, float alpha);
    void Stone(const Box& box, float light);
    void Edge(const Box& box, float thick, uint32_t topLeft, uint32_t bottomRight, float alpha);
    size_t LineOf(size_t caret) const;

    text::Overlay m_overlay;
    text::Atlases m_atlases;
    uint32_t m_frame = 0;
    float m_unit = 1;

    // The stone without anything on it, and what it was made for.
    std::vector<uint32_t> m_stone;
    Box m_panel;
    int m_stoneWidth = 0;
    int m_stoneHeight = 0;

    Box m_field;
    Style m_fieldStyle;
    std::vector<Line> m_fieldLines;
    size_t m_firstLine = 0; // the topmost one shown
    float m_lineHeight = 0;
    std::vector<Box> m_buttons;
};

// One letter of UTF-8 text at `at`, which moves on behind it. What the faces
// have no room for (above U+FFFF) is '?'.
uint16_t Next(const std::string& text, size_t* at);

}

// The note that something was added to the journal (platform/journal_note.h).
#include <catch2/catch_test_macros.hpp>

#include "platform/journal_note.h"

namespace note = platform::journal_note;

TEST_CASE("journal note: it waits for the end of a conversation, and then goes by itself", "[journal]")
{
    note::Queue notes;
    CHECK_FALSE(notes.Step(0.03, true));
    notes.Add(100, "one");
    for (int i = 0; i < 1000; i++)
        CHECK_FALSE(notes.Step(0.03, false));
    notes.Add(101, "two");
    CHECK(notes.Step(0.03, true));
    CHECK(notes.Count() == 2); // one note for both
    CHECK(notes.Entry() == 101);
    CHECK(notes.Text() == "two");
    CHECK((notes.Slid() > 0 && notes.Slid() < 1));
    int ticks = 0;
    while (notes.Step(0.03, true) && ticks < 1000)
        ticks++;
    CHECK((ticks > 150 && ticks < 300)); // 5 to 9 seconds
    CHECK(notes.Count() == 0);
}

TEST_CASE("journal note: a further entry keeps it up", "[journal]")
{
    note::Queue notes;
    notes.Add(100, "one");
    for (int i = 0; i < 150; i++)
        CHECK(notes.Step(0.03, true));
    notes.Add(101, "two");
    for (int i = 0; i < 200; i++)
        CHECK(notes.Step(0.03, true));
    CHECK(notes.Slid() == 1);
    // Another screen was open for a minute.
    CHECK(notes.Step(60, true));
}

TEST_CASE("journal note: the first line", "[journal]")
{
    CHECK(note::FirstLine("\nThe bridge is down.\r\n\r\nMore.") == "The bridge is down.");
    CHECK(note::FirstLine("").empty());
    const std::string text = note::FirstLine(std::string("word, ") + std::string(300, 'x'));
    CHECK(text == "word...");
    const std::string words = note::FirstLine("It is a long way from the docks of the town to the gate in the palisade, and there are goblins on all of it, says he.");
    CHECK(words.size() <= 98);
    CHECK(words.substr(words.size() - 3) == "...");
}

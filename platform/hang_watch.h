#pragma once

#include <cstdio>

namespace platform::hang_watch {

// The freeze watchdog. Start (process entry, after crash::Install) runs a
// thread that watches Beat, which CChitin::WinMain's message loop calls on
// every pass. When the loop has not come round for IWD2R_HANG_SECONDS (default
// 10; 0 turns the watchdog off) it writes hang-<n>.txt into IWD2R_SHOT_DIR (or
// the working directory) and says so on stderr:
//   Linux and macOS: each other thread's backtrace in the .txt;
//   Windows: a minidump of the whole process beside it, hang-<n>.dmp, written
//            by a second copy of the program (DumpCommand).
// The game keeps running: a stall that ends re-arms the watchdog, and it
// reports at most kMaxReports stalls per process. Stop (after the loop ends)
// disarms it, so shutdown is never reported.
//
// The message loop (not the frame) is the heartbeat: frames stop while the
// window is inactive, the loop does not, and a loop that stops is what
// Windows reports as "Not Responding".
//
// The AI thread has its own heartbeat, BeatAi, once per pass of its loop
// (CBaldurChitin::MainAIThread): when it stops the picture may still move while
// the game does not. A paused game keeps beating. Its stall is reported the
// same way, but only while the message loop itself is alive (a stuck message
// loop has its own report, and the AI thread may just be waiting for it), and
// the time the busy hook claims does not count. StopAi: the AI thread's loop
// is over.
void Start();
void Beat();
void BeatAi();
void StopAi();
void Stop();

// What that second copy is started with: true when this is it, its work done.
// Process entry, before anything else.
inline constexpr char kDumpArgument[] = "--write-hang-dump";
bool DumpCommand(int argc, char** argv, int* pExitCode);

// Whether the AI thread has a reason to stay in one update (a load, a wait
// for other players). Called on the watchdog's thread a few times a second, so
// it must only read, never lock. nullptr (the default) means never.
using BusyHook = bool (*)();
void SetAiBusyHook(BusyHook hook);

// The engine's part of a report: called on the watchdog's thread, after the
// header, to describe state the stacks alone do not show (which objects are
// locked, by whom). It runs while the stuck thread is still stuck, so it must
// only read, never lock. nullptr (the default) writes nothing.
using ReportHook = void (*)(std::FILE* out);
void SetReportHook(ReportHook hook);

inline constexpr int kMaxReports = 3;

// The threshold an IWD2R_HANG_SECONDS value gives: 10 for null, empty or
// anything but a whole number from 0 to 3600; 0 means off.
unsigned ParseSeconds(const char* value);

// IWD2R_HANG_TEST=1: Beat sleeps once for twice the threshold, on the first
// pass two seconds after the first, so the tests can see a report; the AI
// thread is not watched. IWD2R_HANG_TEST=2: BeatAi does the same instead.

}

#pragma once

#include <functional>

namespace platform::frame_gate {

// Keeps the save's picture and the frame apart. CChitin::WinMain brackets
// each frame with Begin and End; the AI thread, which draws the save picture
// itself (CInfGame::SynchronousUpdate 0x5BE900), holds new frames back and
// waits for the one under way. The main thread never waits here: while frames
// are held Begin says no and the message loop goes on.

// Main thread: whether a frame may start now.
bool Begin();
// Main thread: the frame Begin allowed is over.
void End();

// Tests only: run once on this thread after a hold blocks new frames,
// outside the gate mutex. An empty callback cancels a pending probe.
void OnNextHoldForTesting(std::function<void()> probe);

// Holds new frames back while it lives. On the thread that is drawing the
// frame it does nothing, and WaitForFrame returns true at once.
class Hold {
public:
    Hold();
    ~Hold();
    Hold(const Hold&) = delete;
    Hold& operator=(const Hold&) = delete;

    // Waits for the frame under way; false when it is still going after `ms`.
    bool WaitForFrame(unsigned ms) const;

private:
    bool m_mine;
};

}

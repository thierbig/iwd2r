#pragma once

#include <string>

namespace platform::virtual_pad {

// Tools only: a gamepad that a driver plugs into a hidden game, through the
// control channel (IWD2R_CONTROL_DIR, platform/script.h). It is SDL's virtual
// joystick, so platform/gamepad.cpp finds, opens and reads it as it does a
// real pad. Main thread.
//
// text is one request of words:
//   plug               plugs the pad in, at rest
//   unplug             pulls it out
//   rest               every stick, trigger and button at rest
//   NAME=VALUE         a stick axis (-1..1), trigger (0..1) or button (0 or
//                      1) by SDL's name: leftx, lefty, rightx, righty,
//                      lefttrigger, righttrigger, a, b, x, y, back, start,
//                      leftstick, rightstick, leftshoulder, rightshoulder,
//                      dpup, dpdown, dpleft, dpright; the others stay
// False with why set when a word cannot be used; the words before it count.
bool Request(const std::string& text, std::string& why);

}

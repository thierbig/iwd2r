// The number of the save format this source writes. Raise it by one in the
// change after which an older iwd2r can't load the new saves: Go back then
// says so first. tools/release_pack.py reads it from here.
#pragma once

namespace launcher {

constexpr int kSaveFormat = 1;

}

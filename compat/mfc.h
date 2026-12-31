// Aggregator for the MFC and Win32 compatibility layer, standing in for the
// engine's afxwin.h style includes.
#pragma once

// win_types.h defines the Windows-style min/max macros (unless NOMINMAX), which
// break libstdc++ headers included after them. Pull in the standard headers the
// shims and the engine use first, so later includes of them are no-ops.
#include <algorithm>
#include <bitset>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <iostream>
#include <limits>
#include <map>
#include <memory>
#include <mutex>
#include <set>
#include <string>
#include <string_view>
#include <type_traits>
#include <unordered_map>
#include <utility>
#include <vector>

// Order is deliberate: win_types.h min/max macros and the compat headers' dependency order.
// clang-format off
#include "win_types.h"
#include "mfc_string.h"
#include "mfc_geometry.h"
#include "mfc_list.h"
#include "mfc_array.h"
#include "mfc_map.h"
#include "mfc_time.h"
#include "mfc_file.h"
#include "mfc_sync.h"
#include "mfc_wnd.h"
#include "mfc_resource.h"
#include "ini.h"
#include "path_hook.h"
#include "platform/win32_api.h"
#include "mfc_filefind.h"
// clang-format on

// Engine code gets the VC6 C runtime's rand sequence on every platform. The standard
// headers above are already included, so they keep the real declarations.
#include "msvc_rand.h"
#define rand() iwd2r_rand()
#define srand(seed) iwd2r_srand(seed)
// VC6's atol wraps at 32 bits, even where the host's long is wider.
#include "msvc_atol.h"
#define atol(text) iwd2r_atol(text)
// And time() through iwd2r_time (compat/msvc_time.h), which the replay mode
// makes virtual; <ctime> is already included above.
#include "msvc_time.h"
#define time(out) iwd2r_time(out)

#define ASSERT(x) ((void)0)
#define TRACE(...) ((void)0)
#define VERIFY(x) ((void)(x))
#define AFX_INLINE inline

// MFC's release-build check: any non-null address is valid. The definition
// lives out-of-line in win_types.cpp (like MFC's real copy, exe 0x7FB089):
// with the body visible here MSVC dropped every call whose result was
// unused -- all four DumpAll validate loops vanished, while the exe calls
// its MFC copy out-of-line (DumpAll exe 0x785FB0: calls at 0x785FCE /
// 0x785FF9 / 0x786021 / 0x786049).
BOOL AfxIsValidAddress(const void* address, UINT bytes, BOOL readWrite = TRUE);

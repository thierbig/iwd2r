"""0x5FF450 CScreenConnection::UpdateSessionList, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 35 of the 37
basic blocks of the original.
- guid-match: m_sessionGuid pinned all-zero through its flat 16-byte leaf
  (this.m_sessionGuid.0x0/0x4/0x8/0xc -- GUID has no named leaves) matches the
  zeroed &sessionGuid stack buffer, so the inline repz cmps at 0x5FF586 passes:
  0x5FF58A (m_nSessionIndex = nIndex) and 0x5FF5B0 (GetSessionName at the
  selected index) both run; GetSessionGUID#0.ret=1 opens the arm.
- ppanel-null: arg0 = 0 fires the UTIL_ASSERT(pPanel != NULL) block 0x5FF48B
  (exe 0xf83, ours 0x900).
- ptext-null: arg0.GetControl(0x4) = 0 fires the UTIL_ASSERT(pText != NULL)
  block 0x5FF4B5 + tail 0x5FF4A0/0x5FF4CA (exe 0xf85, ours 0x902).
0x5FF58A/0x5FF5B0 need the drawn 0x303-masked m_sessionGuid to hit the buffer;
only the pin does it.
0x5FF4A0/0x5FF4CA are the dead add-esp tails behind the noreturn
UtilAssert 0x780c00 calls of the two assertions -- unreachable.
"""
import world

CASE = world.case(0x5FF450, 570, 'CScreenConnection', 'CScreenConnection::UpdateSessionList')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 38},
    'draw-4': {'seed': 24},
    'guid-match': {'seed': 4, 'set': {
        'this.m_nSessionIndex': 0,
        'this.m_sessionGuid.0x0': 0,
        'this.m_sessionGuid.0x4': 0,
        'this.m_sessionGuid.0x8': 0,
        'this.m_sessionGuid.0xc': 0,
        'GetSessionGUID#0.ret': 1,
    }},
    'ppanel-null': {'seed': 4, 'set': {'arg0': 0}},
    'ptext-null': {'seed': 4, 'set': {'arg0.GetControl(0x4)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

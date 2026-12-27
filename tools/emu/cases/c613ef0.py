"""0x613EF0 CScreenCreateChar::OnPlayButtonClick, in a made-up world (tools/emu/world.py).

8 sets: the 5 found by the search in that module plus three steered ones;
together they reach all 80 basic blocks of the original (the stock search's
corpus pass bypasses the case's build(), so its own tally stops at 77).
- ff-hit: FindFirstFileA#0 returns a handle and plants chorus1.wav into the
  WIN32_FIND_DATAA the exe keeps at esp+0x12c, so the hit branch
  0x614187..0x614228 runs its real CString chain (MakeUpper, SpanExcluding
  ".", Left(GetLength()-2)) on the planted name.
- ff-hit-play: the same hit, and the loop ctor 0x7A8C90 plants m_pRes
  (receiver+8) via store_this, so the caller's inline GetRes read at
  0x6142fa takes the non-NULL branch and cSound.Play(FALSE) at 0x61434d
  runs.  This one needs the case's build(): the stock search's corpus pass
  bypasses build(), so its tally does not credit 0x614347/0x614352.
- deny-retry: the GetDeny stub (CGameObjectArray::GetDeny, 0x599C70) runs a
  rets script [SHARED, SUCCESS], so the first call takes the retry head
  0x613f48
  (`je 0x613f48` at 0x613f70 -- the block also executes by fall-through in
  every set, but a fall-through never fires the block hook) and the second
  exits the loop.  A constant SHARED cannot drive it: the loop re-reads
  unchanged entries state, so it would spin to the icount cap.
"""
import world

CASE = world.case(0x613EF0, 1366, 'CScreenCreateChar', 'CScreenCreateChar::OnPlayButtonClick')

# 0x7A8C90 CSound::CSound(CResRef, int, int, int, int, BOOL) -- the ctor the
# loop builds its probe sound with (0x6142e2); ours' map has the same
# signature (CResRef by value + five ints, thiscall, pop 28).
CASE['extra']['snd_orig'] = 0x7A8C90
CASE['extra']['snd_ours'] = ('map', '??0CSound@@QAE@VCResRef@@HHHHH@Z')

SETS = {
    # The `GetShare#0.ret` keys in the first seven sets are DEAD: the stub
    # is named CGameObjectArray::GetDeny (PDB name), and answer() looks up
    # `GetDeny#0.ret` -- GetDeny is in world.py's ERROR_CODES, so the ret
    # the stub draws comes from the seed, not from these keys.  Renaming
    # them to live `GetDeny#0.ret` keys would force 0 and silently change
    # behavior (a seed that draws 1 drives the GetDeny-fail exit
    # 0x61440b), so keep them as they are.
    'draw-0': {'seed': 10, 'set': {'GetShare#0.ret': 0}},
    'draw-1': {'seed': 2, 'set': {'GetShare#0.ret': 0}},
    'draw-2': {'seed': 0, 'set': {'GetShare#0.ret': 0}},
    'draw-3': {'seed': 15, 'set': {'GetShare#0.ret': 0}},
    'draw-4': {'seed': 19, 'set': {'GetShare#0.ret': 0}},
    # FindFirstFileA#0 returns a handle and fills the WIN32_FIND_DATAA the
    # exe keeps at esp+0x12c: a file (attr 0x20, not the directory bit
    # 0x10) called chorus1.wav.  The hit branch 0x614187..0x614228 then
    # runs its real CString chain (MakeUpper, SpanExcluding ".", Left of
    # GetLength()-2) on both sides over the same planted name.
    'ff-hit': {'seed': 10, 'set': {'GetShare#0.ret': 0,
                                   'FindFirstFileA#0': 0x13000400,
                                   'FindFirstFileA#0.attr': 0x20,
                                   'FindFirstFileA#0.data': 'chorus1.wav'}},
    # Same hit, plus the loop ctor plants m_pRes (receiver+8, never
    # dereferenced: Play and ~CSound are stubbed) so the inline GetRes read
    # at 0x6142fa (mov eax,[esp+0x68]; jne 0x614347) takes the non-NULL
    # branch and cSound.Play(FALSE) at 0x61434d runs.
    'ff-hit-play': {'seed': 10, 'set': {'GetShare#0.ret': 0,
                                        'FindFirstFileA#0': 0x13000400,
                                        'FindFirstFileA#0.attr': 0x20,
                                        'FindFirstFileA#0.data': 'chorus1.wav',
                                        'snd-res': 1}},
    # The retry, driven once: the GetDeny stub (CGameObjectArray::GetDeny,
    # 0x599C70) returns SHARED (4) on the first call --
    # `cmp al,ds:0x851870; je 0x613f48` at
    # 0x613f70 then TAKES the retry head -- and SUCCESS (0) on the second,
    # so the loop exits into the sound-search path.  Every other set only
    # falls through 0x613f48, and a fall-through never fires the block
    # hook, so the block stayed uncounted despite executing.  A constant
    # SHARED cannot be planted instead: the loop re-reads unchanged state
    # (the entries' share bytes), so it would spin to the icount cap.  The
    # gate constants are real image bytes: ds:0x851870 = 4 (SHARED),
    # ds:0x851871 = 5 (DENIED, never returned by GetDeny -- ours'
    # `rc == SHARED || rc == DENIED` keeps the arm for symmetry with the
    # exe's second je), ds:0x85186c = 0 (SUCCESS), requested level byte
    # ds:0x851873 = 0.  build() swaps the GetDeny stub's drawn ret for this
    # script.
    'deny-retry': {'seed': 10, 'set': {'deny-retry': 1}},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    if (inp.get('set') or {}).get('deny-retry'):
        # Swap the GetShare closure (world stub, draws one constant ret) for
        # a scripted rets sequence [SHARED, SUCCESS]: call 1 returns 4 (the
        # `je 0x613f48` retry is taken), call 2 returns 0 (the loop exits).
        # The world.py callable returns before machine.py's rets machinery
        # runs, so the spec's 'action' must go; the recorded call lane keeps
        # the same _rec_args decode, and both sides consume the identical
        # script in lockstep, so call 1 vs call 2 can never desync.  Popping
        # the action also makes machine.py COMPARE the recorded args (a
        # callable action's record is excluded), which surfaces a benign ABI
        # artifact: both sides pass BYTE threadNum = THREAD_ASYNCH (0), but
        # the exe zero-extends (`xor ecx,ecx` 0x613f54 then
        # `mov cl,ds:0x851873` 0x613f56 before `push ecx` 0x613f63) while
        # ours loads the BYTE const into
        # an ECX that still holds a pointer and pushes the whole dword, so
        # only the declared BYTE width may be compared (arg_masks, idx2).
        for s in m.stubs.values():
            if s['name'] == 'CGameObjectArray::GetDeny':
                s.pop('action', None)
                s['rets'] = [4, 0]
                s['arg_masks'] = [None, None, 0xFF]
    if not (inp.get('set') or {}).get('snd-res'):
        return m
    # machine.py store_this: write (offset, nbytes, value) through ECX, the
    # ctor's `this`.  The stubbed ctor writes nothing, so the caller's
    # inlined GetRes read (m_pRes at this+0x8) always saw NULL and blocks
    # 0x614347/0x614352 were unreachable; the planted pointer drives the
    # identical control flow on both sides (c2darray store_this pattern).
    # 0x11070000 is outside the image, so no side can ever dereference it.
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28,
                'action': 'store_this',
                'stores': [(8, 4, 0x11070000)], 'ret': 0})
    return m

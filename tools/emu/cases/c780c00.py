"""emu case 0x780C00 CUtil::UtilAssert (ours ?UtilAssert@CUtil@@SAXHPBD00@Z).

static cdecl void(int nLineNumber, const char* szFileName,
const char* pExp, const char* pText) -- the fatal-assert reporter.
Never returns: exe tails `jmp 0x7E9BB9` (fatal exit chain 0x780C6D);
ours is __declspec(noreturn) ending abort()+int3 (0x815FB9..0x815FBF).

exe listing 0x780C00..0x780C71: strrchr(szFileName,'\\\\') 0x780C10 ->
callee 0x7E9BD0 is a REAL in-image CRT strrchr (repne scasb), inc
0x780C21 for the basename; pText NULL -> literal "no msg." 0x8B99AC
(0x780C22..0x780C28); sprintf(buffer, fmt 0x8B9968, basename, line, exp,
text) 0x780C49 -> 0x7E8317, the REAL in-image __stdio_common_vsprintf
wrapper; g_pChitin [0x8CF6D8] -> SuspendThreads 0x78EC20 (direct,
0x780C57); g_pChitin -> virtual ShutDown(line, basename, text) via
[eax+0x9C] 0x780C67; never reaches the tail jmp.

ours 0x815F20: the same chain, plus the portability '/'-arm
(0x815F49..0x815F6B: strrchr(szFileName,'/') and a basename==NULL
fallback -- our __FILE__ may be slash-separated under GCC/Clang; the
exe's basename pick is a bare inc with no NULL guard).  pText NULL ->
literal 0xC7E874 via cmovne 0x815F7D; sprintf call 0x815F95 (ILT ->
static UCRT _sprintf); g_pChitin [0xECF2C0]; SuspendThreads 0x815FA3;
ShutDown via [eax+0x9C] 0x815FB3 -- SAME slot as the exe (CChitin.h:105
`/* 009C */`); abort import 0x815FB9 is dead after the noreturn call.

Fixture:
- strrchr is a CRT PRIMITIVE stubbed symmetrically.  The exe body is
  real in-image code at 0x7E9BD0 (repne scasb) and is hooked at its
  entry (kind 'code'); ours has NO strrchr body at all -- the map symbol
  ?strrchr@@YAPADQADH@Z (0x44A3F0) is just push ebp/mov ebp,esp/pop ebp
  + jmp 0xBCB0AF = `jmp [0x1039A00]`, the VCRUNTIME140.dll import
  thunk -- so the stub rides the IAT slot itself (kind 'iat' at
  ('import','vcruntime140.dll!strrchr'), resolved from the import table,
  never a literal; planting a code address there just self-loops, which
  is exactly what a naive replant of 0x44A3F0 does -- proven: 2M icount,
  400K push-writes).  Both stubs return fblk + path.rfind('\\\\') (ours
  additionally rfind('/') for its second call, NULL when absent) --
  scripted from the planted input, identical semantics to the real CRT,
  so the basename each side's REAL pick logic computes is still earned:
  exe does the bare `inc esi`; ours runs its NULL-guard + '/'-arm
  fallbacks for real.
- sprintf is stubbed at the outer entry both sides (exe CRT wrapper /
  ours static _sprintf) with no action: the FORMAT SEAM is the argument
  stream itself.  fmt / basename / exp / text are compared as cstr
  CONTENT (arg_cstr -- per-side .rdata literal addresses can never match;
  both format literals are byte-identical "ASSERTION FAILED!..."), line
  compared full, buffer pointer masked 0 (per-side stack).
- ShutDown is the TERMINATOR: a synthetic vtable block is planted at
  [chitin] and the stub sits at kind-'iat' vt+0x9C on BOTH sides with
  noreturn=True -- emulation halts at the call on both sides and
  run_case's terminated-compare (same callee + same args) is the check.
  basename compared as cstr content, line full, receiver compared full
  (same planted block address).  TEXT arrives RAW on both sides (exe
  0x780C62 push ebx -- the substitution at 0x780C24..28 feeds sprintf
  only; ours fixed to match, was pushing the substituted literal
  0x815FAE push edi): deref'd to cstr only in the basic set, raw-pointer
  compared in null-text.  The exe's fatal tail
  0x7E9BB9 and ours' abort+int3 are both never executed, so the
  terminator codegen divergence (jmp vs abort) is not exercised.
- SuspendThreads is RECORDED (thiscall, receiver full): the call stream
  per set is [sprintf, SuspendThreads, ShutDown*].

Undriven arms (documented, not emulated):
- szFileName with no '\\\\' at all: exe `inc esi` on the NULL strrchr
  result makes basename 0x1 and the first cstr deref faults loudly --
  UB arm, no comparable continuation (c4337d0 precedent).  Ours guards
  it (falls back to szFileName) and additionally accepts '/'-separated
  paths, which the exe arm cannot; both are our portability layer, keep
  NULL guards.  Ours' '/'-arm fallback (strrchr '/' -> NULL -> keep the
  backslash basename) IS driven for real in both sets: the scripted
  second strrchr ret is NULL for backslash paths, exactly what the real
  CRT returns, and the pick after it is ours' own branchy code.
- Control flow here is driven by REAL code (the pText NULL test, the
  strrchr-result fallbacks) plus per-set ARGUMENTS -- no stub ret flips
  a comparable branch between sets, so there is no flip set; the two
  sets instead diverge on the real NULL-text arm and the cstr tokens
  prove which literal each side picked.

SETS:
- basic      path "X:\\chitin\\CUtil.cpp" (pure backslashes), text
             "custom message": basename "CUtil.cpp" picked by real
             strrchr on both sides, full arg marshalling to sprintf and
             ShutDown.
- null-text  pText == NULL: both sides substitute their own "no msg."
             literal into the sprintf message text (arg_cstr compares the
             CONTENT 'cstr:no msg.' at sprintf arg5), while ShutDown
             receives the RAW NULL pointer on both sides (raw-pointer
             compare) -- the parity fix in src/CUtil.cpp.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_SUSPEND = 0x78EC20           # CChitin::SuspendThreads
EXE_SPRINTF = 0x7E8317           # CRT __stdio_common_vsprintf wrapper
EXE_STRRCHR = 0x7E9BD0           # CRT strrchr (real in-image body)

CASE = {
    'name': 'CUtil::UtilAssert',
    'short': 'CUtil::UtilAssert',
    'exe': 0x780C00,
    'ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'suspend': EXE_SUSPEND,
        'suspend_ours': ('map', '?SuspendThreads@CChitin@@QAEXXZ'),
        'sprintf': EXE_SPRINTF,
        'sprintf_ours': ('map', '_sprintf'),
        # exe: real in-image strrchr body; ours: the VCRUNTIME140.dll
        # import SLOT the call goes through (ours has no strrchr body)
        'strrchr': EXE_STRRCHR,
        'strrchr_ours': ('import', 'vcruntime140.dll!strrchr'),
    },
}

SETS = {
    'basic': dict(line=70, path='X:\\chitin\\CUtil.cpp',
                  exp='pRes != NULL', text='custom message'),
    'null-text': dict(line=70, path='X:\\chitin\\CUtil.cpp',
                      exp='pRes != NULL', text=None),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pack = struct.pack

    BLK_PTR[0] = BLK_LO                 # same block addresses both sides
    chit = blk_alloc(0x80)
    vt = chit + 0x40                    # synthetic CChitin vtable
    fblk = blk_alloc(64)
    eblk = blk_alloc(32)
    tblk = blk_alloc(32)
    b_line = blk_alloc(4)
    b_file = blk_alloc(4)
    b_exp = blk_alloc(4)
    b_text = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'cdecl', 0, 0,
                [('nLineNumber', b_line, 4, 'val'),
                 ('szFileName', b_file, 4, 'val'),
                 ('pExp', b_exp, 4, 'val'),
                 ('pText', b_text, 4, 'val')])

    # --- args ---
    m.set_arg('nLineNumber', 0, pack('<I', inp['line']))
    m.set_arg('szFileName', 0, pack('<I', fblk))
    m.set_arg('pExp', 0, pack('<I', eblk))
    m.set_arg('pText', 0, pack('<I', tblk if inp['text'] is not None else 0))
    m.uc.mem_write(fblk, inp['path'].encode() + b'\0')
    m.uc.mem_write(eblk, inp['exp'].encode() + b'\0')
    if inp['text'] is not None:
        m.uc.mem_write(tblk, inp['text'].encode() + b'\0')

    # --- planted graph ---
    m.uc.mem_write(a('gchitin'), pack('<I', chit))
    m.uc.mem_write(chit, pack('<I', vt))            # [chitin] = vtable

    # --- stubs ---
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # CRT strrchr primitive: exe hooked at its real body (kind 'code'),
    # ours at the import slot its thunk jmps through (kind 'iat').
    # Rets are DERIVED FROM THE PLANTED PATH (rfind), i.e. what the real
    # CRT returns for this input; ours' second call searches '/' --
    # NULL for backslash paths, driving ours' real fallback arm.
    bs = inp['path'].rfind('\\')
    rets = [fblk + bs if bs >= 0 else 0]
    if side == 'ours':
        slash = inp['path'].rfind('/')
        rets.append(fblk + slash if slash >= 0 else 0)
    stub('CRT strrchr', a('strrchr'), 'cdecl', 2, 0,
         kind='iat' if side == 'ours' else 'code',
         arg_cstr=[True, None], rets=rets)

    # format seam, stubbed at the outer entry both sides; the args ARE
    # the check (fmt/basename/exp/text as cstr content, line full,
    # per-side stack buffer pointer masked out)
    stub('sprintf', a('sprintf'), 'cdecl', 6, 0,
         arg_masks=[0, None, None, None, None, None],
         arg_cstr=[None, True, True, None, True, True],
         default={'ret': 0})

    # RECORDED: receiver = planted chitin block (same address both sides)
    stub('CChitin::SuspendThreads', a('suspend'), 'thiscall', 0, 0,
         default={'ret': 0})

    # TERMINATOR: synthetic vtable slot 0x9C (exe listing 0x780C67, ours
    # 0x815FB3 -- CChitin.h:105), kind 'iat' plants the magic into the
    # planted table; noreturn halts both sides at the call and the
    # terminated-compare is the check.  Both sides pass the RAW pText
    # (exe 0x780C62 push ebx; ours passes the original after the parity
    # fix -- the 'no msg.' substitution feeds sprintf only), so the text
    # arg is deref'd only when the set has one.
    stub('CChitin::ShutDown', vt + 0x9C, 'thiscall', 3, 12,
         kind='iat', arg_cstr=[None, None, True, bool(inp['text'])],
         noreturn=True)

    return m

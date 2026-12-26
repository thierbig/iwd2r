#!/usr/bin/env python3
"""Static inventory of what IWD2EE's IEex layer needs from the engine.

    python3 -I tools/ieex/inventory.py [--iwd2ee DIR] [--helper DIR]
                                       [--exports DIR] [--out DIR]

--iwd2ee   the IWD2EE checkout (default ~/.local/share/iwd2r/refs/IWD2EE);
           the Lua is read from iwd2ee/ieex_override, the DLLs from
           iwd2ee/ieex_main_folder. Read only: nothing of it is copied.
--helper   the IEexHelper checkout (default ~/.local/share/iwd2r/refs/IEexHelper)
--exports  the Ghidra export dir with functions.tsv (default
           ~/.local/share/iwd2r/ghidra-exports)
--out      where the TSVs go (default docs/ieex)

Writes (every count is of Lua call sites in the files the boot loads, see
boot_files(); IEex_Trace.lua, the debug tracer only IEex_Debug_Patch loads
on demand, is counted apart):

  native-api.tsv    every function the Lua calls that no Lua file defines:
                    provider (IEex.dll, IEex-assembled, IEexHelper, Lua std,
                    unresolved), boot-path call sites, all call sites, files
  addresses.tsv     every exe address the Lua names: how it is used (hook,
                    patch, call, data, helper, asm-target, label, table),
                    the exe function it lies in, our marker for that
                    function, whether ours recovers it
  externs.tsv       every IEex_Extern_* Lua callback, the hook address(es)
                    whose generated code calls it, its arity
  struct-offsets.tsv  every (base variable, offset) the Lua reads or writes
                    through IEex_Read*/IEex_Write*, with the class the base
                    variable is taken to be and counts
  summary.json      the headline numbers the inventory doc quotes
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import lualex  # noqa: E402

HOME = os.path.expanduser('~')
EXE_LO, EXE_HI = 0x401000, 0xA21000
# tools/re_status.py LIBRARY_RANGES: MSVC CRT/MFC and the import thunks from
# here on; compat/ stands in for them.
LIBRARY_LO = 0x7DE120
# The classes rules file 3 reserves for Bart's lane: hooks there are reported,
# not changed, by this branch.
BART = ('CGameSprite', 'CGameEffect', 'IcewindCGameEffect', 'CPersistantEffect',
        'CScreen', 'CUIControl', 'CInfButtonArray', 'CButtonArray_', 'CRuleTables',
        'CDerivedStats', 'CInfGame', 'CAIObjectType', 'CItem', 'CStore', 'CTimerWorld')


def subsystem(name, marker):
    """The class a function belongs to: from the exe name (Class::Method or
    Class_Method), else from the file of our marker."""
    m = re.match(r'(C[A-Z]\w*?)(?:::|_)', name or '')
    if m:
        return m.group(1)
    if marker:
        return os.path.splitext(os.path.basename(marker.split(':')[0]))[0]
    return ''
TEXT_HI = 0x8468F1
RDATA_LO, DATA_LO = 0x847000, 0x8A5000

# Functions IEex.dll registers itself (strings of IEex.dll: the five names
# next to "IEexLuaInit:" plus the print override _l_log_print).
IEEX_DLL = ['IEex_Init', 'IEex_WriteByte', 'IEex_ExposeToLua', 'IEex_Call',
            'IEex_AddressList', 'print']

LUA_STD = set('''assert collectgarbage dofile error getmetatable ipairs load
loadstring next pairs pcall print rawequal rawget rawset select setmetatable
tonumber tostring type unpack xpcall require module'''.split())
LUA_STD_TABLES = {'string', 'table', 'math', 'os', 'io', 'debug', 'bit',
                  'coroutine', 'package'}

HOOK_FUNCS = {
    'IEex_WriteAssembly', 'IEex_HookBeforeCall', 'IEex_HookAfterCall',
    'IEex_HookBeforeAndAfterCall', 'IEex_HookReturnNOPs', 'IEex_HookRestore',
    'IEex_HookAfterRestore', 'IEex_AttemptHook',
    'IEex_HookReplaceFunctionMaintainOriginal', 'IEex_HookJump',
    'IEex_HookJumpOnFail', 'IEex_HookJumpOnSuccess', 'IEex_HookJumpAutoFail',
    'IEex_HookJumpNoReturn', 'IEex_HookJumpToAutoReturn',
    'IEex_HookChangeRel32', 'IEex_HookChangeRel32Auto',
    'IEex_HookChangeRel32AutoReturn',
}
CALL_FUNCS = {'IEex_Call'}
READ_FUNCS = {'IEex_ReadDword', 'IEex_ReadWord', 'IEex_ReadByte',
              'IEex_ReadSignedWord', 'IEex_ReadSignedByte', 'IEex_ReadString',
              'IEex_ReadLString', 'IEex_ReadLString', 'IEex_ReadUserdata'}
WRITE_FUNCS = {'IEex_WriteDword', 'IEex_WriteWord', 'IEex_WriteByte',
               'IEex_WriteString', 'IEex_WriteLString'}
LABEL_FUNCS = {'IEex_DefineAssemblyLabel'}

# Base-variable name -> the engine class the Lua means by it. Read off the
# getters that produce them (IEex_GetActorShare -> CGameSprite, ...); a name
# not here is reported as '?'.
BASE_CLASS = {
    'share': 'CGameSprite', 'actor': 'CGameSprite', 'sprite': 'CGameSprite',
    'creatureData': 'CGameSprite', 'targetShare': 'CGameSprite',
    'sourceShare': 'CGameSprite', 'sourceData': 'CGameSprite',
    'targetData': 'CGameSprite', 'actorShare': 'CGameSprite',
    'sprite1': 'CGameSprite', 'sprite2': 'CGameSprite',
    'pSprite': 'CGameSprite', 'leaderShare': 'CGameSprite',
    'effectData': 'CGameEffect', 'effect': 'CGameEffect', 'pEffect': 'CGameEffect',
    'originatingEffectData': 'CGameEffect', 'CGameEffect': 'CGameEffect',
    'area': 'CGameArea', 'areaData': 'CGameArea', 'pArea': 'CGameArea',
    'CGameArea': 'CGameArea', 'game': 'CInfGame', 'm_pObjectGame': 'CInfGame',
    'g_pBaldurChitin': 'CBaldurChitin', 'chitin': 'CBaldurChitin',
    'item': 'CItem', 'itemRes': 'Item_Header_st',
    'projectile': 'CProjectile', 'projectileData': 'CProjectile',
    'CProjectile': 'CProjectile',
    'CSpell': 'CSpell',
    'worldScreen': 'CScreenWorld', 'CScreenWorld': 'CScreenWorld',
    'infinity': 'CInfinity', 'control': 'CUIControlBase',
    'panel': 'CUIPanel', 'manager': 'CUIManager', 'CUIManager': 'CUIManager',
    'CGameObject': 'CGameObject', 'object': 'CGameObject',
    'CGameSprite': 'CGameSprite', 'CRes': 'CRes', 'res': 'CRes',
    'CVidCell': 'CVidCell', 'CVidMode': 'CVidMode', 'CInfGame': 'CInfGame',
    'CInfinity': 'CInfinity', 'CScreenCharacter': 'CScreenCharacter',
    'CScreenCreateChar': 'CScreenCreateChar', 'CScreenStore': 'CScreenStore',
    'CBaldurChitin': 'CBaldurChitin', 'CUIControlButton': 'CUIControlButton',
    'CUIPanel': 'CUIPanel', 'CAIObjectType': 'CAIObjectType',
    'CAIAction': 'CAIAction', 'CAITrigger': 'CAITrigger',
    'aiAction': 'CAIAction', 'CSound': 'CSound', 'CItem': 'CItem',
    'CMessage': 'CMessage', 'CGameAIBase': 'CGameAIBase',
    'CGameContainer': 'CGameContainer', 'CGameDoor': 'CGameDoor',
    'CVidFont': 'CVidFont', 'CGameDialogSprite': 'CGameDialogSprite',
    'CScreenWorldMap': 'CScreenWorldMap', 'CObList': 'CObList',
    'CPtrList': 'CPtrList', 'node': 'CPtrList::CNode',
    'CGameAnimationType': 'CGameAnimationType', 'animation': 'CGameAnimationType',
    'CDerivedStats': 'CDerivedStats', 'stats': 'CDerivedStats',
    'CScreenOptions': 'CScreenOptions', 'CScreenKeys': 'CScreenKeys',
    'CScreenInventory': 'CScreenInventory', 'CInfCursor': 'CInfCursor',
    'CTimerWorld': 'CTimerWorld', 'CWorldTimer': 'CTimerWorld',
    'CGameRemoteObjectArray': 'CGameRemoteObjectArray',
    'CGameObjectArray': 'CGameObjectArray',
    # IEex_Opcode / IEex_Creature naming: the sprite under other names
    'staticData': 'CGameSprite', 'currentShare': 'CGameSprite', 'checkData': 'CGameSprite',
    'objectData': 'CGameSprite', 'summonerData': 'CGameSprite', 'triggerData': 'CGameSprite',
    'invokerData': 'CGameSprite', 'casterData': 'CGameSprite', 'victimData': 'CGameSprite',
    # eData is the effect as an EFF v2 record: CGameEffect - 4 (eData + 0x10
    # is the opcode, CGameEffect + 0xC); see BIAS
    'eData': 'CGameEffect',
    'animationData': 'CGameAnimationType',  # sprite + 0x50F0's animation
    'slotData': 'CItem',                      # sprite + 0x4AD8's slots
    'chargenData': 'CScreenCreateChar',
    # resource file bytes (resWrapper:getData()): the file format, which no
    # layout work changes
    'itemData': 'file:ITM', 'spellData': 'file:SPL', 'weaponData': 'file:ITM ability',
    'abilityData': 'file:SPL ability', 'formData': 'file:2DA',
}

# Offsets from a base that is not the object's start.
BIAS = {'eData': -4}

# How each assembled or DLL native is classified for the spike (see the
# runtime in ieex/): the boot needs these first.
BOOT_FILES_ROOT = 'M__IEex.lua'


def read(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read()


def lua_files(override):
    out = {}
    for p in sorted(glob.glob(os.path.join(override, '*'))):
        if p.lower().endswith('.lua'):
            out[os.path.basename(p)] = p
    return out


def resolve(files, ref):
    """'override/IEex_TRA.lua' -> the file name in files, case-insensitive."""
    base = re.split(r'[\\/]', ref)[-1].lower()
    for name in files:
        if name.lower() == base:
            return name
    return None


def boot_files(files, toks):
    """The files the vanilla boot loads, in first-load order: dofile string
    literals reachable from M__IEex.lua (the patch-file list's strings count,
    IEex_IWD2_Patch dofiles every entry of IEex_Normal_Patch_Files), the
    IEex_Modules entries set true, and the Async state's IEex_Async.lua (the
    Core patch hands its path to luaL_loadfilex)."""
    order, seen = [], set()

    def visit(name):
        if name in seen or name is None:
            return
        seen.add(name)
        order.append(name)
        ts = toks[name]
        for i, (k, v, _) in enumerate(ts):
            if k == 'string' and re.match(r'(?i)override[\\/]+[\w]+\.lua$', v.strip()):
                # IEex_Trace.lua is only parsed by IEex_Debug_Patch's
                # on-demand trace command; IEex_Vanilla_Patch_Files is the
                # vanilla-only alternative list.
                if 'IEex_Trace' in v:
                    continue
                visit(resolve(files, v.strip()))
        if name == 'IEex_IWD2_State.lua':
            # for module, tf in pairs(IEex_Modules) ... dofile("override/"..module..".lua")
            ini = toks.get(resolve(files, 'IEex_INI.lua'), [])
            for j, (k, v, _) in enumerate(ini):
                if k == 'string' and j + 3 < len(ini) and ini[j + 3][1] == 'true':
                    visit(resolve(files, v + '.lua'))

    visit(BOOT_FILES_ROOT)
    return order


def find_close(ts, i):
    """Index of the ')' matching the '(' at ts[i]."""
    depth = 0
    for j in range(i, len(ts)):
        v = ts[j][1]
        if ts[j][0] == 'op' and v in '({[':
            depth += 1
        elif ts[j][0] == 'op' and v in ')}]':
            depth -= 1
            if depth == 0:
                return j
    return len(ts) - 1


def defined_functions(ts):
    out = set()
    for i, (k, v, _) in enumerate(ts):
        if k == 'name' and v == 'function' and i + 1 < len(ts) and ts[i + 1][0] == 'name':
            if i > 0 and ts[i - 1][1] == 'local':
                continue
            name = ts[i + 1][1]
            j = i + 2
            while j + 1 < len(ts) and ts[j][1] in ('.', ':') and ts[j + 1][0] == 'name':
                name += ts[j][1] + ts[j + 1][1]
                j += 2
            out.add(name)
        if k == 'name' and i + 2 < len(ts) and ts[i + 1][1] == '=' and ts[i + 2][1] == 'function':
            if i > 0 and (ts[i - 1][1] in ('local', '.', ',') or
                          (ts[i - 1][0] == 'name' and ts[i - 1][1] == 'local')):
                continue
            # skip table fields: previous token '{' or ',' inside a constructor
            if i > 0 and ts[i - 1][1] in ('{', ';'):
                continue
            out.add(v)
        # NAME = other_function (IEex_DumpFunction = print): a global alias
        if k == 'name' and i + 2 < len(ts) and ts[i + 1][1] == '=' and ts[i + 2][0] == 'name' \
                and i > 0 and ts[i - 1][1] not in ('local', '.', ',', '{', ';', '(', '=', '==') \
                and (i + 3 >= len(ts) or ts[i + 3][1] not in ('(', '.', '[', ':')):
            out.add(v)
    return out


def locals_in(ts):
    out = set()
    for i, (k, v, _) in enumerate(ts):
        if v == 'local' and i + 1 < len(ts):
            j = i + 1
            if ts[j][1] == 'function':
                out.add(ts[j + 1][1])
                continue
            while j < len(ts) and ts[j][0] == 'name':
                out.add(ts[j][1])
                if j + 1 < len(ts) and ts[j + 1][1] == ',':
                    j += 2
                else:
                    break
        if v == 'function':
            # parameters
            j = i + 1
            while j < len(ts) and ts[j][1] != '(':
                j += 1
            k2 = find_close(ts, j)
            for t in ts[j + 1:k2]:
                if t[0] == 'name':
                    out.add(t[1])
        if v == 'for':
            j = i + 1
            while j < len(ts) and ts[j][1] not in ('=', 'in'):
                if ts[j][0] == 'name':
                    out.add(ts[j][1])
                j += 1
    return out


def calls(ts):
    """[(name, index)] of global-looking calls: NAME ( / NAME { / NAME 'str',
    not a method or field (no preceding '.' or ':') and not 'function NAME'."""
    out = []
    for i, (k, v, _) in enumerate(ts):
        if k != 'name' or i + 1 >= len(ts):
            continue
        if i > 0 and ts[i - 1][1] in ('.', ':', 'function'):
            continue
        nxt = ts[i + 1]
        if (nxt[0] == 'op' and nxt[1] in ('(', '{')) or nxt[0] == 'string':
            out.append((v, i))
    return out


def native_registry(ieex_toks, helper_dir):
    reg = {}
    for n in IEEX_DLL:
        reg[n] = 'IEex.dll'
    for name, ts in ieex_toks.items():
        for i, (k, v, _) in enumerate(ts):
            if k == 'name' and v == 'IEex_WriteAssemblyFunction' and ts[i + 2][0] == 'string':
                reg.setdefault(ts[i + 2][1], 'IEex-assembled')
            if k == 'name' and v == 'IEex_ExposeToLua':
                j = find_close(ts, i + 1)
                strs = [t[1] for t in ts[i + 2:j] if t[0] == 'string']
                if strs:
                    reg.setdefault(strs[-1], 'IEex-assembled')
    helper_cpp = read(os.path.join(helper_dir, 'IEexHelper', 'IEexHelper.cpp'))
    m = re.search(r'void __stdcall ExposeFunctions\(lua_State\* L\)(.*?)\n}', helper_cpp, re.S)
    if not m:
        sys.exit('inventory: ExposeFunctions not found in IEexHelper.cpp')
    for fn, name in re.findall(r'ExposeFunction\(L,\s*(\w+),\s*"(\w+)"\)', m.group(1)):
        reg[name] = 'IEexHelper'
    return reg


def helper_exports(helper_dir):
    """{name: C++ symbol} of the IEexHelper functions ExportFunctions hands
    to the Lua as assembly labels: hook code calls them (`!call >name`)."""
    helper_cpp = read(os.path.join(helper_dir, 'IEexHelper', 'IEexHelper.cpp'))
    m = re.search(r'void ExportFunctions\(lua_State\* L\)(.*?)\n}', helper_cpp, re.S)
    if not m:
        sys.exit('inventory: ExportFunctions not found in IEexHelper.cpp')
    body = re.sub(r'^\s*//.*$', '', m.group(1), flags=re.M)
    return {name: re.sub(r'\s+', ' ', fn.strip())
            for fn, name in re.findall(r'ExportFunction\(L,\s*([^"]+?),\s*"(\w+)"\)', body, re.S)}


def exe_functions(exports):
    rows = []
    path = os.path.join(exports, 'functions.tsv')
    if not os.path.isfile(path):
        return rows
    for line in open(path, encoding='utf-8', errors='replace'):
        p = line.rstrip('\n').split('\t')
        if len(p) < 3:
            continue
        try:
            rows.append((int(p[0], 16), p[1], int(p[2])))
        except ValueError:
            continue
    rows.sort()
    return rows


def containing(funcs, addr):
    import bisect
    starts = [r[0] for r in funcs]
    i = bisect.bisect_right(starts, addr) - 1
    if i >= 0:
        a, n, s = funcs[i]
        if a <= addr < a + max(s, 1):
            return funcs[i]
    return None


def src_markers():
    """({addr: 'file:line'} for standalone // 0xADDR markers,
        {addr: 'file:line'} for any mention)."""
    std, anym = {}, {}
    marker = re.compile(r'^\s*//\s*0x([0-9A-Fa-f]+)\s*$')
    mention = re.compile(r'0x([0-9A-Fa-f]{6})\b')
    for path in sorted(glob.glob(os.path.join(ROOT, 'src', '*.*'))):
        if not path.endswith(('.cpp', '.h')):
            continue
        rel = os.path.relpath(path, ROOT)
        for ln, line in enumerate(open(path, encoding='utf-8', errors='replace'), 1):
            m = marker.match(line)
            if m:
                std.setdefault(int(m.group(1), 16), f'{rel}:{ln}')
            for mm in mention.finditer(line):
                anym.setdefault(int(mm.group(1), 16), f'{rel}:{ln}')
    return std, anym


def recovered(exports):
    """Addresses re_status counts as recovered (a real body), when it can be
    imported; else None (then 'ported' falls back to marker presence)."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location('re_status', os.path.join(ROOT, 'tools', 're_status.py'))
        rs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rs)
        rows = rs.read_table(os.path.join(exports, 'functions.tsv'))
        table = {a: (n, s) for a, n, s in rows}
        gp = os.path.join(exports, 'callgraph.tsv')
        graph = rs.read_graph(gp) if os.path.isfile(gp) else None
        return {int(a, 16) for a in rs.recovered_functions(ROOT, table, graph)}
    except Exception as e:  # pragma: no cover - informational fallback
        print('inventory: re_status import failed, ported = marker present:', e, file=sys.stderr)
        return None


ASM_ADDR = re.compile(r'(?<![\w>*$@])([:#])([0-9A-Fa-f]{6})\b')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--iwd2ee', default=os.path.join(HOME, '.local/share/iwd2r/refs/IWD2EE'))
    ap.add_argument('--helper', default=os.path.join(HOME, '.local/share/iwd2r/refs/IEexHelper'))
    ap.add_argument('--exports', default=os.path.join(HOME, '.local/share/iwd2r/ghidra-exports'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'docs', 'ieex'))
    a = ap.parse_args()
    override = os.path.join(a.iwd2ee, 'iwd2ee', 'ieex_override')
    files = lua_files(override)
    toks = {n: list(lualex.tokens(read(p))) for n, p in files.items()}
    boot = boot_files(files, toks)
    os.makedirs(a.out, exist_ok=True)

    defined = set()
    for n in files:
        defined |= defined_functions(toks[n])
    reg = native_registry(toks, a.helper)

    # -- native API ---------------------------------------------------------
    sites = collections.defaultdict(lambda: collections.Counter())
    for n in files:
        loc = locals_in(toks[n])
        for name, i in calls(toks[n]):
            if name in reg or (name not in defined and name not in loc
                               and name not in LUA_STD_TABLES and name not in (
                                   'function', 'if', 'while', 'return', 'and', 'or',
                                   'not', 'elseif', 'until', 'in', 'local', 'end')):
                sites[name][n] += 1
    natives = []
    for name in sorted(set(sites) | set(reg)):
        if name in defined and reg.get(name) is None:
            continue
        prov = reg.get(name) or ('Lua std' if name in LUA_STD else 'unresolved')
        if prov == 'unresolved' and not name.startswith(('IEex', 'B3', 'EX', 'IE')):
            # free names that are neither IEex nor std: locals the scan missed
            continue
        c = sites.get(name, collections.Counter())
        bootc = sum(v for f, v in c.items() if f in boot)
        allc = sum(c.values())
        natives.append((name, prov, bootc, allc,
                        ','.join(f'{f}:{v}' for f, v in c.most_common(6))))
    exports = helper_exports(a.helper)
    asm_refs = collections.defaultdict(collections.Counter)
    for n in files:
        for k, v, _ in toks[n]:
            if k == 'string':
                for m in re.finditer(r'[>*](IEex_Helper_\w+)', v):
                    asm_refs[m.group(1)][n] += 1
    for name in sorted(exports):
        c = asm_refs.get(name, collections.Counter())
        bootc = sum(v for f, v in c.items() if f in boot)
        natives.append((name, 'IEexHelper-export (hook asm)', bootc, sum(c.values()),
                        ','.join(f'{f}:{v}' for f, v in c.most_common(6))))
    natives.sort(key=lambda r: (-r[2], r[0]))
    with open(os.path.join(a.out, 'native-api.tsv'), 'w') as f:
        f.write('name\tprovider\tboot_sites\tall_sites\ttop_files\n')
        for r in natives:
            f.write('\t'.join(map(str, r)) + '\n')

    # -- addresses -------------------------------------------------------------
    funcs = exe_functions(a.exports)
    std, anym = src_markers()
    rec = recovered(a.exports)
    uses = collections.defaultdict(lambda: collections.Counter())
    where = collections.defaultdict(list)
    helper_names = {}

    def note(addr, kind, fname, line):
        uses[addr][kind] += 1
        if len(where[addr]) < 4:
            where[addr].append(f'{fname}:{line}')

    trace_hooks = 0
    for n in files:
        ts = toks[n]
        if n == 'IEex_Trace.lua':
            trace_hooks = sum(1 for k, v, _ in ts if k == 'name' and v == 'IEex_AttemptHook')
            continue
        stack = []  # [(callee name, open index, close index)]
        for i, (k, v, ln) in enumerate(ts):
            while stack and i > stack[-1][2]:
                stack.pop()
            if k == 'name' and i + 1 < len(ts) and ts[i + 1][1] == '(':
                stack.append((v, i + 1, find_close(ts, i + 1)))
            if k == 'number':
                val = lualex.number_value(v)
                if not isinstance(val, int) or not (EXE_LO <= val < EXE_HI):
                    continue
                if not v.lower().startswith('0x'):
                    continue
                callee = stack[-1][0] if stack else None
                first_arg = stack and i == stack[-1][1] + 1
                if n == 'IEex_Helper_Addresses.lua':
                    kind = 'helper'
                    if i >= 3 and ts[i - 3][0] == 'string':
                        helper_names[val] = ts[i - 3][1]
                elif callee in HOOK_FUNCS and first_arg:
                    kind = 'hook' if callee != 'IEex_WriteAssembly' else 'patch'
                elif callee in CALL_FUNCS and first_arg:
                    kind = 'call'
                elif callee in READ_FUNCS | WRITE_FUNCS and first_arg:
                    kind = 'data-read' if callee in READ_FUNCS else 'data-write'
                elif callee in LABEL_FUNCS:
                    kind = 'label'
                elif val >= DATA_LO and callee is None:
                    kind = 'data'
                else:
                    kind = 'table' if val < RDATA_LO else 'data'
                note(val, kind, n, ln)
            if k == 'string':
                for m in ASM_ADDR.finditer(v):
                    val = int(m.group(2), 16)
                    if EXE_LO <= val < EXE_HI:
                        kind = 'asm-target' if m.group(1) == ':' else 'asm-imm'
                        note(val, kind, n, ln + v.count('\n', 0, m.start()))

    def ported(fstart):
        if fstart is None:
            return '?'
        if fstart >= LIBRARY_LO and not (rec and fstart in rec):
            return 'library'
        if rec is not None:
            return 'yes' if fstart in rec else ('stub' if fstart in std else 'no')
        return 'yes' if fstart in std else 'no'

    seam_for = {
        'hook': 'callback point', 'patch': 'behaviour change in our source',
        'call': 'native binding (exe address -> our function)',
        'helper': 'native binding used by IEexHelper',
        'data-read': 'global binding (exe global -> our global)',
        'data-write': 'global binding (exe global -> our global)',
        'data': 'data table / vtable / global', 'label': 'label (native binding)',
        'asm-target': 'inside hook code (callee of generated asm)',
        'asm-imm': 'immediate in hook code (opcode number, address push)',
        'table': 'table entry (constructor/vtable address)',
    }
    rows = []
    boot_set = set(boot)
    for addr in sorted(uses):
        kinds = uses[addr]
        fn = containing(funcs, addr) if addr < RDATA_LO else None
        fstart = fn[0] if fn else None
        main_kind = max(kinds, key=lambda k: (k in ('hook', 'patch', 'call', 'helper'), kinds[k]))
        boot_hit = any(w.split(':')[0] in boot_set for w in where[addr])
        exe_name = helper_names.get(addr) or (fn[1] if fn else '')
        marker = std.get(fstart, '') if fstart else anym.get(addr, '')
        sub = subsystem(fn[1] if fn else exe_name, marker)
        if fn and 0x640000 <= fn[0] < 0x652E50:
            sub = sub or 'CScreenMultiPlayer'
        lane = 'bart' if (sub.startswith(BART) or (fn and 0x640000 <= fn[0] < 0x652E50)) else ''
        rows.append({
            'subsystem': sub,
            'lane': lane,
            'address': f'0x{addr:06X}',
            'kind': main_kind,
            'all_kinds': ','.join(f'{k}:{c}' for k, c in sorted(kinds.items())),
            'sites': sum(kinds.values()),
            'boot': 'yes' if boot_hit else 'no',
            'exe_function': f'0x{fstart:06X}' if fstart else '',
            'exe_name': (helper_names.get(addr) or (fn[1] if fn else '')),
            'offset_in_fn': f'+0x{addr - fstart:X}' if fstart is not None else '',
            'ours_marker': std.get(fstart, '') if fstart else (anym.get(addr, '')),
            'ported': ported(fstart) if fstart else ('global' if addr >= RDATA_LO else '?'),
            'seam': seam_for.get(main_kind, ''),
            'where': ' '.join(where[addr]),
        })
    cols = ['address', 'kind', 'all_kinds', 'sites', 'boot', 'subsystem', 'lane',
            'exe_function', 'exe_name', 'offset_in_fn', 'ours_marker', 'ported', 'seam', 'where']
    with open(os.path.join(a.out, 'addresses.tsv'), 'w') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r[c]) for c in cols) + '\n')

    # -- externs: which hook calls which IEex_Extern_ ------------------------
    ext_def = {}
    for n in files:
        ts = toks[n]
        for i, (k, v, ln) in enumerate(ts):
            if k == 'name' and v.startswith('IEex_Extern_') and i > 0 and ts[i - 1][1] == 'function':
                j = i + 1
                close = find_close(ts, j)
                arity = sum(1 for t in ts[j + 1:close] if t[0] == 'name')
                ext_def.setdefault(v, (n, ln, arity))
    ext_hooks = collections.defaultdict(set)
    ext_refs = collections.Counter()
    for n in files:
        ts = toks[n]
        hook_stack = []
        for i, (k, v, ln) in enumerate(ts):
            while hook_stack and i > hook_stack[-1][1]:
                hook_stack.pop()
            if k == 'name' and v in HOOK_FUNCS | {'IEex_WriteAssemblyAuto', 'IEex_WriteOpcode',
                                                  'IEex_WriteAssemblyFunction'} \
                    and i + 1 < len(ts) and ts[i + 1][1] == '(':
                close = find_close(ts, i + 1)
                tgt = ts[i + 2]
                label = None
                if tgt[0] == 'number':
                    label = f'0x{lualex.number_value(tgt[1]):06X}'
                elif v == 'IEex_WriteAssemblyAuto':
                    label = f'(code page, {n}:{ln})'
                elif v == 'IEex_WriteOpcode':
                    label = f'(new opcode, {n}:{ln})'
                elif tgt[0] == 'string':
                    label = f'(native {tgt[1]})'
                else:
                    label = f'({tgt[1]} @ {n}:{ln})'
                hook_stack.append((label, close))
            if k == 'string':
                for m in re.finditer(r'IEex_Extern_\w+', v):
                    ext_refs[m.group(0)] += 1
                    if hook_stack:
                        ext_hooks[m.group(0)].add(hook_stack[0][0])
    with open(os.path.join(a.out, 'externs.tsv'), 'w') as f:
        f.write('extern\tdefined_in\tarity\thook_sites\tstring_refs\n')
        for e in sorted(set(ext_def) | set(ext_refs)):
            d = ext_def.get(e, ('', '', ''))
            f.write(f'{e}\t{d[0]}:{d[1]}\t{d[2]}\t{" ".join(sorted(ext_hooks.get(e, [])))}\t{ext_refs.get(e, 0)}\n')

    # -- struct offsets ------------------------------------------------------
    acc = collections.Counter()
    acc_files = collections.defaultdict(set)
    for n in files:
        if n == 'IEex_Trace.lua':
            continue
        ts = toks[n]
        for i, (k, v, ln) in enumerate(ts):
            if k == 'name' and v in READ_FUNCS | WRITE_FUNCS and i + 5 < len(ts) and ts[i + 1][1] == '(':
                # IEex_ReadDword(base + 0xOFF ...  /  IEex_ReadDword(base.x + 0xOFF
                j = i + 2
                base = []
                while j < len(ts) and (ts[j][0] == 'name' or ts[j][1] in ('.', '[', ']')) and ts[j][1] != '+':
                    if ts[j][1] in ('[', ']'):
                        break
                    base.append(ts[j][1])
                    j += 1
                if not base or j + 1 >= len(ts) or ts[j][1] != '+' or ts[j + 1][0] != 'number':
                    continue
                off = lualex.number_value(ts[j + 1][1])
                if not isinstance(off, int) or off > 0x20000:
                    continue
                bname = base[-1]
                if ts[j + 2][1] == '+':
                    continue  # base + off + i: array walk, offset is not a member
                op = 'W' if v in WRITE_FUNCS else 'R'
                acc[(bname, off, op)] += 1
                acc_files[(bname, off)].add(n)
    by = collections.defaultdict(lambda: [0, 0])
    for (b, off, op), c in acc.items():
        by[(b, off)][0 if op == 'R' else 1] += c
    with open(os.path.join(a.out, 'struct-offsets.tsv'), 'w') as f:
        f.write('class\tbase_var\toffset\tclass_offset\treads\twrites\tfiles\n')
        for (b, off), (r, w) in sorted(by.items(), key=lambda kv: (BASE_CLASS.get(kv[0][0], '~'), kv[0][1] + BIAS.get(kv[0][0], 0), kv[0][0])):
            co = off + BIAS.get(b, 0)
            f.write(f'{BASE_CLASS.get(b, "?")}\t{b}\t0x{off:X}\t{"0x%X" % co if co >= 0 else "-0x%X" % -co}\t{r}\t{w}\t{",".join(sorted(acc_files[(b, off)]))}\n')

    # -- summary -------------------------------------------------------------
    lines_all = {n: read(files[n]).count('\n') for n in files}
    s = {
        'lua_files': len(files),
        'lua_lines': sum(lines_all.values()),
        'boot_files': boot,
        'boot_lines': sum(lines_all[n] for n in boot),
        'natives_by_provider': dict(collections.Counter(r[1] for r in natives)),
        'native_boot_sites': sum(r[2] for r in natives if r[1] not in ('Lua std',)),
        'addresses': len(rows),
        'addresses_by_kind': dict(collections.Counter(r['kind'] for r in rows)),
        'hook_or_patch_sites': sum(1 for r in rows if r['kind'] in ('hook', 'patch')),
        'hook_or_patch_by_ported': dict(collections.Counter(r['ported'] for r in rows if r['kind'] in ('hook', 'patch'))),
        'hooks_mid_function': sum(1 for r in rows if r['kind'] in ('hook', 'patch') and r['offset_in_fn'] not in ('', '+0x0')),
        'hooks_in_bart_lane': sum(1 for r in rows if r['kind'] in ('hook', 'patch') and r['lane'] == 'bart'),
        'hooks_by_subsystem': dict(collections.Counter(r['subsystem'] for r in rows if r['kind'] in ('hook', 'patch')).most_common()),
        'call_by_ported': dict(collections.Counter(r['ported'] for r in rows if r['kind'] == 'call')),
        'helper_by_ported': dict(collections.Counter(r['ported'] for r in rows if r['kind'] == 'helper')),
        'trace_lua_hooks_debug_only': trace_hooks,
        'externs_defined': len(ext_def),
        'externs_called_from_hooks': sum(1 for e in ext_hooks if ext_hooks[e]),
        'struct_offset_pairs': len(by),
        'struct_access_sites': sum(r + w for r, w in by.values()),
        'struct_access_classed': sum(r + w for (b, _), (r, w) in by.items() if b in BASE_CLASS),
    }
    with open(os.path.join(a.out, 'summary.json'), 'w') as f:
        json.dump(s, f, indent=1, sort_keys=True)
        f.write('\n')
    print(json.dumps(s, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()

"""Replay captures on a two-host rig: a Windows host records the original in
Windows Sandbox, a Linux host replays the scenario in our engine and compares
the state dumps.

`tools/oracle.py replay record|compare` drives both sides on one Windows
machine through WSL (wslpath, /mnt/c, cmd.exe interop, one filesystem). A rig
without WSL can still run replays by splitting the two halves, which is what
this module does:

  record (Windows host, native PowerShell/python)
      python tools/rig/replay.py record --tree C:\\wt\\replay \\
          --scenario scenarios/walk_and_talk.txt --out C:\\replay\\runs\\wt
  compare (Linux host, after the recording's dumps are copied to
           RUN/original/)
      python tools/rig/replay.py compare --run /data/replay-runs/wt \\
          --scenario walk_and_talk

The record half mirrors the sandbox half of oracle.record_original: it builds
the .wsb, the read-only tools folder (replay-driver.ps1 + config.json + the
host's DirectPlay files) and runs the injector with the recorder DLL inside a
fresh Windows Sandbox, then copies the recorder's dumps out. The compare half
mirrors oracle.run_ours and oracle.compare_checkpoints/compare_frames: it runs
our engine headless over the same scenario and compares the dumps.

Three things a WSL-less rig has to do itself, and this module encodes:

- Windows Sandbox does not start from an SSH session: SSH runs in session 0
  and the sandbox needs the interactive console session. The record half
  launches it through a one-shot scheduled task with an interactive logon
  token (Register-ScheduledTask -LogonType Interactive + Start-ScheduledTask).
  The task must name the console's user: when SSH logs in as a different
  account than the one at the console (marvin: Bort over SSH, barto at the
  console), an Interactive task for the SSH account is accepted and never
  runs (LastRunTime stays at the Windows epoch, no sandbox process, no
  done.txt), so pass --user MARVIN\barto.
- The sandbox image has no Visual C++ runtime, so injector.exe fails with
  STATUS_DLL_NOT_FOUND (0xC0000135). deploy_runtime() copies the x86 runtime
  DLLs from the host's SysWOW64 beside the build artifacts.
- The sandbox image's DirectPlay DLLs are stubs, so the original's imports
  must be the host's 32-bit files (see tools/winsandbox.py's
  stage_directplay). The record half stages them into the tools folder, as
  replay-driver.ps1 installs them into the sandbox's SysWOW64.

The module keeps the file-format helpers pure (INI rewrite, recorder
environment, driver config, .wsb text, staging plans, the scenario header
directives' staging) so they are testable on any host; only
run_record/run_compare touch a machine.

Standard library only, plus the repository's tools/realinput.py (the scenario
header parser oracle.py reads the same directives with).
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

# The sandbox's fixed paths, as winsandbox.replay_folders maps them. The game
# folder keeps its own host path inside the sandbox: its icewind2.ini's
# [Alias] paths name it.
BOX_ORACLE = r'C:\iwd2r\oracle'
BOX_RESULTS = r'C:\iwd2r\results'
BOX_TOOLS = r'C:\iwd2r\tools'
BOX_REPLAY_DIR = BOX_RESULTS + r'\replay'
MEMORY_MB = 4096
# replay-driver.ps1 kills the injector this long after the injector's own
# timeout should have ended the run.
BACKSTOP = 60
# On top of the backstop the host gives the sandbox for booting, running and
# shutting down before it gives up on done.txt.
BOOT_ALLOWANCE = 180
# The sandbox rarely closes within a few seconds of the driver's shutdown;
# a replay's results are complete once done.txt exists (written last).
CLOSE_TIMEOUT = 5
VANILLA_RESOLUTION = '800'
DIRECTPLAY = ('dplayx.dll', 'dpmodemx.dll', 'dpwsockx.dll', 'dplaysvr.exe',
              'dpnet.dll', 'dpnaddr.dll', 'dpnhpast.dll', 'dpnhupnp.dll',
              'dpnlobby.dll', 'dpnsvr.exe')
# The x86 Visual C++ runtime the injector and the recorder link against. The
# sandbox has no redistributable; the host's SysWOW64 copies are deployed
# beside them. vcruntime140_1.dll is x64-only, so it is optional.
VC_RUNTIME = ('msvcp140.dll', 'msvcp140_1.dll', 'msvcp140_2.dll',
              'vcruntime140.dll', 'concrt140.dll',
              'MSVCP140_ATOMIC_WAIT.dll')
SANDBOX_EXE = r'C:\Windows\System32\WindowsSandbox.exe'
CMD_EXE = r'C:\Windows\System32\cmd.exe'
TASKKILL_EXE = r'C:\Windows\System32\taskkill.exe'
TASKLIST_EXE = r'C:\Windows\System32\tasklist.exe'
POWERSHELL = r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
SANDBOX_TASK = 'iwd2r-sandbox'
SANDBOX_PROCESSES = ('WindowsSandbox.exe', 'WindowsSandboxClient.exe',
                     'WindowsSandboxRemoteSession.exe',
                     'WindowsSandboxServer.exe')


# ---------------------------------------------------------------------------
# Pure helpers: the formats the driver and the recorder read


def sandbox_ini(text):
    """icewind2.ini's text set up for a recording: windowed
    (Full Screen=0) at Resolution=VANILLA_RESOLUTION and muted (the sandbox's
    audio device stays, so a volume above 0 would be audible). Raises
    ValueError when a required key is missing rather than guessing where it
    belongs."""
    for key in ('Full Screen', 'Resolution'):
        if not re.search(r'^%s=' % key, text, re.MULTILINE):
            raise ValueError('icewind2.ini has no %s= line' % key)
    text = re.sub(r'^(Full Screen=)[^\r\n]*', r'\g<1>0', text,
                  flags=re.MULTILINE)
    text = re.sub(r'^(Resolution=)[^\r\n]*',
                  r'\g<1>' + VANILLA_RESOLUTION, text, flags=re.MULTILINE)
    return re.sub(r'^(Volume (?:Movie|Music|Voices|Ambients|SFX)=)[^\r\n]*',
                  r'\g<1>0', text, flags=re.MULTILINE)


def recorder_environment(script_win, replay_dir_win, seed, dump_every,
                         probe=None, rand_trace=None):
    """The recorder's environment as oracle.recorder_env builds it (sandbox
    paths): the scenario, the dump folder, the seed and the dump interval,
    the state probe's frames (platform/replay_probe.h) and the rand trace
    (docs/rand-trace.md) when a recording asks for them."""
    env = {'IWD2R_SCRIPT': script_win,
           'IWD2R_REPLAY_DIR': replay_dir_win,
           'IWD2R_DUMP_EVERY': str(dump_every),
           'IWD2R_SEED': str(seed)}
    if probe:
        env['IWD2R_PROBE'] = probe
    if rand_trace:
        env['IWD2R_RAND_TRACE'] = rand_trace
    return env


def driver_config(injector_win, recorder_win, exe_win, game_win, script_win,
                  seed, dump_every, timeout, probe=None, rand_trace=None):
    """config.json for tools/sandbox/replay-driver.ps1, the same fields
    tools/winsandbox.py's replay_driver_config writes. Every path is the
    *sandbox's*: the build is mapped read-only at BOX_ORACLE and the run
    folder's results and tools at BOX_RESULTS/BOX_TOOLS, so the host paths
    would not resolve inside. Only the game stays at its host path, because
    the copy's INI names it."""
    replay_dir = BOX_REPLAY_DIR
    return {
        'injector': injector_win,
        'recorder': recorder_win,
        'exe': exe_win,
        'workdir': game_win,
        'replay_dir': replay_dir,
        'results': BOX_RESULTS,
        'env': recorder_environment(script_win, replay_dir, seed, dump_every,
                                    probe, rand_trace),
        'timeout': timeout,
        'backstop': timeout + BACKSTOP,
        'exclusions': [BOX_ORACLE, game_win, BOX_RESULTS],
        'stop_audio': False,
        'directplay': BOX_TOOLS + r'\directplay',
        'shutdown': True,
    }


def wsb_text(folders, logon_command, memory_mb=MEMORY_MB):
    """The .wsb XML text. folders: (host_path, sandbox_path, read_only)."""
    root = ET.Element('Configuration')
    ET.SubElement(root, 'vGPU').text = 'Enable'
    ET.SubElement(root, 'Networking').text = 'Disable'
    ET.SubElement(root, 'MemoryInMB').text = str(memory_mb)
    ET.SubElement(root, 'ClipboardRedirection').text = 'Disable'
    ET.SubElement(root, 'PrinterRedirection').text = 'Disable'
    ET.SubElement(root, 'AudioInput').text = 'Disable'
    ET.SubElement(root, 'VideoInput').text = 'Disable'
    mapped = ET.SubElement(root, 'MappedFolders')
    for host, box, read_only in folders:
        folder = ET.SubElement(mapped, 'MappedFolder')
        ET.SubElement(folder, 'HostFolder').text = host
        ET.SubElement(folder, 'SandboxFolder').text = box
        ET.SubElement(folder, 'ReadOnly').text = \
            'true' if read_only else 'false'
    logon = ET.SubElement(root, 'LogonCommand')
    ET.SubElement(logon, 'Command').text = logon_command
    ET.indent(root)
    return ET.tostring(root, encoding='unicode') + '\n'


def replay_folders(build_host, game_host, out_host):
    """The .wsb mapped folders of a recording: the build and the tools are
    read-only, the game copy and the results are writable."""
    return [(build_host, BOX_ORACLE, True),
            (game_host, game_host, False),
            (out_host + r'\results', BOX_RESULTS, False),
            (out_host + r'\tools', BOX_TOOLS, True)]


def logon_command(tools_win=BOX_TOOLS):
    """The sandbox's logon command: replay-driver.ps1 with the config the
    record half writes into the tools folder."""
    return ('powershell.exe -NoProfile -ExecutionPolicy Bypass -File '
            '%s\\replay-driver.ps1 -Config %s\\config.json'
            % (tools_win, tools_win))


def sandbox_script_path(script_win=BOX_REPLAY_DIR + r'\scenario.txt'):
    """The scenario path inside the sandbox (the recorder's IWD2R_SCRIPT)."""
    return script_win


def staging_plan(source_dir, names):
    """(source, destination-name) pairs for the DLLs a run stages, and the
    names source_dir lacks. Case-insensitive, as the Windows folders are."""
    have = {name.lower(): name for name in os.listdir(source_dir)}
    pairs = []
    missing = []
    for name in names:
        if name.lower() in have:
            pairs.append((os.path.join(source_dir, have[name.lower()]), name))
        else:
            missing.append(name)
    return pairs, missing


# The scenario header directives oracle.py honours on a replay: "# fixtures:"
# stages character files into the copy's Characters folder around the launch
# and "# cheats: 1" sets the copy's [Game Options] Cheats for it. The staging
# helpers below mirror oracle.prepare_character_fixtures,
# prepare_cheats_ini/restore_cheats_ini and their header readers; they are
# duplicated here because the record half runs on the Windows host without
# importing oracle.py, and the compare half must stage exactly what the
# recording's half did.


def load_realinput():
    """tools/realinput.py from this checkout: the scenario header parser
    oracle.py reads the run directives with, imported the same way there
    (python3 -I keeps the script's folder off sys.path)."""
    tools = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import realinput
    return realinput


def scenario_fixtures(script):
    """A scenario's "# fixtures:" character list (realinput
    .load_header_fixtures): the run stages them into the game copy's
    Characters folder around the launch, as oracle.record_original does.
    Exits for a header that names no file, as oracle.scenario_fixtures
    does."""
    realinput = load_realinput()
    try:
        return realinput.load_header_fixtures(script)
    except realinput.ScenarioError as e:
        sys.exit('replay: %s' % e)


def scenario_cheats(script):
    """Whether a scenario's header opts the run into the original's cheats
    (realinput.load_header_cheats): "# cheats: 1" writes [Game Options]
    Cheats=1 into the copy's icewind2.ini for the run. Exits for a value that
    is not 0 or 1, as oracle's header reading does."""
    realinput = load_realinput()
    try:
        return realinput.load_header_cheats(script)
    except realinput.ScenarioError as e:
        sys.exit('replay: %s' % e)


def scenario_auto_pause(script):
    """The Auto Pause State a scenario's header sets (realinput
    .load_header_auto_pause): "# auto-pause: 547" writes [Game Options]
    Auto Pause State=547 and Auto Pause Center=1 into the copy's
    icewind2.ini for the run. Exits for a bad value, as scenario_cheats
    does."""
    realinput = load_realinput()
    try:
        return realinput.load_header_auto_pause(script)
    except realinput.ScenarioError as e:
        sys.exit('replay: %s' % e)


SAVE_SIGNATURE = b'GAMEV2.2'
SAVES_LINE = re.compile(r'^#\s*saves:\s*(.*?)\s*$', re.IGNORECASE)
SAVES_MODES = ('empty', 'load')
MPSAVE = 'mpsave'
MPSAVE_OWN = 'default'


def scenario_saves(script):
    """A scenario's "# saves: MODE" header (oracle.header_saves): "empty"
    starts with no saves, "load" starts with only the --load save (which the
    run must be given). The header is the comment and blank lines before
    the first command. Exits for a bad or repeated line, as oracle.py does."""
    with open(script, encoding='utf-8') as f:
        text = f.read()
    found = None
    for number, raw in enumerate(text.split('\n'), 1):
        line = raw.strip()
        if not line:
            continue
        if not line.startswith('#'):
            break
        m = SAVES_LINE.match(line)
        if not m:
            continue
        if found is not None:
            sys.exit('replay: %s: line %d: a second "# saves:" line'
                     % (script, number))
        if m.group(1).lower() not in SAVES_MODES:
            sys.exit('replay: %s: line %d: "# saves:" takes %s, not %r'
                     % (script, number, ' or '.join(SAVES_MODES),
                        m.group(1)))
        found = m.group(1).lower()
    return found


def entry_named(folder, name):
    """folder's entry named name in any case (the game's file system is
    Windows'), or folder/name when there is none."""
    try:
        for entry in os.listdir(folder):
            if entry.lower() == name.lower():
                return os.path.join(folder, entry)
    except OSError:
        pass
    return os.path.join(folder, name)


def is_save(folder):
    """True when folder is a save the game lists (SAVE_SIGNATURE)."""
    try:
        with open(entry_named(folder, 'ICEWIND2.GAM'), 'rb') as f:
            return f.read(len(SAVE_SIGNATURE)) == SAVE_SIGNATURE
    except OSError:
        return False


def save_plan(script, load):
    """A run's save plan as oracle.save_plan builds it: {'mode': 'load',
    'load': the save folder} with --load, else {'mode': 'empty', 'load':
    None}. A "# saves: load" scenario needs --load; --load needs a save
    folder (an ICEWIND2.GAM starting with GAMEV2.2) not named default."""
    mode = scenario_saves(script)
    if load is None:
        if mode == 'load':
            sys.exit('replay: %s starts from a save ("# saves: load"); '
                     'give one with --load' % script)
        return {'mode': 'empty', 'load': None}
    load = os.path.abspath(load)
    if not is_save(load):
        sys.exit('replay: --load %s is not a save folder (no ICEWIND2.GAM '
                 'starting with %s)' % (load, SAVE_SIGNATURE.decode()))
    if os.path.basename(load).lower() == MPSAVE_OWN:
        sys.exit('replay: --load %s: the game keeps its own folder of that '
                 'name; copy the save under another name' % load)
    return {'mode': 'load', 'load': load}


def mpsave_entries(mpsave):
    """mpsave's entries but the game's own folder, in name order."""
    try:
        names = os.listdir(mpsave)
    except OSError:
        return []
    return sorted(n for n in names if n.lower() != MPSAVE_OWN)


def remove_entry(path):
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    else:
        os.remove(path)


def same_tree(a, b):
    """True when folders a and b hold the same files with the same bytes."""
    def files(root):
        out = {}
        for folder, _, names in os.walk(root):
            for name in names:
                path = os.path.join(folder, name)
                out[os.path.relpath(path, root)] = path
        return out
    fa, fb = files(a), files(b)
    if set(fa) != set(fb):
        return False
    for rel, path in fa.items():
        with open(path, 'rb') as x, open(fb[rel], 'rb') as y:
            if x.read() != y.read():
                return False
    return True


def harvest(path, dest):
    """Moves the entry at path to dest (copied, then deleted)."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.copytree(path, dest)
    else:
        shutil.copyfile(path, dest)
    remove_entry(path)


def prepare_saves(game, out, plan):
    """Stage a save plan on the copy for one recording, as oracle.py's
    prepared_saves does: mpsave's own entries other than default move aside
    (game/mpsave-aside is outside the sandbox's game folder; see oracle's
    save section), the --load save is copied in under its own name so it is
    the load screen's first slot. Returns the state restore_saves wants."""
    mpsave = entry_named(game, MPSAVE)
    os.makedirs(mpsave, exist_ok=True)
    aside = os.path.join(os.path.dirname(os.path.abspath(game)),
                         'mpsave-aside')
    # A recording that died before restore_saves put its entries back: put
    # them back before taking this run's out.
    if os.path.isdir(aside):
        for name in mpsave_entries(aside):
            target = os.path.join(mpsave, name)
            if os.path.lexists(target):
                remove_entry(target)
            os.rename(os.path.join(aside, name), target)
        shutil.rmtree(aside)
    taken = mpsave_entries(mpsave)
    os.makedirs(aside, exist_ok=True)
    for name in taken:
        os.rename(os.path.join(mpsave, name), os.path.join(aside, name))
    slot = None
    if plan['load']:
        slot = os.path.basename(plan['load'].rstrip('/\\'))
        shutil.copytree(plan['load'], os.path.join(mpsave, slot))
        print('staged save %s as %s' % (plan['load'],
                                        os.path.join(mpsave, slot)))
    return {'plan': plan, 'mpsave': mpsave, 'aside': aside, 'slot': slot,
            'out': out}


def restore_saves(state):
    """Undo prepare_saves after the sandbox is gone: the loaded copy is
    removed when the run did not write over it (same_tree), every other
    entry the run made moves into out/saves/<name> (harvest), and the
    copy's own saves move back from aside."""
    plan = state['plan']
    mpsave = state['mpsave']
    aside = state['aside']
    out = state['out']
    slot = state['slot']
    made = []
    for name in mpsave_entries(mpsave):
        path = os.path.join(mpsave, name)
        loaded_copy = name == slot and plan['load'] and same_tree(
            path, plan['load'])
        if loaded_copy:
            remove_entry(path)
        else:
            harvest(path, os.path.join(out, 'saves', name))
            made.append(name)
    if os.path.isdir(aside):
        for name in mpsave_entries(aside):
            os.rename(os.path.join(aside, name), os.path.join(mpsave, name))
        shutil.rmtree(aside)
    if made:
        print('saves: the run made %s (in %s)'
              % (', '.join(made), os.path.join(out, 'saves')))
    return made


def _option_key(text, key, value):
    """icewind2.ini's text with the [Game Options] key set to value or
    removed (None). Raises ValueError when there is no [Game Options]
    section, rather than guessing where the key belongs."""
    m = re.search(r'^\[Game Options\][^\r\n]*(?:\r?\n)', text,
                  re.MULTILINE)
    if not m:
        raise ValueError('icewind2.ini has no [Game Options] section')
    end = text.find('\n[', m.end())
    body = text[m.end():end] if end >= 0 else text[m.end():]
    tail = text[end:] if end >= 0 else ''
    pattern = r'^%s=[^\r\n]*\r?\n?' % re.escape(key)
    if value is None:
        body = re.sub(pattern, '', body, flags=re.MULTILINE)
    elif re.search(r'^%s=' % re.escape(key), body, re.MULTILINE):
        body = re.sub(r'^(%s=)[^\r\n]*' % re.escape(key),
                      lambda mm: mm.group(1) + value, body,
                      flags=re.MULTILINE)
    else:
        eol = '\r\n' if '\r\n' in text else '\n'
        body = '%s=%s%s%s' % (key, value, eol, body)
    return text[:m.end()] + body + tail


def option_ini_values(text, keys):
    """The values of [Game Options] keys in icewind2.ini, None when absent."""
    m = re.search(r'^\[Game Options\][^\r\n]*(?:\r?\n)', text,
                  re.MULTILINE)
    if not m:
        return {key: None for key in keys}
    end = text.find('\n[', m.end())
    body = text[m.end():end] if end >= 0 else text[m.end():]
    out = {}
    for key in keys:
        found = re.search(r'^%s=([^\r\n]*)' % re.escape(key), body,
                          re.MULTILINE)
        out[key] = found.group(1) if found else None
    return out


def prepare_auto_pause_ini(game, state):
    """Set [Game Options] Auto Pause State=state and Auto Pause Center=1
    for a run whose scenario's header asked for it; returns the prior values
    {key: value or None} for restore_auto_pause_ini, or None with nothing
    written when state is None. Raises ValueError when the ini has no
    [Game Options] section (before writing anything)."""
    if state is None:
        return None
    path = ini_path(game)
    with open(path, 'rb') as f:
        text = f.read().decode('latin-1')
    keys = ('Auto Pause State', 'Auto Pause Center')
    prior = option_ini_values(text, keys)
    new = _option_key(text, 'Auto Pause State', str(state))
    new = _option_key(new, 'Auto Pause Center', '1')
    if new != text:
        with open(path, 'wb') as f:
            f.write(new.encode('latin-1'))
        print('set Auto Pause State=%d, Auto Pause Center=1 in %s'
              % (state, path))
    return prior


def restore_auto_pause_ini(game, prior):
    """Put the two auto-pause keys back to prior (prepare_auto_pause_ini's
    return): an absent key is removed."""
    if prior is None:
        return
    path = ini_path(game)
    with open(path, 'rb') as f:
        text = f.read().decode('latin-1')
    new = text
    for key in ('Auto Pause State', 'Auto Pause Center'):
        new = _option_key(new, key, prior.get(key))
    if new != text:
        with open(path, 'wb') as f:
            f.write(new.encode('latin-1'))
        print('restored Auto Pause State/Center in %s' % path)


def ini_path(game):
    """The copy's icewind2.ini path (the case-insensitive lookup
    oracle._ini_path does), or RuntimeError when the copy has none."""
    names = {name.lower(): name for name in os.listdir(game)}
    if 'icewind2.ini' not in names:
        raise RuntimeError('%s has no icewind2.ini' % game)
    return os.path.join(game, names['icewind2.ini'])


def _cheats_key(text, value):
    """icewind2.ini's text with the [Game Options] Cheats key set to value
    ('0'/'1') or removed (None). Raises ValueError when there is no
    [Game Options] section, rather than guessing where the key belongs."""
    m = re.search(r'^\[Game Options\][^\r\n]*(?:\r?\n)', text,
                  re.MULTILINE)
    if not m:
        raise ValueError('icewind2.ini has no [Game Options] section')
    end = text.find('\n[', m.end())
    body = text[m.end():end] if end >= 0 else text[m.end():]
    tail = text[end:] if end >= 0 else ''
    if value is None:
        body = re.sub(r'^Cheats=[^\r\n]*\r?\n?', '', body,
                      flags=re.MULTILINE)
    elif re.search(r'^Cheats=', body, re.MULTILINE):
        body = re.sub(r'^(Cheats=)[^\r\n]*', r'\g<1>' + value, body,
                      flags=re.MULTILINE)
    else:
        eol = '\r\n' if '\r\n' in text else '\n'
        body = 'Cheats=%s%s%s' % (value, eol, body)
    return text[:m.end()] + body + tail


def cheats_ini(text, on):
    """icewind2.ini's text with the original's cheats on
    ([Game Options] Cheats=1) for a run that opted in; the text unchanged
    otherwise, so a run that does not opt in leaves the ini
    byte-identical."""
    if not on:
        return text
    return _cheats_key(text, '1')


def cheats_ini_value(text):
    """The [Game Options] Cheats value ('0'/'1'/...), or None when the key
    is absent (the original then defaults to 0)."""
    m = re.search(r'^\[Game Options\][^\r\n]*(?:\r?\n)', text,
                  re.MULTILINE)
    if not m:
        return None
    end = text.find('\n[', m.end())
    body = text[m.end():end] if end >= 0 else text[m.end():]
    key = re.search(r'^Cheats=([^\r\n]*)', body, re.MULTILINE)
    return key.group(1) if key else None


def set_cheats_ini(path, on):
    """cheats_ini applied to the icewind2.ini at path. Writes only when the
    run opted in and the text changes. Raises ValueError when the ini has no
    [Game Options] section (cheats_ini), before writing anything."""
    if not on:
        return
    with open(path, 'rb') as f:
        old = f.read()
    text = old.decode('latin-1')
    new = cheats_ini(text, True)
    if new != text:
        with open(path, 'wb') as f:
            f.write(new.encode('latin-1'))
        print('set Cheats=1 in %s' % path)


def prepare_cheats_ini(game, on):
    """Turn the copy's [Game Options] Cheats on for one opted-in run; returns
    the prior Cheats value for restore_cheats_ini ('0'/'1'/..., None when the
    key was absent), or None with nothing written when there is no opt-in --
    the caller restores only for an opt-in run. Raises ValueError (and writes
    nothing) when the ini has no [Game Options] section."""
    if not on:
        return None
    path = ini_path(game)
    with open(path, 'rb') as f:
        text = f.read().decode('latin-1')
    prior = cheats_ini_value(text)
    set_cheats_ini(path, True)
    return prior


def restore_cheats_ini(game, prior):
    """Put the copy's Cheats key back to prior (prepare_cheats_ini's return)
    after an opted-in run: prior None removes the key (it was absent before
    the run). Only that key changes, so the run's own ini write-back (its
    console history) survives."""
    path = ini_path(game)
    with open(path, 'rb') as f:
        old = f.read()
    text = old.decode('latin-1')
    new = _cheats_key(text, prior)
    if new != text:
        with open(path, 'wb') as f:
            f.write(new.encode('latin-1'))
        print('restored Cheats in %s' % path)


def console_ini_block(text):
    """The [Lua Edit] section's whole block -- its header line through the
    newline that ends the section's last line -- or None when the ini has
    no such section. The original preloads the console edit box with the
    section's String0 and writes every submitted line back as the new
    String0 at exit, so the section is cross-run state: left in the copy,
    the next run's typed command appends to the last run's line and the
    dispatcher's prefix check rejects the concatenation (oracle.py's
    console_ini_block, duplicated because the record half runs on the
    Windows host without importing oracle.py)."""
    m = re.search(r'^\[Lua Edit\][^\r\n]*(?:\r?\n)', text, re.MULTILINE)
    if not m:
        return None
    end = text.find('\n[', m.end())
    if end < 0:
        return text[m.start():]
    return text[m.start():end + 1]


def prepare_console_ini(game):
    """Strip the copy's [Lua Edit] console history so a console scenario's
    edit box opens empty; returns the section's prior block for
    restore_console_ini (None when the ini had none, and nothing is
    written)."""
    path = ini_path(game)
    with open(path, 'rb') as f:
        text = f.read().decode('latin-1')
    block = console_ini_block(text)
    if block is None:
        return None
    with open(path, 'wb') as f:
        f.write(text.replace(block, '', 1).encode('latin-1'))
    print('stripped [Lua Edit] from %s' % path)
    return block


def restore_console_ini(game, prior):
    """Put the copy's [Lua Edit] block back to prior (prepare_console_ini's
    return) after the run: the block swaps in place where the run's own
    write-back sits, prior None removes that write-back, and a run that
    left no section gets the prior block appended at the end."""
    path = ini_path(game)
    with open(path, 'rb') as f:
        old = f.read()
    text = old.decode('latin-1')
    block = console_ini_block(text)
    if prior is None:
        new = text.replace(block, '', 1) if block is not None else text
    elif block is not None:
        new = text.replace(block, prior, 1)
    else:
        eol = '\r\n' if '\r\n' in text else '\n'
        new = text + ('' if not text or text.endswith(('\r\n', '\n'))
                      else eol) + prior
    if new.encode('latin-1') != old:
        with open(path, 'wb') as f:
            f.write(new.encode('latin-1'))
        print('restored [Lua Edit] in %s' % path)


def prepare_character_fixtures(game, fixtures):
    """Copy a scenario's character fixtures (load_header_fixtures' [(source,
    name)] list) into the copy's Characters folder for the run, so both
    engines read them through their own roots; returns the [(name, prior
    bytes or None)] list restore_character_fixtures wants. None means the
    copy had no file of that name, so the restore removes the staged one --
    and a file the run itself exported under that name with it."""
    folder = os.path.join(game, 'Characters')
    os.makedirs(folder, exist_ok=True)
    prior = []
    for source, name in fixtures:
        path = os.path.join(folder, name)
        old = None
        if os.path.exists(path):
            with open(path, 'rb') as f:
                old = f.read()
        shutil.copyfile(source, path)
        print('staged %s as %s' % (source, path))
        prior.append((name, old))
    return prior


def restore_character_fixtures(game, prior):
    """Put the copy's Characters folder back after prepare_character_fixtures:
    each staged name gets its prior bytes back, or is removed when the copy
    had none (whatever the run left there)."""
    folder = os.path.join(game, 'Characters')
    for name, old in prior:
        path = os.path.join(folder, name)
        if old is None:
            if os.path.exists(path):
                os.remove(path)
                print('removed %s' % path)
            continue
        if not os.path.exists(path):
            with open(path, 'wb') as f:
                f.write(old)
            print('restored %s' % path)
            continue
        with open(path, 'rb') as f:
            if f.read() != old:
                with open(path, 'wb') as f:
                    f.write(old)
                print('restored %s' % path)


def launch_task_command(wsb, user, task=SANDBOX_TASK):
    """The PowerShell that starts Windows Sandbox in the logged-on user's
    session: an interactive scheduled task, because SSH is session 0 and the
    sandbox does not start there. The .wsb path is double-quoted inside the
    single-quoted -Argument value (spaces in a rig path)."""
    return (
        "$a = New-ScheduledTaskAction -Execute '{exe}' -Argument '\"{wsb}\"'; "
        "$p = New-ScheduledTaskPrincipal -UserId '{user}' "
        "-LogonType Interactive -RunLevel Limited; "
        "Register-ScheduledTask -TaskName '{task}' -Action $a -Principal $p "
        "-Force | Out-Null; Start-ScheduledTask -TaskName '{task}'"
        .format(exe=SANDBOX_EXE, wsb=wsb, user=user, task=task))


def build_dir(tree):
    """The runner/replay build folder of a Windows tree (the preset's output
    where injector.exe, recorder.dll and iwd2r_oracle.exe sit)."""
    return os.path.join(tree, 'build', 'windows-msvc-x86', 'oracle',
                        'RelWithDebInfo')


def sandbox_running(listing):
    """Whether a tasklist CSV listing names a sandbox process (tools
    winsandbox.sandbox_running's check, from text so it is testable)."""
    out = listing.lower()
    return any(name.lower() in out for name in SANDBOX_PROCESSES)


# ---------------------------------------------------------------------------
# The Windows half


def run_command(command, **kwargs):
    result = subprocess.run(command, capture_output=True, text=True, **kwargs)
    if result.returncode != 0:
        raise RuntimeError('%s failed (%d): %s %s'
                           % (command[0], result.returncode, result.stdout,
                              result.stderr))
    return result


def deploy_runtime(build, syswow64=r'C:\Windows\SysWOW64'):
    """Copies the x86 Visual C++ runtime DLLs from the host's SysWOW64 beside
    the build's injector.exe: the sandbox image has no redistributable, and
    the injector exits with STATUS_DLL_NOT_FOUND without them."""
    pairs, missing = staging_plan(syswow64, VC_RUNTIME)
    for source, name in pairs:
        shutil.copyfile(source, os.path.join(build, name))
    optional = ('vcruntime140_1.dll',)
    missing = [name for name in missing if name.lower() not in optional]
    if missing:
        raise RuntimeError('the host has no x86 runtime: %s'
                           % ', '.join(missing))
    print('deployed %d runtime DLL(s) into %s' % (len(pairs), build))


def copy_vanilla(vanilla, game, install_hint=None):
    """A writable copy of the verified vanilla folder, its INI paths moved to
    the copy and set up for a recording. The copy is created once; later runs
    only rewrite the INI."""
    if not os.path.isfile(os.path.join(game, 'iwd2.exe')):
        if not os.path.isdir(os.path.dirname(game)):
            os.makedirs(os.path.dirname(game))
        print('copying the vanilla game to %s' % game)
        if os.path.isdir(game):
            shutil.rmtree(game)
        shutil.copytree(vanilla, game)
    path = ini_path(game)
    with open(path, 'rb') as f:
        text = f.read().decode('latin-1')
    if install_hint:
        text = re.sub(re.escape(install_hint), lambda m: game, text,
                      flags=re.IGNORECASE)
    text = sandbox_ini(text)
    with open(path, 'wb') as f:
        f.write(text.encode('latin-1'))
    return game


def remove_tree(path, attempts=15, delay=2):
    """Remove a run folder. A sandbox that was just closed still holds its
    mapped folders for a few seconds (WinError 32), so the removal retries
    instead of failing the run."""
    for attempt in range(attempts):
        if not os.path.isdir(path):
            return
        try:
            shutil.rmtree(path)
            return
        except PermissionError:
            if attempt + 1 == attempts:
                raise
            time.sleep(delay)


def kill_sandbox():
    for name in SANDBOX_PROCESSES:
        subprocess.run([TASKKILL_EXE, '/IM', name, '/F'],
                       capture_output=True)


def wait_sandbox_gone(timeout=30):
    """Wait until no sandbox process is left. A sandbox that is still
    shutting down keeps its mapped folders and makes the next launch exit at
    once without running its logon command, so a recording starts from a
    clean host."""
    end = time.time() + timeout
    while time.time() < end:
        listing = run_command([TASKLIST_EXE, '/FO', 'CSV', '/NH']).stdout
        if not sandbox_running(listing):
            return True
        time.sleep(2)
    return False


def run_record(args):
    tree = os.path.abspath(args.tree)
    build = os.path.abspath(args.build or build_dir(tree))
    injector = os.path.join(build, 'injector.exe')
    recorder = os.path.join(build, 'recorder.dll')
    for path in (injector, recorder):
        if not os.path.isfile(path):
            sys.exit('replay: no %s; build iwd2r_injector iwd2r_recorder'
                     % path)
    # A relative scenario is looked up in the tree (as tools/oracle.py's
    # scenario_path does), so the command works from any directory.
    script = args.scenario if os.path.isabs(args.scenario) \
        else os.path.join(tree, args.scenario)
    script = os.path.abspath(script)
    if not os.path.isfile(script):
        sys.exit('replay: no scenario %s' % script)
    # The scenario header directives oracle.py honours for a run: staging the
    # CHRs and turning the cheats on happen around the launch below. Parsed
    # before the run folder is touched, so a header that names no fixture
    # fails before anything is removed.
    fixtures = scenario_fixtures(script)
    cheats = scenario_cheats(script)
    auto_pause = scenario_auto_pause(script)
    saves = save_plan(script, args.load)
    if args.deploy_runtime:
        deploy_runtime(build, args.syswow64)
    game = copy_vanilla(args.vanilla, args.game, args.install_hint)
    out = os.path.abspath(args.out)
    remove_tree(out)
    results = os.path.join(out, 'results')
    tools = os.path.join(out, 'tools')
    os.makedirs(os.path.join(results, 'replay'))
    os.makedirs(tools)
    shutil.copyfile(script, os.path.join(results, 'replay', 'scenario.txt'))
    config = driver_config(
        BOX_ORACLE + r'\injector.exe', BOX_ORACLE + r'\recorder.dll',
        os.path.join(game, 'iwd2.exe'), game,
        BOX_REPLAY_DIR + r'\scenario.txt', args.seed, args.dump_every,
        args.timeout, args.probe, args.rand_trace)
    with open(os.path.join(tools, 'config.json'), 'w') as f:
        json.dump(config, f, indent=1)
    driver = os.path.join(tree, 'tools', 'sandbox', 'replay-driver.ps1')
    if not os.path.isfile(driver):
        sys.exit('replay: no %s' % driver)
    shutil.copy2(driver, os.path.join(tools, 'replay-driver.ps1'))
    directplay = os.path.join(tools, 'directplay')
    os.makedirs(directplay)
    pairs, missing = staging_plan(args.syswow64, DIRECTPLAY)
    if missing:
        sys.exit('replay: the host lacks DirectPlay (%s); enable it under '
                 'Windows Features, Legacy Components' % ', '.join(missing))
    for source, name in pairs:
        shutil.copyfile(source, os.path.join(directplay, name))
    wsb = os.path.join(out, 'run.wsb')
    with open(wsb, 'w', newline='\r\n') as f:
        f.write(wsb_text(replay_folders(build, game, out), logon_command()))
    listing = run_command([TASKLIST_EXE, '/FO', 'CSV', '/NH']).stdout
    if sandbox_running(listing):
        kill_sandbox()
        if not wait_sandbox_gone():
            sys.exit('replay: a Windows Sandbox is still running')
    # The scenario's fixtures and its cheats go into the copy for the launch
    # and come out after it, whatever the launch did (a killed run
    # included) -- the staging oracle.record_original does, moved after the
    # sandbox cleanup so nothing writes the copy while an old sandbox still
    # maps it.
    prior_cheats = None
    cheats_staged = False
    prior_auto_pause = None
    prior_fixtures = []
    prior_console = None
    save_state = None
    try:
        save_state = prepare_saves(game, out, saves)
        prior_console = prepare_console_ini(game)
        if cheats:
            try:
                prior_cheats = prepare_cheats_ini(game, True)
            except ValueError as e:
                sys.exit('replay: %s: %s' % (ini_path(game), e))
            cheats_staged = True
        if auto_pause is not None:
            try:
                prior_auto_pause = prepare_auto_pause_ini(game, auto_pause)
            except ValueError as e:
                sys.exit('replay: %s: %s' % (ini_path(game), e))
        if fixtures:
            prior_fixtures = prepare_character_fixtures(game, fixtures)
        run_command([POWERSHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass',
                     '-Command',
                     launch_task_command(wsb, args.user or current_user())])
        print('recording %s in a fresh Windows Sandbox'
              % os.path.basename(script))
        done = os.path.join(results, 'done.txt')
        end = time.time() + args.timeout + BACKSTOP + BOOT_ALLOWANCE
        while not os.path.isfile(done):
            if time.time() > end:
                kill_sandbox()
                wait_sandbox_gone()
                sys.exit('replay: the sandbox wrote no done.txt within %d s'
                         % (args.timeout + BACKSTOP + BOOT_ALLOWANCE))
            time.sleep(2)
        end = time.time() + CLOSE_TIMEOUT
        while time.time() < end:
            time.sleep(1)
        kill_sandbox()
        wait_sandbox_gone()
    finally:
        if cheats_staged:
            restore_cheats_ini(game, prior_cheats)
        if prior_auto_pause is not None:
            restore_auto_pause_ini(game, prior_auto_pause)
        if prior_fixtures:
            restore_character_fixtures(game, prior_fixtures)
        restore_console_ini(game, prior_console)
        if save_state is not None:
            restore_saves(save_state)

    def read(name):
        path = os.path.join(results, name)
        if not os.path.isfile(path):
            return ''
        with open(path, 'rb') as f:
            return f.read().decode('latin-1').strip()

    code = read('exitcode.txt')
    error = read('error.txt')
    status = read(os.path.join('replay', 'status.txt'))
    dumps = sorted(name for name in os.listdir(os.path.join(results, 'replay'))
                   if os.path.isfile(os.path.join(results, 'replay', name)))
    print('injector exit code %r, error %r, %d result file(s)'
          % (code or None, error or None, len(dumps)))
    if status:
        print('status: %s' % status.replace('\n', ' '))
    print('original dumps: %s' % os.path.join(results, 'replay'))
    return 0 if code == '0' and not error else 1


def current_user():
    """The interactive user the sandbox task must run as: the SSH token's
    domain\\user, not $env:USERDOMAIN (WORKGROUP on a standalone host)."""
    out = subprocess.run(
        [POWERSHELL, '-NoProfile', '-Command',
         '[System.Security.Principal.WindowsIdentity]::GetCurrent().Name'],
        capture_output=True, text=True).stdout.strip()
    if not out:
        sys.exit('replay: cannot resolve the current user; pass --user')
    return out


# ---------------------------------------------------------------------------
# The Linux half


def load_oracle(root, home, win_home):
    """tools/oracle with the two Windows-only path assumptions pointed at
    this host: IWD2R_WIN_HOME must be set before the import (ORACLE_DIR is
    computed at import), and the copy lives under that folder. The copy is
    ours, so the Windows-drive guard is relaxed."""
    os.environ['IWD2R_HOME'] = home
    os.environ['IWD2R_WIN_HOME'] = win_home
    tools = os.path.join(root, 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import oracle
    oracle.unsafe_target = lambda game, install, *a, **k: None
    oracle.windows_reparse = lambda path: None
    return oracle


def run_compare(args):
    root = os.path.abspath(args.root)
    run_dir = os.path.abspath(args.run)
    original = os.path.join(run_dir, 'original')
    if not os.path.isdir(original):
        sys.exit('replay: %s has no original/ folder; copy the recording '
                 'there first' % run_dir)
    oracle = load_oracle(root, args.home, args.win_home)
    script = oracle.scenario_path(args.scenario)
    actions = oracle.load_actions(script)
    names = [action['name'] for action in actions
             if action['op'] == 'checkpoint']
    screens = oracle.load_screens()
    known = oracle.load_known()
    timeout = oracle.replay_timeout(args.timeout, script)
    # The header directives the original's recording honoured must hold for
    # our half too, or the two runs read different characters/cheats. Parsed
    # even when the run is skipped in favour of an existing ours/: a header
    # this half cannot stage is an error before it compares anything.
    fixtures = scenario_fixtures(script)
    cheats = scenario_cheats(script)
    auto_pause = scenario_auto_pause(script)
    saves = save_plan(script, args.load)
    exe = args.exe or os.path.join(root, 'build', 'linux-gcc', 'iwd2r')
    if not os.path.isfile(exe):
        sys.exit('replay: no Linux engine at %s' % exe)
    game = oracle.ensure_vanilla()
    oracle.prepare_replay_ini(game)
    print('scenario %s, seed %d, %d checkpoint(s), timeout %d s'
          % (os.path.basename(script), args.seed, len(names), timeout))
    ours = os.path.join(run_dir, 'ours')
    if not os.path.isdir(ours):
        prior_cheats = None
        cheats_staged = False
        prior_auto_pause = None
        prior_fixtures = []
        prior_console = None
        try:
            prior_console = prepare_console_ini(game)
            if cheats:
                try:
                    prior_cheats = prepare_cheats_ini(game, True)
                except ValueError as e:
                    sys.exit('replay: %s: %s' % (ini_path(game), e))
                cheats_staged = True
            if auto_pause is not None:
                try:
                    prior_auto_pause = prepare_auto_pause_ini(game, auto_pause)
                except ValueError as e:
                    sys.exit('replay: %s: %s' % (ini_path(game), e))
            if fixtures:
                prior_fixtures = prepare_character_fixtures(game, fixtures)
            oracle.run_ours(exe, game, script, actions, args.seed, timeout,
                            oracle.REPLAY_DUMP_EVERY, run_dir, 'ours',
                            saves=saves)
        finally:
            if cheats_staged:
                restore_cheats_ini(game, prior_cheats)
            if prior_auto_pause is not None:
                restore_auto_pause_ini(game, prior_auto_pause)
            if prior_fixtures:
                restore_character_fixtures(game, prior_fixtures)
            restore_console_ini(game, prior_console)
    counts = {}
    lines, failures, _ = oracle.compare_checkpoints(
        original, ours, names, screens, known, counts)
    for line in lines:
        print(line)
    frame_lines, frame_failures, _ = oracle.compare_frames(
        original, ours, screens, known, counts)
    frames = len([n for n in os.listdir(original) if n.startswith('frame-')])
    print('frames: %d dump(s), %d failure(s); checkpoints: %d failure(s)'
          % (frames, frame_failures, failures))
    return 0 if failures == 0 and frame_failures == 0 else 1


# ---------------------------------------------------------------------------


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__.split('\n\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    record = sub.add_parser('record',
                            help='record one scenario in Windows Sandbox '
                                 '(Windows host)')
    record.add_argument('--tree', required=True,
                        help='the repository tree the build was made in')
    record.add_argument('--build', help='the build folder (default: the '
                        "tree's windows-msvc-x86 RelWithDebInfo)")
    record.add_argument('--scenario', required=True,
                        help='scenarios/<name>.txt')
    record.add_argument('--out', required=True,
                        help='run folder; receives results/replay and '
                             'tools/ (removed first)')
    record.add_argument('--seed', type=int, default=1)
    record.add_argument('--dump-every', type=int, default=30)
    record.add_argument('--probe',
                        help='platform/replay_probe.h frames: FIRST-LAST '
                             '(probe.txt beside the dumps)')
    record.add_argument('--rand-trace',
                        help='docs/rand-trace.md: 1 or 2 '
                             '(rand.txt beside the dumps)')
    record.add_argument('--timeout', type=int, default=180)
    record.add_argument('--load', metavar='SAVE',
                        help='a save folder copied into mpsave before the run '
                             '(required by "# saves: load")')
    record.add_argument('--vanilla', default=r'C:\iwd2r-cos\oracle\game',
                        help='the verified vanilla copy to copy')
    record.add_argument('--game', default=r'C:\iwd2r-cos\replay\game',
                        help='the writable game copy a recording runs')
    record.add_argument('--install-hint',
                        help='the path the copy came from: its INI paths are '
                             'rewritten to --game')
    record.add_argument('--syswow64', default=r'C:\Windows\SysWOW64')
    record.add_argument('--user',
                        help='interactive user for the sandbox task '
                             '(default: the SSH token user)')
    record.add_argument('--no-deploy-runtime', dest='deploy_runtime',
                        action='store_false',
                        help='skip copying the x86 VC runtime beside the '
                             'build')
    record.set_defaults(func=run_record)
    compare = sub.add_parser('compare',
                             help='replay a scenario in our engine and '
                                  'compare it with a recording (Linux host)')
    compare.add_argument('--run', required=True,
                         help='run folder with original/ and for ours/')
    compare.add_argument('--scenario', required=True,
                         help='scenarios/<name>.txt or a path')
    compare.add_argument('--root', default=os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))),
        help='the repository root (default: this module\'s)')
    compare.add_argument('--home', default=os.environ.get(
        'IWD2R_HOME', os.path.expanduser('~/.local/share/iwd2r')),
        help='the data home (the oracle copy is HOME/iwd2r-oracle)')
    compare.add_argument('--win-home', default=os.environ.get(
        'IWD2R_WIN_HOME', os.path.dirname(os.environ.get(
            'IWD2R_HOME', os.path.expanduser('~/.local/share/iwd2r')))),
        help='the parent of the oracle folder (default: HOME\'s parent)')
    compare.add_argument('--exe', help='our engine (default: '
                         'build/linux-gcc/iwd2r)')
    compare.add_argument('--seed', type=int, default=1)
    compare.add_argument('--load', metavar='SAVE',
                        help='a save folder for a "# saves: load" scenario')
    compare.add_argument('--timeout', type=int, default=None,
                         help='seconds (default: the scenario header)')
    compare.set_defaults(func=run_compare)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())

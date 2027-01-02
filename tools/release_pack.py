#!/usr/bin/env python3
"""Packs a build for players and signs the list of its files.

The launcher uses only releases whose list (iwd2r-release.txt) is signed with
the key it has the public half of; launcher/core/release.h describes the list.

    release_pack.py pack --system linux-x64 --build build/linux-gcc-iwd2ee --out OUT
    release_pack.py image --build build/macos-clang-iwd2ee --out OUT
    release_pack.py sign --key KEYFILE --notes NOTES --out OUT
    release_pack.py check --public HEX --out OUT
    release_pack.py public --key KEYFILE

pack makes OUT/iwd2r-<version>-<system>.zip, once per system; the version is
the one in CMakeLists.txt. image, only on a Mac, makes what a player there
downloads, OUT/iwd2r-<version>-macos.dmg with the same files as an app. The
launcher in it updates itself from the archive, as everywhere. sign writes the list for every archive in OUT and
refuses a launcher that was built without this key's public half. NOTES is a
text file, one line for each thing that changed. Everything in OUT then goes
to a release with the tag v<version>.

The key is an Ed25519 key in a PEM file outside of the repository:

    openssl genpkey -algorithm ed25519 -out KEYFILE

It needs OpenSSL 3 for the key. Nothing here talks to a network.
"""

import argparse
import hashlib
import json
import os
import plistlib
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = "iwd2r-release.txt"
FIRST = b"iwd2r-signature-1 "
SYSTEMS = {"windows-x64": b"MZ", "windows-x86": b"MZ", "linux-x64": b"\x7fELF", "macos": b"\xcf\xfa\xed\xfe"}
# What precedes the 32 bytes of the key in its DER form (RFC 8410).
DER = bytes.fromhex("302a300506032b6570032100")
# The oldest launcher that can install a release of this kind. Raise it when
# the list or the way of installing changes.
OLDEST_LAUNCHER = "0.0.21"
# core/unzip.cpp reads no larger file.
# Unpacks GOG's Windows installer, and its licence.
TOOL = ("innoextract", "innoextract-LICENSE.txt")
LARGEST = 256 * 1024 * 1024


def fail(text):
    sys.exit("release_pack: " + text)


def read(path):
    with open(path, "rb") as file:
        return file.read()


def found(pattern, *path):
    match = re.search(pattern, read(os.path.join(ROOT, *path)).decode("utf-8"), re.M)
    if not match:
        fail("can't find %s in %s" % (pattern, "/".join(path)))
    return match.group(1)


def version():
    return found(r"^project\(iwd2r VERSION (\d+\.\d+\.\d+)", "CMakeLists.txt")


def save_format():
    return int(found(r"kSaveFormat = (\d+);", "launcher", "core", "save_format.h"))


def programs(system):
    end = ".exe" if system.startswith("windows") else ""
    return "iwd2r" + end, "Icewind Dale II Resurrected" + end


def program(path, system):
    """The program's bytes, on Linux and macOS without what only a debugger reads."""
    if system.startswith("windows"):
        return read(path)
    with tempfile.TemporaryDirectory() as folder:
        smaller = os.path.join(folder, "program")
        try:
            subprocess.run(["strip", "-S" if system == "macos" else "--strip-debug", "-o", smaller, path], check=True)
        except (FileNotFoundError, subprocess.CalledProcessError) as error:
            fail("strip: %s" % error)
        return read(smaller)


def placed(files, system):
    """Only the launcher at the top, the rest in a folder (core/version.h, kProgramFolder)."""
    return {name if name == programs(system)[1] else "program/" + name: data for name, data in files.items()}


def contents(system, build):
    """{name in the archive: bytes}"""
    files = {}
    for name in programs(system):
        path = os.path.join(build, name)
        if not os.path.isfile(path):
            fail("%s is missing. Build with -DIWD2R_LAUNCHER=ON." % path)
        if not read(path).startswith(SYSTEMS[system]):
            fail("%s isn't a program for %s" % (path, system))
        files[name] = program(path, system)
        if ("iwd2r %s " % version()).encode() not in files[name]:
            fail("%s isn't version %s. Configure and build again." % (path, version()))
    if system == "macos":
        for name in TOOL:
            if not os.path.isfile(os.path.join(build, name)):
                fail("%s is missing. Run tools/innoextract.sh %s." % (os.path.join(build, name), build))
        files[TOOL[0]] = read(os.path.join(build, TOOL[0]))
        files["licences/" + TOOL[1]] = read(os.path.join(build, TOOL[1]))
    lua = os.path.join(build, "iwd2ee")
    if not os.path.isdir(lua):
        fail("%s is missing. Build with one of the *-iwd2ee presets." % lua)
    for folder, _, names in os.walk(lua):
        for name in names:
            path = os.path.join(folder, name)
            files["iwd2ee/" + os.path.relpath(path, lua).replace(os.sep, "/")] = read(path)
    menu = os.path.join(ROOT, "art", "menu")
    for name in sorted(os.listdir(menu)):
        files["menu/" + name] = read(os.path.join(menu, name))
    files["LICENSE.md"] = read(os.path.join(ROOT, "LICENSE.md"))
    files["THIRD_PARTY.md"] = read(os.path.join(ROOT, "docs", "THIRD_PARTY.md"))
    third = os.path.join(ROOT, "third_party")
    for folder in sorted(os.listdir(third)):
        for name in sorted(os.listdir(os.path.join(third, folder))) if os.path.isdir(os.path.join(third, folder)) else []:
            if re.match(r"(LICEN[CS]E|COPYING|COPYRIGHT|OFL)", name, re.I) and os.path.isfile(os.path.join(third, folder, name)):
                files["licences/%s-%s" % (folder, name)] = read(os.path.join(third, folder, name))
    return placed(files, system)


def pack(args):
    files = contents(args.system, args.build)
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, "iwd2r-%s-%s.zip" % (version(), args.system))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(files):
            if len(files[name]) > LARGEST:
                fail("%s is too large" % name)
            # The same files always make the same archive.
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.rpartition("/")[2] in programs(args.system) else 0o100644) << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, files[name])
    print("%s: %d files, %.1f MB" % (path, len(files), os.path.getsize(path) / 1e6))


def run(*args):
    try:
        done = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except FileNotFoundError:
        fail("the %s program is needed; an image can only be made on a Mac" % args[0])
    if done.returncode != 0:
        fail("%s: %s" % (args[0], done.stdout.decode("utf-8", "replace").strip()))


def image(args):
    """An app in a disk image. Signed without an identity ("-") it starts only
    after the player allowed it in System Settings."""
    launcher = programs("macos")[1]
    path = os.path.abspath(os.path.join(args.out, "iwd2r-%s-macos.dmg" % version()))
    os.makedirs(args.out, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        top = os.path.join(folder, "image")
        app = os.path.join(top, launcher + ".app")
        inside = os.path.join(app, "Contents")
        for name, data in contents("macos", args.build).items():
            # Only programs may lie beside the launcher (core/launcher.cpp, BundledProgram).
            target = os.path.join(inside, "MacOS" if name == launcher else "Resources", name)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as file:
                file.write(data)
            os.chmod(target, 0o755 if os.path.basename(name) in programs("macos") + TOOL[:1] else 0o644)
        with open(os.path.join(inside, "Info.plist"), "wb") as file:
            plistlib.dump({"CFBundleExecutable": launcher, "CFBundleIdentifier": "com.github.thierbig.iwd2r", "CFBundleName": launcher,
                           "CFBundlePackageType": "APPL", "CFBundleShortVersionString": version(), "CFBundleVersion": version(),
                           "CFBundleIconFile": "icon", "LSMinimumSystemVersion": args.oldest, "LSApplicationCategoryType": "public.app-category.role-playing-games",
                           "NSHighResolutionCapable": True}, file)
        icons = os.path.join(folder, "icon.iconset")
        os.makedirs(icons)
        for size in (16, 32, 128, 256, 512):
            for scale in (1, 2):
                name = "icon_%dx%d%s.png" % (size, size, "@2x" if scale == 2 else "")
                run("sips", "-z", str(size * scale), str(size * scale), os.path.join(ROOT, "launcher", "app", "art", "icon.png"), "--out", os.path.join(icons, name))
        run("iconutil", "-c", "icns", icons, "-o", os.path.join(inside, "Resources", "icon.icns"))
        for target in [os.path.join(inside, "Resources", "program", name) for name in ("iwd2r", TOOL[0])] + [app]:
            run("codesign", "--force", "--sign", "-", target)
        run("codesign", "--verify", "--deep", "--strict", app)
        os.symlink("/Applications", os.path.join(top, "Applications"))
        run("hdiutil", "create", "-quiet", "-ov", "-volname", launcher, "-srcfolder", top, "-format", "UDZO", path)
    print("%s: %.1f MB" % (path, os.path.getsize(path) / 1e6))


def openssl(*args):
    try:
        done = subprocess.run(["openssl", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError:
        fail("the openssl program is needed")
    if done.returncode != 0:
        fail("openssl %s: %s" % (args[0], done.stderr.decode("utf-8", "replace").strip()))
    return done.stdout


def public_half(key):
    if os.path.realpath(key).startswith(os.path.realpath(ROOT) + os.sep):
        fail("the key lies in the repository. Keep it somewhere else.")
    der = openssl("pkey", "-in", key, "-pubout", "-outform", "DER")
    if len(der) != len(DER) + 32 or not der.startswith(DER):
        fail("%s isn't an Ed25519 key" % key)
    return der[len(DER):].hex()


def entry(name, data):
    return {"name": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def sign(args):
    public = public_half(args.key)
    notes = [line.strip().lstrip("-* ") for line in read(args.notes).decode("utf-8").splitlines() if line.strip()]
    if not notes:
        fail("%s says nothing about what changed" % args.notes)
    systems = {}
    for system in SYSTEMS:
        name = "iwd2r-%s-%s.zip" % (version(), system)
        path = os.path.join(args.out, name)
        if not os.path.isfile(path):
            continue
        with zipfile.ZipFile(path) as archive:
            files = {item.filename: archive.read(item) for item in archive.infolist()}
        for wanted in placed(dict.fromkeys(programs(system)), system):
            if wanted not in files:
                fail("%s has no %s" % (path, wanted))
        if public.encode() not in files[programs(system)[1]]:
            fail("the launcher in %s doesn't know this key. Build it with IWD2R_RELEASE_KEY=%s (launcher/CMakeLists.txt)." % (path, public))
        systems[system] = {"archive": entry(name, read(path)), "files": [entry(file, files[file]) for file in sorted(files)]}
    if not systems:
        fail("no archive of version %s in %s" % (version(), args.out))
    text = json.dumps({"what": "iwd2r release", "format": 1, "version": version(), "launcher": OLDEST_LAUNCHER,
                       "save_format": save_format(), "notes": notes, "systems": systems}, indent=1, ensure_ascii=False).encode("utf-8") + b"\n"
    with tempfile.TemporaryDirectory() as folder:
        plain = os.path.join(folder, "list")
        with open(plain, "wb") as file:
            file.write(text)
        signature = openssl("pkeyutl", "-sign", "-rawin", "-inkey", args.key, "-in", plain)
    with open(os.path.join(args.out, LIST), "wb") as file:
        file.write(FIRST + signature.hex().encode() + b"\n" + text)
    verify(args.out, public)


def verify(out, public):
    """The same checks as the launcher's, on what lies in out."""
    signed = read(os.path.join(out, LIST))
    line, _, text = signed.partition(b"\n")
    if not line.startswith(FIRST) or not re.fullmatch(r"[0-9a-f]{64}", public):
        fail("no signature, or the public key isn't 64 hexadecimal digits")
    with tempfile.TemporaryDirectory() as folder:
        paths = [os.path.join(folder, name) for name in ("list", "signature", "key")]
        for path, data in zip(paths, (text, bytes.fromhex(line[len(FIRST):].decode()), DER + bytes.fromhex(public))):
            with open(path, "wb") as file:
                file.write(data)
        openssl("pkeyutl", "-verify", "-rawin", "-pubin", "-keyform", "DER", "-inkey", paths[2], "-sigfile", paths[1], "-in", paths[0])
    release = json.loads(text)
    for system, item in release["systems"].items():
        path = os.path.join(out, item["archive"]["name"])
        if entry(item["archive"]["name"], read(path)) != item["archive"]:
            fail("%s isn't the signed one" % path)
        with zipfile.ZipFile(path) as archive:
            if [entry(name, archive.read(name)) for name in sorted(archive.namelist())] != item["files"]:
                fail("%s holds other files than its list" % path)
        print("%s: %s, %d files, signed" % (system, item["archive"]["name"], len(item["files"])))
    print("version %s, save format %d, public key %s" % (release["version"], release["save_format"], public))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = parser.add_subparsers(dest="step", required=True)
    step = steps.add_parser("pack", help="make the archive of one system")
    step.add_argument("--system", required=True, choices=sorted(SYSTEMS))
    step.add_argument("--build", required=True, help="the folder with the built programs")
    step.add_argument("--out", required=True)
    step = steps.add_parser("image", help="make the disk image for a Mac")
    step.add_argument("--build", required=True, help="the folder with the built programs")
    step.add_argument("--oldest", default="14.0", help="the macOS it was built for (CMAKE_OSX_DEPLOYMENT_TARGET)")
    step.add_argument("--out", required=True)
    step = steps.add_parser("sign", help="write and sign the list")
    step.add_argument("--key", required=True, help="the private key's file, outside of the repository")
    step.add_argument("--notes", required=True, help="what changed, a line each")
    step.add_argument("--out", required=True)
    step = steps.add_parser("check", help="verify the list and the archives")
    step.add_argument("--public", required=True, help="the public key, 64 hexadecimal digits")
    step.add_argument("--out", required=True)
    step = steps.add_parser("public", help="print the public half of a key")
    step.add_argument("--key", required=True)
    args = parser.parse_args()
    if args.step == "pack":
        pack(args)
    elif args.step == "image":
        image(args)
    elif args.step == "sign":
        sign(args)
    elif args.step == "check":
        verify(args.out, args.public)
    else:
        print(public_half(args.key))


if __name__ == "__main__":
    main()

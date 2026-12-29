#!/usr/bin/env python3
"""Prepare/build one local Morphe bundle without touching an installed APK."""
from __future__ import annotations
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HUSH_URL = "https://github.com/SysAdminDoc/HushGram.git"
HUSH_TAG = "v0.0.27"
HUSH_COMMIT = "31d16c33a31f54e999b29beacd5a2aa730851177"
VERSION = "0.1.0"
APPLE = "com.apple.android.music"
INSTAGRAM = "com.instagram.android"
APPLE_PATCH = "Samsung Modes and Routines support"
MPE = "extensions/applemusic.mpe"
EXPECTED_APP_VERSIONS = {APPLE: "7.1.0", INSTAGRAM: "460.0.0.45.74"}

def run(argv, cwd=None, env=None):
    print("+", " ".join(map(str, argv)), flush=True)
    subprocess.run(list(map(str, argv)), cwd=cwd, env=env, check=True)

def replace_once(path: Path, before: str, after: str):
    s = path.read_text(encoding="utf-8")
    if s.count(before) != 1:
        raise RuntimeError(f"Upstream layout changed: {path}, expected exactly 1 matching fragment.")
    path.write_text(s.replace(before, after, 1), encoding="utf-8")

def upstream_catalog(root: Path):
    data = json.loads((root / "patches-list.json").read_text())
    if data["version"] != HUSH_TAG or set(data["appNames"]) != {INSTAGRAM}:
        raise RuntimeError("Unexpected HushGram release or app scope.")
    if len(data["patches"]) != 217 or not all(
        p["compatiblePackages"] == {INSTAGRAM: [EXPECTED_APP_VERSIONS[INSTAGRAM]]}
        for p in data["patches"]
    ):
        raise RuntimeError("Unexpected HushGram patch count or compatibility scope.")
    return {p["name"] for p in data["patches"]}

def prepare(root: Path, source_url: str):
    expected = upstream_catalog(root)
    # Copy only the isolated receiver and its named patch, not the rest of Nich87.
    for path in sorted((ROOT/"overlay").rglob("*")):
        if path.is_file():
            target = root / path.relative_to(ROOT/"overlay")
            if target.exists():
                raise RuntimeError(f"Overlay collision: {target}")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    gradle = root/"patches/build.gradle.kts"
    replace_once(gradle, 'name = "HushGram"', 'name = "Simon Patches"')
    old_description = 'description = "HushGram patches for the Instagram app, built for Morphe. Hides ads, cleans tracking keys off the links you share, keeps usage events on your phone, and keeps a patched build from locking you out."'
    replace_once(gradle, old_description, 'description = "Independent local bundle: HushGram for Instagram and Nich87 Samsung Routines support for Apple Music."')
    if source_url:
        # A published source URL is supplied only when there really is a source repository.
        if not re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", source_url):
            raise ValueError("--source-url must be a GitHub repository HTTPS URL")
        replace_once(gradle, 'source = "https://github.com/SysAdminDoc/HushGram"', f'source = "{source_url}"')
        replace_once(gradle, 'website = "https://github.com/SysAdminDoc/HushGram"', f'website = "{source_url}"')
        replace_once(gradle, 'contact = "https://github.com/SysAdminDoc/HushGram/issues"', f'contact = "{source_url}/issues"')
    replace_once(gradle, 'author = "SysAdminDoc"', 'author = "Simon Patches (upstream: SysAdminDoc, Nich87 and contributors)"')
    replace_once(root/"gradle.properties", "version = 0.0.27", "version = "+VERSION)
    # Morphe 2.9.1 was republished to Maven Central under a new group.
    # The jar is byte-for-byte identical to the pinned HushGram artifact.
    replace_once(root/"gradle/libs.versions.toml",
        'module = "app.morphe:morphe-patcher"',
        'module = "io.github.morpheapp:morphe-patcher"')
    # v0.0.27 omitted two metadata hashes used by a fresh Gradle cache.
    # Checked against Maven Central's published .sha256 and downloaded bytes.
    # Preserve strict Gradle dependency verification (no broad trust exceptions).
    verification = root/"gradle/verification-metadata.xml"
    # HushGram's release was built on Windows. Pin matching Linux and macOS
    # AAPT2 artifacts for the CI and local Mac builds. All four SHA-256 hashes
    # match Google's published checksums and independently downloaded bytes.
    aapt2_hashes = {
        "9.1.0-14792394": {
            "linux": "e7ae17af6e4093c771243e82d66462353de87befaac206bfb43e557ac1c34440",
            "osx": "b58cb80ac24aa343d02316fa50a662e2710b2f9ea14fc7da6d08d9cd801cafa3",
        },
        "9.5.3-16666295": {
            "linux": "fa1014cb1431622d292ef55ba870e75882ea19987bec541698b912f446a2d08f",
            "osx": "a43df4c45549e8a877a8d61b130ee255669eec8a36064f2fc8cd58206457f2a3",
        },
    }
    for aapt2_version, platforms in aapt2_hashes.items():
        anchor = f'<component group="com.android.tools.build" name="aapt2" version="{aapt2_version}">'
        additions = "".join(
            f'\n         <artifact name="aapt2-{aapt2_version}-{platform}.jar">\n'
            f'            <sha256 value="{sha256}" origin="Google Maven published SHA-256 verified 2026-12-29"/>\n'
            '         </artifact>'
            for platform, sha256 in platforms.items()
        )
        replace_once(verification, anchor, anchor + additions)
    replace_once(
        verification,
        '<component group="org.bouncycastle" name="bc-jdk18on-bom" version="1.80.2">',
        '<component group="org.bouncycastle" name="bc-jdk18on-bom" version="1.80.2">\n'
        '         <artifact name="bc-jdk18on-bom-1.80.2.module">\n'
        '            <sha256 value="dd652f7a3141dd8ad81406ae5efc9ebeb47c99c0ab136931d1cd087bccd80474" origin="Maven Central published SHA-256, verified 2026-12-29"/>\n'
        '         </artifact>',
    )
    replace_once(
        verification,
        '   </components>',
        '      <component group="com.google.guava" name="guava-parent" version="33.8.0-jre">\n'
        '         <artifact name="guava-parent-33.8.0-jre.pom">\n'
        '            <sha256 value="31b614120ff2858dd84fded11a96b8c00cb75abc8bfcdd14b6551050e27bcdc1" origin="Maven Central published SHA-256, verified 2026-12-29"/>\n'
        '         </artifact>\n'
        '      </component>\n'
        '      <component group="io.github.morpheapp" name="morphe-patcher" version="2.9.1">\n'
        '         <artifact name="morphe-patcher-2.9.1.jar">\n'
        '            <sha256 value="63e2584b4c5cf69e46f67493b49c65b6396e6cf0d30e21753294f379a18f5130" origin="Identical to HushGram v0.0.27 jar, Maven Central verified 2026-12-29"/>\n'
        '         </artifact>\n'
        '         <artifact name="morphe-patcher-2.9.1.module">\n'
        '            <sha256 value="bb85fcf8d8dbe78ce6ed094e1e0dab84669408fe28781519e3ef5f798c45c84d" origin="Maven Central, published SHA-1 checked, SHA-256 pinned 2026-12-29"/>\n'
        '         </artifact>\n'
        '         <artifact name="morphe-patcher-2.9.1.pom">\n'
        '            <sha256 value="eed02bded52167ac84d05b66c3663230e24a81306fce25327aea284e148249ca" origin="Maven Central, published SHA-1 checked, SHA-256 pinned 2026-12-29"/>\n'
        '         </artifact>\n'
        '      </component>\n'
        '   </components>',
    )
    keep = root/"extensions/proguard-rules.pro"
    with keep.open("a", encoding="utf-8") as f:
        f.write("\n# Simon Patches: manifest-instantiated receiver and callbacks.\n-keep class app.voidhack.extension.applemusic.routines.** { *; }\n")
    verifier = root/"patches/src/main/kotlin/app/morphe/util/BundleVerifier.kt"
    replace_once(verifier, '"classes.dex", "extensions/instagram.mpe", "extensions/shared.mpe"', '"classes.dex", "extensions/instagram.mpe", "extensions/shared.mpe", "extensions/applemusic.mpe"')
    with (root/"NOTICE").open("a", encoding="utf-8") as f:
        f.write("\nSimon Patches local derivative\n------------------------------\nApple Music Samsung Modes and Routines patch and MediaButtonReceiver from Nich87/nich87-patches v1.14.0, GPL-3.0.\nhttps://github.com/Nich87/nich87-patches/tree/v1.14.0\nOriginal attribution and license notices above are retained. This bundle is not an official HushGram, Nich87, Apple, Meta or Morphe release.\n")
    shutil.copy2(ROOT/"licenses/Nich87-LICENSE", root/"LICENSE-Nich87.txt")
    return expected

def verify_catalog(path: Path, expected_ig_names: set[str]):
    data = json.loads(path.read_text())
    if data["version"] != "v"+VERSION or set(data["appNames"]) != {APPLE, INSTAGRAM}:
        raise RuntimeError("Incorrect bundle version or app catalog.")
    rows = data["patches"]
    if len(rows) != 218 or len({p["name"] for p in rows}) != 218:
        raise RuntimeError("Unexpected number of patches (expected 217 Instagram + 1 Apple Music).")
    apple_rows, ig_names = [], set()
    for p in rows:
        comp = p["compatiblePackages"]
        if comp == {APPLE: ["7.1.0"]}:
            apple_rows.append(p)
        elif comp == {INSTAGRAM: ["460.0.0.45.74"]}:
            ig_names.add(p["name"])
        else:
            raise RuntimeError(f"Unexpected compatibility scope: {p['name']}: {comp}")
    if len(apple_rows) != 1 or apple_rows[0]["name"] != APPLE_PATCH or apple_rows[0]["use"] is not True:
        raise RuntimeError("Apple Music must expose exactly the enabled Routines patch.")
    if ig_names != expected_ig_names:
        raise RuntimeError("Instagram patch catalog differs from pinned HushGram release.")
    for name in ("Hide ads", "Download any story"):
        if name not in ig_names:
            raise RuntimeError(f"Missing required Instagram feature: {name}")
    targets = apple_rows[0]["compatibility"][0]["targets"]
    if len(targets)!=1 or targets[0]["version"]!="7.1.0" or targets[0].get("experimental"):
        raise RuntimeError("Unexpected Apple Music target or beta.")
    version_codes = targets[0].get("versionCodes") or {}
    if 1635 not in version_codes.values():
        raise RuntimeError(f"Apple Music versionCode not 1635: {version_codes}")
    print("Catalog verified: 217 Instagram patches, 1 Apple Music patch, no other apps.")

def verify_bundle(path: Path):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        for n in ("classes.dex", "extensions/instagram.mpe", "extensions/shared.mpe", MPE):
            if n not in names or not z.read(n).startswith(b"dex\n"):
                raise RuntimeError(f"Missing/invalid DEX payload: {n}")
        if "META-INF/morphe/patch-classes" not in names:
            raise RuntimeError("Missing Android patch class index.")
        payload = z.read(MPE)
        if b"Lapp/voidhack/extension/applemusic/routines/MediaButtonReceiver;" not in payload:
            raise RuntimeError("Receiver not in Apple Music extension DEX.")
        if b"Lapp/hushgram/" in payload:
            raise RuntimeError("Unexpected Instagram code in Apple Music extension.")
        if z.testzip():
            raise RuntimeError("Bundle CRC verification failed.")
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepare-only", action="store_true", help="Get and prepare pinned source, do not compile.")
    p.add_argument("--source-url", default="", help="Your existing GitHub source URL, for bundle metadata.")
    p.add_argument("--output", default=str(ROOT / "dist"), help="Destination for verified build results; must be new.")
    a = p.parse_args()
    output = Path(a.output).expanduser().resolve()
    if output.exists():
        p.error(f"Output already exists, choose another directory: {output}")
    work = Path(tempfile.mkdtemp(prefix="simon-patches-", dir=ROOT))
    src = work/"source"
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1")
    # Build locally unsigned; Morphe Manager uses its own APK signing key. Do not
    # inherit or attempt to use an upstream release-signing key.
    env.pop("MORPHE_SIGNING_KEY", None)
    run(["git","clone","--depth","1","--branch",HUSH_TAG,HUSH_URL,src],env=env)
    actual = subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"], text=True).strip()
    if actual != HUSH_COMMIT:
        raise RuntimeError(f"Wrong upstream commit: {actual}; expected {HUSH_COMMIT}")
    names = prepare(src,a.source_url)
    print("Prepared source:",src,flush=True)
    if a.prepare_only:
        return
    # The upstream input audit enumerates tracked names and hashes working bytes.
    # Stage the prepared source in the disposable clone, including the new Apple
    # Music module and license, before Gradle can snapshot canonical inputs.
    # This does not modify the outer repository or disable any audit checks.
    run(["git", "add", "--all"], cwd=src, env=env)
    gradlew = ["bash","./gradlew","--no-daemon"]
    run(gradlew+ [":patches:generatePatchesList"],cwd=src,env=env)
    catalog = src/"patches-list.json"
    verify_catalog(catalog,names)
    run(gradlew+ [":patches:buildAndroid"],cwd=src,env=env)
    built = src/f"patches/build/release/patches-{VERSION}.mpp"
    digest = verify_bundle(built)
    upstream_digest = (built.parent/"bundle.sha256").read_text().strip()
    if digest != upstream_digest:
        raise RuntimeError("Bundle changed after upstream verifier.")
    output.mkdir(parents=True)
    dest = output/f"simon-patches-{VERSION}.mpp"
    shutil.copy2(built,dest)
    shutil.copy2(catalog,output/"patches-list.json")
    (output/"SHA256SUMS.txt").write_text(f"{digest}  {dest.name}\n")
    for f in ("LICENSE","NOTICE","LICENSE-Nich87.txt"):
        shutil.copy2(src/f,output/f)
    print("SUCCESS:",dest,flush=True)
    print("Complete corresponding source remains at:",src,flush=True)

if __name__ == "__main__":
    main()

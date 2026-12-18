#!/usr/bin/env python3
"""Export the verified model caches as a relocatable tar, with no credentials."""

import argparse
import io
import json
import os
from pathlib import Path
import stat
import sys
import tarfile

POLICY = "models--CMU-AIRe--Optimist"
POLICY_REV = "6670ff0ff292b6f6ed653d32a97a7099605aa971"
LTX = "models--Lightricks--LTX-2.5-Diffusers"
LTX_REV = "a97165959b05f5eb52a9f40f19c55957e334abe9"
INKLING = "models--thinkingmachines--Inkling-2-Mini"
INKLING_REV = "7a67ae2314b44ef05c87fd1d4d311c58aaeb18f6"

REQUIRED = (
    f"hf/hub/{POLICY}/snapshots/{POLICY_REV}/manifest.json",
    f"hf/hub/{LTX}/snapshots/{LTX_REV}/vae/diffusion_pytorch_model.safetensors",
    f"assets/ltx-{LTX_REV}/converted.json",
    f"assets/inkling/{INKLING}/snapshots/{INKLING_REV}/config.json",
)
MARKER = "bundle.json"
REVISION_RECORD = {"optimist": POLICY_REV, "ltx": LTX_REV, "inkling": INKLING_REV}


def source_trees(hub, assets):
    trees = {
        hub / POLICY: Path(f"hf/hub/{POLICY}"),
        hub / LTX: Path(f"hf/hub/{LTX}"),
        assets / f"ltx-{LTX_REV}": Path(f"assets/ltx-{LTX_REV}"),
        assets / "inkling" / INKLING: Path(f"assets/inkling/{INKLING}"),
    }
    for source, target in ((hub / "blobs", "hf/hub/blobs"),
                           (assets / "inkling/blobs", "assets/inkling/blobs")):
        if source.is_dir():
            trees[source] = Path(target)
    return trees


def inventory(trees):
    entries = {}
    for source, destination in trees.items():
        if not source.is_dir() or source.is_symlink():
            raise ValueError(f"Missing cache directory: {source}")
        entries[destination] = source
        for current, folders, files in os.walk(source):
            folders[:] = sorted(name for name in folders if name != ".locks")
            for name in sorted([*folders, *files]):
                if name.endswith((".lock", ".incomplete")):
                    continue
                entry = Path(current) / name
                entries[destination / entry.relative_to(source)] = entry
    return entries


def links_for(entries):
    exported = {source: destination for destination, source in entries.items()}
    links = {}
    for name, source in entries.items():
        if source.is_symlink():
            target = Path(os.path.abspath(source.parent / os.readlink(source)))
            target = target.parent.resolve() / target.name
            if target not in exported or not source.exists():
                raise ValueError(f"Link points outside the exported cache or is broken: {source}")
            links[name] = os.path.relpath(exported[target], name.parent)
    return links


def describe(entries, links):
    for relative in map(Path, REQUIRED):
        if relative not in entries or not entries[relative].is_file():
            raise ValueError(f"Missing model file: {relative}")
    size = sum(info.st_size for path in entries.values()
               if stat.S_ISREG((info := path.lstat()).st_mode))
    return {"format": 1, "revisions": REVISION_RECORD, "payload_bytes": size,
            "entries": len(entries), "relocatable_links": len(links)}


def seal(root):
    root = root.resolve()
    entries = inventory(source_trees(root / "hf/hub", root / "assets"))
    links = links_for(entries)
    report = describe(entries, links)
    for name, target in links.items():
        source = entries[name]
        if os.readlink(source) != target:
            source.unlink()
            source.symlink_to(target)
    pending = root / "bundle.json.incomplete"
    pending.write_text(json.dumps(report))
    pending.replace(root / MARKER)
    check(root)


def pack(trees, write_archive):
    entries = inventory(trees)
    links = links_for(entries)
    report = describe(entries, links)
    if not write_archive:
        print(json.dumps(report, indent=2))
        return
    with tarfile.open(mode="w|", fileobj=sys.stdout.buffer) as archive:
        for name, source in entries.items():
            item = archive.gettarinfo(str(source), arcname=str(name))
            if item.issym():
                item.linkname = links[name]
            if item.isreg():
                with source.open("rb") as stream:
                    archive.addfile(item, stream)
            else:
                archive.addfile(item)
        record = json.dumps(report).encode()
        info = tarfile.TarInfo(MARKER)
        info.size = len(record)
        archive.addfile(info, io.BytesIO(record))


def check(root):
    root = root.resolve()
    report = json.loads((root / MARKER).read_text())
    if report.get("format") != 1 or report.get("revisions") != REVISION_RECORD:
        raise ValueError("The cache bundle belongs to a different model release")
    for item in REQUIRED:
        if not (root / item).is_file():
            raise ValueError(f"Broken or missing file in restored bundle: {item}")
    for link in root.rglob("*"):
        if link.is_symlink() and (Path(os.readlink(link)).is_absolute()
                                  or not link.resolve(strict=True).is_relative_to(root)):
            raise ValueError(f"Link leaves the restored bundle: {link}")
    print(f"Restored model cache is ready at {root}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choices = parser.add_subparsers(dest="command", required=True)
    for command in ("plan", "archive"):
        action = choices.add_parser(command)
        action.add_argument("--hub", type=Path, default=Path("/workspace/.hf_home/hub"))
        action.add_argument("--assets", type=Path, default=Path("/root/.cache/optimist"))
    for command in ("check", "seal"):
        restore = choices.add_parser(command)
        restore.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "check":
            check(args.root)
        elif args.command == "seal":
            seal(args.root)
        else:
            pack(source_trees(args.hub.resolve(), args.assets.resolve()), args.command == "archive")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

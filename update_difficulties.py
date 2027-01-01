#!/usr/bin/env python3
"""Maintain difficulties.txt. Run before committing."""
import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "difficulties.txt"
WORK_NUMBER = re.compile(r"\d+")


def read_levels():
    levels, failed = {}, False
    for score in sorted(ROOT.rglob("*.musicxml")):
        path = score.relative_to(ROOT).as_posix()
        try:
            work_number = (ET.parse(score).findtext("work/work-number") or "").strip()
        except ET.ParseError as error:
            print(f"ERROR   {path}: {error}", file=sys.stderr)
            failed = True
            continue
        if not work_number:
            continue
        if not WORK_NUMBER.fullmatch(work_number) or int(work_number) > 5:
            print(f"WARNING {path}: ignored work number '{work_number}', the level must be 0-5")
            continue
        levels[path] = int(work_number)
    return levels, failed


def set_work_number(xml, level):
    """Edit the text directly, because ElementTree would drop the DOCTYPE and comments."""
    element = f"<work-number>{level}</work-number>"
    xml, found = re.subn(r"<work-number\s*(?:/>|>[^<]*</work-number>)", element, xml, count=1)
    if found:
        return xml
    xml, found = re.subn(r"<work>(\s*)", lambda m: f"<work>{m[1]}{element}{m[1]}", xml, count=1)
    if found:
        return xml
    # <work> has to precede these elements.
    following = re.search(r"<(?:movement-number|movement-title|identification|defaults|credit|part-list)\b", xml)
    if not following:
        return xml
    start = following.start()
    indent = xml[:start][len(xml[:start].rstrip(" \t")):]
    newline = "\r\n" if "\r\n" in xml else "\n"
    separator = newline + indent if xml[:start - len(indent)].endswith("\n") else ""
    child = separator + "  " if separator else ""
    return f"{xml[:start]}<work>{child}{element}{separator}</work>{separator}{xml[start:]}"


def update_scores():
    """Copy the levels in difficulties.txt into the listed scores."""
    changes, failed = 0, False
    text = MANIFEST.read_text(encoding="utf-8") if MANIFEST.exists() else ""
    for line in text.splitlines():
        path, separator, level = line.rpartition("=")
        path, level = path.strip(), level.strip()
        if not separator or line.lstrip().startswith("#"):
            continue
        score = ROOT / path
        if not score.is_file():
            print(f"WARNING {path}: file does not exist")
        elif score.suffix != ".musicxml":
            print(f"WARNING {path}: skipped, only .musicxml files can be updated")
        elif not WORK_NUMBER.fullmatch(level) or int(level) > 5:
            print(f"WARNING {path}: ignored level '{level}', it must be 0-5")
        else:
            try:
                data = score.read_bytes()
                old = (ET.fromstring(data).findtext("work/work-number") or "").strip()
                if old == level:
                    continue
                updated = set_work_number(data.decode("utf-8"), level).encode("utf-8")
                if ET.fromstring(updated).findtext("work/work-number") != level:
                    raise ValueError("could not add the work number")
            except (ET.ParseError, ValueError) as error:
                print(f"ERROR   {path}: {error}", file=sys.stderr)
                failed = True
                continue
            score.write_bytes(updated)
            print(f"UPDATED {path}: {old or '(none)'} -> {level}")
            changes += 1
    print(f"{changes} score(s) changed")
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    direction = parser.add_mutually_exclusive_group()
    direction.add_argument("-u", "--update", action="store_true",
                           help="add or update levels from each score's work number")
    direction.add_argument("-ub", "--update-backwards", action="store_true",
                           help="set each score's work number from difficulties.txt")
    parser.add_argument("-d", "--delete", action="store_true",
                        help="remove entries whose score file does not exist")
    args = parser.parse_args()
    if not (args.update or args.update_backwards or args.delete):
        parser.print_help()
        return 0

    scores_failed = update_scores() if args.update_backwards else False
    if args.update_backwards and not args.delete:
        return 1 if scores_failed else 0

    levels, failed = read_levels() if args.update else ({}, False)
    failed = failed or scores_failed
    text = MANIFEST.read_text(encoding="utf-8") if MANIFEST.exists() else ""
    lines = []
    listed = set()
    changes = 0
    for line in text.splitlines():
        path, separator, old = line.rpartition("=")
        path = path.strip()
        if separator and not line.lstrip().startswith("#"):
            listed.add(path)
            missing = not (ROOT / path).is_file()
            if missing and args.delete:
                print(f"REMOVED {path}")
                changes += 1
                continue
            if path in levels and old.strip() != str(levels[path]):
                print(f"UPDATED {path}: {old.strip()} -> {levels[path]}")
                line = f"{path}={levels[path]}"
                changes += 1
            if missing:
                # The app's sync fails on entries without a file.
                print(f"WARNING {path}: file does not exist, use -d to remove the entry")
        lines.append(line)
    for path, level in levels.items():
        if path not in listed:
            print(f"ADDED   {path}: {level}")
            lines.append(f"{path}={level}")
            changes += 1
    if changes:
        MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{changes} change(s) to difficulties.txt")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

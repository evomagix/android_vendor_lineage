#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 CustomOS
# SPDX-License-Identifier: Apache-2.0
"""Generate a clean, date-grouped CustomOS changelog from local git repositories."""

import argparse
import datetime
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict


DEFAULT_REPOS = [
    "frameworks/base",
    "frameworks/libs/systemui",
    "packages/apps/Settings",
    "packages/apps/Updater",
    "packages/apps/Launcher3",
    "packages/apps/ThemePicker",
    "packages/apps/LineageParts",
    "packages/apps/SetupWizard",
    "packages/apps/Dialer",
    "bootable/recovery",
    "build/soong",
    "vendor/lineage",
    "device/google/muzel",
    "device/google/laguna",
]

SKIP_PREFIXES = (
    "Automatic translation import",
    "Merge ",
    "New Crowdin updates",
    "New crowdin updates",
)


def discover_repos(top_dir: str) -> list[str]:
    manifest = os.path.join(top_dir, ".repo", "local_manifests", "evomagix.xml")
    repos = []
    if os.path.isfile(manifest):
        try:
            root = ET.parse(manifest).getroot()
            for proj in root.findall("project"):
                p = proj.attrib.get("path")
                if p and os.path.isdir(os.path.join(top_dir, p)):
                    repos.append(p)
        except Exception:
            pass
    if not repos:
        repos = [p for p in DEFAULT_REPOS if os.path.isdir(os.path.join(top_dir, p))]
    return sorted(set(repos))


def collect_commits(top_dir: str, repos: list[str], days: int) -> dict[str, dict[str, list[str]]]:
    since_arg = f"--since={days}.days.ago"
    # date -> repo -> [subjects]
    by_date: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for repo in repos:
        repo_path = os.path.join(top_dir, repo)
        if not os.path.exists(os.path.join(repo_path, ".git")):
            continue
        try:
            res = subprocess.run(
                [
                    "git", "-C", repo_path, "log",
                    "--no-merges",
                    since_arg,
                    "-n", "40",
                    "--format=%cs%x09%s",
                ],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if res.returncode != 0:
                continue
            for line in res.stdout.splitlines():
                if "\t" not in line:
                    continue
                date_str, subject = line.split("\t", 1)
                subject = subject.strip()
                if not subject or subject.startswith(SKIP_PREFIXES):
                    continue
                if subject not in by_date[date_str][repo]:
                    by_date[date_str][repo].append(subject)
        except Exception:
            continue
    return by_date


def format_changelog(by_date: dict[str, dict[str, list[str]]], device: str) -> str:
    today = datetime.date.today().isoformat()
    header_dev = f" ({device})" if device else ""
    lines = [
        f"CustomOS 17{header_dev}",
        f"Build date: {today}",
        "",
    ]
    if not by_date:
        lines.append("No recent changes recorded.")
        lines.append("")
        return "\n".join(lines)

    for date_str in sorted(by_date.keys(), reverse=True):
        lines.append(f"==== {date_str} ====")
        repos_map = by_date[date_str]
        for repo in sorted(repos_map.keys()):
            lines.append(f"[{repo}]")
            for subj in repos_map[repo]:
                lines.append(f"  * {subj}")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, help="Output changelog file path")
    parser.add_argument("--device", default="", help="Device codename")
    parser.add_argument("--days", type=int, default=14, help="Days of history to include")
    parser.add_argument("--top", default=".", help="Android workspace root")
    args = parser.parse_args()

    top_dir = os.path.abspath(args.top)
    repos = discover_repos(top_dir)
    by_date = collect_commits(top_dir, repos, args.days)
    content = format_changelog(by_date, args.device.strip())

    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    # Preserve mtime if contents are identical (avoids unnecessary Soong/Ninja rebuilds)
    if os.path.isfile(out_path):
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                if f.read() == content:
                    return 0
        except Exception:
            pass
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return 0


if __name__ == "__main__":
    sys.exit(main())

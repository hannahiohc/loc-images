#!/usr/bin/env python3

import argparse
import sys
import re
from pathlib import Path
from urllib.parse import urlparse

RESET = "\033[0m"
BOLD = "\033[1m"
UNDERLINE = "\033[4m"
GREEN = "\033[32m"
BLUE = "\033[34m"
RED = "\033[31m"
YELLOW = "\033[33m"

SIZE_RE = re.compile(
    r'^(?P<prefix>.+?)_(?P<size>xsmall|small|medium|large|xlarge)(?:_2x)?\.(?:jpg|jpeg|png|gif|webp)$',
    re.IGNORECASE,
)

def parse_image_list(text):
    tmp = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split()
        if parts[0] in ('A', 'M', 'D'):
            parts = parts[1:]
        if not parts:
            continue
        url = parts[0]
        if not (url.startswith('http://') or url.startswith('https://') or url.startswith('/')):
            continue
        path = urlparse(url).path if url.startswith('http') else url
        if '/kr/' not in path:
            continue
        after_kr = path.split('/kr/', 1)[1]
        parts2 = after_kr.split('/')
        if len(parts2) < 3:
            continue
        product = parts2[0]
        try:
            images_idx = parts2.index('images')
        except ValueError:
            continue
        tail = parts2[images_idx+1:]
        if not tail:
            continue
        filename = tail[-1]
        dir_elems = tail[:-1]
        dirpath = '/'.join(dir_elems)
        m = SIZE_RE.match(filename)
        if not m:
            continue
        prefix = m.group('prefix')
        key = (product, dirpath, prefix)
        it = tmp.get(key)
        if not it:
            it = {
                'product': product,
                'dirpath': dirpath,
                'prefix': prefix,
                'raw_path': path,
                'sources': []
            }
            tmp[key] = it
        it['sources'].append(raw_line)
    return list(tmp.values())

def build_patterns(work, keep_v):
    product = work['product']
    dirpath = work['dirpath']
    prefix = work['prefix']

    tail_parts = ['images']
    if dirpath:
        tail_parts += dirpath.strip('/').split('/')
    tail_regex = '/'.join(map(re.escape, tail_parts)) + '/' + re.escape(prefix) + '_'

    if keep_v:
        pat_keep_rel = re.compile(
            rf"/(?:kr/)?v/{re.escape(product)}/[^\"'\s>]*?{tail_regex}",
            re.IGNORECASE,
        )
        pat_keep_abs = re.compile(
            rf"https?://[^\"'\s>]+/(?:kr/)?v/{re.escape(product)}/[^\"'\s>]*?{tail_regex}",
            re.IGNORECASE,
        )
        def swap_leading_v(m):
            s = m.group(0)
            return re.sub(
                rf"^/(?:kr/)?v/{re.escape(product)}/",
                f"/kr/{product}/",
                s,
                count=1,
                flags=re.IGNORECASE,
            )
        def swap_leading_v_abs(m):
            s = m.group(0)
            return re.sub(
                rf"^(https?://[^\"'\s>]+/)(?:kr/)?v/{re.escape(product)}/",
                rf"\1kr/{product}/",
                s,
                count=1,
                flags=re.IGNORECASE,
            )
        pat_ok_any_rel = re.compile(rf"/kr/{re.escape(product)}/[^\"'\s>]*?{tail_regex}", re.IGNORECASE)
        pat_ok_any_abs = re.compile(rf"https?://[^\"'\s>]+/kr/{re.escape(product)}/[^\"'\s>]*?{tail_regex}", re.IGNORECASE)
        return [
            (pat_keep_rel, swap_leading_v, "keepv-rel"),
            (pat_keep_abs, swap_leading_v_abs, "keepv-abs"),
            (pat_ok_any_rel, None, "ok-any-rel"),
            (pat_ok_any_abs, None, "ok-any-abs"),
        ]

    tail_plain = 'images/' + (dirpath.strip('/') + '/' if dirpath else '') + prefix + '_'
    pat_v_rel = re.compile(
        rf"/(?:kr/)?v/{re.escape(product)}/(?P<vdir>[^/]+)/{tail_regex}",
        re.IGNORECASE,
    )
    pat_v_abs = re.compile(
        rf"https?://[^\"'\s>]+/(?:kr/)?v/{re.escape(product)}/(?P<vdir>[^/]+)/{tail_regex}",
        re.IGNORECASE,
    )
    repl_v = f"/kr/{product}/" + tail_plain
    pat_nonkr_rel = re.compile(
        rf"(?<!/kr)/(?:[a-z]{{2}}/)?{re.escape(product)}/{tail_regex}",
        re.IGNORECASE,
    )
    repl_nonkr_rel = f"/kr/{product}/" + tail_plain

    pat_nonkr_abs = re.compile(
        rf"https?://[^\"'\s>]+/(?:(?!kr/)[a-z]{{2}}/)?{re.escape(product)}/{tail_regex}",
        re.IGNORECASE,
    )
    repl_nonkr_abs = f"/kr/{product}/" + tail_plain

    pat_ok_flat_rel = re.compile(
        rf"/kr/{re.escape(product)}/{tail_regex}",
        re.IGNORECASE,
    )
    pat_ok_flat_abs = re.compile(
        rf"https?://[^\"'\s>]+/kr/{re.escape(product)}/{tail_regex}",
        re.IGNORECASE,
    )
    pat_ok_v_rel = re.compile(
        rf"/kr/{re.escape(product)}/[^/]+/{tail_regex}",
        re.IGNORECASE,
    )
    pat_ok_v_abs = re.compile(
        rf"https?://[^\"'\s>]+/kr/{re.escape(product)}/[^/]+/{tail_regex}",
        re.IGNORECASE,
    )

    return [
        (pat_v_rel,      repl_v,           "v-path-rel"),
        (pat_v_abs,      repl_v,           "v-path-abs"),
        (pat_nonkr_rel,  repl_nonkr_rel,   "nonkr-rel"),
        (pat_nonkr_abs,  repl_nonkr_abs,   "nonkr-abs"),
        (pat_ok_flat_rel, None,            "ok-flat-rel"),
        (pat_ok_flat_abs, None,            "ok-flat-abs"),
        (pat_ok_v_rel,    None,            "ok-v-rel"),
        (pat_ok_v_abs,    None,            "ok-v-abs"),
    ]

def process_file(path, work_items, keep_v, write=False):
    text = path.read_text(encoding='utf-8', errors='ignore')
    original = text

    hits_per_item = [0] * len(work_items)
    ok_hits_per_item = [0] * len(work_items)
    rewrite_hits = 0

    for idx, w in enumerate(work_items):
        for pat, repl, _why in build_patterns(w, keep_v):
            def repl_func(m):
                nonlocal rewrite_hits
                hits_per_item[idx] += 1
                if repl is None:
                    ok_hits_per_item[idx] += 1
                    return m.group(0)
                if callable(repl):
                    rewrite_hits += 1
                    return repl(m)
                rewrite_hits += 1
                return repl
            text = pat.sub(repl_func, text)

    deduped = re.sub(r'(?i)/kr/(?:kr/)+', '/kr/', text)
    changed = (deduped != original)

    if write:
        if changed:
            path.write_text(deduped, encoding='utf-8')
    else:
        out_path = path.with_name(path.stem + ".pre" + path.suffix)
        out_path.write_text(deduped, encoding='utf-8')

    total_matches = sum(hits_per_item)
    total_ok = sum(ok_hits_per_item)

    return changed, total_matches, hits_per_item, total_ok, rewrite_hits

def print_help():
    print(
        f"{BOLD}{UNDERLINE}{BLUE}Commands{RESET}\n"
        "  loc-images               # writes index.pre.html with updated image URLs\n"
        "  loc-images -r            # updates image URLs in index.html (in place)\n"
        "  loc-images --keep-v -r   # keep /v/ path in paths and updates index.html\n"
        "  loc-images my-list.txt   # uses a custom list\n"
        "  loc-images help          # show this help\n\n"
        f"{BOLD}{UNDERLINE}{BLUE}Options{RESET}\n"
        "  -r                       # replaces image URLs in place\n"
        "  --keep-v                 # keep the /v/ path\n\n"
        f"{BOLD}{UNDERLINE}{BLUE}Output{RESET}\n"
        "  Rewrites                 # number of URLs changed\n"
        "  Already correct          # number of matches already using /kr/...\n"
        "  Mismatches               # entries from the list not found in index.html\n\n"
        "  Missing items are printed as shorthand. The issue might be coming from CSS."
    )

def make_parser():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("image_list", nargs="?", default="list.txt")
    ap.add_argument("--keep-v", action="store_true")
    ap.add_argument("-r", dest="write", action="store_true")
    return ap

def main():
    if len(sys.argv) > 1 and sys.argv[1].lower() == "help":
        print_help()
        return

    parser = make_parser()
    args = parser.parse_args()

    list_path = Path(args.image_list)
    if not list_path.exists():
        print(f"{RED}List file not found: {list_path}{RESET}")
        return

    list_text = list_path.read_text(encoding='utf-8', errors='ignore')
    work_items = parse_image_list(list_text)
    if not work_items:
        print(f'{RED}Nothing useful parsed. Make sure lines include "/kr/..." and filenames end with "_xsmall/_small/_medium/_large/_xlarge."{RESET}')
        return

    html_path = Path("index.html")
    if not html_path.exists():
        print(f"{RED}index.html not found in current folder.{RESET}")
        return

    changed, total_matches, hits_per_item, total_ok, rewrite_hits = process_file(
        html_path, work_items, keep_v=args.keep_v, write=args.write
    )

    if args.write:
        if total_matches:
            print(f"🥳 Replaced URLs in {1 if changed else 0} file: {html_path}")
    else:
        out_path = html_path.with_name(html_path.stem + ".pre" + html_path.suffix)
        print(f"😎 Preview HTML written with updated image URLs: {out_path}")

    total_items = len(work_items)
    matched_items = sum(1 for n in hits_per_item if n > 0)
    mismatches = total_items - matched_items

    print(f"\n{BOLD}{GREEN}Rewrites:{RESET} {rewrite_hits}")
    print(f"{BOLD}{YELLOW}Already correct:{RESET} {total_ok}")
    print(f"{BOLD}{RED}Mismatches:{RESET} {mismatches}")

    missing_idx = [i for i, n in enumerate(hits_per_item) if n == 0]
    if missing_idx:
        print(f"\n{RED}{UNDERLINE}Not found in {html_path}{RESET}")
        shown = set()
        for i in missing_idx:
            item = work_items[i]
            show_dir = f"/{item['dirpath']}" if item['dirpath'] else ""
            shorthand = f"/kr/{item['product']}/images{show_dir}/{item['prefix']}_*"
            if shorthand not in shown:
                print(f"  {shorthand}")
                shown.add(shorthand)

if __name__ == "__main__":
    main()
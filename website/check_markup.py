"""Check the app's DOM bindings before replacing a built page."""

import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re


WEB = Path(__file__).resolve().parent


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.h1 = 0
        self.preloaded_fonts = set()

    def handle_starttag(self, tag, attributes):
        values = dict(attributes)
        if "id" in values:
            self.ids.append(values["id"])
        self.h1 += int(tag == "h1")
        if (
            tag == "link"
            and values.get("rel") == "preload"
            and values.get("as") == "font"
            and values.get("type") == "font/woff2"
            and "crossorigin" in values
        ):
            self.preloaded_fonts.add(values.get("href"))


def check_page(page, script):
    parsed = Markup()
    parsed.feed(page)
    repeated = sorted(key for key, count in Counter(parsed.ids).items() if count != 1)
    assert not repeated, "Duplicate DOM IDs: " + ", ".join(repeated)
    required = set(re.findall(r'(?<![\w$.])get\("([^"\n]+)"\)', script))
    missing = sorted(required - set(parsed.ids))
    assert not missing, "Missing application DOM IDs: " + ", ".join(missing)
    assert parsed.h1 == 1, "Exactly one main page heading is required"
    font_faces = re.findall(r"@font-face\s*\{([^}]+)\}", page, re.S)
    assert font_faces and all(
        re.search(r"font-display\s*:\s*optional\s*;", face) for face in font_faces
    ), "Every page font must avoid a late swap"
    critical_fonts = {
        "fonts/barlow/barlow-normal-400-latin.woff2",
        "fonts/barlow-condensed/barlow-condensed-normal-600-latin.woff2",
    }
    assert critical_fonts <= parsed.preloaded_fonts, "Critical fonts are not preloaded"
    return {
        "passed": True,
        "literal_dom_bindings": len(required),
        "unique_ids": len(parsed.ids),
        "optional_font_faces": len(font_faces),
        "critical_font_preloads": len(critical_fonts),
    }


def selftest(page, script):
    result = check_page(page, script)
    check_page(page, script + '\nnew URLSearchParams().get("not-a-DOM-id");')
    for name in ("native-risk-label", "native-threshold-label"):
        changed = page.replace(f'id="{name}"', f'data-missing-id="{name}"', 1)
        try:
            check_page(changed, script)
        except AssertionError as error:
            assert name in str(error)
        else:
            raise AssertionError("The missing-label regression was not detected")
    try:
        check_page(page + '<p id="native-risk-label">Duplicate</p>', script)
    except AssertionError as error:
        assert "Duplicate DOM IDs" in str(error)
    else:
        raise AssertionError("A duplicate application binding was not detected")
    for changed, message in (
        (page.replace("font-display: optional;", "font-display: swap;", 1), "late swap"),
        (
            page.replace(
                'href="fonts/barlow/barlow-normal-400-latin.woff2"',
                'data-missing-preload="font"',
                1,
            ),
            "not preloaded",
        ),
    ):
        try:
            check_page(changed, script)
        except AssertionError as error:
            assert message in str(error)
        else:
            raise AssertionError("A font-loading regression was not detected")
    return {
        **result,
        "missing_label_regressions": 2,
        "duplicate_binding_regressions": 1,
        "font_loading_regressions": 2,
    }


if __name__ == "__main__":
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    page = (WEB / "dist/index.html").read_text()
    script = (WEB / "dist/app.js").read_text()
    print(
        json.dumps((selftest if args.selftest else check_page)(page, script), indent=2)
    )

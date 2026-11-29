"""Add the Riot Games disclaimer to the UI footer and the README. Idempotent."""
import os, sys
ROOT = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/c9")
TEXT = ("This project isn\u2019t endorsed by Riot Games and doesn\u2019t reflect the views or opinions of Riot Games or anyone "
        "officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are "
        "trademarks or registered trademarks of Riot Games, Inc.")

lay = os.path.join(ROOT, "frontend/app/layout.tsx")
s = open(lay, encoding="utf-8").read()
if "endorsed by Riot Games" in s:
    print("already applied: layout.tsx")
else:
    old = "<body>{children}</body>"
    assert old in s, "layout.tsx body tag not found"
    foot = '<body>{children}<footer className="mx-auto max-w-[1500px] px-8 pb-8 text-xs text-white/40">' + TEXT + "</footer></body>"
    open(lay, "w", encoding="utf-8").write(s.replace(old, foot, 1)); print("patched: layout.tsx")

rd = os.path.join(ROOT, "README.md")
r = open(rd, encoding="utf-8").read()
if "endorsed by Riot Games" in r:
    print("already applied: README.md")
else:
    r += "\n## Legal\n" + TEXT + "\n\nCode is MIT licensed (see LICENSE). GRID match data is licensed separately and is not part of this repository.\n"
    open(rd, "w", encoding="utf-8").write(r); print("patched: README.md")

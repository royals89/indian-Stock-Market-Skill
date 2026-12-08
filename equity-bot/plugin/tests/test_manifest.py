# Plugin manifest checks (no network). The claude.ai plugin uploader rejects descriptions over 500 characters.
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, "..")
ok = fail = 0
def check(name, cond):
    global ok, fail
    print(("PASS " if cond else "FAIL ") + name); ok += bool(cond); fail += (not cond)
m = json.load(open(os.path.join(P, ".claude-plugin", "plugin.json")))
check(f"plugin.json description <= 500 chars (now {len(m.get('description', ''))})", 0 < len(m.get("description", "")) <= 500)
check("plugin.json name set", m.get("name") == "indian-equity-swing-intel")
check("plugin.json version is semver", bool(re.fullmatch(r"\d+\.\d+\.\d+", m.get("version", ""))))
skills = sorted(d for d in os.listdir(os.path.join(P, "skills")) if os.path.isfile(os.path.join(P, "skills", d, "SKILL.md")))
check(f"13 skills present (found {len(skills)})", len(skills) == 13)
for s in skills:
    t = open(os.path.join(P, "skills", s, "SKILL.md")).read()
    fm = re.match(r"---\nname: (.+)\ndescription: (.+?)\n---", t, re.S)
    check(f"{s}: frontmatter name matches folder", bool(fm) and fm.group(1).strip() == s)
    check(f"{s}: description <= 1024 chars", bool(fm) and len(fm.group(2)) <= 1024)
print(f"\nSUMMARY: {ok} PASS, {fail} FAIL (MANIFEST)")
sys.exit(1 if fail else 0)

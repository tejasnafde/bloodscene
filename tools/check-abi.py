#!/usr/bin/env python3
"""Compares the structs in wgpu.blood with the C headers: python3 tools/check-abi.py [clang]

Blood cannot read a C header, so a wrong field order would only show as a crash or a bad picture.
Each struct marked `/// C: WGPUName` must match that struct field by field. Needs tools/fetch-wgpu.sh.
"""
import pathlib, re, subprocess, sys

root = pathlib.Path(__file__).resolve().parent.parent
lib = root / "lib/bloodscene"
source = (lib / "wgpu.blood").read_text(encoding="utf-8")
header = (lib / "vendor/include/webgpu/webgpu.h").read_text(encoding="utf-8")
header = re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", header, flags=re.S))
layouts = {"u32": (4, 4), "i32": (4, 4), "f32": (4, 4), "u64": (8, 8), "f64": (8, 8)}
checks, errors, structs = [], [], 0

for name, attributes, blood, body in re.findall(r"/// C: (\w+)\n((?:///[^\n]*\n|@[^\n]*\n)*)struct (\w+) \{(.*?)\}\n(?=\n|$)", source, re.S):
    structs += 1
    if "@repr(C)" not in attributes:
        errors.append(f"{blood}: no @repr(C)")
    body = re.sub(r"//[^\n]*", "", body)
    fields = re.findall(r"(\w+): (\w+)", re.sub(r"\{[^}]*\}", "", body))
    c_body = re.search(r"typedef struct " + name + r" \{(.*?)\}", header, re.S)
    c_fields = re.findall(r"(\w+);", c_body[1])
    if len(fields) != len(c_fields):
        errors.append(f"{blood}: {len(fields)} fields, {name} has {len(c_fields)}")
        continue
    at, align = 0, 1
    for (field, kind), c_field in zip(fields, c_fields):
        size, needs = layouts[kind]
        at = (at + needs - 1) // needs * needs
        for what, value in ((f"offsetof({name}, {c_field})", at), (f"sizeof((({name} *)0)->{c_field})", size)):
            checks.append(f'_Static_assert({what} == {value}, "{blood}.{field}");')
        at, align = at + size, max(align, needs)
    size = (at + align - 1) // align * align
    layouts[blood] = (size, align)
    checks.append(f'_Static_assert(sizeof({name}) == {size}, "{blood}");')

if structs != source.count("/// C: "):
    errors.append(f"read {structs} structs of {source.count('/// C: ')}")
program = "#include <stddef.h>\n#include <webgpu/webgpu.h>\n" + "\n".join(checks)
clang = sys.argv[1] if len(sys.argv) > 1 else "clang"
result = subprocess.run([clang, "-std=c11", "-fsyntax-only", f"-I{lib / 'vendor/include'}", "-x", "c", "-"], input=program, text=True)
if errors or result.returncode:
    sys.exit("\n".join(["check-abi: the structs differ", *errors]))
print(f"check-abi: {structs} structs match")

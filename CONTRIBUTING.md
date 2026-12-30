# Contributing

Bug reports and small fixes are welcome, and so are results from real graphics cards on Windows. For a bigger change, open an issue first.

You need exactly Blood 0.0.23, which `workspace.blood` pins, Clang 16 or later, and Python 3 for the struct check.

```sh
tools/fetch-wgpu.sh             # once: the pinned wgpu-native, checked by digest
blood pkg fetch                 # once: Blood's math and image packages
blood check
blood lint                      # one known warning, about `ship.say`
blood test                      # draws real frames, so it needs a GPU
python3 tools/check-abi.py      # compares the C structs with wgpu-native's headers
blood build ship.main -o out/ship
out/ship --png out/ship.png     # then look at the picture
```

On Windows the two test files run separately. [The workflow](.github/workflows/windows.yml) has the commands, and the README says why.

## What CI proves

On `windows-2025`, for every pull request: the structs match the C headers, `blood check` and the tests pass, `ship` and `spin` build, and `ship` draws offscreen and for 120 frames in a window. That machine has only a software GPU, and nobody looks at the window. CI does not run on macOS and does not run `blood lint`, so say in the pull request which system and graphics card you tried.

## Rules

- A build that compiles does not prove that the picture is right. Render a PNG and look at it.
- `apps/spin` and the example in the README are the same. Change both.
- No asset files: everything drawn is made in code. Third-party code goes in `THIRD-PARTY.md` with its licence.
- Plain words, no em dashes, no emoji.
- Merge, never rebase.

[AGENTS.md](AGENTS.md) has the layout and the traps in wgpu-native, the window systems and Blood. It is worth reading for people too. Report security problems as [SECURITY.md](SECURITY.md) says.

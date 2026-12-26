# Bloodscene: notes for agents

A 3D renderer in Blood over wgpu-native. Blood is pre-alpha: trust `blood guide <topic>` and the
compiler, not memory. The toolchain is pinned to 0.0.23 in `workspace.blood`.

## Commands

```sh
tools/fetch-wgpu.sh                       # once: the pinned wgpu-native, checked by digest
blood pkg fetch                           # once: Blood's math and image packages
blood check && blood test                 # the tests draw real frames, so they need a GPU or WARP
python3 tools/check-abi.py                # after any change to a struct in wgpu.blood
blood build ship.main -o out/ship
out/ship --png docs/ship.png              # then look at the picture
out/ship --bench 1000                     # frame time, offscreen
out/ship --frames 300                     # a window that closes itself, with its frame time
```

A build that compiles is not proof that the picture is right. Render a PNG and look at it.

## Where things are

- `lib/bloodscene/wgpu.blood`: the C structs and functions, the callbacks, and `Scratch`.
- `lib/bloodscene/renderer.blood`: the public `Renderer` and its two passes.
- `lib/bloodscene/shader.blood`: the WGSL. `Vertex`, `Instance` and `Globals` must match it.
- `lib/bloodscene/window.blood`: AppKit and Win32 windows.
- `lib/bloodscene/mesh.blood`: meshes and solids. No GPU.
- `apps/ship`: the demo. `apps/spin`: the README example. Keep the two copies the same.

## Rules

- No em dashes and no emoji. No asset files: everything drawn is made in code.
- Third-party code goes in `THIRD-PARTY.md` with its licence. Merge, never rebase.

## Traps

- In an `extern service`, `s: S` passes `const S *`. For a struct by value write `move s: S`, in
  callbacks and in the `CFn<fn(..)>` type too. A null pointer for a plain `s: S` in a `@c_fn` traps.
- A descriptor that points at another struct needs an address. Blood gives those out only with
  `std.Unsafe`, which a fetched package may not hold. So `Memory.put_*` declares `memcpy` once for
  each struct type and copies them into `Scratch`.
- One C symbol can be declared many times with different signatures. `objc_msgSend` relies on it.
- Without an error callback, wgpu-native ends the process on the first mistake. With it, mistakes
  come back from `finish` as `SceneError.Gpu`.
- wgpu-native answers `RequestAdapter` and `RequestDevice` before the call returns. A browser does not.
- A covered window on macOS gives no texture (`Occluded`) and returns at once. `finish` waits 16 ms
  and returns false. Never count such frames in a timing.
- `isVisible` is false for a minimised window and after Cmd+H, not only for a closed one.
- The macOS build links `libwgpu_native.a`. Keep the dylib out of `vendor/lib`, or the linker picks it.
- On Windows, `wgpu_native.dll` must be on `PATH` for the renderer tests, and beside a finished `.exe`.
  Blood runs pure tests with a clean environment, so there they fail with exit 53 (DLL not found). Run
  `blood test lib/bloodscene/mesh_tests.blood --engine vm` for those.
- Closures that capture cannot be stored in a `let`. There are no slice patterns. `Stdio` has
  `eprintln` but no `println`. A `catch` arm names the type: `SceneError.Gpu { .. }`, not `.Gpu`.
- `allow_callbacks` is refused for a workspace dependency and needed for a Git one.
- `blood test` prints that its verdict cache is off because of the 34 MB `.a` file. That is harmless.

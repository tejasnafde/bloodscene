# bloodscene

[![Windows](https://github.com/tejasnafde/bloodscene/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/tejasnafde/bloodscene/actions/workflows/windows.yml)

A small real-time 3D renderer for the [Blood](https://github.com/anomalyco/blood) language: lit meshes
in a native window, or in an image with no window at all.

![A small fighter ship with orange fins and two lit engines, drawn by bloodscene](docs/ship.png)

It draws meshes with a depth buffer, a perspective camera, one directional light plus ambient light,
glow, 4x antialiasing, instancing, and an HDR image that is tone mapped at the end. It has no textures,
shadows, transparency, text or input handling.

## Status

Early, version 0.1.0. Blood itself is pre-alpha, and this needs exactly Blood 0.0.23.

| System | State |
|---|---|
| macOS on Apple silicon (Metal) | Works: window, offscreen images, all tests. Tried on one M1. |
| Windows x64 (Direct3D 12) | Works on GitHub's `windows-2025` runner, which has only a software GPU: tests, offscreen images ([picture](docs/ship-windows.png)), and 120 frames in a window. The window's contents were not looked at, and no real graphics card was tried. |
| Intel Macs, Linux, browsers | Not supported. |

Frame times on an Apple M1 (8 GB) with other programs running. "Offscreen" waits for the GPU after
each frame, so it is the full cost of a frame.

| What | Median | 99% under |
|---|---|---|
| Window, 1 ship, 2560x1440, waiting for a 60 Hz display | 16.66 ms | 19.3 ms |
| Offscreen, 1 ship, 1280x720 | 1.33 ms | 1.6 ms |
| Offscreen, 1000 ships of 1296 triangles, 1280x720 | 3.9 ms | 6.1 ms |

The slow 1% moved between 19 and 56 ms from run to run in the window, with the load on the machine.
Windows' software GPU takes 18 ms for the one ship and 226 ms for 1000.

## Install

Your program links [wgpu-native](https://github.com/gfx-rs/wgpu-native), which this repository does not
contain. `tools/fetch-wgpu.sh` downloads the pinned release and checks its digest.

To try it here:

```sh
git clone https://github.com/tejasnafde/bloodscene && cd bloodscene
tools/fetch-wgpu.sh
blood pkg fetch
blood run ship.main
```

To use it in your own project, copy `lib/bloodscene/vendor/lib` to `vendor/lib` in your project, and
put this in `package.blood`:

```blood
Package {
    name: "game"
    entry: "game.main"
    toolchain: "0.0.23"
    deps: [
        Dep {
            name: "bloodscene"
            source: .Git { url: "https://github.com/tejasnafde/bloodscene.git", branch: "main", path: "lib/bloodscene" }
            allow_ffi: true
            allow_callbacks: ["bloodscene_on_handle", "bloodscene_on_map", "bloodscene_on_error"]
        }
        Dep { name: "math", source: .Blood }
    ]
    ffi: Ffi {
        symbols: []
        macos: Link { lib_dirs: ["vendor/lib"] }
        windows: Link { lib_dirs: ["vendor/lib"] }
    }
}
```

Then run `blood pkg lock`. On macOS the program is one file. On Windows, put `wgpu_native.dll` beside
the `.exe`. The linker warns about a missing search path inside the package cache; ignore it.

## Example

This is `apps/spin/main.blood`, a spinning box:

```blood
namespace spin

pub fn main() fails { bloodscene.SceneError } {
    provide { bloodscene.Native } {
        let window = bloodscene.Window.open("Spin", 960, 540)?
        defer window.close()
        let r = bloodscene.Renderer.on_window(window, true)?
        defer r.close()
        let mesh = bloodscene.Mesh.new()
        mesh.cuboid(math.Vec3.ZERO, math.Vec3.splat(2.0), .{ color: math.Vec3.new(0.1, 0.4, 0.8) })
        let box = r.upload(mesh)
        r.set_camera(.{ eye: math.Vec3.new(0.0, 2.0, 6.0) })
        while window.poll() {
            let (width, height) = window.size()
            r.resize(width, height)
            let seconds = (std.perf.now_ns() / 1000000).to_f32() / 1000.0
            r.draw(box, math.Mat4.from_rotation_y(seconds), .{})
            let _ = r.finish()?
        }
    }
}
```

## API

Everything is in the namespace `bloodscene`. `blood map --sig 'bloodscene.*'` prints the signatures.
Provide `bloodscene.Native` once in `main`, and call everything from the main thread.

| Call | What it does |
|---|---|
| `Window.open(title, width, height)` | Opens a window. Can fail. |
| `window.poll()` | Handles waiting events. False once the user closed the window. |
| `window.size()` | The drawing area in real pixels. |
| `window.native_handle()` | The `NSWindow *` or `HWND`, for input and other things not covered here. |
| `window.close()` | Closes it. Close its renderer first. |
| `Renderer.on_window(window, vsync)` | A renderer that draws in a window. Can fail. |
| `Renderer.offscreen(width, height)` | A renderer that draws into an image. Can fail. |
| `r.upload(mesh)` | Copies a mesh to the GPU and returns its `MeshId`. |
| `r.set_camera(Camera)` | Eye, target, up, field of view, near and far. |
| `r.set_light(Light)` | Direction, colour, and ambient colour. |
| `r.set_background(color)` | The colour behind everything. |
| `r.draw(mesh, model, Look)` | Adds one copy to this frame, with a matrix, a colour and a glow. |
| `r.finish()` | Draws and shows the frame. False if the window was hidden. Can fail. |
| `r.resize(width, height)` | Call it before each frame. Free when nothing changed. |
| `r.read_pixels()`, `r.png()` | The last offscreen frame as RGBA bytes or a PNG file. |
| `r.wait()` | Waits for the GPU, for measuring. |
| `r.width()`, `r.height()`, `r.adapter_name()` | About the picture and the graphics card. |
| `r.close()` | Frees everything, meshes included. |

Build a `Mesh` with `triangle`, `quad`, `loft`, `cuboid`, `tube` and `cap`, or fill its `vertices` and
`indices` yourself. Coordinates are right-handed with Y up, as in Blood's `math` package. Triangles are
counter-clockwise from outside. Colours are linear, not sRGB. Failures are `SceneError` values with
wgpu's own message in them.

Meshes cannot be freed one at a time yet, only with the whole renderer.

## Tests and screenshots

```sh
blood test                        # 8 tests; 4 of them draw frames and read the pixels back
python3 tools/check-abi.py        # compares every C struct with wgpu-native's headers
blood build ship.main -o out/ship
out/ship --png out/ship.png       # one frame to a file, with no window
out/ship --bench 1000             # time 1000 ships
```

`docs/ship.png` came from `ship --png`. On Windows, put `wgpu_native.dll` on `PATH` and run the two test
files separately, as `.github/workflows/windows.yml` does: Blood starts tests that touch nothing outside
without your `PATH`, so as native programs they cannot find the DLL.

[CONTRIBUTING.md](CONTRIBUTING.md) says what CI checks and what to run before a pull request.

## Why wgpu-native

One renderer and one shader language then cover Metal and Direct3D 12, and Windows CI can draw with
the software GPU that comes with Windows. Its C API is plain functions and structs, which Blood calls
without any C source of our own. The other choice was Metal through Blood's `objc` package plus a second
renderer for Windows. That means no download, but two drivers and two sets of shaders. Blood's own `gpu`
package does bookkeeping only and has no driver.

The cost is about 6 MB in a macOS program, or a 9 MB DLL on Windows.

## Could it run in a browser?

Yes in principle, but not today. Blood already turns this library into
LLVM code for WebAssembly, and the API and the shaders are WebGPU's own. What is missing is the other side: wgpu-native does not run in a
browser, so about 50 WebGPU calls need a JavaScript file that passes them on. Two parts of the library
must also change. A browser answers adapter, device and read-back requests later, while this code
expects the answer at once, and a browser calls you for each frame instead of letting you loop. Only
that first compile step was tried: nothing was linked or run.

## Credits

- [Blood](https://github.com/anomalyco/blood), its standard library, and its `math` and `image` packages (MIT)
- [wgpu-native](https://github.com/gfx-rs/wgpu-native) and [wgpu](https://github.com/gfx-rs/wgpu), by the gfx-rs developers (MIT or Apache 2.0)
- [webgpu-headers](https://github.com/webgpu-native/webgpu-headers), used by the struct check (BSD 3-Clause)
- The tone curve is Krzysztof Narkowicz's fit of the ACES film curve

The licences are in [THIRD-PARTY.md](THIRD-PARTY.md). Bloodscene itself is [MIT](LICENSE).

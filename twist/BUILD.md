# Rebuild Vodka Twist Q25

Use the [twist-q25.1 tag](https://github.com/Ty1an/Vodka-Twist/tree/twist-q25.1) in a clean folder on Windows x64. It contains the complete integrated runtime and Frame Warp source, stock launcher source, shader sources, patches and packaging scripts. The release core was built at `7a2ab216ea8fc5ab5f168b853430f1248971d01b`. Subsequent packaging and documentation commits do not alter the runtime code. Keep the upstream shader sources pinned. The package step applies the eight experiments to copies.

Install Git, PowerShell 7, Rust via rustup with the pinned MSVC toolchain, Visual Studio C++ Build Tools and Windows SDK 10.0.26100.0 including DXC. See the [upstream build notes](../UPSTREAM.md) for dependencies. Use a checkout and user path without spaces for the example below. In PowerShell at the repository root run

```powershell
$env:DXC = "C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\dxc.exe"
$env:CARGO_TARGET_DIR = "$PWD\target"
$env:RUSTFLAGS = "-C target-cpu=x86-64-v3 --remap-path-prefix=$env:USERPROFILE=/build -C link-arg=/PDBALTPATH:%_PDB%"
$env:VODKA_BUILD_ID = "7a2ab216ea8f-20261215030607"
cargo build --release --locked -p larp --bin vodka
if ($LASTEXITCODE) { throw 'Build failed' }
./twist/package.ps1 -ReleaseDir "$env:CARGO_TARGET_DIR\release"
```

The output is `dist/Vodka-Twist-Q25-win64.zip`. Only x86-64-v3 compatible processors are supported. A different Rust, linker, SDK or DXC version can change binary hashes. Use a unique build ID for your own releases. No separate launcher build is needed.

For the core tests, run `cargo test --locked -p larp-gpu -p larp-game -p larp-hle --lib`. Run `python -B -m unittest discover -s scripts/tests` for the analysis scripts. Some ignored tests require a GPU or private fixtures.

For camera sweeps use a disposable save and the [timed pad script](sweep.txt) via `LARP_INPUT_SCRIPT`. Human input cancels current and pending right-stick movements in this revision. `scripts/series_x_stats.py` summarizes qualifying gameplay and excludes incomplete windows. The [comparison CSV](comparison.csv) instead preserves every report in the fixed time segment, including pipeline stalls. The two methods can give different averages.

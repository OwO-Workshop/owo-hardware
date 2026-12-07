---
status: accepted
---

# OwO CAD MCP Zero-GUI Local Rust 2024 Architecture

> **Extracted to [`OwO-Workshop/owo-maker`](https://github.com/OwO-Workshop/owo-maker):** Under `.owo-spec/products/owo-hardware.md` and `.owo-spec/products/owo-maker.md`, the generic 8-crate Rust workspace and Python/Blender runner bridges formerly at `hardware/cad-mcp/` were extracted into standalone [`OwO-Workshop/owo-maker`](https://github.com/OwO-Workshop/owo-maker) (paired with [`OwO-Workshop/owo-print`](https://github.com/OwO-Workshop/owo-print) for prototyping). This ADR is retained in `owo-hardware` as the historical architecture decision record for the external `owo-maker` toolchain.

Offline CAD compilation, PCB routing verification, mechanical B-Rep generation, headless Blender visual/BVH inspection, and PCBWay turnkey packaging for the **OwO** hardware family (**OwO Terminal S1-Audio `V3`** and **`2×1` OwO Pad**) are unified behind a **zero-GUI, zero-network, local-only Rust 2024 Cargo workspace** in [`OwO-Workshop/owo-maker`](https://github.com/OwO-Workshop/owo-maker) (formerly `hardware/cad-mcp/`), targeting Apple Silicon macOS (`aarch64-apple-darwin`, `-C target-cpu=apple-m1`) under **Apache-2.0** (`LICENSE`):

1. **Workspace Layout & Parallel Worktree Ergonomics (`hardware/cad-mcp/`)**
   - Uses Rust `edition = "2024"`, `resolver = "2"`, and **`members = ["crates/*"]`** so parallel implementation worktrees (`#80`–`#86`) can add crates without conflicting on the workspace root `Cargo.toml`.
   - Pins the Rust toolchain in `rust-toolchain.toml` (`1.98.0`, `aarch64-apple-darwin`, `rustfmt`, `clippy`), pins every external crate in `[workspace.dependencies]` to an exact version (`=x.y.z`, zero wildcards), and commits `Cargo.lock` so all local and CI builds run with `--locked`.
   - Enforces fail-closed workspace lints (`unsafe_op_in_unsafe_fn = "deny"`, `missing_docs = "warn"`, and Clippy denies on `unwrap_used`, `expect_used`, `panic`, `todo`, `unimplemented`, and `dbg_macro`) plus hardened release defaults (`opt-level = 3`, `lto = "thin"`, `codegen-units = 1`, `panic = "abort"`, `strip = "symbols"`).

2. **Unidirectional 8-Crate Architecture**
   Dependencies strictly point downward toward foundational crates with no cycles and one clear responsibility per crate:
   - **`owo-cad-fs`** — Target-guarded (`aarch64-apple-darwin`) staging root resolver, private `0o700`/`0o600` atomic filesystem primitives (`O_NOFOLLOW`, `fchmod`, `sync_all`, RAII cleanup), path-hygiene validator, bounded private reader (`openat` + `O_NONBLOCK`), and isolated process-group subprocess runner (`setpgid`, `SIGTERM` → `SIGKILL`, `env_clear()` + allowlist, capped `stdout`/`stderr`).
   - **`owo-cad-core`** — Shared CAD/ECAD domain types, millimeter/tolerance units, deterministic intermediate representations, schema validation, and typed domain errors.
   - **`owo-kicad-compiler`** — Pure-Rust KiCad 10 S-expression compiler/emitter and headless `kicad-cli` ERC, DRC, Gerber/drill/BOM/CPL, and 3D `.step` export orchestrator.
   - **`owo-route`** — Deterministic 4-layer Black & Gold PCB routing & verification engine enforcing zero `90°` bends, 3-stage routing order, `90 Ω` USB 2.0 differential pairs, and local decoupling/keepout rules.
   - **`owo-mcad-bridge`** — Headless `uv run --directory hardware` `build123d` bridge for deterministic B-Rep `.step`, MJF `.3mf`/`.stl`, 2D CNC `.pdf` generation, and interference gates.
   - **`owo-blender-bridge`** — Read-only headless **Blender 5.2.1 LTS** (`arm64` Metal GPU) bridge driving `cad_import_bridge.py` for BVH collision verification, datum-drift checks, macro QC renders, and `.glb` Digital Twin exports.
   - **`owo-fab-pack`** — Turnkey **PCBWay** release assembler and validator producing deterministic Gerber `.zip`, Excellon drills, BOM, CPL, Assembly PDFs, CNC `.step` + 2D `.pdf`, and SHA-256 sign-off manifests.
   - **`owo-cad-mcp`** — Local stdio JSON-RPC 2.0 MCP server exposing workspace-scoped hardware compilation, verification, rendering, and fabrication-packaging tools to AI coding clients.

3. **Zero-GUI Headless Execution Model**
   - Every external hardware tool (`kicad-cli`, `uv` + `build123d`, `Blender --background`) executes strictly headlessly via `owo-cad-fs::run_isolated_process` with zero GUI windows, zero interactive prompts, cleared environment variables (`env_clear()` + explicit per-tool allowlist), dedicated POSIX process groups (`setpgid(0, 0)`), hard wall-clock timeouts (`SIGTERM` → grace period → `SIGKILL` to `-pgid`), and explicit `stdout`/`stderr` byte ceilings.
   - All tool outputs and diagnostics are deterministic and machine-readable JSON.

4. **Zero-Network Guarantee**
   - `deny.toml` (in [`OwO-Workshop/owo-maker`](https://github.com/OwO-Workshop/owo-maker)) enforces an offline-only dependency graph on `aarch64-apple-darwin`: `wildcards = "deny"`, `unknown-registry = "deny"`, `unknown-git = "deny"`, an explicit OSI-permissive license allowlist, and explicit bans on all 16 network/HTTP/TLS/socket crates (`reqwest`, `hyper`, `ureq`, `curl`, `curl-sys`, `socket2`, `tokio-rustls`, `rustls`, `native-tls`, `openssl-sys`, `h2`, `quinn`, `tungstenite`, `surf`, `isahc`, `attohttpc`).
   - CI in [`OwO-Workshop/owo-maker`](https://github.com/OwO-Workshop/owo-maker) runs on `macos-15` with `permissions: contents: read`, enforcing the `ADR-0002` privacy leak gate, `cargo fmt`, `cargo clippy --workspace --all-targets --locked -- -D warnings`, `cargo test --workspace --locked`, and `cargo deny --locked check`.

5. **Atomic Staging & Path-Hygiene Policy**
   - Staging roots resolve strictly in order: `OWO_CAD_TMPDIR` → `OWO_TMP_DIR` → `RUNNER_TEMP` → `<workspace_root>/.owo-cad-tmp`.
   - Shared system temp roots (`/tmp`, `/private/tmp`, and any descendant or symlink resolving into them), relative environment paths, `..` traversal, NUL/control characters, symlinks, and group/world-writable (`0o022`) or foreign-owned directories are rejected fail-closed before any write occurs.
   - Zero hardcoded `/Users/...` or `/Volumes/...` paths, private IP addresses, or credentials may appear anywhere in source, tests, or scripts (`ADR-0002`).
   - All staged directories are created with 128-bit OS CSPRNG hex suffixes at `0o700` with RAII recursive cleanup; all staged private files use `create_new(true)` + `O_NOFOLLOW` + `fchmod 0o600` + `write_all` + `sync_all` + atomic `rename(2)` + parent directory `sync_all`.

6. **Strict Non-Overlap Boundaries (`host/mcp/` & `hardware/ecad/` / `hardware/mcad/`)**
   - **`hardware/cad-mcp/` vs `host/mcp/`:** `host/mcp/` (`@owo-workshop/mcp`, Node/TypeScript) exclusively owns live USB-C / WebSerial / HID runtime communication with physical OwO Terminal and OwO Pad hardware. `hardware/cad-mcp/` exclusively owns offline hardware design compilation, verification, rendering, and fabrication packaging. Neither workspace imports, wraps, or duplicates the other's tools.
   - **`hardware/cad-mcp/` vs `hardware/ecad/` & `hardware/mcad/`:** `hardware/ecad/` remains the sole electrical source of truth (KiCad 10 projects and `OwO-Custom-Parts` libraries) and `hardware/mcad/` remains the sole mechanical source of truth (`build123d` Python modules). `hardware/cad-mcp/` operates strictly through validated file and headless CLI seams without moving or replacing those source trees.

## Preserved Decisions from `ADR-0002`, `ADR-0005` & `ADR-0014`

This ADR extends the 100% FOSS toolchain locked in [`ADR-0014`](0014-foss-build123d-kicad-blender-hardware-toolchain.md) without superseding any prior decision:

- **`ADR-0002` Hygiene:** Zero hardcoded user/volume paths, zero secrets or Tailscale IPs, pure offline reproducibility.
- **`ADR-0005` Licensing & Governance:** **Apache-2.0** (`LICENSE`) for all `hardware/cad-mcp/` Rust crates and scripts; **CERN-OHL-P-2.0** (`LICENSE-HARDWARE`) for hardware designs; **PCBWay** turnkey fabrication target; No-CLA Inbound = Outbound governance.
- **`ADR-0014` Toolchain Authority:** `build123d` (MCAD master), KiCad 10 + `kicad-cli` (ECAD master), and Blender 5.2.1 LTS (read-only visual/BVH/Digital Twin consumer), with zero Autodesk Fusion 360 or EAGLE dependencies.

## Context & Rationale

- **Deterministic, Fail-Closed Hardware Automation:** Invoking `kicad-cli`, `build123d`, and `Blender` ad hoc from shell commands risks hung child processes, `/tmp` symlink/collision bugs, ambient environment leakage, and non-reproducible partial outputs. Centralizing subprocess isolation and atomic staging in one audited Rust crate (`owo-cad-fs`) eliminates an entire class of filesystem and process-lifecycle defects across all downstream CAD tools.
- **Single Audited Native Toolchain:** Rust 2024 produces fast, memory-safe, zero-runtime-dependency `arm64` binaries with compile-time error-handling enforcement (`unwrap_used`/`expect_used`/`panic` denied) and automated supply-chain verification via `cargo-deny`.
- **Conflict-Free Parallel Execution:** Using `members = ["crates/*"]` and shared `[workspace.dependencies]` lets independent feature tickets implement `owo-cad-core`, `owo-kicad-compiler`, `owo-route`, `owo-mcad-bridge`, `owo-blender-bridge`, `owo-fab-pack`, and `owo-cad-mcp` concurrently in isolated worktrees.

## Considered Options

- **Extend `host/mcp/` (Node.js/TypeScript) with CAD/ECAD tools:** Rejected — mixes live end-user USB device control (`@owo-workshop/mcp`) with developer-only offline CAD/fabrication tooling, pulls a large npm dependency graph into hardware build gates, and lacks Rust's compile-time `O_NOFOLLOW`/process-group/zero-network enforcement.
- **Standalone Python MCP server under `hardware/`:** Rejected — diverges from the repo's compiled-tooling standard (`PROG-023`), lacks `cargo-deny` zero-network supply-chain enforcement, and makes strict `O_NOFOLLOW`/`openat`/process-group invariants harder to guarantee uniformly.
- **GUI-driven or cloud-backed CAD MCP bridges (Fusion 360 / Onshape):** Rejected — already superseded by `ADR-0014`; incompatible with offline, headless, zero-cloud reproducibility.

## Consequences

- Every crate added under `hardware/cad-mcp/crates/*` automatically inherits workspace lints, edition `2024`, `Apache-2.0` licensing, `aarch64-apple-darwin` targeting, and `deny.toml` zero-network checks.
- All filesystem staging and CLI tool invocations across `hardware/cad-mcp/` MUST go through `owo-cad-fs` rather than `std::env::temp_dir()`, raw `std::fs::write`, or bare `std::process::Command`.
- CI in [`OwO-Workshop/owo-maker`](https://github.com/OwO-Workshop/owo-maker) verifies every PR on GitHub Actions `macos-15` (`cargo fmt`, `cargo clippy`, `cargo test`, `cargo deny`).

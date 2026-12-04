// OwO Helper macOS shell: registers Carbon global hotkeys, probes OwO Mux over its local Unix socket,
// falls back to iTerm2/Ghostty AppleScript, and runs user-configured local macros. Zero network calls.
import AppKit
import Carbon.HIToolbox
import Darwin
import ServiceManagement

let owoFolder = NSString(string: "~/.config/owo").expandingTildeInPath
let legacyUwuFolder = NSString(string: "~/.config/uwu").expandingTildeInPath
let actionsFile = owoFolder + "/actions.json"
let hotkeysFile = owoFolder + "/hotkeys.json"
let legacyBundleID = "dev.constdecimalserrno.uwu"
let owoMuxSocketPath = NSString(string: "~/Library/Application Support/owo-mux/control.sock").expandingTildeInPath
let owoHotKeySignature: OSType = 0x6F77_6F21 // "owo!"
let owoMuxTimeoutMs: Int32 = 500
let maxActionsFileBytes = 1_048_576
let maxHotkeysFileBytes = 65_536

// Prevent broken local Unix sockets from terminating the process with SIGPIPE.
_ = signal(SIGPIPE, SIG_IGN)

// Dispatch `dock-window` early before single-instance guard, SMAppService, or Carbon hotkey startup.
if CommandLine.arguments.count > 1 && CommandLine.arguments[1] == "dock-window" {
    exit(runDockWindowCLI(Array(CommandLine.arguments.dropFirst(2))))
}

func log(_ line: String) { NSLog("owo-helper: %@", line) }

/// Typed result for reading a bounded user config file so missing files and unreadable/rejected files stay distinct.
enum ActionsFileRead: Equatable {
    case missing
    case loaded(String)
    case unusable(String)
}

enum LocalFileError: Error, LocalizedError {
    case symlinkNotAllowed(String)
    case permissionFailed(String)
    case tempFileCreationFailed(String)
    case writeFailed(String)
    case renameFailed(String)

    var errorDescription: String? {
        switch self {
        case .symlinkNotAllowed(let path): return "refusing symlink at \(path)"
        case .permissionFailed(let path): return "failed to set 0700 permissions on \(path)"
        case .tempFileCreationFailed(let path): return "failed to create temp file in \(path)"
        case .writeFailed(let path): return "failed to write \(path)"
        case .renameFailed(let path): return "failed to atomically replace \(path)"
        }
    }
}

/// Returns true if `path` exists as a symbolic link (without following it).
func isSymlink(_ path: String) -> Bool {
    var st = stat()
    guard lstat(path, &st) == 0 else { return false }
    return (st.st_mode & S_IFMT) == S_IFLNK
}

/// Reads a bounded regular non-symlink UTF-8 file directly from an `O_NOFOLLOW` descriptor,
/// verifying parent directory ownership/permissions to prevent symlink and TOCTOU escapes.
func readBoundedFile(
    at path: String = actionsFile,
    displayPath: String = actionsDisplayPath,
    maxBytes: Int = maxActionsFileBytes
) -> ActionsFileRead {
    let parent = (path as NSString).deletingLastPathComponent
    var parentStat = stat()
    if lstat(parent, &parentStat) != 0 {
        if errno == ENOENT { return .missing }
        return .unusable("couldn't inspect parent folder of \(displayPath)")
    }
    let parentType = parentStat.st_mode & S_IFMT
    if parentType == S_IFLNK {
        log("refusing symlink parent folder for \(displayPath)")
        return .unusable("refusing symlink folder for \(displayPath)")
    }
    guard parentType == S_IFDIR, parentStat.st_uid == getuid(), (parentStat.st_mode & 0o022) == 0 else {
        log("refusing unsafe parent folder permissions/ownership for \(displayPath)")
        return .unusable("unsafe parent folder permissions for \(displayPath)")
    }

    let fd = Darwin.open(path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
    if fd < 0 {
        if errno == ENOENT { return .missing }
        if errno == ELOOP {
            log("refusing symlink at \(displayPath)")
            return .unusable("refusing symlink at \(displayPath)")
        }
        return .unusable("couldn't open \(displayPath)")
    }
    defer { _ = Darwin.close(fd) }

    var st = stat()
    guard fstat(fd, &st) == 0 else {
        return .unusable("couldn't inspect \(displayPath)")
    }
    guard (st.st_mode & S_IFMT) == S_IFREG else {
        return .unusable("\(displayPath) is not a regular file")
    }
    guard st.st_size >= 0, Int(st.st_size) <= maxBytes else {
        return .unusable("\(displayPath) exceeds the \(maxBytes) byte safety limit")
    }

    var data = Data()
    var buf = [UInt8](repeating: 0, count: 4096)
    while true {
        let remaining = (maxBytes + 1) - data.count
        if remaining <= 0 {
            return .unusable("\(displayPath) exceeds the \(maxBytes) byte safety limit")
        }
        let n = Darwin.read(fd, &buf, min(buf.count, remaining))
        if n > 0 {
            data.append(contentsOf: buf[0..<n])
            continue
        }
        if n == 0 { break }
        if errno == EINTR { continue }
        return .unusable("couldn't read \(displayPath)")
    }
    guard data.count <= maxBytes else {
        return .unusable("\(displayPath) exceeds the \(maxBytes) byte safety limit")
    }
    guard let text = String(data: data, encoding: .utf8) else {
        return .unusable("\(displayPath) is not valid UTF-8")
    }
    return .loaded(text)
}

/// Ensures `path` exists as a real non-symlink directory with strict `0700` permissions.
func ensurePrivateDirectory(_ path: String) throws {
    if isSymlink(path) { throw LocalFileError.symlinkNotAllowed(path) }
    try FileManager.default.createDirectory(
        atPath: path,
        withIntermediateDirectories: true,
        attributes: [.posixPermissions: 0o700]
    )
    guard chmod(path, 0o700) == 0 else { throw LocalFileError.permissionFailed(path) }
}

/// Atomically writes `content` to `path` at mode `0600` inside `owoFolder`, refusing symlinks.
func writePrivateFile(_ content: String, to path: String) throws {
    let parent = (path as NSString).deletingLastPathComponent
    try ensurePrivateDirectory(parent)
    if isSymlink(path) { throw LocalFileError.symlinkNotAllowed(path) }

    var template = Array((parent + "/.owo-tmp.XXXXXX").utf8CString)
    let fd = template.withUnsafeMutableBufferPointer { buf -> Int32 in
        guard let base = buf.baseAddress else { return -1 }
        return mkstemp(base)
    }
    guard fd >= 0 else { throw LocalFileError.tempFileCreationFailed(parent) }

    let tempPath = template.withUnsafeBufferPointer { buf -> String in
        guard let base = buf.baseAddress else { return "" }
        return String(cString: base)
    }
    var closed = false
    var renamed = false
    defer {
        if !closed { _ = close(fd) }
        if !renamed, !tempPath.isEmpty { _ = unlink(tempPath) }
    }

    guard fchmod(fd, 0o600) == 0 else { throw LocalFileError.writeFailed(path) }
    let bytes = Array(content.utf8)
    var written = 0
    while written < bytes.count {
        let rc = bytes.withUnsafeBytes { raw -> Int in
            guard let ptr = raw.baseAddress else { return -1 }
            return Darwin.write(fd, ptr.advanced(by: written), bytes.count - written)
        }
        if rc <= 0 {
            if rc < 0 && errno == EINTR { continue }
            throw LocalFileError.writeFailed(path)
        }
        written += rc
    }
    _ = fsync(fd)
    _ = close(fd)
    closed = true

    guard rename(tempPath, path) == 0 else { throw LocalFileError.renameFailed(path) }
    renamed = true
}

/// Non-destructively migrates `~/.config/uwu/actions.json` (and custom `scripts/`) to `~/.config/owo/` on first launch.
func migrateLegacyConfigIfNeeded() {
    let fm = FileManager.default
    guard !fm.fileExists(atPath: actionsFile), !isSymlink(actionsFile), !isSymlink(legacyUwuFolder) else { return }
    let legacyActions = legacyUwuFolder + "/actions.json"

    let raw: String
    switch readBoundedFile(at: legacyActions, displayPath: "~/.config/uwu/actions.json") {
    case .missing:
        return
    case .unusable(let reason):
        log("skipped migrating legacy config: \(reason)")
        return
    case .loaded(let content):
        raw = content
    }

    do {
        let migrated = migrateLegacyActionsText(raw)
        try writePrivateFile(migrated, to: actionsFile)
        log("migrated ~/.config/uwu/actions.json to ~/.config/owo/actions.json (0600)")

        let legacyScripts = legacyUwuFolder + "/scripts"
        let newScripts = owoFolder + "/scripts"
        var isDir: ObjCBool = false
        if !fm.fileExists(atPath: newScripts),
           !isSymlink(newScripts),
           !isSymlink(legacyScripts),
           fm.fileExists(atPath: legacyScripts, isDirectory: &isDir),
           isDir.boolValue {
            try fm.copyItem(atPath: legacyScripts, toPath: newScripts)
            _ = chmod(newScripts, 0o700)
            log("copied legacy custom scripts to ~/.config/owo/scripts")
        }
    } catch {
        log("couldn't migrate legacy config: \(error.localizedDescription)")
    }
}

/// Terminates any running legacy `dev.constdecimalserrno.uwu` process so hotkeys never collide after upgrade.
func retireLegacyHelperInstances() {
    let legacyApps = NSRunningApplication.runningApplications(withBundleIdentifier: legacyBundleID)
    guard !legacyApps.isEmpty else { return }
    for app in legacyApps {
        log("retiring running legacy \(legacyBundleID) instance (pid \(app.processIdentifier))")
        app.terminate()
    }
    let deadline = Date().addingTimeInterval(0.3)
    while Date() < deadline && legacyApps.contains(where: { !$0.isTerminated }) {
        Thread.sleep(forTimeInterval: 0.02)
    }
    for app in legacyApps where !app.isTerminated {
        log("force-terminating unresponsive legacy \(legacyBundleID) instance (pid \(app.processIdentifier))")
        app.forceTerminate()
    }
}

// `--uninstall` removes only the login item; install.sh uninstall handles app bundles and defaults.
if CommandLine.arguments.contains("--uninstall") {
    do { try SMAppService.mainApp.unregister(); log("removed from login items") }
    catch { log("couldn't remove from login items: \(error)") }
    exit(0)
}

// Refuse to register login items or populate config when run straight out of a mounted DMG or App Translocation.
if Bundle.main.bundlePath.hasPrefix("/Volumes/") || Bundle.main.bundlePath.contains("/AppTranslocation/") {
    dragMeFirst()
}

retireLegacyHelperInstances()

// Single-instance guard so two copies never fight over Carbon hotkeys.
if let bundleID = Bundle.main.bundleIdentifier,
   NSRunningApplication.runningApplications(withBundleIdentifier: bundleID).contains(where: { $0.processIdentifier != getpid() }) {
    log("already running, exiting")
    exit(0)
}

if SMAppService.mainApp.status != .enabled {
    do { try SMAppService.mainApp.register(); log("registered as login item") }
    catch { log("couldn't register login item: \(error)") }
}

migrateLegacyConfigIfNeeded()

// Seed default actions.json (0600) and examples/ into ~/.config/owo (0700) on first launch without overwriting edits.
do {
    try ensurePrivateDirectory(owoFolder)
    if !FileManager.default.fileExists(atPath: actionsFile),
       let shippedActions = Bundle.main.resourceURL?.appendingPathComponent("actions.json").path {
        let content = try String(contentsOfFile: shippedActions, encoding: .utf8)
        try writePrivateFile(content, to: actionsFile)
        log("installed default ~/.config/owo/actions.json (0600)")
    }
    let examplesDst = owoFolder + "/examples"
    if !FileManager.default.fileExists(atPath: examplesDst),
       !isSymlink(examplesDst),
       let shippedExamples = Bundle.main.resourceURL?.appendingPathComponent("examples").path {
        try FileManager.default.copyItem(atPath: shippedExamples, toPath: examplesDst)
        log("installed default examples at ~/.config/owo/examples")
    }
} catch {
    log("couldn't initialize ~/.config/owo: \(error.localizedDescription)")
}

// Active global hotkey registrations (loaded from optional ~/.config/owo/hotkeys.json; defaults to F13 + F16-F18).
var registeredKeys: [(code: UInt32, name: String, key: Key)] = []
private var registeredHotKeyRefs: [EventHotKeyRef] = []
private var lastHotkeysFileState: ActionsFileRead = .missing

struct HotkeyRegistrationReport {
    let config: HotkeyConfig
    let primaryConflicts: [String]
    let modifierConflicts: [String]
}

/// Reads and validates optional `~/.config/owo/hotkeys.json`, falling back safely to defaults when missing or invalid.
func loadHotkeyConfigFromDisk() -> (config: HotkeyConfig, warning: String?, fileState: ActionsFileRead) {
    let fileState = readBoundedFile(at: hotkeysFile, displayPath: hotkeysDisplayPath, maxBytes: maxHotkeysFileBytes)
    switch fileState {
    case .missing:
        return (.default, nil, fileState)
    case .unusable(let reason):
        return (.default, reason, fileState)
    case .loaded(let content):
        switch parseHotkeyConfig(content) {
        case .success(let config):
            return (config, nil, fileState)
        case .failure(let error):
            return (.default, error.description, fileState)
        }
    }
}

/// Replaces all active Carbon global hotkey registrations for `config` and reports any registration conflicts.
@discardableResult
func registerHotkeys(using config: HotkeyConfig) -> HotkeyRegistrationReport? {
    guard let bindings = resolveCarbonHotkeys(config) else {
        log("refusing invalid hotkey config")
        return nil
    }
    let normalized = HotkeyConfig(hop: bindings[0].name, macros: Array(bindings.dropFirst().map(\.name)))

    for ref in registeredHotKeyRefs {
        let status = UnregisterEventHotKey(ref)
        if status != noErr {
            log("couldn't unregister previous hotkey (error \(status))")
        }
    }
    registeredHotKeyRefs.removeAll()
    registeredKeys = bindings

    var primaryConflicts: [String] = []
    var modifierConflicts: [String] = []
    for (index, entry) in registeredKeys.enumerated() {
        for modifiers in [0, controlKey, optionKey, shiftKey, cmdKey] {
            var ref: EventHotKeyRef?
            let id = EventHotKeyID(signature: owoHotKeySignature, id: UInt32(index))
            let status = RegisterEventHotKey(entry.code, UInt32(modifiers), id, GetApplicationEventTarget(), 0, &ref)
            if status == noErr, let ref {
                registeredHotKeyRefs.append(ref)
            } else {
                log("couldn't register \(entry.key) on \(entry.name) with modifiers \(modifiers) (error \(status); another app may hold this hotkey)")
                if modifiers == 0 {
                    if !primaryConflicts.contains(entry.name) { primaryConflicts.append(entry.name) }
                } else {
                    if !modifierConflicts.contains(entry.name) { modifierConflicts.append(entry.name) }
                }
            }
        }
    }
    return HotkeyRegistrationReport(config: normalized, primaryConflicts: primaryConflicts, modifierConflicts: modifierConflicts)
}

enum HotkeySaveError: Error, LocalizedError {
    case invalid(HotkeyConfigError)
    case registrationConflict([String])
    case writeFailed(String)

    var errorDescription: String? {
        switch self {
        case .invalid(let error):
            return error.description
        case .registrationConflict(let keys):
            return "couldn't claim \(keys.joined(separator: ", ")) (already held by macOS or another app) — try F13-F20"
        case .writeFailed(let message):
            return message
        }
    }
}

/// Reloads `~/.config/owo/hotkeys.json` if edited externally while the UI has no unsaved hotkey draft.
func reloadHotkeysFromDiskIfChanged() {
    let loaded = loadHotkeyConfigFromDisk()
    guard loaded.fileState != lastHotkeysFileState else { return }
    lastHotkeysFileState = loaded.fileState
    if let warning = loaded.warning {
        log("ignoring external change in \(hotkeysDisplayPath): \(warning)")
        MenuBar.shared.hotkeyNote = "Ignored \(hotkeysDisplayPath): \(warning)"
        return
    }
    if let report = registerHotkeys(using: loaded.config) {
        let conflictNote = report.primaryConflicts.isEmpty
            ? ""
            : "Conflict on \(report.primaryConflicts.joined(separator: ", ")) — try F13-F20"
        MenuBar.shared.syncHotkeys(report.config, note: conflictNote)
    }
}

/// Validates, registers Carbon hotkeys (rolling back on primary conflict), and atomically writes `~/.config/owo/hotkeys.json` (0600).
func saveAndReloadHotkeys(_ config: HotkeyConfig) -> Result<HotkeyRegistrationReport, HotkeySaveError> {
    let normalized: HotkeyConfig
    switch validateHotkeyConfig(config) {
    case .success(let valid):
        normalized = valid
    case .failure(let error):
        return .failure(.invalid(error))
    }

    let previousConfig = MenuBar.shared.hotkeys
    guard let report = registerHotkeys(using: normalized) else {
        return .failure(.invalid(.invalidJSON))
    }
    if !report.primaryConflicts.isEmpty {
        _ = registerHotkeys(using: previousConfig)
        return .failure(.registrationConflict(report.primaryConflicts))
    }

    let formatted = formatHotkeyConfig(normalized)
    do {
        try writePrivateFile(formatted, to: hotkeysFile)
    } catch {
        _ = registerHotkeys(using: previousConfig)
        return .failure(.writeFailed("couldn't save \(hotkeysDisplayPath): \(error.localizedDescription)"))
    }

    lastHotkeysFileState = .loaded(formatted)
    let note: String
    if report.modifierConflicts.isEmpty {
        note = "Saved \(normalized.hop) + \(normalized.macros.joined(separator: ", ")) (active immediately)"
    } else {
        note = "Saved, but \(report.modifierConflicts.joined(separator: ", ")) had a modifier-chord conflict — try F13-F20"
    }
    MenuBar.shared.syncHotkeys(normalized, note: note)
    log("saved \(hotkeysDisplayPath) (hop=\(normalized.hop), macros=\(normalized.macros.joined(separator: ",")))")
    return .success(report)
}

/// Verifies `path` is a non-symlink `0600` Unix domain socket owned by the current UID in a safe owned directory.
/// When `requirePrivateParent` is `true`, the parent directory must also be `0700` (no group/other bits).
func isSafeLocalSocket(_ path: String, requirePrivateParent: Bool = false) -> Bool {
    let sunPathCapacity = MemoryLayout.size(ofValue: sockaddr_un().sun_path)
    guard path.utf8.count < sunPathCapacity else { return false }
    let parent = (path as NSString).deletingLastPathComponent
    var parentStat = stat()
    let forbiddenParentBits: mode_t = requirePrivateParent ? 0o077 : 0o022
    guard lstat(parent, &parentStat) == 0,
          (parentStat.st_mode & S_IFMT) == S_IFDIR,
          parentStat.st_uid == getuid(),
          (parentStat.st_mode & forbiddenParentBits) == 0 else {
        return false
    }
    var sockStat = stat()
    guard lstat(path, &sockStat) == 0,
          (sockStat.st_mode & S_IFMT) == S_IFSOCK,
          sockStat.st_uid == getuid(),
          (sockStat.st_mode & 0o077) == 0 else {
        return false
    }
    return true
}

func remainingMs(until deadline: DispatchTime) -> Int32 {
    let now = DispatchTime.now().uptimeNanoseconds
    let end = deadline.uptimeNanoseconds
    if now >= end { return 0 }
    let diffMs = (end - now) / 1_000_000
    return Int32(min(diffMs, UInt64(Int32.max)))
}

func waitSocket(_ fd: Int32, events: Int16, until deadline: DispatchTime) -> Bool {
    var pfd = pollfd(fd: fd, events: events, revents: 0)
    while true {
        let timeout = remainingMs(until: deadline)
        guard timeout > 0 else { return false }
        let rc = Darwin.poll(&pfd, 1, timeout)
        if rc > 0 { return (pfd.revents & (events | Int16(POLLHUP))) != 0 && (pfd.revents & Int16(POLLERR | POLLNVAL)) == 0 }
        if rc < 0 && errno == EINTR { continue }
        return false
    }
}

/// Sends one newline-delimited JSON-RPC 2.0 request to OwO Mux's local `control.sock` within a strict total timeout.
func owoMuxRequest(_ jsonLine: String) -> Data? {
    guard isSafeLocalSocket(owoMuxSocketPath) else { return nil }
    let fd = Darwin.socket(AF_UNIX, SOCK_STREAM, 0)
    guard fd >= 0 else { return nil }
    defer { _ = Darwin.close(fd) }

    var noSigPipe: Int32 = 1
    _ = setsockopt(fd, SOL_SOCKET, SO_NOSIGPIPE, &noSigPipe, socklen_t(MemoryLayout<Int32>.size))

    let flags = fcntl(fd, F_GETFL, 0)
    guard flags >= 0, fcntl(fd, F_SETFL, flags | O_NONBLOCK) == 0 else { return nil }

    var addr = sockaddr_un()
    addr.sun_family = sa_family_t(AF_UNIX)
    let pathBytes = Array(owoMuxSocketPath.utf8CString)
    let sunPathCapacity = MemoryLayout.size(ofValue: addr.sun_path)
    guard pathBytes.count <= sunPathCapacity else { return nil }
    withUnsafeMutableBytes(of: &addr.sun_path) { dst in
        pathBytes.withUnsafeBytes { src in
            dst.copyMemory(from: src)
        }
    }

    let deadline = DispatchTime.now() + .milliseconds(Int(owoMuxTimeoutMs))
    let connectRC = withUnsafePointer(to: &addr) { ptr in
        ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) { sockPtr in
            Darwin.connect(fd, sockPtr, socklen_t(MemoryLayout<sockaddr_un>.size))
        }
    }
    if connectRC != 0 {
        guard errno == EINPROGRESS else { return nil }
        guard waitSocket(fd, events: Int16(POLLOUT), until: deadline) else { return nil }
        var soError: Int32 = 0
        var soLen = socklen_t(MemoryLayout<Int32>.size)
        guard getsockopt(fd, SOL_SOCKET, SO_ERROR, &soError, &soLen) == 0, soError == 0 else { return nil }
    }

    let payload = Array((jsonLine + "\n").utf8)
    var sent = 0
    while sent < payload.count {
        let n = payload.withUnsafeBytes { raw -> Int in
            guard let ptr = raw.baseAddress else { return -1 }
            return Darwin.write(fd, ptr.advanced(by: sent), payload.count - sent)
        }
        if n > 0 {
            sent += n
            continue
        }
        if n < 0 && errno == EINTR { continue }
        if n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK) {
            guard waitSocket(fd, events: Int16(POLLOUT), until: deadline) else { return nil }
            continue
        }
        return nil
    }

    var response = Data()
    var buf = [UInt8](repeating: 0, count: 4096)
    while response.count < maxOwoMuxResponseBytes {
        let n = Darwin.read(fd, &buf, min(buf.count, maxOwoMuxResponseBytes - response.count))
        if n > 0 {
            if let newlineIdx = buf[0..<n].firstIndex(of: 0x0A) {
                response.append(contentsOf: buf[0..<newlineIdx])
                return response
            }
            response.append(contentsOf: buf[0..<n])
            continue
        }
        if n == 0 {
            return response.isEmpty ? nil : response
        }
        if errno == EINTR { continue }
        if errno == EAGAIN || errno == EWOULDBLOCK {
            guard waitSocket(fd, events: Int16(POLLIN), until: deadline) else { return nil }
            continue
        }
        return nil
    }
    return nil
}

/// Probes OwO Mux over `control.sock` within `<= 500 ms` to detect open sessions and `needs_attention` state.
func probeOwoMux() -> (live: Bool, hasAttention: Bool) {
    let request = #"{"jsonrpc":"2.0","id":1,"method":"ctl/call","params":{"name":"list_sessions","arguments":{}}}"#
    guard let reply = owoMuxRequest(request) else { return (false, false) }
    return parseOwoMuxSessionsResponse(reply, expectedId: 1)
}

func dispatchOwoMuxNextAttention(fallbackToCycle: Bool = true) {
    let req = #"{"jsonrpc":"2.0","id":1,"method":"ctl/call","params":{"name":"focus_next_attention","arguments":{}}}"#
    guard let reply = owoMuxRequest(req) else {
        log("owo-mux focus_next_attention request did not complete")
        return
    }
    if parseOwoMuxFocusResult(reply, expectedId: 1) {
        return
    }
    if fallbackToCycle {
        // Attention cleared between probe and dispatch; cycle to the next OwO Mux session.
        dispatchOwoMuxCycleNext()
    } else {
        log("owo-mux focus_next_attention found no attention/error session to focus")
    }
}

func dispatchOwoMuxCycleNext() {
    let req = #"{"jsonrpc":"2.0","id":1,"method":"ctl/call","params":{"name":"cycle_session","arguments":{"direction":"next"}}}"#
    guard let reply = owoMuxRequest(req) else {
        log("owo-mux cycle_session request did not complete")
        return
    }
    if parseOwoMuxResult(reply, expectedId: 1) == nil {
        log("owo-mux cycle_session returned an error response")
    }
}

// Fallback AppleScripts for iTerm2 and Ghostty when OwO Mux is not running.
let scripts: [String: (list: String, focus: (String) -> String)] = [
    "com.googlecode.iterm2": (list: """
        set sep to character id 9
        tell application id "com.googlecode.iterm2"
            set out to ""
            repeat with w in windows
                set flags to ""
                if miniaturized of w then set flags to "minimized"
                if is hotkey window of w then set flags to flags & " dropdown"
                set wid to id of w
                repeat with t in tabs of w
                    set ti to «property Indx» of t
                    set pane to 0
                    repeat with s in sessions of t
                        set pane to pane + 1
                        set out to out & "session" & sep & wid & sep & ti & sep & pane & sep & (id of s) & sep & flags & linefeed
                    end repeat
                end repeat
            end repeat
            try
                set out to out & "current" & sep & (id of current session of current window) & linefeed
            end try
            return out
        end tell
        """,
        focus: { id in """
        tell application id "com.googlecode.iterm2"
            repeat with w in (get windows)
                repeat with t in (get tabs of w)
                    repeat with s in (get sessions of t)
                        if id of s is \(quoted(id)) then
                            select s
                            select t
                            select w
                            activate
                            return
                        end if
                    end repeat
                end repeat
            end repeat
        end tell
        """ }),
    "com.mitchellh.ghostty": (list: """
        set sep to character id 9
        tell application id "com.mitchellh.ghostty"
            set out to ""
            repeat with w in windows
                set wid to id of w
                repeat with t in tabs of w
                    set ti to index of t
                    set pane to 0
                    repeat with s in terminals of t
                        set pane to pane + 1
                        set out to out & "session" & sep & wid & sep & ti & sep & pane & sep & (id of s) & sep & linefeed
                    end repeat
                end repeat
            end repeat
            try
                set out to out & "current" & sep & (id of focused terminal of selected tab of front window) & linefeed
            end try
            return out
        end tell
        """,
        focus: { id in """
        tell application id "com.mitchellh.ghostty"
            focus terminal id \(quoted(id))
            activate
        end tell
        """ }),
]

var lastTerminal: String?
NSWorkspace.shared.notificationCenter.addObserver(forName: NSWorkspace.didActivateApplicationNotification, object: nil, queue: .main) { note in
    let app = (note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication)?.bundleIdentifier
    if let app, terminals.contains(app) { lastTerminal = app }
}

func pressed(_ key: Key) {
    if Setup.shared.isOpen { return Setup.shared.saw(key.description) }
    if key != .cycle {
        switch readBoundedFile() {
        case .loaded(let text):
            return act(decide(key, actionWorld(text)), key)
        case .missing:
            return act(decide(key, actionWorld(nil)), key)
        case .unusable(let reason):
            return act(.nothing(reason), key)
        }
    }

    var world = World()
    let mux = probeOwoMux()
    world.owoMuxLive = mux.live
    world.owoMuxHasAttention = mux.hasAttention

    if !mux.live {
        world.frontmost = NSWorkspace.shared.frontmostApplication?.bundleIdentifier
        world.lastTerminal = lastTerminal
        for app in terminals where !NSRunningApplication.runningApplications(withBundleIdentifier: app).isEmpty {
            if let spec = scripts[app] {
                world.listings[app] = applescript(spec.list)
            }
        }
    }
    act(decide(key, world), key)
}

func actionWorld(_ actions: String?) -> World {
    World(actions: actions, folder: owoFolder, home: NSHomeDirectory()) { path in
        var isDir: ObjCBool = false
        guard FileManager.default.fileExists(atPath: path, isDirectory: &isDir), !isDir.boolValue else { return .missing }
        return FileManager.default.isExecutableFile(atPath: path) ? .executable : .plain
    }
}

func act(_ effect: Effect, _ key: Key) {
    switch effect {
    case .type(let text):
        log("\(key): typing \(text.count) characters")
        typeText(text)
    case .run(let command):
        log("\(key): running configured command")
        launch("/bin/sh", ["-c", command])
    case .script(let runner, let path):
        log("\(key): running \(path)" + (runner.map { " with \($0)" } ?? ""))
        if let runner { launch(runner, [path]) } else { launch(path, []) }
    case .owoMuxNextAttention:
        log("\(key): focusing next-attention session in OwO Mux")
        dispatchOwoMuxNextAttention(fallbackToCycle: key == .cycle)
    case .owoMuxCycleNext:
        log("\(key): cycling to next session in OwO Mux")
        dispatchOwoMuxCycleNext()
    case .focus(let app, let session):
        log("\(key): focusing Session \(session) in \(app)")
        if let spec = scripts[app] {
            applescript(spec.focus(session))
        }
    case .activate(let app):
        log("\(key): activating \(app)")
        applescript("tell application id \(quoted(app)) to activate")
    case .nothing(let why):
        log("\(key): nothing, \(why)")
    }
}

@discardableResult
func applescript(_ source: String, timeout: Int = 2) -> String? {
    var error: NSDictionary?
    guard let script = NSAppleScript(source: "with timeout of \(timeout) seconds\n\(source)\nend timeout") else { return nil }
    let result = script.executeAndReturnError(&error)
    if let error {
        log("AppleScript failed: \(error[NSAppleScript.errorMessage] ?? error)")
        return nil
    }
    return result.stringValue
}

func quoted(_ text: String) -> String {
    "\"" + text.replacingOccurrences(of: "\\", with: "\\\\").replacingOccurrences(of: "\"", with: "\\\"") + "\""
}

func typeText(_ text: String) {
    guard AXIsProcessTrusted() else {
        return log("can't type without Accessibility; enable OwO Helper in System Settings")
    }
    let source = CGEventSource(stateID: .privateState)
    for character in text {
        let units = Array(String(character).utf16)
        for down in [true, false] {
            let event = CGEvent(keyboardEventSource: source, virtualKey: 0, keyDown: down)
            event?.flags = []
            event?.keyboardSetUnicodeString(stringLength: units.count, unicodeString: units)
            event?.post(tap: .cgSessionEventTap)
        }
    }
}

func launch(_ program: String, _ arguments: [String]) {
    do { _ = try Process.run(URL(fileURLWithPath: program), arguments: arguments) }
    catch { log("couldn't run \(program): \(error)") }
}

// Register Carbon global hotkeys (zero Accessibility required for detection).
var pressedSpec = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
let handlerStatus = InstallEventHandler(GetApplicationEventTarget(), { _, event, _ in
    var id = EventHotKeyID()
    let status = GetEventParameter(
        event,
        EventParamName(kEventParamDirectObject),
        EventParamType(typeEventHotKeyID),
        nil,
        MemoryLayout<EventHotKeyID>.size,
        nil,
        &id
    )
    let index = Int(id.id)
    guard status == noErr, id.signature == owoHotKeySignature, registeredKeys.indices.contains(index) else { return noErr }
    pressed(registeredKeys[index].key)
    return noErr
}, 1, &pressedSpec, nil, nil)
if handlerStatus != noErr {
    log("couldn't install Carbon hotkey handler (error \(handlerStatus))")
}

let initialHotkeys = loadHotkeyConfigFromDisk()
lastHotkeysFileState = initialHotkeys.fileState
var startupHotkeyNote = ""
if let warning = initialHotkeys.warning {
    log("ignoring \(hotkeysDisplayPath): \(warning); using defaults (\(HotkeyConfig.default.hop) / \(HotkeyConfig.default.macros.joined(separator: ",")))")
    startupHotkeyNote = "Ignored \(hotkeysDisplayPath): \(warning)"
}
if let report = registerHotkeys(using: initialHotkeys.config) {
    if startupHotkeyNote.isEmpty && !report.primaryConflicts.isEmpty {
        startupHotkeyNote = "Couldn't claim \(report.primaryConflicts.joined(separator: ", ")) (held by another app) — try F13-F20"
    }
    MenuBar.shared.syncHotkeys(report.config, note: startupHotkeyNote)
}

if !AXIsProcessTrusted() {
    log("no Accessibility permission yet; enable OwO Helper in System Settings so Macro keys can type")
    if Setup.shared.done {
        AXIsProcessTrustedWithOptions([kAXTrustedCheckOptionPrompt.takeUnretainedValue(): true] as CFDictionary)
    }
}
log("up and listening")
NSApplication.shared.delegate = Setup.shared
NSApplication.shared.run()

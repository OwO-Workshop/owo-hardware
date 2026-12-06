import { OWO_PAD_VIAL_USAGE, OWO_PAD_VIAL_USAGE_PAGE } from "@owo-terminal/protocol";

export const VIA_HID_REPORT_BYTE_LENGTH = 32;

export type OwOControlCaller = (
  endpoint: string,
  body?: unknown,
  options?: { readonly method?: string },
) => Promise<unknown>;

interface GlobalOwOUIHost {
  readonly OwOUI?: {
    readonly call?: OwOControlCaller;
    readonly transport?: () => string;
  };
}

export interface BrowserHidDeviceLike {
  readonly productName?: string;
  readonly opened: boolean;
  open(): Promise<void>;
  close(): Promise<void>;
  sendReport(reportId: number, data: BufferSource): Promise<void>;
  addEventListener(type: "inputreport", listener: (event: { data: DataView }) => void): void;
  removeEventListener(type: "inputreport", listener: (event: { data: DataView }) => void): void;
}

export interface BrowserHidNavigatorLike {
  hid?: {
    requestDevice(options: {
      filters: Array<{ usagePage: number; usage: number }>;
    }): Promise<BrowserHidDeviceLike[]>;
    addEventListener?(
      type: "disconnect",
      listener: (event: { device: BrowserHidDeviceLike }) => void,
    ): void;
    removeEventListener?(
      type: "disconnect",
      listener: (event: { device: BrowserHidDeviceLike }) => void,
    ): void;
  };
}

export type PadHidConnectResult =
  | { readonly ok: true; readonly deviceName: string }
  | { readonly ok: false; readonly message: string };

/**
 * Transport interface abstracting Vial Raw HID (0xFF60 / 0x61) I/O across
 * Chromium WebHID (`WebHidTransport`) and `owo-control`'s `/api/svc/hw-broker/*`
 * proxy (`BrokerTransport`, used inside Mux WKWebView where WebHID is absent).
 */
export interface PadHidTransport {
  readonly mode: "webhid" | "broker";
  isAvailable(): boolean;
  isOpen(): boolean;
  connect(): Promise<PadHidConnectResult>;
  disconnect(): Promise<void>;
  sendReport(packet: Uint8Array<ArrayBuffer>): Promise<void>;
  transactReport(
    packet: Uint8Array<ArrayBuffer>,
    match: (data: DataView) => boolean,
    timeoutMs: number,
  ): Promise<DataView>;
  onInputReport(listener: (data: DataView) => void): () => void;
  onDisconnect(listener: () => void): () => void;
}

export function isWebHidSupported(): boolean {
  if (typeof navigator === "undefined") {
    return false;
  }
  return Boolean((navigator as unknown as BrowserHidNavigatorLike).hid);
}

export function getGlobalOwOUICaller(): OwOControlCaller | null {
  const host = globalThis as unknown as GlobalOwOUIHost;
  return typeof host.OwOUI?.call === "function" ? host.OwOUI.call : null;
}

interface PendingHidWaiter {
  readonly match: (data: DataView) => boolean;
  readonly resolve: (data: DataView) => void;
  readonly reject: (error: Error) => void;
  readonly timer: ReturnType<typeof setTimeout>;
}

/** Browser WebHID transport for OwO Pad Vial Raw HID (0xFF60 / 0x61). */
export class WebHidTransport implements PadHidTransport {
  public readonly mode = "webhid" as const;
  private hidDevice: BrowserHidDeviceLike | null = null;
  private inputReportHandler: ((event: { data: DataView }) => void) | null = null;
  private hidDisconnectHandler: ((event: { device: BrowserHidDeviceLike }) => void) | null = null;
  private readonly inputListeners = new Set<(data: DataView) => void>();
  private readonly disconnectListeners = new Set<() => void>();
  private readonly pendingWaiters = new Set<PendingHidWaiter>();

  public isAvailable(): boolean {
    return isWebHidSupported();
  }

  public isOpen(): boolean {
    return Boolean(this.hidDevice?.opened);
  }

  public onInputReport(listener: (data: DataView) => void): () => void {
    this.inputListeners.add(listener);
    return () => {
      this.inputListeners.delete(listener);
    };
  }

  public onDisconnect(listener: () => void): () => void {
    this.disconnectListeners.add(listener);
    return () => {
      this.disconnectListeners.delete(listener);
    };
  }

  public handleInputReport(data: DataView): void {
    for (const waiter of this.pendingWaiters) {
      if (waiter.match(data)) {
        clearTimeout(waiter.timer);
        this.pendingWaiters.delete(waiter);
        waiter.resolve(data);
        return;
      }
    }
    for (const listener of this.inputListeners) {
      listener(data);
    }
  }

  public async connect(): Promise<PadHidConnectResult> {
    const hidApi =
      typeof navigator !== "undefined"
        ? (navigator as unknown as BrowserHidNavigatorLike).hid
        : undefined;
    if (!hidApi) {
      return {
        ok: false,
        message: "WebHID is unavailable in this browser. Use Chromium for live Vial WebHID configuration.",
      };
    }

    try {
      const devices = await hidApi.requestDevice({
        filters: [{ usagePage: OWO_PAD_VIAL_USAGE_PAGE, usage: OWO_PAD_VIAL_USAGE }],
      });
      const selected = devices[0];
      if (!selected) {
        return { ok: false, message: "No OwO Pad Vial HID device selected." };
      }

      if (selected === this.hidDevice && selected.opened) {
        return { ok: true, deviceName: selected.productName || "OwO Pad (Vial WebHID)" };
      }

      if (!selected.opened) {
        await selected.open();
      }
      await this.closeExistingDevice();
      this.hidDevice = selected;

      const onReport = (event: { data: DataView }): void => {
        this.handleInputReport(event.data);
      };
      this.inputReportHandler = onReport;
      selected.addEventListener("inputreport", onReport);

      if (typeof hidApi.addEventListener === "function") {
        const onHidDisconnect = (event: { device: BrowserHidDeviceLike }): void => {
          if (event.device === this.hidDevice) {
            this.detachListeners();
            for (const listener of this.disconnectListeners) {
              listener();
            }
          }
        };
        this.hidDisconnectHandler = onHidDisconnect;
        hidApi.addEventListener("disconnect", onHidDisconnect);
      }

      return { ok: true, deviceName: selected.productName || "OwO Pad (Vial WebHID)" };
    } catch (connectError) {
      const message = connectError instanceof Error ? connectError.message : String(connectError);
      return { ok: false, message };
    }
  }

  public async disconnect(): Promise<void> {
    await this.closeExistingDevice();
  }

  public async sendReport(packet: Uint8Array<ArrayBuffer>): Promise<void> {
    const device = this.hidDevice;
    if (!device || !device.opened) {
      throw new Error("OwO Pad WebHID device is not open.");
    }
    await device.sendReport(0, packet);
  }

  public async transactReport(
    packet: Uint8Array<ArrayBuffer>,
    match: (data: DataView) => boolean,
    timeoutMs: number,
  ): Promise<DataView> {
    const device = this.hidDevice;
    if (!device || !device.opened) {
      throw new Error("OwO Pad WebHID device is not open.");
    }

    const responsePromise = new Promise<DataView>((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pendingWaiters.delete(waiter);
        reject(new Error(`VIA HID command 0x${(packet[0] ?? 0).toString(16)} timed out`));
      }, timeoutMs);
      const waiter: PendingHidWaiter = { match, resolve, reject, timer };
      this.pendingWaiters.add(waiter);
    });

    try {
      await device.sendReport(0, packet);
    } catch (sendError) {
      const errObj = sendError instanceof Error ? sendError : new Error(String(sendError));
      for (const waiter of this.pendingWaiters) {
        if (waiter.match === match) {
          clearTimeout(waiter.timer);
          this.pendingWaiters.delete(waiter);
          waiter.reject(errObj);
        }
      }
    }
    return responsePromise;
  }

  private rejectAllPendingWaiters(reason: string): void {
    const error = new Error(reason);
    for (const waiter of this.pendingWaiters) {
      clearTimeout(waiter.timer);
      waiter.reject(error);
    }
    this.pendingWaiters.clear();
  }

  private detachListeners(): void {
    this.rejectAllPendingWaiters("OwO Pad WebHID disconnected");
    if (this.hidDevice && this.inputReportHandler) {
      this.hidDevice.removeEventListener("inputreport", this.inputReportHandler);
    }
    if (this.hidDisconnectHandler && typeof navigator !== "undefined") {
      const hidApi = (navigator as unknown as BrowserHidNavigatorLike).hid;
      hidApi?.removeEventListener?.("disconnect", this.hidDisconnectHandler);
    }
    this.hidDevice = null;
    this.inputReportHandler = null;
    this.hidDisconnectHandler = null;
  }

  private async closeExistingDevice(): Promise<void> {
    const existing = this.hidDevice;
    this.detachListeners();
    if (existing && existing.opened) {
      try {
        await existing.close();
      } catch {
        // Ignore OS teardown errors if HID keypad was unplugged.
      }
    }
  }
}

export interface BrokerTransportOptions {
  readonly call?: OwOControlCaller;
  readonly basePath?: string;
}

function unwrapBrokerRecord(raw: unknown): Record<string, unknown> {
  if (!raw || typeof raw !== "object") {
    return {};
  }
  const obj = raw as Record<string, unknown>;
  if (obj.result && typeof obj.result === "object" && !Array.isArray(obj.result)) {
    return obj.result as Record<string, unknown>;
  }
  return obj;
}

function parseBrokerReportBytes(record: Record<string, unknown>): DataView | null {
  const raw = record.response ?? record.report ?? record.data;
  if (raw instanceof Uint8Array) {
    return new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
  }
  if (Array.isArray(raw)) {
    const bytes = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i += 1) {
      const value = raw[i];
      if (typeof value !== "number" || !Number.isInteger(value) || value < 0 || value > 255) {
        return null;
      }
      bytes[i] = value;
    }
    return new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  }
  return null;
}

function formatBrokerApprovalMessage(record: Record<string, unknown>): string | null {
  if (record.approval_required !== true && record.status !== "approval_required") {
    return null;
  }
  const detail =
    typeof record.message === "string" && record.message.trim().length > 0
      ? record.message.trim()
      : "OwO Pad write requires human approval in OwO Control.";
  const approvalId =
    typeof record.approval_id === "string" && record.approval_id.trim().length > 0
      ? ` (approval ${record.approval_id.trim()})`
      : "";
  return `${detail}${approvalId}`;
}

/**
 * `owo-hw-broker` Vial HID transport routed through `owo-control`'s
 * `/api/svc/hw-broker/*` RPC proxy (`OwOUI.call`). Used automatically when
 * WebHID is unavailable (e.g. `WKWebView` inside OwO Mux).
 */
export class BrokerTransport implements PadHidTransport {
  public readonly mode = "broker" as const;
  private readonly injectedCaller: OwOControlCaller | undefined;
  private readonly basePath: string;
  private openState = false;
  private readonly inputListeners = new Set<(data: DataView) => void>();
  private readonly disconnectListeners = new Set<() => void>();

  public constructor(options: BrokerTransportOptions = {}) {
    this.injectedCaller = options.call;
    this.basePath = (options.basePath ?? "/api/svc/hw-broker").replace(/\/+$/, "");
  }

  public isAvailable(): boolean {
    if (this.injectedCaller) {
      return true;
    }
    const host = globalThis as unknown as GlobalOwOUIHost;
    if (typeof host.OwOUI?.call !== "function") {
      return false;
    }
    if (typeof host.OwOUI.transport === "function" && host.OwOUI.transport() === "offline") {
      return false;
    }
    return true;
  }

  public isOpen(): boolean {
    return this.openState;
  }

  public onInputReport(listener: (data: DataView) => void): () => void {
    this.inputListeners.add(listener);
    return () => {
      this.inputListeners.delete(listener);
    };
  }

  public onDisconnect(listener: () => void): () => void {
    this.disconnectListeners.add(listener);
    return () => {
      this.disconnectListeners.delete(listener);
    };
  }

  public async connect(): Promise<PadHidConnectResult> {
    const caller = this.resolveCaller();
    if (!caller) {
      return {
        ok: false,
        message: "owo-hw-broker transport is unavailable outside owo ui hardware.",
      };
    }

    try {
      const raw = await caller(`${this.basePath}/vial.status`, {});
      const record = unwrapBrokerRecord(raw);
      if (record.connected === false) {
        this.openState = false;
        const reason =
          typeof record.message === "string" && record.message.trim().length > 0
            ? record.message.trim()
            : "No OwO Pad detected by owo-hw-broker.";
        return { ok: false, message: reason };
      }
      this.openState = true;
      const deviceName =
        typeof record.device_name === "string" && record.device_name.trim().length > 0
          ? record.device_name.trim()
          : "OwO Pad (owo-hw-broker)";
      return { ok: true, deviceName };
    } catch (connectError) {
      this.openState = false;
      const message = connectError instanceof Error ? connectError.message : String(connectError);
      return { ok: false, message: `owo-hw-broker connect failed: ${message}` };
    }
  }

  public async disconnect(): Promise<void> {
    this.openState = false;
  }

  public async sendReport(packet: Uint8Array<ArrayBuffer>): Promise<void> {
    const reply = await this.dispatchBrokerHid(packet);
    if (reply) {
      for (const listener of this.inputListeners) {
        listener(reply);
      }
    }
  }

  public async transactReport(
    packet: Uint8Array<ArrayBuffer>,
    match: (data: DataView) => boolean,
    timeoutMs: number,
  ): Promise<DataView> {
    let timer: ReturnType<typeof setTimeout> | null = null;
    try {
      const timeoutPromise = new Promise<never>((_resolve, reject) => {
        timer = setTimeout(() => {
          reject(new Error(`Broker Vial HID command 0x${(packet[0] ?? 0).toString(16)} timed out`));
        }, timeoutMs);
      });
      const reply = await Promise.race([this.dispatchBrokerHid(packet), timeoutPromise]);
      if (!reply) {
        throw new Error(`Broker Vial HID command 0x${(packet[0] ?? 0).toString(16)} returned no report bytes.`);
      }
      if (!match(reply)) {
        throw new Error(`Broker Vial HID command 0x${(packet[0] ?? 0).toString(16)} returned mismatched report.`);
      }
      return reply;
    } finally {
      if (timer !== null) {
        clearTimeout(timer);
      }
    }
  }

  private resolveCaller(): OwOControlCaller | null {
    return this.injectedCaller ?? getGlobalOwOUICaller();
  }

  private async dispatchBrokerHid(packet: Uint8Array<ArrayBuffer>): Promise<DataView | null> {
    if (!this.openState) {
      throw new Error("OwO Pad broker transport is not connected.");
    }
    if (packet.byteLength !== VIA_HID_REPORT_BYTE_LENGTH) {
      throw new Error(
        `Invalid VIA HID report length ${packet.byteLength}; expected ${VIA_HID_REPORT_BYTE_LENGTH} bytes.`,
      );
    }
    const caller = this.resolveCaller();
    if (!caller) {
      throw new Error("owo-hw-broker caller is unavailable.");
    }

    const raw = await caller(`${this.basePath}/vial.raw_hid`, {
      report: Array.from(packet),
    });
    const record = unwrapBrokerRecord(raw);
    const approvalError = formatBrokerApprovalMessage(record);
    if (approvalError) {
      throw new Error(approvalError);
    }
    return parseBrokerReportBytes(record);
  }
}

/**
 * Picks `WebHidTransport` when browser WebHID (`navigator.hid`) is available,
 * and falls back automatically to `BrokerTransport` (`/api/svc/hw-broker/*`)
 * in WKWebView / non-WebHID environments.
 */
export function createDefaultPadHidTransport(options?: BrokerTransportOptions): PadHidTransport {
  if (isWebHidSupported()) {
    return new WebHidTransport();
  }
  return new BrokerTransport(options);
}

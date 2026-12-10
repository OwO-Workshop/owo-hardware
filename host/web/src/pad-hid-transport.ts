import { OWO_PAD_VIAL_USAGE, OWO_PAD_VIAL_USAGE_PAGE } from "@owo-workshop/protocol";
import {
  invokeHardwareTool,
  unwrapControlRecord,
  type HardwareApprovalHandler,
  type OwOControlCaller,
} from "./hardware-approval.js";

export { unwrapControlRecord, type OwOControlCaller };

const VIA_HID_REPORT_BYTE_LENGTH = 32;
const VIA_CMD_GET_KEYBOARD_VALUE = 0x02;
const VIA_KB_VALUE_SWITCH_MATRIX_STATE = 0x03;
const VIA_CMD_SET_KEYCODE = 0x05;
const VIA_CMD_LIGHTING_SET_VALUE = 0x07;
const VIA_CMD_LIGHTING_GET_VALUE = 0x08;
const VIA_CMD_EEPROM_RESET = 0x0a;
const VIA_CMD_MACRO_GET_BUFFER_SIZE = 0x0d;
const VIA_CMD_MACRO_GET_BUFFER = 0x0e;
const VIA_CMD_MACRO_SET_BUFFER = 0x0f;
const VIALRGB_CMD_MODE = 0x41;
const VIAL_RESET_EEPROM_CONFIRM = "RESET_EEPROM";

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
  | { readonly ok: true; readonly deviceName: string; readonly reusedExisting?: boolean }
  | { readonly ok: false; readonly message: string };

/**
 * Transport interface abstracting Vial Raw HID (0xFF60 / 0x61) I/O across
 * Chromium WebHID (`WebHidTransport`) and `owo-control`'s `/api/svc/hardware/vial_*`
 * proxy (`BrokerTransport`, used inside Mux WKWebView where WebHID is absent).
 */
export interface PadHidTransport {
  readonly mode: "webhid" | "broker";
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
        return {
          ok: true,
          deviceName: selected.productName || "OwO Pad (Vial WebHID)",
          reusedExisting: true,
        };
      }

      if (this.hidDevice === selected) {
        this.detachListeners();
      } else {
        await this.closeExistingDevice();
      }
      if (!selected.opened) {
        await selected.open();
      }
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
  readonly onApproval?: HardwareApprovalHandler;
}

export interface BrokerVialKeymapReadResult {
  readonly layer?: number;
  readonly row?: number;
  readonly col?: number;
  readonly keycode?: number;
  readonly offset?: number;
  readonly size?: number;
  readonly data?: readonly number[];
}

export interface BrokerVialMacroBufferResult {
  readonly bufferSize: number;
  readonly offset: number;
  readonly data: Uint8Array;
}

function extractDeviceName(record: Record<string, unknown>): string {
  const deviceObj =
    record.device && typeof record.device === "object" && !Array.isArray(record.device)
      ? (record.device as Record<string, unknown>)
      : null;
  for (const candidate of [
    deviceObj?.product_name,
    deviceObj?.product,
    deviceObj?.name,
    record.device_name,
    record.device,
  ]) {
    if (typeof candidate === "string" && candidate.trim().length > 0) {
      return candidate.trim();
    }
  }
  return "OwO Pad (owo-hw-broker)";
}

function parseByteArray(raw: unknown): Uint8Array {
  if (raw instanceof Uint8Array) {
    return raw;
  }
  if (!Array.isArray(raw)) {
    throw new Error("owo-hw-broker returned missing or non-array Vial macro buffer data.");
  }
  const bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i += 1) {
    const val = raw[i];
    if (typeof val !== "number" || !Number.isInteger(val) || val < 0 || val > 255) {
      throw new Error(`owo-hw-broker returned invalid byte at macro buffer index ${i}.`);
    }
    bytes[i] = val;
  }
  return bytes;
}

/**
 * `owo-hw-broker` Vial HID transport routed through `owo-control`'s canonical
 * `/api/svc/hardware/vial_*` RPC proxy (`OwOUI.call`) with Pillar 5 Micro-Approval support.
 * Used automatically when WebHID is unavailable (e.g. `WKWebView` inside OwO Mux).
 */
export class BrokerTransport implements PadHidTransport {
  public readonly mode = "broker" as const;
  private readonly injectedCaller: OwOControlCaller | undefined;
  private readonly onApproval: HardwareApprovalHandler | undefined;
  private openState = false;
  private layerCount: number | null = null;
  private readonly inputListeners = new Set<(data: DataView) => void>();

  public constructor(options: BrokerTransportOptions = {}) {
    this.injectedCaller = options.call;
    this.onApproval = options.onApproval;
  }

  public isOpen(): boolean {
    return this.openState;
  }

  public getLayerCountCache(): number | null {
    return this.layerCount;
  }

  public onInputReport(listener: (data: DataView) => void): () => void {
    this.inputListeners.add(listener);
    return () => {
      this.inputListeners.delete(listener);
    };
  }

  public onDisconnect(_listener: () => void): () => void {
    return () => {};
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
      const versionRecord = await invokeHardwareTool({
        caller,
        action: "vial_get_protocol_version",
        payload: {},
        onApproval: this.onApproval,
      });
      if (versionRecord.ok === false || versionRecord.connected === false) {
        this.openState = false;
        const reason =
          typeof versionRecord.message === "string" && versionRecord.message.trim().length > 0
            ? versionRecord.message.trim()
            : "No OwO Pad detected by owo-hw-broker.";
        return { ok: false, message: reason };
      }
      const layerRecord = await invokeHardwareTool({
        caller,
        action: "vial_get_layer_count",
        payload: {},
        onApproval: this.onApproval,
      });
      this.layerCount =
        typeof layerRecord.layer_count === "number" && Number.isInteger(layerRecord.layer_count)
          ? layerRecord.layer_count
          : null;
      this.openState = true;
      return { ok: true, deviceName: extractDeviceName(versionRecord) };
    } catch (connectError) {
      this.openState = false;
      const message = connectError instanceof Error ? connectError.message : String(connectError);
      return { ok: false, message: `owo-hw-broker connect failed: ${message}` };
    }
  }

  public async disconnect(): Promise<void> {
    this.openState = false;
    this.layerCount = null;
  }

  public async getLayerCount(): Promise<number> {
    const record = await this.invokeConnected("vial_get_layer_count", {});
    if (typeof record.layer_count !== "number" || !Number.isInteger(record.layer_count) || record.layer_count < 0) {
      throw new Error("owo-hw-broker returned missing or invalid Vial layer_count.");
    }
    this.layerCount = record.layer_count;
    return record.layer_count;
  }

  public async getKeymap(
    params:
      | { readonly layer: number; readonly row: number; readonly col: number }
      | { readonly offset?: number; readonly size: number },
  ): Promise<BrokerVialKeymapReadResult> {
    const record = await this.invokeConnected("vial_get_keymap", { ...params });
    return {
      layer: typeof record.layer === "number" ? record.layer : undefined,
      row: typeof record.row === "number" ? record.row : undefined,
      col: typeof record.col === "number" ? record.col : undefined,
      keycode: typeof record.keycode === "number" ? record.keycode : undefined,
      offset: typeof record.offset === "number" ? record.offset : undefined,
      size: typeof record.size === "number" ? record.size : undefined,
      data: Array.isArray(record.data) ? (record.data as number[]) : undefined,
    };
  }

  public async getMacroBuffer(params?: {
    readonly offset?: number;
    readonly size?: number;
  }): Promise<BrokerVialMacroBufferResult> {
    const payload: Record<string, unknown> = {};
    if (params?.offset !== undefined) {
      payload.offset = params.offset;
    }
    if (params?.size !== undefined) {
      payload.size = params.size;
    }
    const record = await this.invokeConnected("vial_get_macro_buffer", payload);
    const data = parseByteArray(record.data);
    const bufferSize =
      typeof record.buffer_size === "number" && Number.isInteger(record.buffer_size)
        ? record.buffer_size
        : data.length;
    const offset = typeof record.offset === "number" ? record.offset : (params?.offset ?? 0);
    return { bufferSize, offset, data };
  }

  public async setKeymap(params: {
    readonly layer: number;
    readonly row: number;
    readonly col: number;
    readonly keycode: number;
  }): Promise<Record<string, unknown>> {
    return this.invokeConnected("vial_set_keymap", {
      layer: params.layer,
      row: params.row,
      col: params.col,
      keycode: params.keycode,
    });
  }

  public async setMacroBuffer(params: {
    readonly offset?: number;
    readonly data: readonly number[];
  }): Promise<Record<string, unknown>> {
    const payload: Record<string, unknown> = { data: Array.from(params.data) };
    if (params.offset !== undefined) {
      payload.offset = params.offset;
    }
    return this.invokeConnected("vial_set_macro_buffer", payload);
  }

  public async resetEeprom(): Promise<Record<string, unknown>> {
    return this.invokeConnected("vial_reset_eeprom", { confirm: VIAL_RESET_EEPROM_CONFIRM });
  }

  public async getSwitchMatrix(): Promise<{ readonly mask: number; readonly data: Uint8Array }> {
    const record = await this.invokeConnected("vial_get_switch_matrix", {});
    if (Array.isArray(record.data)) {
      const data = parseByteArray(record.data);
      return { mask: data[0] ?? 0, data };
    }
    if (typeof record.mask === "number" && Number.isInteger(record.mask)) {
      const mask = record.mask & 0xff;
      return { mask, data: new Uint8Array([mask]) };
    }
    if (typeof record.row0_mask === "number" && Number.isInteger(record.row0_mask)) {
      const mask = record.row0_mask & 0xff;
      return { mask, data: new Uint8Array([mask]) };
    }
    if (Array.isArray(record.pressed_keys)) {
      let mask = 0;
      for (let i = 0; i < Math.min(record.pressed_keys.length, 8); i += 1) {
        if (record.pressed_keys[i]) {
          mask |= 1 << i;
        }
      }
      return { mask, data: new Uint8Array([mask]) };
    }
    throw new Error("owo-hw-broker returned missing or invalid Vial switch matrix payload.");
  }

  public async getKeyboardValue(valueId: number): Promise<Uint8Array> {
    const record = await this.invokeConnected("vial_get_keyboard_value", { value_id: valueId });
    if (Array.isArray(record.data)) {
      return parseByteArray(record.data);
    }
    if (typeof record.value === "number" && Number.isInteger(record.value)) {
      return new Uint8Array([record.value & 0xff]);
    }
    return new Uint8Array(0);
  }

  public async setLightingValue(params: {
    readonly subcmd: number;
    readonly data: readonly number[];
    readonly effectId?: number;
    readonly speed?: number;
    readonly hue?: number;
    readonly sat?: number;
    readonly val?: number;
  }): Promise<Record<string, unknown>> {
    const payload: Record<string, unknown> = {
      subcmd: params.subcmd,
      data: Array.from(params.data),
    };
    if (params.effectId !== undefined) payload.effect_id = params.effectId;
    if (params.speed !== undefined) payload.speed = params.speed;
    if (params.hue !== undefined) payload.hue = params.hue;
    if (params.sat !== undefined) payload.sat = params.sat;
    if (params.val !== undefined) payload.val = params.val;
    return this.invokeConnected("vial_set_lighting_value", payload);
  }

  public async getLightingValue(params: {
    readonly subcmd: number;
    readonly data?: readonly number[];
  }): Promise<Uint8Array> {
    const payload: Record<string, unknown> = { subcmd: params.subcmd };
    if (params.data !== undefined && params.data.length > 0) {
      payload.data = Array.from(params.data);
    }
    const record = await this.invokeConnected("vial_get_lighting_value", payload);
    if (Array.isArray(record.data)) {
      return parseByteArray(record.data);
    }
    if (
      typeof record.effect_id === "number" &&
      typeof record.speed === "number" &&
      typeof record.hue === "number" &&
      typeof record.sat === "number" &&
      typeof record.val === "number"
    ) {
      return new Uint8Array([
        record.effect_id & 0xff,
        (record.effect_id >>> 8) & 0xff,
        record.speed & 0xff,
        record.hue & 0xff,
        record.sat & 0xff,
        record.val & 0xff,
      ]);
    }
    return new Uint8Array(0);
  }

  public async sendReport(packet: Uint8Array<ArrayBuffer>): Promise<void> {
    const reply = await this.dispatchViaPacket(packet);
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
      const dispatchPromise = this.dispatchViaPacket(packet);
      // Surface late broker rejections after timeout so transport faults are never silently dropped (RULE-025).
      dispatchPromise.catch((err: unknown) => {
        const reason = err instanceof Error ? err.message : String(err);
        console.warn(
          `[owo-pad-hid] late broker rejection for command 0x${(packet[0] ?? 0).toString(16)}: ${reason}`,
        );
      });
      const timeoutPromise = new Promise<never>((_resolve, reject) => {
        timer = setTimeout(() => {
          reject(new Error(`Broker Vial HID command 0x${(packet[0] ?? 0).toString(16)} timed out`));
        }, timeoutMs);
      });
      const reply = await Promise.race([dispatchPromise, timeoutPromise]);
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

  private async invokeConnected(
    action: string,
    payload: Record<string, unknown>,
  ): Promise<Record<string, unknown>> {
    if (!this.openState) {
      throw new Error("OwO Pad broker transport is not connected.");
    }
    const caller = this.resolveCaller();
    if (!caller) {
      throw new Error("owo-hw-broker caller is unavailable.");
    }
    return invokeHardwareTool({
      caller,
      action,
      payload,
      onApproval: this.onApproval,
    });
  }

  private async dispatchViaPacket(packet: Uint8Array<ArrayBuffer>): Promise<DataView | null> {
    if (!this.openState) {
      throw new Error("OwO Pad broker transport is not connected.");
    }
    if (packet.byteLength !== VIA_HID_REPORT_BYTE_LENGTH) {
      throw new Error(
        `Invalid VIA HID report length ${packet.byteLength}; expected ${VIA_HID_REPORT_BYTE_LENGTH} bytes.`,
      );
    }

    const cmd = packet[0] ?? 0;
    if (cmd === VIA_CMD_GET_KEYBOARD_VALUE) {
      const valueId = packet[1] ?? 0;
      const reply = new Uint8Array(VIA_HID_REPORT_BYTE_LENGTH);
      reply[0] = VIA_CMD_GET_KEYBOARD_VALUE;
      reply[1] = valueId;
      if (valueId === VIA_KB_VALUE_SWITCH_MATRIX_STATE) {
        const matrix = await this.getSwitchMatrix();
        reply.set(matrix.data.subarray(0, VIA_HID_REPORT_BYTE_LENGTH - 2), 2);
      } else {
        const valueBytes = await this.getKeyboardValue(valueId);
        reply.set(valueBytes.subarray(0, VIA_HID_REPORT_BYTE_LENGTH - 2), 2);
      }
      return new DataView(reply.buffer, reply.byteOffset, reply.byteLength);
    }
    if (cmd === VIA_CMD_SET_KEYCODE) {
      const layer = packet[1] ?? 0;
      const row = packet[2] ?? 0;
      const col = packet[3] ?? 0;
      const keycode = ((packet[4] ?? 0) << 8) | (packet[5] ?? 0);
      await this.setKeymap({ layer, row, col, keycode });
      return new DataView(packet.buffer, packet.byteOffset, packet.byteLength);
    }
    if (cmd === VIA_CMD_LIGHTING_SET_VALUE) {
      const subcmd = packet[1] ?? 0;
      const data = Array.from(packet.subarray(2));
      if (subcmd === VIALRGB_CMD_MODE) {
        const effectId = (packet[2] ?? 0) | ((packet[3] ?? 0) << 8);
        await this.setLightingValue({
          subcmd,
          data,
          effectId,
          speed: packet[4] ?? 0,
          hue: packet[5] ?? 0,
          sat: packet[6] ?? 0,
          val: packet[7] ?? 0,
        });
      } else {
        await this.setLightingValue({ subcmd, data });
      }
      return new DataView(packet.buffer, packet.byteOffset, packet.byteLength);
    }
    if (cmd === VIA_CMD_LIGHTING_GET_VALUE) {
      const subcmd = packet[1] ?? 0;
      const bytes = await this.getLightingValue({ subcmd, data: Array.from(packet.subarray(2)) });
      const reply = new Uint8Array(VIA_HID_REPORT_BYTE_LENGTH);
      reply[0] = VIA_CMD_LIGHTING_GET_VALUE;
      reply[1] = subcmd;
      reply.set(bytes.subarray(0, VIA_HID_REPORT_BYTE_LENGTH - 2), 2);
      return new DataView(reply.buffer, reply.byteOffset, reply.byteLength);
    }
    if (cmd === VIA_CMD_EEPROM_RESET) {
      await this.resetEeprom();
      return new DataView(packet.buffer, packet.byteOffset, packet.byteLength);
    }
    if (cmd === VIA_CMD_MACRO_GET_BUFFER_SIZE) {
      const res = await this.getMacroBuffer({ offset: 0, size: 0 });
      const reply = new Uint8Array(VIA_HID_REPORT_BYTE_LENGTH);
      reply[0] = VIA_CMD_MACRO_GET_BUFFER_SIZE;
      reply[1] = (res.bufferSize >>> 8) & 0xff;
      reply[2] = res.bufferSize & 0xff;
      return new DataView(reply.buffer, reply.byteOffset, reply.byteLength);
    }
    if (cmd === VIA_CMD_MACRO_GET_BUFFER) {
      const offset = ((packet[1] ?? 0) << 8) | (packet[2] ?? 0);
      const size = packet[3] ?? 0;
      const res = await this.getMacroBuffer({ offset, size });
      const reply = new Uint8Array(VIA_HID_REPORT_BYTE_LENGTH);
      reply[0] = VIA_CMD_MACRO_GET_BUFFER;
      reply[1] = packet[1] ?? 0;
      reply[2] = packet[2] ?? 0;
      reply[3] = size;
      reply.set(res.data.subarray(0, Math.min(size, VIA_HID_REPORT_BYTE_LENGTH - 4)), 4);
      return new DataView(reply.buffer, reply.byteOffset, reply.byteLength);
    }
    if (cmd === VIA_CMD_MACRO_SET_BUFFER) {
      const offset = ((packet[1] ?? 0) << 8) | (packet[2] ?? 0);
      const len = packet[3] ?? 0;
      const slice = Array.from(packet.subarray(4, 4 + len));
      await this.setMacroBuffer({ offset, data: slice });
      return new DataView(packet.buffer, packet.byteOffset, packet.byteLength);
    }

    throw new Error(
      `VIA raw command 0x${cmd.toString(16)} is not supported over owo-hw-broker typed Vial RPC.`,
    );
  }
}

/**
 * Picks `WebHidTransport` when browser WebHID (`navigator.hid`) is available,
 * and falls back automatically to `BrokerTransport` (`/api/svc/hardware/vial_*`)
 * in WKWebView / non-WebHID environments.
 */
export function createDefaultPadHidTransport(options?: BrokerTransportOptions): PadHidTransport {
  if (isWebHidSupported()) {
    return new WebHidTransport();
  }
  return new BrokerTransport(options);
}

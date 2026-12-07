import {
  OWO_AUDIO_VOLUME_MAX,
  OWO_AVATAR_STATES,
  OWO_AVATAR_SUBTITLE_MAX_BYTES,
  OWO_BUILTIN_FOLEY_CLIPS,
  OWO_CARD_LINE_MAX_BYTES,
  OWO_CARD_MAX_LINES,
  OWO_CARD_TITLE_MAX_BYTES,
  OWO_ERROR_CODE,
  OWO_RGB_MODES,
  isAvatarState,
  isRgbMode,
  isValidAssetId,
  parseHexColor,
  utf8ByteLength,
} from "@owo-workshop/protocol";
import type { OwoTerminalClient } from "./terminal-client.js";

/** Locked v1 S1-Audio V3 MCP tool roster per docs/SPEC.md §11 and ADR-0011. */
export const LOCKED_MCP_TOOL_NAMES = [
  "set_avatar_state",
  "play_foley",
  "set_ambient_rgb",
  "show_status_card",
  "clear_card",
  "get_terminal_status",
] as const;

export type LockedMcpToolName = (typeof LOCKED_MCP_TOOL_NAMES)[number];

export interface McpToolDefinition {
  readonly name: LockedMcpToolName;
  readonly description: string;
  readonly inputSchema: Record<string, unknown>;
}

export interface McpToolCallResult {
  readonly isError?: boolean;
  readonly content: readonly [{ readonly type: "text"; readonly text: string }];
}

export const MCP_TOOL_DEFINITIONS: readonly McpToolDefinition[] = [
  {
    name: "set_avatar_state",
    description:
      "Set the active OwO Terminal Avatar State on the 2.41-inch AMOLED display with an optional subtitle and optional paired Foley Clip.",
    inputSchema: {
      type: "object",
      properties: {
        state: {
          type: "string",
          enum: [...OWO_AVATAR_STATES],
          description: "Target Avatar State.",
        },
        subtitle: {
          type: "string",
          maxLength: OWO_AVATAR_SUBTITLE_MAX_BYTES,
          description: "Optional short subtitle shown below the avatar (<= 64 UTF-8 bytes).",
        },
        foley: {
          type: "string",
          description: `Optional Foley Clip ID to play alongside the state change (built-in: ${OWO_BUILTIN_FOLEY_CLIPS.join(", ")}, or uploaded asset_id).`,
        },
      },
      required: ["state"],
      additionalProperties: false,
    },
  },
  {
    name: "play_foley",
    description:
      "Play a built-in or user-uploaded .wav Foley Clip through the OwO Terminal S1-Audio V3 rear-firing 300 Hz HPF speaker.",
    inputSchema: {
      type: "object",
      properties: {
        clip_id: {
          type: "string",
          description: `Foley Clip ID (built-in: ${OWO_BUILTIN_FOLEY_CLIPS.join(", ")}, or uploaded asset_id).`,
        },
        volume: {
          type: "integer",
          minimum: 0,
          maximum: OWO_AUDIO_VOLUME_MAX,
          description: "Optional per-play volume override (0..100).",
        },
      },
      required: ["clip_id"],
      additionalProperties: false,
    },
  },
  {
    name: "set_ambient_rgb",
    description:
      "Configure the 6x SK6812MINI-E coplanar Ambient RGB Diffuser Rim underglow (hardware-capped <= 200 mA).",
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [...OWO_RGB_MODES],
          description: "Ambient RGB animation or sync mode.",
        },
        color: {
          type: "string",
          pattern: "^#[0-9a-fA-F]{6}$",
          description: "Optional #RRGGBB hex color.",
        },
        brightness: {
          type: "integer",
          minimum: 0,
          maximum: 100,
          description: "Optional brightness percentage (0..100).",
        },
      },
      required: ["mode"],
      additionalProperties: false,
    },
  },
  {
    name: "show_status_card",
    description: "Display a structured Status Card overlay on the OwO Terminal 600x450 AMOLED.",
    inputSchema: {
      type: "object",
      properties: {
        title: {
          type: "string",
          minLength: 1,
          maxLength: OWO_CARD_TITLE_MAX_BYTES,
          description: "Card header title (<= 64 UTF-8 bytes).",
        },
        lines: {
          type: "array",
          items: { type: "string", maxLength: OWO_CARD_LINE_MAX_BYTES },
          maxItems: OWO_CARD_MAX_LINES,
          description: "Up to 6 body lines (<= 80 UTF-8 bytes each).",
        },
        progress: {
          type: "integer",
          minimum: -1,
          maximum: 100,
          description: "Optional progress bar value (0..100, or -1 to hide).",
        },
        accent: {
          type: "string",
          pattern: "^#[0-9a-fA-F]{6}$",
          description: "Optional #RRGGBB accent stripe color.",
        },
      },
      required: ["title", "lines"],
      additionalProperties: false,
    },
  },
  {
    name: "clear_card",
    description: "Dismiss the active Status Card and restore the active Avatar State.",
    inputSchema: {
      type: "object",
      properties: {},
      additionalProperties: false,
    },
  },
  {
    name: "get_terminal_status",
    description:
      "Read live OwO Terminal S1-Audio V3 hardware status (avatar, AMOLED brightness, audio volume/mute/rail, RGB mA budget, OwO Pad dock state, storage).",
    inputSchema: {
      type: "object",
      properties: {},
      additionalProperties: false,
    },
  },
];

function jsonToolResult(payload: Record<string, unknown>, isError: boolean = false): McpToolCallResult {
  return {
    ...(isError ? { isError: true } : {}),
    content: [{ type: "text", text: JSON.stringify(payload) }],
  };
}

function validationErrorResult(message: string): McpToolCallResult {
  return jsonToolResult(
    {
      ok: false,
      code: OWO_ERROR_CODE.ERR_INVALID_ARG,
      err: "ERR_INVALID_ARG",
      message,
    },
    true,
  );
}

/** Validates tool arguments before touching USB serial (PROG-064) and executes over Wire Protocol v1. */
export async function executeMcpToolCall(
  client: OwoTerminalClient,
  toolName: string,
  rawArgs: Record<string, unknown>,
): Promise<McpToolCallResult> {
  let wireCommand: Record<string, unknown>;

  switch (toolName) {
    case "set_avatar_state": {
      if (!isAvatarState(rawArgs.state)) {
        return validationErrorResult(
          `state must be one of: ${OWO_AVATAR_STATES.join(", ")}`,
        );
      }
      if (
        rawArgs.subtitle !== undefined &&
        (typeof rawArgs.subtitle !== "string" ||
          utf8ByteLength(rawArgs.subtitle) > OWO_AVATAR_SUBTITLE_MAX_BYTES)
      ) {
        return validationErrorResult(
          `subtitle must be a string <= ${OWO_AVATAR_SUBTITLE_MAX_BYTES} UTF-8 bytes`,
        );
      }
      if (
        rawArgs.foley !== undefined &&
        (typeof rawArgs.foley !== "string" || !isValidAssetId(rawArgs.foley))
      ) {
        return validationErrorResult("foley must be a valid clip ID matching [a-zA-Z0-9_-]{1,48}");
      }
      wireCommand = {
        cmd: "avatar.set",
        state: rawArgs.state,
        ...(rawArgs.subtitle !== undefined ? { subtitle: rawArgs.subtitle } : {}),
        ...(rawArgs.foley !== undefined ? { foley: rawArgs.foley } : {}),
      };
      break;
    }

    case "play_foley": {
      if (typeof rawArgs.clip_id !== "string" || !isValidAssetId(rawArgs.clip_id)) {
        return validationErrorResult("clip_id must match [a-zA-Z0-9_-]{1,48}");
      }
      if (
        rawArgs.volume !== undefined &&
        (typeof rawArgs.volume !== "number" ||
          !Number.isInteger(rawArgs.volume) ||
          rawArgs.volume < 0 ||
          rawArgs.volume > OWO_AUDIO_VOLUME_MAX)
      ) {
        return validationErrorResult("volume must be an integer 0..100");
      }
      wireCommand = {
        cmd: "foley.play",
        clip_id: rawArgs.clip_id,
        ...(rawArgs.volume !== undefined ? { volume: rawArgs.volume } : {}),
      };
      break;
    }

    case "set_ambient_rgb": {
      if (!isRgbMode(rawArgs.mode)) {
        return validationErrorResult(`mode must be one of: ${OWO_RGB_MODES.join(", ")}`);
      }
      if (rawArgs.color !== undefined) {
        if (typeof rawArgs.color !== "string" || !parseHexColor(rawArgs.color).ok) {
          return validationErrorResult("color must be a #RRGGBB hex string");
        }
      }
      if (
        rawArgs.brightness !== undefined &&
        (typeof rawArgs.brightness !== "number" ||
          !Number.isInteger(rawArgs.brightness) ||
          rawArgs.brightness < 0 ||
          rawArgs.brightness > 100)
      ) {
        return validationErrorResult("brightness must be an integer 0..100");
      }
      wireCommand = {
        cmd: "rgb.set",
        mode: rawArgs.mode,
        ...(rawArgs.color !== undefined ? { color: rawArgs.color } : {}),
        ...(rawArgs.brightness !== undefined ? { brightness: rawArgs.brightness } : {}),
      };
      break;
    }

    case "show_status_card": {
      if (
        typeof rawArgs.title !== "string" ||
        rawArgs.title.length === 0 ||
        utf8ByteLength(rawArgs.title) > OWO_CARD_TITLE_MAX_BYTES
      ) {
        return validationErrorResult(
          `title must be a non-empty string <= ${OWO_CARD_TITLE_MAX_BYTES} UTF-8 bytes`,
        );
      }
      if (!Array.isArray(rawArgs.lines) || rawArgs.lines.length > OWO_CARD_MAX_LINES) {
        return validationErrorResult(`lines must be an array of at most ${OWO_CARD_MAX_LINES} strings`);
      }
      for (const line of rawArgs.lines) {
        if (typeof line !== "string" || utf8ByteLength(line) > OWO_CARD_LINE_MAX_BYTES) {
          return validationErrorResult(
            `every item in lines must be a string <= ${OWO_CARD_LINE_MAX_BYTES} UTF-8 bytes`,
          );
        }
      }
      if (
        rawArgs.progress !== undefined &&
        (typeof rawArgs.progress !== "number" ||
          !Number.isInteger(rawArgs.progress) ||
          rawArgs.progress < -1 ||
          rawArgs.progress > 100)
      ) {
        return validationErrorResult("progress must be an integer -1..100");
      }
      if (rawArgs.accent !== undefined) {
        if (typeof rawArgs.accent !== "string" || !parseHexColor(rawArgs.accent).ok) {
          return validationErrorResult("accent must be a #RRGGBB hex string");
        }
      }
      wireCommand = {
        cmd: "card.show",
        title: rawArgs.title,
        lines: rawArgs.lines,
        ...(rawArgs.progress !== undefined ? { progress: rawArgs.progress } : {}),
        ...(rawArgs.accent !== undefined ? { accent: rawArgs.accent } : {}),
      };
      break;
    }

    case "clear_card":
      wireCommand = { cmd: "card.clear" };
      break;

    case "get_terminal_status":
      wireCommand = { cmd: "device.info" };
      break;

    default:
      return jsonToolResult(
        {
          ok: false,
          code: OWO_ERROR_CODE.ERR_UNKNOWN_COMMAND,
          err: "ERR_UNKNOWN_COMMAND",
          message: `unknown MCP tool "${toolName}"`,
        },
        true,
      );
  }

  const responseResult = await client.sendCommand(wireCommand);
  if (!responseResult.ok) {
    return jsonToolResult(
      {
        ok: false,
        connected: false,
        error_code: responseResult.error.code,
        message: responseResult.error.message,
        hint: "Connect OwO Terminal S1-Audio (V3) over USB-C or specify OWO_SERIAL_PORT.",
      },
      true,
    );
  }

  const envelope = responseResult.value;
  if (!envelope.ok) {
    return jsonToolResult(
      {
        connected: true,
        port: client.getConnectedPortPath(),
        ...envelope,
      },
      true,
    );
  }

  return jsonToolResult({
    connected: true,
    port: client.getConnectedPortPath(),
    ...envelope,
  });
}

import { reactive } from "vue";
import { call } from "frappe-ui";
import { socket } from "@/socket";

export interface TicketCardInfo {
  ticket_id: string;
  subject: string;
  status: string;
  priority?: string;
  customer?: string;
  ticket_channel_id?: string;
}

export interface MentionedTicketInfo {
  ticket_id: string;
  subject: string;
  status: string;
  customer?: string;
}

export interface ReplyPreviewInfo {
  message_id: string;
  sender: string;
  sender_name: string;
  is_external?: boolean;
  message_type: string;
  text: string;
  file?: string;
  file_name?: string;
}

export interface CommsMessage {
  name: string;
  channel_id: string;
  sender: string;
  sender_name: string;
  sender_image?: string;
  is_external?: boolean;
  is_agent_anonymous?: boolean;
  message_type: "Text" | "Image" | "File" | "System" | string;
  text: string;
  file?: string;
  download_url?: string;
  file_name?: string;
  file_size?: number;
  link_doctype?: string;
  link_document?: string;
  ticket_card?: TicketCardInfo | null;
  mentioned_tickets?: MentionedTicketInfo[];
  is_reply?: boolean;
  reply_to?: ReplyPreviewInfo | null;
  creation: string;
  timestamp_ms: number;
}

export interface RavenCommsState {
  status: "idle" | "connecting" | "connected" | "error";
  userId: string;
  error: string | null;
  messagesByChannel: Record<string, CommsMessage[]>;
}

export const commsState = reactive<RavenCommsState>({
  status: "idle",
  userId: "",
  error: null,
  messagesByChannel: {},
});

let listenerAttached = false;

export function formatCommsError(err: unknown): string {
  if (!err) return "Unexpected comms error";
  if (typeof err === "string") return err;
  if (err instanceof Error && err.message && err.message !== "[object Object]") {
    return err.message;
  }
  if (typeof err === "object") {
    const obj = err as Record<string, unknown>;
    if (typeof obj._server_messages === "string" && obj._server_messages) {
      try {
        const parsed = JSON.parse(obj._server_messages) as string[];
        if (Array.isArray(parsed) && parsed.length > 0) {
          const inner = JSON.parse(parsed[0]) as Record<string, unknown>;
          if (typeof inner.message === "string" && inner.message) {
            return inner.message.replace(/<[^>]*>/g, "");
          }
        }
      } catch {
        // fallback below
      }
    }
    if (Array.isArray(obj.messages) && obj.messages.length > 0) {
      return String(obj.messages[0]).replace(/<[^>]*>/g, "");
    }
    if (typeof obj.message === "string" && obj.message && obj.message !== "[object Object]") {
      return obj.message;
    }
    if (typeof obj.exc_type === "string" && obj.exc_type) {
      return obj.exc_type;
    }
    try {
      return JSON.stringify(obj);
    } catch {
      return "Unexpected comms error";
    }
  }
  return String(err);
}

export function upsertMessage(msg: CommsMessage) {
  if (!msg || !msg.channel_id || !msg.name) return;
  const list = commsState.messagesByChannel[msg.channel_id] || [];
  const idx = list.findIndex((m) => m.name === msg.name);
  if (idx >= 0) {
    list[idx] = msg;
  } else {
    list.push(msg);
    list.sort((a, b) => (a.timestamp_ms || 0) - (b.timestamp_ms || 0));
  }
  commsState.messagesByChannel[msg.channel_id] = list;
}

export function initRealtimeListener(userId: string) {
  commsState.userId = userId;
  commsState.status = socket.connected ? "connected" : "connected";
  commsState.error = null;

  if (listenerAttached) return;
  listenerAttached = true;

  socket.on("connect", () => {
    commsState.status = "connected";
    commsState.error = null;
  });

  socket.on("disconnect", () => {
    commsState.status = "connecting";
  });

  socket.on("etms_comms_message", (payload: CommsMessage) => {
    if (payload && payload.channel_id) {
      upsertMessage(payload);
    }
  });
}

export async function loadChannelMessages(channelId: string, limit = 50): Promise<CommsMessage[]> {
  if (!channelId) return [];
  const rows = await call("etms_comms_link.api.messages.get_messages", {
    channel_id: channelId,
    limit,
  });
  const normalized = Array.isArray(rows) ? (rows as CommsMessage[]) : [];
  commsState.messagesByChannel[channelId] = normalized;
  return normalized;
}

export async function sendChannelText(
  channelId: string,
  text: string,
  replyTo?: string | null
): Promise<CommsMessage> {
  const created = (await call("etms_comms_link.api.messages.send_message", {
    channel_id: channelId,
    text,
    message_type: "Text",
    reply_to: replyTo || null,
  })) as CommsMessage;
  upsertMessage(created);
  return created;
}

export async function uploadAndSendChannelFile(params: {
  channelId: string;
  file: File;
  text?: string;
  doctype?: string;
  docname?: string | number;
  replyTo?: string | null;
}): Promise<CommsMessage> {
  const formData = new FormData();
  formData.append("file", params.file, params.file.name);
  formData.append("channel_id", params.channelId);

  const csrfToken = (window as unknown as { csrf_token?: string }).csrf_token || "";
  const resp = await fetch("/api/method/etms_comms_link.api.messages.upload_attachment", {
    method: "POST",
    credentials: "include",
    headers: csrfToken ? { "X-Frappe-CSRF-Token": csrfToken } : {},
    body: formData,
  });

  const payload = await resp.json();
  if (!resp.ok || payload?.exc) {
    throw new Error(formatCommsError(payload));
  }

  const fileUrl: string = payload?.message?.file_url || "";
  if (!fileUrl) {
    throw new Error("File upload did not return a valid URL.");
  }

  const isImage = params.file.type.startsWith("image/");
  const created = (await call("etms_comms_link.api.messages.send_message", {
    channel_id: params.channelId,
    text: params.text || "",
    file_url: fileUrl,
    message_type: isImage ? "Image" : "File",
    reply_to: params.replyTo || null,
  })) as CommsMessage;
  upsertMessage(created);
  return created;
}

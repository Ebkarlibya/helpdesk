<template>
  <div
    ref="scrollContainerRef"
    class="flex-1 space-y-3 overflow-y-auto bg-slate-50/80 px-4 py-4"
  >
    <div
      v-if="messages.length === 0"
      class="flex h-full min-h-[180px] flex-col items-center justify-center gap-2 text-center"
    >
      <div class="flex h-11 w-11 items-center justify-center rounded-2xl bg-white shadow-sm ring-1 ring-gray-200">
        <Icon icon="lucide:messages-square" class="h-5 w-5 text-gray-400" />
      </div>
      <p class="text-sm font-medium text-gray-700">No messages yet</p>
      <p class="max-w-xs text-xs text-gray-500">
        {{ emptyHint }}
      </p>
    </div>

    <template v-else>
      <template v-for="(group, gIdx) in groupedMessages" :key="group.dateLabel + gIdx">
        <!-- Date Separator -->
        <div class="flex items-center justify-center py-1">
          <span
            class="rounded-full border border-gray-200/80 bg-white/90 px-3 py-0.5 text-[11px] font-medium text-gray-500 shadow-2xs"
          >
            {{ group.dateLabel }}
          </span>
        </div>

        <!-- Messages -->
        <div
          v-for="msg in group.items"
          :key="msg.name"
          :data-msg-id="msg.name"
          class="flex items-end gap-2 rounded-2xl pt-2 transition-all duration-300"
          :class="[
            isMine(msg) ? 'flex-row-reverse' : 'flex-row',
            highlightedMsgId === msg.name ? 'bg-emerald-100/70 p-1.5 ring-2 ring-emerald-400' : '',
          ]"
          @mouseenter="hoveredMsgId = msg.name"
          @mouseleave="if (hoveredMsgId === msg.name) hoveredMsgId = null"
        >
          <!-- Sender Avatar -->
          <div
            class="flex h-7 w-7 shrink-0 items-center justify-center overflow-hidden rounded-full text-[11px] font-semibold shadow-2xs"
            :class="
              isMine(msg)
                ? 'bg-emerald-600 text-white'
                : 'bg-white text-gray-700 ring-1 ring-gray-200'
            "
            :title="senderLabel(msg)"
          >
            <img
              v-if="msg.sender_image"
              :src="msg.sender_image"
              :alt="senderLabel(msg)"
              class="h-full w-full object-cover"
            />
            <Icon
              v-else-if="msg.is_agent_anonymous || msg.sender === '__support_agent__'"
              icon="lucide:headset"
              class="h-3.5 w-3.5 text-gray-700"
            />
            <span v-else>{{ senderInitials(msg) }}</span>
          </div>

          <!-- Message Bubble Wrapper (hosts floating toolbar directly ABOVE bubble) -->
          <div class="relative max-w-[78%]">
            <!-- Floating Action Bar ABOVE the message bubble -->
            <div
              v-if="(allowReply || (allowCreateTicket && !hasTicketCard(msg))) && hoveredMsgId === msg.name"
              class="absolute -top-4 z-20 flex items-center gap-1 rounded-full border border-gray-200 bg-white px-1.5 py-0.5 shadow-md"
              :class="isMine(msg) ? 'left-2' : 'right-2'"
            >
              <button
                v-if="allowReply"
                type="button"
                class="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium text-gray-700 transition hover:bg-gray-100 hover:text-gray-900"
                title="Reply to this message"
                @click.stop="emit('reply-to-message', msg)"
              >
                <Icon icon="lucide:corner-up-left" class="h-3.5 w-3.5 text-emerald-600" />
                <span>Reply</span>
              </button>

              <button
                v-if="allowCreateTicket && !hasTicketCard(msg)"
                type="button"
                class="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium text-gray-700 transition hover:bg-gray-100 hover:text-gray-900"
                title="Open a support ticket from this message"
                @click.stop="emit('create-ticket-from-message', msg)"
              >
                <Icon icon="lucide:ticket-plus" class="h-3.5 w-3.5 text-emerald-600" />
                <span>Ticket</span>
              </button>
            </div>

            <!-- Message Bubble (double-click to reply, Telegram style) -->
            <div
              class="rounded-2xl px-3.5 py-2 text-sm shadow-xs"
              :class="
                isMine(msg)
                  ? 'rounded-br-sm bg-gray-900 text-white'
                  : 'rounded-bl-sm border border-gray-200/90 bg-white text-gray-900'
              "
              @dblclick="allowReply && emit('reply-to-message', msg)"
            >
              <div
                class="mb-1 flex items-center justify-between gap-2 text-[11px]"
                :class="isMine(msg) ? 'text-gray-300' : 'text-gray-500'"
              >
                <div class="flex items-center gap-1.5">
                  <span class="font-medium">{{ senderLabel(msg) }}</span>
                  <span
                    v-if="msg.is_external && !isMine(msg)"
                    class="rounded bg-emerald-50 px-1.5 py-0.2 text-[9px] font-semibold text-emerald-700"
                  >
                    Customer
                  </span>
                  <span
                    v-else-if="msg.is_agent_anonymous && !isMine(msg)"
                    class="rounded bg-blue-50 px-1.5 py-0.2 text-[9px] font-semibold text-blue-700"
                  >
                    Support
                  </span>
                </div>
                <div class="flex items-center gap-1.5">
                  <span class="tabular-nums opacity-80">
                    {{ formatTime(msg.timestamp_ms) }}
                  </span>
                  <button
                    v-if="allowReply"
                    type="button"
                    class="rounded p-0.5 opacity-60 transition hover:opacity-100"
                    :class="isMine(msg) ? 'hover:bg-white/15' : 'hover:bg-gray-100'"
                    title="Reply to this message"
                    @click.stop="emit('reply-to-message', msg)"
                  >
                    <Icon icon="lucide:corner-up-left" class="h-3 w-3" />
                  </button>
                </div>
              </div>

              <!-- Telegram-Style Quoted Reply Block -->
              <button
                v-if="msg.reply_to && msg.reply_to.message_id"
                type="button"
                class="mb-2 flex w-full items-start gap-2 rounded-lg border-l-[3px] px-2.5 py-1.5 text-start text-xs transition"
                :class="
                  isMine(msg)
                    ? 'border-emerald-400 bg-white/10 text-gray-100 hover:bg-white/15'
                    : 'border-emerald-500 bg-emerald-50/80 text-gray-800 hover:bg-emerald-100/80'
                "
                title="Click to jump to original message"
                @click.stop="scrollToQuotedMessage(msg.reply_to.message_id)"
              >
                <Icon
                  icon="lucide:corner-up-left"
                  class="mt-0.5 h-3.5 w-3.5 shrink-0"
                  :class="isMine(msg) ? 'text-emerald-300' : 'text-emerald-600'"
                />
                <div class="min-w-0 flex-1">
                  <div
                    class="truncate text-[11px] font-semibold"
                    :class="isMine(msg) ? 'text-emerald-300' : 'text-emerald-700'"
                    dir="auto"
                  >
                    {{ msg.reply_to.sender_name || "Message" }}
                  </div>
                  <div
                    class="truncate text-[11px]"
                    :class="isMine(msg) ? 'text-gray-300' : 'text-gray-600'"
                    dir="auto"
                  >
                    {{ formatReplySnippet(msg.reply_to) }}
                  </div>
                </div>
              </button>

            <!-- Interactive Linked Ticket Card -->
            <div
              v-if="hasTicketCard(msg)"
              class="mt-1 min-w-[240px] cursor-pointer rounded-xl border p-3 transition"
              :class="
                isMine(msg)
                  ? 'border-white/20 bg-white/10 hover:bg-white/15'
                  : 'border-emerald-200 bg-emerald-50/60 hover:border-emerald-300 hover:bg-emerald-50'
              "
              @click="emitOpenTicket(msg, true)"
            >
              <div class="flex items-start justify-between gap-2">
                <div class="flex items-center gap-2">
                  <div
                    class="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg"
                    :class="
                      isMine(msg)
                        ? 'bg-emerald-500/25 text-emerald-200'
                        : 'bg-emerald-600 text-white'
                    "
                  >
                    <Icon icon="lucide:ticket" class="h-4 w-4" />
                  </div>
                  <div class="min-w-0">
                    <div
                      class="text-[11px] font-semibold uppercase tracking-wide"
                      :class="isMine(msg) ? 'text-emerald-200' : 'text-emerald-700'"
                    >
                      Ticket #{{ getTicketId(msg) }}
                    </div>
                    <button
                      type="button"
                      class="text-left text-sm font-semibold underline-offset-2 hover:underline"
                      :class="isMine(msg) ? 'text-white' : 'text-gray-900'"
                      dir="auto"
                      @click.stop="emitOpenTicket(msg, true)"
                    >
                      {{ getTicketSubject(msg) }}
                    </button>
                  </div>
                </div>
                <span
                  class="shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold"
                  :class="
                    isMine(msg)
                      ? 'bg-white/15 text-white'
                      : 'bg-white text-emerald-800 ring-1 ring-emerald-200'
                  "
                >
                  {{ msg.ticket_card?.status || "Open" }}
                </span>
              </div>

              <div
                class="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t pt-2 text-[11px]"
                :class="isMine(msg) ? 'border-white/15' : 'border-emerald-200/70'"
              >
                <span
                  class="inline-flex items-center gap-1 font-medium"
                  :class="isMine(msg) ? 'text-emerald-200' : 'text-emerald-700'"
                >
                  <span>Open Ticket &amp; Live Chat</span>
                  <Icon icon="lucide:arrow-up-right" class="h-3.5 w-3.5" />
                </span>

                <button
                  v-if="showInlineRoomSwitch && msg.ticket_card?.ticket_channel_id"
                  type="button"
                  class="inline-flex items-center gap-1 rounded-lg px-2 py-0.5 text-[11px] font-medium transition"
                  :class="
                    isMine(msg)
                      ? 'bg-white/15 text-white hover:bg-white/25'
                      : 'bg-white text-gray-700 ring-1 ring-gray-200 hover:bg-gray-50'
                  "
                  @click.stop="emitOpenTicketChat(msg)"
                >
                  <Icon icon="lucide:messages-square" class="h-3 w-3" />
                  <span>Open Room Here</span>
                </button>
              </div>
            </div>

            <!-- Image Attachment -->
            <div v-else-if="msg.message_type === 'Image' && msg.file" class="space-y-1.5">
              <a
                :href="msg.download_url || msg.file"
                target="_blank"
                rel="noopener"
                class="block overflow-hidden rounded-xl border border-black/10"
              >
                <img
                  :src="msg.download_url || msg.file"
                  alt="Uploaded image"
                  class="max-h-56 w-auto object-contain transition hover:opacity-95"
                />
              </a>
              <p v-if="msg.text" class="whitespace-pre-wrap break-words text-xs leading-relaxed" dir="auto">
                <template v-for="(seg, sIdx) in parseTextSegments(msg)" :key="sIdx">
                  <button
                    v-if="seg.type === 'ticket'"
                    type="button"
                    class="mx-0.5 inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 font-semibold underline-offset-2 transition hover:underline"
                    :class="
                      isMine(msg)
                        ? 'bg-emerald-500/25 text-emerald-200 hover:bg-emerald-500/35'
                        : 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200 hover:bg-emerald-100'
                    "
                    :title="seg.tooltip"
                    @click.stop="emitTicketReference(seg.ticketId)"
                  >
                    <Icon icon="lucide:ticket" class="h-3 w-3 shrink-0" />
                    <span>#{{ seg.ticketId }}</span>
                  </button>
                  <span v-else>{{ seg.text }}</span>
                </template>
              </p>
            </div>

            <!-- File Attachment -->
            <div
              v-else-if="msg.message_type === 'File' && msg.file"
              class="space-y-1.5"
            >
              <div
                class="flex items-center gap-2.5 rounded-xl border p-2"
                :class="
                  isMine(msg)
                    ? 'border-white/15 bg-white/10'
                    : 'border-gray-200 bg-gray-50'
                "
              >
                <div
                  class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg"
                  :class="isMine(msg) ? 'bg-white/15 text-white' : 'bg-white text-gray-600 shadow-2xs'"
                >
                  <Icon icon="lucide:file-down" class="h-4 w-4" />
                </div>
                <div class="min-w-0 flex-1">
                  <div class="truncate text-xs font-medium">
                    {{ msg.file_name || "Attachment" }}
                  </div>
                  <div
                    v-if="msg.file_size"
                    class="text-[10px]"
                    :class="isMine(msg) ? 'text-gray-300' : 'text-gray-500'"
                  >
                    {{ formatBytes(msg.file_size) }}
                  </div>
                </div>
                <a
                  :href="msg.download_url || msg.file"
                  target="_blank"
                  rel="noopener"
                  class="rounded-lg px-2 py-1 text-[11px] font-medium underline"
                  :class="isMine(msg) ? 'text-emerald-300 hover:text-emerald-200' : 'text-blue-600 hover:text-blue-700'"
                >
                  Open
                </a>
              </div>
              <p v-if="msg.text" class="whitespace-pre-wrap break-words text-xs leading-relaxed" dir="auto">
                <template v-for="(seg, sIdx) in parseTextSegments(msg)" :key="sIdx">
                  <button
                    v-if="seg.type === 'ticket'"
                    type="button"
                    class="mx-0.5 inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 font-semibold underline-offset-2 transition hover:underline"
                    :class="
                      isMine(msg)
                        ? 'bg-emerald-500/25 text-emerald-200 hover:bg-emerald-500/35'
                        : 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200 hover:bg-emerald-100'
                    "
                    :title="seg.tooltip"
                    @click.stop="emitTicketReference(seg.ticketId)"
                  >
                    <Icon icon="lucide:ticket" class="h-3 w-3 shrink-0" />
                    <span>#{{ seg.ticketId }}</span>
                  </button>
                  <span v-else>{{ seg.text }}</span>
                </template>
              </p>
            </div>

            <!-- Text Content with Clickable #Ticket Links -->
            <div v-else class="space-y-2">
              <div class="whitespace-pre-wrap break-words leading-relaxed" dir="auto">
                <template v-for="(seg, sIdx) in parseTextSegments(msg)" :key="sIdx">
                  <button
                    v-if="seg.type === 'ticket'"
                    type="button"
                    class="mx-0.5 inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs font-semibold underline-offset-2 transition hover:underline"
                    :class="
                      isMine(msg)
                        ? 'bg-emerald-500/25 text-emerald-200 hover:bg-emerald-500/35'
                        : 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200 hover:bg-emerald-100'
                    "
                    :title="seg.tooltip"
                    @click.stop="emitTicketReference(seg.ticketId)"
                  >
                    <Icon icon="lucide:ticket" class="h-3 w-3 shrink-0" />
                    <span>#{{ seg.ticketId }}</span>
                  </button>
                  <span v-else>{{ seg.text }}</span>
                </template>
              </div>

              <!-- Enriched Mentioned Ticket Preview Chips -->
              <div
                v-if="msg.mentioned_tickets && msg.mentioned_tickets.length > 0"
                class="flex flex-wrap gap-1.5 border-t pt-1.5"
                :class="isMine(msg) ? 'border-white/15' : 'border-gray-100'"
              >
                <button
                  v-for="mt in msg.mentioned_tickets"
                  :key="mt.ticket_id"
                  type="button"
                  class="inline-flex max-w-full items-center gap-1.5 rounded-lg border px-2 py-1 text-left text-[11px] transition"
                  :class="
                    isMine(msg)
                      ? 'border-white/20 bg-white/10 text-white hover:bg-white/20'
                      : 'border-emerald-200 bg-emerald-50/70 text-gray-800 hover:border-emerald-300 hover:bg-emerald-50'
                  "
                  @click.stop="emitTicketReference(mt.ticket_id)"
                >
                  <Icon
                    icon="lucide:ticket"
                    class="h-3.5 w-3.5 shrink-0"
                    :class="isMine(msg) ? 'text-emerald-300' : 'text-emerald-600'"
                  />
                  <span class="font-semibold">#{{ mt.ticket_id }}</span>
                  <span class="max-w-[180px] truncate opacity-90" dir="auto">{{ mt.subject }}</span>
                  <span
                    class="shrink-0 rounded px-1.5 py-0.2 text-[9px] font-medium"
                    :class="isMine(msg) ? 'bg-white/15 text-gray-200' : 'bg-white text-gray-600 ring-1 ring-gray-200'"
                  >
                    {{ mt.status }}
                  </span>
                  <Icon icon="lucide:arrow-up-right" class="h-3 w-3 shrink-0 opacity-75" />
                </button>
              </div>
            </div>
            </div>
          </div>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { Icon } from "@iconify/vue";
import type { CommsMessage, ReplyPreviewInfo } from "@/composables/useRavenComms";

interface TextSegment {
  type: "text" | "ticket";
  text: string;
  ticketId: string;
  tooltip?: string;
}

const TICKET_TOKEN_RE = /(https?:\/\/[^\s]+\/support_link\/(?:my-)?tickets\/(\d+)\b|\/support_link\/(?:my-)?tickets\/(\d+)\b|(?<=^|[\s(\[{])#(\d+)\b)/g;

const props = withDefaults(
  defineProps<{
    messages: CommsMessage[];
    currentUserId: string;
    emptyHint?: string;
    allowCreateTicket?: boolean;
    allowReply?: boolean;
    showInlineRoomSwitch?: boolean;
  }>(),
  {
    emptyHint: "Send a message, type # to link a ticket, or use voice dictation (STT).",
    allowCreateTicket: false,
    allowReply: true,
    showInlineRoomSwitch: false,
  }
);

const emit = defineEmits<{
  (
    e: "open-ticket",
    payload: { ticketId: string; ticketChannelId?: string; openChat?: boolean }
  ): void;
  (e: "open-ticket-chat", payload: { ticketId: string; ticketChannelId: string }): void;
  (e: "create-ticket-from-message", msg: CommsMessage): void;
  (e: "reply-to-message", msg: CommsMessage): void;
}>();

const scrollContainerRef = ref<HTMLElement | null>(null);
const hoveredMsgId = ref<string | null>(null);
const highlightedMsgId = ref<string | null>(null);
let highlightTimer: ReturnType<typeof setTimeout> | null = null;

function formatReplySnippet(rep: ReplyPreviewInfo) {
  if (rep.text && rep.text.trim()) return rep.text.trim();
  if (rep.message_type === "Image") return "Photo";
  if (rep.file_name) return `Attachment: ${rep.file_name}`;
  return "Message";
}

function scrollToQuotedMessage(messageId: string) {
  if (!messageId || !scrollContainerRef.value) return;
  const target = scrollContainerRef.value.querySelector(
    `[data-msg-id="${CSS.escape(messageId)}"]`
  ) as HTMLElement | null;
  if (!target) return;
  target.scrollIntoView({ behavior: "smooth", block: "center" });
  highlightedMsgId.value = messageId;
  if (highlightTimer) clearTimeout(highlightTimer);
  highlightTimer = setTimeout(() => {
    highlightedMsgId.value = null;
  }, 1600);
}

onBeforeUnmount(() => {
  if (highlightTimer) clearTimeout(highlightTimer);
});

function isMine(m: CommsMessage) {
  return m.sender === props.currentUserId;
}

function senderLabel(m: CommsMessage) {
  return m.sender_name || m.sender || "User";
}

function senderInitials(m: CommsMessage) {
  const label = senderLabel(m).trim();
  const parts = label.split(/[\s@._-]+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return label.slice(0, 2).toUpperCase() || "U";
}

function hasTicketCard(m: CommsMessage) {
  return Boolean(
    m.ticket_card?.ticket_id ||
      (m.link_doctype === "HD Ticket" && m.link_document)
  );
}

function getTicketId(m: CommsMessage) {
  return m.ticket_card?.ticket_id || m.link_document || "";
}

function getTicketSubject(m: CommsMessage) {
  return m.ticket_card?.subject || m.text || `Ticket #${getTicketId(m)}`;
}

function parseTextSegments(m: CommsMessage): TextSegment[] {
  const raw = m.text || "";
  if (!raw) return [];

  const metaMap = new Map<string, { subject: string; status: string }>();
  for (const item of m.mentioned_tickets || []) {
    metaMap.set(String(item.ticket_id), {
      subject: item.subject,
      status: item.status,
    });
  }

  const segments: TextSegment[] = [];
  let lastIndex = 0;
  TICKET_TOKEN_RE.lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = TICKET_TOKEN_RE.exec(raw)) !== null) {
    const start = match.index;
    if (start > lastIndex) {
      segments.push({
        type: "text",
        text: raw.slice(lastIndex, start),
        ticketId: "",
      });
    }
    const tid = match[2] || match[3] || match[4] || "";
    const meta = metaMap.get(tid);
    const tooltip = meta
      ? `Ticket #${tid}: ${meta.subject} (${meta.status}) — Click to open`
      : `Open Ticket #${tid}`;
    segments.push({
      type: "ticket",
      text: match[0],
      ticketId: tid,
      tooltip,
    });
    lastIndex = start + match[0].length;
  }

  if (lastIndex < raw.length) {
    segments.push({
      type: "text",
      text: raw.slice(lastIndex),
      ticketId: "",
    });
  }

  return segments.length > 0
    ? segments
    : [{ type: "text", text: raw, ticketId: "" }];
}

function emitTicketReference(ticketId: string) {
  if (!ticketId) return;
  emit("open-ticket", { ticketId, openChat: false });
}

function emitOpenTicket(m: CommsMessage, openChat = true) {
  const ticketId = getTicketId(m);
  if (!ticketId) return;
  emit("open-ticket", {
    ticketId,
    ticketChannelId: m.ticket_card?.ticket_channel_id || "",
    openChat,
  });
}

function emitOpenTicketChat(m: CommsMessage) {
  const ticketId = getTicketId(m);
  const ticketChannelId = m.ticket_card?.ticket_channel_id || "";
  if (!ticketId || !ticketChannelId) return;
  emit("open-ticket-chat", { ticketId, ticketChannelId });
}

function formatTime(ts?: number) {
  if (!ts) return "";
  return new Date(ts).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatDateLabel(ts?: number) {
  if (!ts) return "Recent";
  const d = new Date(ts);
  const now = new Date();
  const todayKey = now.toDateString();
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);

  if (d.toDateString() === todayKey) return "Today";
  if (d.toDateString() === yesterday.toDateString()) return "Yesterday";
  return d.toLocaleDateString([], { month: "short", day: "numeric", year: "numeric" });
}

function formatBytes(bytes: number) {
  if (!bytes) return "";
  const units = ["B", "KB", "MB", "GB"];
  const idx = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / Math.pow(1024, idx)).toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
}

const groupedMessages = computed(() => {
  const groups: Array<{ dateLabel: string; items: CommsMessage[] }> = [];
  for (const m of props.messages) {
    const label = formatDateLabel(m.timestamp_ms);
    const last = groups[groups.length - 1];
    if (last && last.dateLabel === label) {
      last.items.push(m);
    } else {
      groups.push({ dateLabel: label, items: [m] });
    }
  }
  return groups;
});

watch(
  () => props.messages.length,
  async () => {
    await nextTick();
    if (scrollContainerRef.value) {
      scrollContainerRef.value.scrollTop = scrollContainerRef.value.scrollHeight;
    }
  },
  { immediate: true }
);
</script>

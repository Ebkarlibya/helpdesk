<template>
  <div class="relative space-y-1.5">
    <div
      v-if="internalWarning"
      class="flex items-center gap-1.5 rounded-lg border border-amber-200/80 bg-amber-50/90 px-3 py-1 text-[11px] font-medium text-amber-800"
    >
      <Icon icon="lucide:lock" class="h-3.5 w-3.5 shrink-0 text-amber-600" />
      <span>Internal Team Mode — messages here are visible only to agents, never to customers.</span>
    </div>

    <!-- Floating #Ticket Mention Autocomplete Popover -->
    <div
      v-if="mentionOpen"
      class="absolute bottom-full left-0 right-0 z-30 mb-2 overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-xl"
    >
      <div class="flex items-center justify-between border-b border-gray-100 bg-gray-50/80 px-3 py-1.5 text-[11px] font-semibold text-gray-500">
        <span class="inline-flex items-center gap-1.5">
          <Icon icon="lucide:ticket" class="h-3.5 w-3.5 text-emerald-600" />
          <span>Mention Ticket ({{ mentionQuery ? `#${mentionQuery}` : "Recent Tickets" }})</span>
        </span>
        <button
          type="button"
          class="rounded p-0.5 text-gray-400 hover:bg-gray-200 hover:text-gray-700"
          @click="closeMentionMenu"
        >
          <Icon icon="lucide:x" class="h-3.5 w-3.5" />
        </button>
      </div>

      <div v-if="mentionLoading" class="px-3 py-3 text-center text-xs text-gray-400">
        Searching tickets...
      </div>
      <div
        v-else-if="mentionCandidates.length === 0"
        class="px-3 py-3 text-center text-xs text-gray-400"
      >
        No matching tickets found.
      </div>
      <div v-else class="max-h-48 overflow-y-auto p-1">
        <button
          v-for="(item, idx) in mentionCandidates"
          :key="item.ticket_id"
          type="button"
          class="flex w-full items-center justify-between gap-2 rounded-xl px-2.5 py-1.5 text-left text-xs transition"
          :class="
            idx === mentionIndex
              ? 'bg-gray-900 text-white'
              : 'text-gray-800 hover:bg-gray-100'
          "
          @mousedown.prevent="selectTicketMention(item)"
        >
          <div class="flex min-w-0 items-center gap-2">
            <span
              class="shrink-0 rounded-md px-1.5 py-0.5 font-mono text-[11px] font-semibold"
              :class="
                idx === mentionIndex
                  ? 'bg-emerald-500/25 text-emerald-200'
                  : 'bg-emerald-50 text-emerald-700'
              "
            >
              #{{ item.ticket_id }}
            </span>
            <span class="truncate font-medium" dir="auto">{{ item.subject }}</span>
          </div>
          <span
            class="shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium"
            :class="
              idx === mentionIndex
                ? 'bg-white/15 text-gray-200'
                : 'bg-gray-100 text-gray-600'
            "
          >
            {{ item.status }}
          </span>
        </button>
      </div>
    </div>

    <!-- Telegram-Style Replying-To Banner directly ABOVE the message box -->
    <div
      v-if="replyingTo"
      class="flex items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50/90 px-3 py-2 shadow-2xs"
    >
      <div class="flex min-w-0 items-center gap-2.5">
        <Icon icon="lucide:corner-up-left" class="h-4 w-4 shrink-0 text-emerald-600" />
        <div class="min-w-0 border-l-[3px] border-emerald-500 pl-2.5">
          <div class="truncate text-[11px] font-semibold text-emerald-800" dir="auto">
            Replying to {{ replyingTo.sender_name || "Message" }}
          </div>
          <div class="truncate text-xs text-gray-700" dir="auto">
            {{ replyPreviewLabel(replyingTo) }}
          </div>
        </div>
      </div>
      <button
        type="button"
        class="rounded-full p-1 text-gray-500 transition hover:bg-emerald-100 hover:text-gray-800"
        title="Cancel reply (Esc)"
        @click="emit('cancel-reply')"
      >
        <Icon icon="lucide:x" class="h-4 w-4" />
      </button>
    </div>

    <div
      class="rounded-2xl border bg-white p-2.5 shadow-sm transition-all duration-150"
      :class="[
        internalWarning
          ? 'border-amber-300/90 focus-within:border-amber-400 focus-within:ring-2 focus-within:ring-amber-100'
          : 'border-gray-200 focus-within:border-gray-400 focus-within:ring-2 focus-within:ring-gray-100',
        disabled ? 'opacity-60 pointer-events-none' : '',
      ]"
    >
      <!-- Staged Attachment Preview Chip -->
      <div v-if="stagedFile" class="mb-2 flex items-center gap-2.5 rounded-xl border border-gray-200 bg-gray-50/90 p-2">
        <img
          v-if="stagedPreviewUrl"
          :src="stagedPreviewUrl"
          alt="Staged preview"
          class="h-11 w-11 rounded-lg border border-gray-200 object-cover"
        />
        <div
          v-else
          class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-gray-200/80 text-gray-600"
        >
          <Icon icon="lucide:file-text" class="h-5 w-5" />
        </div>
        <div class="min-w-0 flex-1">
          <div class="truncate text-xs font-medium text-gray-800">
            {{ stagedFile.name }}
          </div>
          <div class="text-[11px] text-gray-500">
            {{ formatBytes(stagedFile.size) }}
          </div>
        </div>
        <button
          type="button"
          class="rounded-full p-1 text-gray-400 transition hover:bg-gray-200 hover:text-gray-700"
          title="Remove attachment"
          @click="clearStagedFile"
        >
          <Icon icon="lucide:x" class="h-4 w-4" />
        </button>
      </div>

      <!-- Auto-growing Textarea -->
      <textarea
        ref="textareaRef"
        v-model="draft"
        rows="1"
        dir="auto"
        :disabled="disabled || sending"
        :placeholder="placeholder"
        class="max-h-32 w-full resize-none border-0 bg-transparent px-1.5 py-1 text-sm leading-relaxed text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-0"
        @input="onTextareaInput"
        @click="checkMentionTrigger"
        @keydown="handleKeydown"
        @paste="handlePaste"
      />

      <!-- Action Toolbar -->
      <div class="mt-1.5 flex items-center justify-between gap-2 border-t border-gray-100 pt-2">
        <div class="flex items-center gap-2">
          <label
            class="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-gray-200 bg-gray-50 px-2.5 py-1 text-xs font-medium text-gray-700 transition hover:border-gray-300 hover:bg-gray-100"
            title="Attach file or image (or paste screenshot)"
          >
            <Icon icon="lucide:paperclip" class="h-3.5 w-3.5 text-gray-600" />
            <span>Attach</span>
            <input
              ref="fileInputRef"
              type="file"
              class="hidden"
              @change="onFileSelected"
            />
          </label>

          <!-- Mention Ticket Button (`#`) -->
          <button
            type="button"
            class="inline-flex items-center gap-1 rounded-full border border-gray-200 bg-gray-50 px-2.5 py-1 text-xs font-medium text-gray-700 transition hover:border-emerald-300 hover:bg-emerald-50 hover:text-emerald-800"
            title="Reference a ticket (#)"
            @click="triggerTicketMentionButton"
          >
            <Icon icon="lucide:hash" class="h-3.5 w-3.5 text-emerald-600" />
            <span>Ticket</span>
          </button>

          <!-- Native Support Link Speech-to-Text (AR/EN) -->
          <SttButton
            doctype="HD Ticket"
            docname="__new__"
            :save-to-document="false"
            @transcribed="appendTranscript"
          />
        </div>

        <div class="flex items-center gap-2">
          <span class="hidden text-[11px] text-gray-400 sm:inline">
            # to link ticket · Enter to send
          </span>
          <button
            type="button"
            :disabled="!canSend || sending || disabled"
            class="inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm transition-all duration-150 disabled:cursor-not-allowed disabled:opacity-45"
            :class="
              internalWarning
                ? 'bg-amber-600 hover:bg-amber-700'
                : 'bg-gray-900 hover:bg-gray-800'
            "
            @click="submit"
          >
            <Icon
              v-if="sending"
              icon="lucide:loader-2"
              class="h-3.5 w-3.5 animate-spin"
            />
            <Icon v-else icon="lucide:send" class="h-3.5 w-3.5" />
            <span>{{ sending ? "Sending" : "Send" }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { Icon } from "@iconify/vue";
import SttButton from "@/components/SttButton.vue";
import { useCommsStore } from "@/stores/comms";
import type { CommsMessage, MentionedTicketInfo } from "@/composables/useRavenComms";

const props = withDefaults(
  defineProps<{
    disabled?: boolean;
    sending?: boolean;
    placeholder?: string;
    doctype?: string;
    docname?: string | number;
    channelId?: string;
    internalWarning?: boolean;
    replyingTo?: CommsMessage | null;
  }>(),
  {
    disabled: false,
    sending: false,
    placeholder: "Write a message, type # to mention a ticket, or use STT...",
    doctype: "HD Ticket",
    docname: "__new__",
    channelId: "",
    internalWarning: false,
    replyingTo: null,
  }
);

const emit = defineEmits<{
  (e: "send-text", text: string): void;
  (e: "send-file", file: File): void;
  (e: "cancel-reply"): void;
}>();

const comms = useCommsStore();
const draft = ref("");
const textareaRef = ref<HTMLTextAreaElement | null>(null);
const fileInputRef = ref<HTMLInputElement | null>(null);
const stagedFile = ref<File | null>(null);
const stagedPreviewUrl = ref<string | null>(null);

// #Ticket mention autocomplete state
const mentionOpen = ref(false);
const mentionQuery = ref("");
const mentionStartPos = ref(-1);
const mentionLoading = ref(false);
const mentionCandidates = ref<MentionedTicketInfo[]>([]);
const mentionIndex = ref(0);
let mentionDebounceTimer: ReturnType<typeof setTimeout> | null = null;

const canSend = computed(() => Boolean(draft.value.trim() || stagedFile.value));

function replyPreviewLabel(msg: CommsMessage) {
  if (msg.text && msg.text.trim()) return msg.text.trim();
  if (msg.message_type === "Image") return "Photo";
  if (msg.file_name) return `Attachment: ${msg.file_name}`;
  if (msg.ticket_card) return `Ticket #${msg.ticket_card.ticket_id}: ${msg.ticket_card.subject}`;
  return "Message";
}

watch(
  () => props.replyingTo,
  (val) => {
    if (val) {
      void nextTick(() => textareaRef.value?.focus());
    }
  }
);

function formatBytes(bytes: number) {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const idx = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / Math.pow(1024, idx)).toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
}

function autoResize() {
  const el = textareaRef.value;
  if (!el) return;
  el.style.height = "auto";
  el.style.height = `${Math.min(el.scrollHeight, 128)}px`;
}

function closeMentionMenu() {
  mentionOpen.value = false;
  mentionStartPos.value = -1;
  mentionQuery.value = "";
}

async function fetchMentionTickets(query: string) {
  mentionLoading.value = true;
  try {
    mentionCandidates.value = await comms.searchMentionableTickets({
      channel_id: props.channelId || undefined,
      query,
    });
    mentionIndex.value = 0;
  } catch {
    mentionCandidates.value = [];
  } finally {
    mentionLoading.value = false;
  }
}

function checkMentionTrigger() {
  const el = textareaRef.value;
  if (!el) {
    closeMentionMenu();
    return;
  }
  const cursor = el.selectionStart ?? draft.value.length;
  const before = draft.value.slice(0, cursor);
  const match = before.match(/(?:^|[\s(])#([^\s#]{0,40})$/);
  if (!match) {
    closeMentionMenu();
    return;
  }

  const query = match[1] || "";
  const hashIndex = before.lastIndexOf("#");
  mentionStartPos.value = hashIndex;
  mentionQuery.value = query;
  mentionOpen.value = true;

  if (mentionDebounceTimer) clearTimeout(mentionDebounceTimer);
  mentionDebounceTimer = setTimeout(() => {
    void fetchMentionTickets(query);
  }, 150);
}

function onTextareaInput() {
  autoResize();
  checkMentionTrigger();
}

function triggerTicketMentionButton() {
  const el = textareaRef.value;
  const current = draft.value;
  const cursor = el ? el.selectionStart ?? current.length : current.length;
  const before = current.slice(0, cursor);
  const after = current.slice(cursor);
  const needsSpace = before.length > 0 && !/\s$/.test(before);
  const insert = `${needsSpace ? " " : ""}#`;
  draft.value = `${before}${insert}${after}`;
  const nextCursor = before.length + insert.length;
  void nextTick(() => {
    if (textareaRef.value) {
      textareaRef.value.focus();
      textareaRef.value.setSelectionRange(nextCursor, nextCursor);
    }
    autoResize();
    checkMentionTrigger();
  });
}

function selectTicketMention(item: MentionedTicketInfo) {
  const el = textareaRef.value;
  const cursor = el ? el.selectionStart ?? draft.value.length : draft.value.length;
  const start = mentionStartPos.value >= 0 ? mentionStartPos.value : cursor;
  const before = draft.value.slice(0, start);
  const after = draft.value.slice(cursor);
  const token = `#${item.ticket_id} `;
  draft.value = `${before}${token}${after}`;
  const nextCursor = before.length + token.length;
  closeMentionMenu();
  void nextTick(() => {
    if (textareaRef.value) {
      textareaRef.value.focus();
      textareaRef.value.setSelectionRange(nextCursor, nextCursor);
    }
    autoResize();
  });
}

function stageFile(file: File) {
  clearStagedFile();
  stagedFile.value = file;
  if (file.type.startsWith("image/")) {
    stagedPreviewUrl.value = URL.createObjectURL(file);
  }
}

function clearStagedFile() {
  if (stagedPreviewUrl.value) {
    URL.revokeObjectURL(stagedPreviewUrl.value);
    stagedPreviewUrl.value = null;
  }
  stagedFile.value = null;
  if (fileInputRef.value) {
    fileInputRef.value.value = "";
  }
}

function onFileSelected(ev: Event) {
  const input = ev.target as HTMLInputElement;
  const file = input.files?.[0];
  if (file) {
    stageFile(file);
  }
}

function handlePaste(ev: ClipboardEvent) {
  const items = ev.clipboardData?.items;
  if (!items) return;
  for (const item of Array.from(items)) {
    if (item.kind === "file") {
      const file = item.getAsFile();
      if (file) {
        ev.preventDefault();
        stageFile(file);
        return;
      }
    }
  }
}

function appendTranscript(text: string) {
  const clean = (text || "").trim();
  if (!clean) return;
  const existing = draft.value;
  draft.value = existing
    ? `${existing}${existing.endsWith(" ") || existing.endsWith("\n") ? "" : " "}${clean}`
    : clean;
  void nextTick(() => {
    autoResize();
    textareaRef.value?.focus();
  });
}

function handleKeydown(ev: KeyboardEvent) {
  if (mentionOpen.value) {
    if (ev.key === "Escape") {
      ev.preventDefault();
      closeMentionMenu();
      return;
    }
    if (mentionCandidates.value.length > 0) {
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        mentionIndex.value = (mentionIndex.value + 1) % mentionCandidates.value.length;
        return;
      }
      if (ev.key === "ArrowUp") {
        ev.preventDefault();
        mentionIndex.value =
          (mentionIndex.value - 1 + mentionCandidates.value.length) %
          mentionCandidates.value.length;
        return;
      }
      if (ev.key === "Enter" || ev.key === "Tab") {
        ev.preventDefault();
        selectTicketMention(mentionCandidates.value[mentionIndex.value]);
        return;
      }
    }
  }

  if (ev.key === "Escape" && props.replyingTo) {
    ev.preventDefault();
    emit("cancel-reply");
    return;
  }

  if (ev.key === "Enter" && !ev.shiftKey) {
    ev.preventDefault();
    submit();
  }
}

function submit() {
  if (!canSend.value || props.disabled || props.sending) return;
  closeMentionMenu();
  if (stagedFile.value) {
    const fileToSend = stagedFile.value;
    clearStagedFile();
    emit("send-file", fileToSend);
  }
  const textToSend = draft.value.trim();
  if (textToSend) {
    draft.value = "";
    void nextTick(autoResize);
    emit("send-text", textToSend);
  }
}

onBeforeUnmount(() => {
  if (mentionDebounceTimer) clearTimeout(mentionDebounceTimer);
  clearStagedFile();
});
</script>

<template>
  <div class="flex h-full overflow-hidden bg-[#f8fafc]">
    <!-- Left Sidebar: Stitch Conversation Inbox -->
    <aside class="flex w-96 max-w-full shrink-0 flex-col border-e border-gray-200 bg-white">
      <!-- Top Controls -->
      <div class="space-y-3 border-b border-gray-200 p-3.5">
        <!-- Support | Internal Mode Switcher (Agents / Internal Users with multiple modes) -->
        <div
          v-if="showModeSwitcher"
          class="grid grid-cols-2 gap-1 rounded-xl bg-gray-100 p-1"
        >
          <button
            type="button"
            class="flex items-center justify-center gap-1.5 rounded-lg py-1.5 text-xs font-semibold transition"
            :class="
              store.filters.mode === 'Support'
                ? 'bg-gray-900 text-white shadow-sm'
                : 'text-gray-600 hover:text-gray-900'
            "
            @click="switchMode('Support')"
          >
            <Icon icon="lucide:headphones" class="h-3.5 w-3.5" />
            <span>Support</span>
            <span
              v-if="store.supportUnread > 0"
              class="rounded-full px-1.5 py-0.5 text-[10px]"
              :class="store.filters.mode === 'Support' ? 'bg-white/20 text-white' : 'bg-[#008774] text-white'"
            >
              {{ store.supportUnread }}
            </span>
          </button>
          <button
            type="button"
            class="flex items-center justify-center gap-1.5 rounded-lg py-1.5 text-xs font-semibold transition"
            :class="
              store.filters.mode === 'Internal'
                ? 'bg-gray-900 text-white shadow-sm'
                : 'text-gray-600 hover:text-gray-900'
            "
            @click="switchMode('Internal')"
          >
            <Icon icon="lucide:users" class="h-3.5 w-3.5" />
            <span>Internal</span>
            <span
              v-if="store.internalUnread > 0"
              class="rounded-full px-1.5 py-0.5 text-[10px]"
              :class="store.filters.mode === 'Internal' ? 'bg-white/20 text-white' : 'bg-[#008774] text-white'"
            >
              {{ store.internalUnread }}
            </span>
          </button>
        </div>

        <!-- Search + Filter Modal Trigger -->
        <div class="flex items-center gap-2">
          <div class="relative flex-1">
            <Icon
              icon="lucide:search"
              class="pointer-events-none absolute start-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400"
            />
            <input
              v-model="searchInput"
              type="search"
              :placeholder="
                store.filters.mode === 'Support'
                  ? 'Search conversations by subject or message...'
                  : 'Search internal conversations...'
              "
              class="w-full rounded-xl border border-gray-200 bg-gray-50 py-2 ps-9 pe-3 text-xs text-gray-900 placeholder:text-gray-400 focus:border-[#008774] focus:bg-white focus:outline-none"
              @input="onSearchInput"
            />
          </div>
          <button
            type="button"
            class="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border transition"
            :class="
              activeAdvancedFilterCount > 0
                ? 'border-[#008774] bg-[#008774]/10 text-[#008774]'
                : 'border-gray-200 bg-white text-gray-600 hover:border-[#008774]'
            "
            title="Filter conversations"
            @click="showFilterModal = true"
          >
            <Icon icon="lucide:sliders-horizontal" class="h-4 w-4" />
            <span
              v-if="activeAdvancedFilterCount > 0"
              class="absolute -end-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#008774] px-1 text-[10px] font-bold text-white"
            >
              {{ activeAdvancedFilterCount }}
            </span>
          </button>
        </div>

        <!-- Row 1: Type / Subject Filter Chips -->
        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="chip in typeChips"
            :key="chip.value"
            type="button"
            class="inline-flex shrink-0 items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] font-medium transition"
            :class="
              store.filters.conversation_type === chip.value
                ? 'border-[#008774] bg-[#008774] text-white'
                : 'border-gray-200 bg-white text-gray-600 hover:bg-gray-50'
            "
            @click="selectTypeChip(chip.value)"
          >
            <Icon
              v-if="chip.icon"
              :icon="chip.icon"
              class="h-3 w-3"
              :class="store.filters.conversation_type === chip.value ? 'text-white' : chip.iconClass"
            />
            <span>{{ chip.label }}</span>
          </button>
        </div>

        <!-- Row 2: Status Filter Chips -->
        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="chip in statusChips"
            :key="chip.value"
            type="button"
            class="shrink-0 rounded-lg border px-2.5 py-1 text-[11px] font-medium transition"
            :class="
              store.filters.status === chip.value
                ? 'border-gray-900 bg-gray-900 text-white'
                : 'border-gray-200 bg-white text-gray-600 hover:bg-gray-50'
            "
            @click="selectStatusChip(chip.value)"
          >
            {{ chip.label }}
          </button>
        </div>
      </div>

      <!-- Conversation Cards List -->
      <div class="flex-1 space-y-2 overflow-y-auto bg-[#f8fafc] p-2.5">
        <div v-if="store.loading && store.items.length === 0" class="py-10 text-center text-xs text-gray-400">
          Loading conversations...
        </div>

        <div
          v-else-if="store.items.length === 0"
          class="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center"
        >
          <div class="flex h-12 w-12 items-center justify-center rounded-full bg-gray-100 text-gray-400">
            <Icon icon="lucide:messages-square" class="h-5 w-5" />
          </div>
          <p class="text-xs font-semibold text-gray-700">No conversations found</p>
          <p class="text-[11px] text-gray-400">Try clearing filters or start a new conversation.</p>
        </div>

        <button
          v-for="conv in store.items"
          :key="conv.name"
          type="button"
          class="flex w-full flex-col gap-2 rounded-xl border p-3 text-start transition"
          :class="
            store.activeConversation?.name === conv.name
              ? 'border-[#008774] bg-white shadow-sm ring-1 ring-[#008774]/30'
              : conv.unread_count > 0
              ? 'border-[#008774]/40 bg-white shadow-sm hover:border-[#008774]'
              : 'border-gray-200 bg-white hover:border-[#008774]/60'
          "
          @click="selectConversation(conv)"
        >
          <!-- Card Header: Badges + Time -->
          <div class="flex items-start justify-between gap-2">
            <div class="flex flex-wrap items-center gap-1">
              <span
                class="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold"
                :class="typeBadgeClass(conv.conversation_type)"
              >
                <Icon :icon="typeIcon(conv.conversation_type)" class="h-3 w-3" />
                <span>{{ conv.conversation_type }}</span>
              </span>
              <span
                class="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold"
                :class="statusBadgeClass(conv.status)"
              >
                <Icon v-if="statusIcon(conv.status)" :icon="statusIcon(conv.status)" class="h-2.5 w-2.5" />
                <span>{{ conv.status }}</span>
              </span>
              <span
                v-if="conv.linked_ticket"
                class="rounded-full bg-gray-900 px-2 py-0.5 font-mono text-[10px] font-semibold text-white"
              >
                #{{ conv.linked_ticket }}
              </span>
            </div>
            <span class="shrink-0 text-[10px] font-medium tabular-nums text-gray-400">
              {{ formatShortTime(conv.last_message_at) }}
            </span>
          </div>

          <!-- Customer Label (Agent view in Support mode) -->
          <div
            v-if="isAgent && conv.conversation_mode === 'Support' && conv.customer_name"
            class="flex items-center gap-1.5 text-[10px] font-medium text-[#008774]"
          >
            <Icon icon="lucide:building-2" class="h-3 w-3" />
            <span class="truncate">{{ conv.customer_name }}</span>
          </div>

          <!-- Title -->
          <div class="line-clamp-1 text-sm font-semibold text-gray-900" dir="auto">
            {{ conv.title }}
          </div>

          <!-- Last message preview -->
          <p class="line-clamp-2 text-xs text-gray-500" dir="auto">
            <span v-if="conv.last_message_by_name" class="font-medium text-gray-700">
              {{ conv.last_message_by_name }}:
            </span>
            {{ conv.last_message_preview || "No messages yet" }}
          </p>

          <!-- Footer: Privacy/Participants + Unread/State -->
          <div class="flex items-center justify-between border-t border-gray-100 pt-2 text-[11px] text-gray-500">
            <span v-if="conv.is_private" class="inline-flex items-center gap-1">
              <Icon icon="lucide:lock" class="h-3 w-3" />
              <span>Private</span>
            </span>
            <span v-else class="inline-flex items-center gap-1">
              <Icon icon="lucide:users" class="h-3 w-3" />
              <span>{{ conv.participant_count }} participants</span>
            </span>

            <span
              v-if="conv.unread_count > 0"
              class="inline-flex h-5 min-w-[20px] items-center justify-center rounded-full bg-gray-900 px-1.5 text-[10px] font-semibold tabular-nums text-white"
            >
              {{ conv.unread_count }}
            </span>
            <span v-else-if="conv.status === 'Closed' || conv.status === 'Ticket Linked'">
              Archived
            </span>
            <span v-else>Read</span>
          </div>
        </button>
      </div>

      <!-- Bottom New Conversation CTA -->
      <div class="border-t border-gray-200 bg-white p-3">
        <button
          type="button"
          class="flex w-full items-center justify-center gap-2 rounded-xl bg-[#008774] px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-[#009b85]"
          @click="showNewModal = true"
        >
          <Icon icon="lucide:message-square-plus" class="h-4 w-4" />
          <span>New Conversation</span>
        </button>
      </div>
    </aside>

    <!-- Right Pane: Active Conversation Thread -->
    <main class="flex min-w-0 flex-1 flex-col bg-[#f8fafc]">
      <div
        v-if="!store.activeConversation"
        class="flex flex-1 flex-col items-center justify-center gap-3 p-8 text-center"
      >
        <div class="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#008774]/10 text-[#008774]">
          <Icon icon="lucide:messages-square" class="h-7 w-7" />
        </div>
        <h2 class="text-base font-semibold text-gray-800">
          {{ store.filters.mode === "Support" ? "Support Conversations" : "Internal Conversations" }}
        </h2>
        <p class="max-w-sm text-xs text-gray-500">
          Select a conversation from the inbox or start a new subject-based thread.
        </p>
        <button
          type="button"
          class="mt-1 inline-flex items-center gap-2 rounded-xl bg-[#008774] px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-[#009b85]"
          @click="showNewModal = true"
        >
          <Icon icon="lucide:message-square-plus" class="h-4 w-4" />
          <span>New Conversation</span>
        </button>
      </div>

      <template v-else>
        <!-- Thread Header -->
        <header class="flex items-start justify-between gap-3 border-b border-gray-200 bg-white px-4 py-3">
          <div class="min-w-0 flex-1 space-y-1">
            <h1 class="truncate text-sm font-bold text-gray-900" dir="auto">
              {{ store.activeConversation.title }}
            </h1>
            <div class="flex flex-wrap items-center gap-1.5">
              <span
                class="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold"
                :class="typeBadgeClass(store.activeConversation.conversation_type)"
              >
                <Icon :icon="typeIcon(store.activeConversation.conversation_type)" class="h-3 w-3" />
                <span>{{ store.activeConversation.conversation_type }}</span>
              </span>
              <span
                class="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold"
                :class="statusBadgeClass(store.activeConversation.status)"
              >
                {{ store.activeConversation.status }}
              </span>
              <span
                v-if="store.activeConversation.is_private"
                class="inline-flex items-center gap-1 rounded-full bg-gray-100 px-2 py-0.5 text-[10px] font-semibold text-gray-600"
              >
                <Icon icon="lucide:lock" class="h-2.5 w-2.5" />
                <span>Private</span>
              </span>
              <button
                v-if="store.activeConversation.linked_ticket"
                type="button"
                class="inline-flex items-center gap-1 rounded-full bg-gray-900 px-2.5 py-0.5 text-[10px] font-semibold text-white transition hover:bg-gray-800"
                @click="navigateToTicket(store.activeConversation.linked_ticket)"
              >
                <Icon icon="lucide:ticket" class="h-3 w-3" />
                <span>Ticket #{{ store.activeConversation.linked_ticket }}</span>
                <Icon icon="lucide:arrow-up-right" class="h-3 w-3" />
              </button>
              <span
                v-else-if="store.activeConversation.reference_name"
                class="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2 py-0.5 text-[10px] font-semibold text-blue-700"
              >
                <Icon :icon="store.activeConversation.reference_doctype === 'Project' ? 'lucide:folder-kanban' : 'lucide:check-square'" class="h-3 w-3" />
                <span>{{ store.activeConversation.reference_label || store.activeConversation.reference_name }}</span>
              </span>
            </div>
          </div>

          <div class="flex shrink-0 items-center gap-2">
            <!-- Agent-ONLY Open Ticket button -->
            <button
              v-if="store.activeConversation.permissions.can_open_ticket"
              type="button"
              class="inline-flex items-center gap-1.5 rounded-xl bg-[#008774] px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-[#009b85]"
              @click="openEscalateFromHeader"
            >
              <Icon icon="lucide:ticket-plus" class="h-3.5 w-3.5" />
              <span>Open Ticket</span>
            </button>

            <button
              type="button"
              class="flex h-8 w-8 items-center justify-center rounded-full bg-[#008774]/10 text-[#008774] transition hover:bg-[#008774]/20"
              title="Conversation Info"
              @click="showInfoDrawer = true"
            >
              <Icon icon="lucide:info" class="h-4 w-4" />
            </button>
          </div>
        </header>

        <!-- Error Banner -->
        <div v-if="store.error" class="border-b border-red-200 bg-red-50 px-4 py-2 text-xs text-red-700">
          {{ store.error }}
        </div>

        <!-- Messages Feed (reusing Telegram-style reply + #ticket mentions + anonymous agent masking) -->
        <CommsMessageFeed
          :messages="activeMessages"
          :current-user-id="store.profile?.user || ''"
          :empty-hint="'Start discussing this topic below.'"
          :allow-reply="store.activeConversation.permissions.can_reply"
          :allow-create-ticket="store.activeConversation.permissions.can_open_ticket"
          :show-inline-room-switch="false"
          @open-ticket="(payload) => navigateToTicket(payload.ticketId)"
          @create-ticket-from-message="openEscalateFromMessage"
          @reply-to-message="(msg) => (replyingTo = msg)"
        />

        <!-- Bottom Area: Ticket Linked Archive Banner OR Archived Banner OR Composer -->
        <div
          v-if="store.activeConversation.status === 'Ticket Linked' && store.activeConversation.linked_ticket"
          class="border-t border-gray-200 bg-white px-4 py-3"
        >
          <div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#008774]/25 bg-[#008774]/5 px-4 py-3">
            <div class="flex items-center gap-2.5 text-xs text-gray-800">
              <div class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#008774] text-white">
                <Icon icon="lucide:archive" class="h-4 w-4" />
              </div>
              <div>
                <div class="font-semibold">
                  Conversation closed &amp; linked to Ticket #{{ store.activeConversation.linked_ticket }}
                </div>
                <div class="text-[11px] text-gray-500">
                  This conversation is archived for reference. Please continue all follow-up inside the ticket.
                </div>
              </div>
            </div>
            <button
              type="button"
              class="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#008774] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#009b85]"
              @click="navigateToTicket(store.activeConversation.linked_ticket)"
            >
              <span>Open Ticket #{{ store.activeConversation.linked_ticket }}</span>
              <Icon icon="lucide:arrow-up-right" class="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        <div
          v-else-if="store.activeConversation.is_archived || !store.activeConversation.permissions.can_reply"
          class="flex items-center justify-center gap-2 border-t border-gray-200 bg-gray-50 px-4 py-3 text-xs text-gray-500"
        >
          <Icon icon="lucide:lock" class="h-4 w-4" />
          <span>This conversation is {{ store.activeConversation.status }} and archived (read-only).</span>
        </div>

        <div v-else class="border-t border-gray-200 bg-white px-4 py-3">
          <CommsComposer
            :sending="sending"
            :channel-id="store.activeConversation.raven_channel"
            :replying-to="replyingTo"
            @send-text="handleSendText"
            @send-file="handleSendFile"
            @cancel-reply="replyingTo = null"
          />
        </div>
      </template>
    </main>

    <!-- Modals -->
    <ConversationFilterModal
      v-model="showFilterModal"
      :mode="store.filters.mode"
      :privacy="store.filters.privacy"
      :initiated-by="store.filters.initiated_by"
      :customer="store.filters.customer"
      :is-agent="isAgent"
      :initiator-options="initiatorOptions"
      :customer-options="customerOptions"
      @apply="applyAdvancedFilters"
    />

    <NewConversationModal
      v-model="showNewModal"
      :mode="store.filters.mode"
      :is-agent="isAgent"
      :default-customer="store.filters.customer || store.profile?.default_customer"
      :customer-options="customerOptions"
      @created="onConversationCreated"
    />

    <ConversationInfoDrawer
      v-model="showInfoDrawer"
      :conversation="store.activeConversation"
      @escalate="
        showInfoDrawer = false;
        openEscalateFromHeader();
      "
      @open-ticket="(tid) => navigateToTicket(tid)"
    />

    <EscalateTicketModal
      v-model="showEscalateModal"
      :conversation="store.activeConversation"
      :source-message-id="escalateSourceMsgId"
      :initial-description="escalateInitialDesc"
      @created="onTicketEscalated"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { Icon } from "@iconify/vue";
import { call } from "frappe-ui";
import { AGENT_PORTAL_TICKET } from "@/router";
import { isCustomerPortal, createToast } from "@/utils";
import { useConversationsStore, type CommsConversation } from "@/stores/conversations";
import { commsState, formatCommsError, type CommsMessage } from "@/composables/useRavenComms";
import CommsMessageFeed from "@/components/comms/CommsMessageFeed.vue";
import CommsComposer from "@/components/comms/CommsComposer.vue";
import ConversationFilterModal from "@/components/comms/ConversationFilterModal.vue";
import NewConversationModal from "@/components/comms/NewConversationModal.vue";
import ConversationInfoDrawer from "@/components/comms/ConversationInfoDrawer.vue";
import EscalateTicketModal from "@/components/comms/EscalateTicketModal.vue";

const props = defineProps<{
  initialGroupId?: string;
}>();

const route = useRoute();
const router = useRouter();
const store = useConversationsStore();

const searchInput = ref("");
const sending = ref(false);
const replyingTo = ref<CommsMessage | null>(null);
const showFilterModal = ref(false);
const showNewModal = ref(false);
const showInfoDrawer = ref(false);
const showEscalateModal = ref(false);
const escalateSourceMsgId = ref<string | null>(null);
const escalateInitialDesc = ref("");
const customerOptions = ref<Array<{ name: string; customer_name: string }>>([]);
const colleagueOptions = ref<Array<{ user: string; full_name: string }>>([]);

let searchTimer: ReturnType<typeof setTimeout> | null = null;

const isAgent = computed(() => Boolean(store.profile?.is_agent && !store.profile?.is_external));
const showModeSwitcher = computed(() => (store.profile?.modes?.length || 0) > 1);

const activeMessages = computed<CommsMessage[]>(() => {
  const ch = store.activeConversation?.raven_channel;
  return ch ? commsState.messagesByChannel[ch] || [] : [];
});

const activeAdvancedFilterCount = computed(() => {
  let count = 0;
  if (store.filters.privacy !== "all") count += 1;
  if (store.filters.initiated_by !== "all") count += 1;
  if (store.filters.customer) count += 1;
  return count;
});

const typeChips = computed(() => {
  if (store.filters.mode === "Support") {
    return [
      { value: "all", label: "All Types", icon: "", iconClass: "" },
      { value: "Issue", label: "Issue", icon: "lucide:bug", iconClass: "text-red-500" },
      { value: "Request", label: "Request", icon: "lucide:clipboard-list", iconClass: "text-[#008774]" },
      { value: "Inquiry", label: "Inquiry", icon: "lucide:help-circle", iconClass: "text-teal-500" },
    ];
  }
  return [
    { value: "all", label: "All Subjects", icon: "", iconClass: "" },
    { value: "General", label: "General", icon: "lucide:message-square-text", iconClass: "text-[#008774]" },
    { value: "Project", label: "Project", icon: "lucide:folder-kanban", iconClass: "text-blue-500" },
    { value: "Task", label: "Task", icon: "lucide:check-square", iconClass: "text-amber-500" },
  ];
});

const statusChips = computed(() => {
  if (store.filters.mode === "Support") {
    return [
      { value: "all", label: "All Statuses" },
      { value: "Open", label: "Open" },
      { value: "Ticket Linked", label: "Ticket Linked" },
      { value: "Solved", label: "Solved" },
      { value: "Closed", label: "Closed" },
      { value: "Cancelled", label: "Cancelled" },
    ];
  }
  return [
    { value: "all", label: "All Statuses" },
    { value: "Active", label: "Active" },
    { value: "Closed", label: "Closed" },
  ];
});

const initiatorOptions = computed(() => {
  const me = store.profile?.user;
  return colleagueOptions.value.filter((u) => u.user !== me);
});

async function loadMetaOptions() {
  try {
    if (isAgent.value) {
      const custs = await call("etms_comms_link.api.channels.search_customers", { query: "", limit: 40 });
      customerOptions.value = Array.isArray(custs) ? custs : [];
    } else if (store.profile?.is_external) {
      colleagueOptions.value = await store.getCustomerColleagues();
    }
  } catch {
    // ignore
  }
}

onMounted(async () => {
  await store.init();
  if (typeof route.query.customer === "string" && route.query.customer) {
    store.filters.customer = route.query.customer;
    store.filters.mode = "Support";
  }
  await loadMetaOptions();
  await store.fetchConversations();

  const initialId = props.initialGroupId || (typeof route.params.groupId === "string" ? route.params.groupId : "");
  if (initialId) {
    await store.openConversation(initialId);
  }
});

watch(
  () => props.initialGroupId,
  async (newId) => {
    if (newId && newId !== store.activeConversation?.name && newId !== store.activeConversation?.raven_channel) {
      await store.openConversation(newId);
    }
  }
);

async function switchMode(mode: "Support" | "Internal") {
  if (store.filters.mode === mode) return;
  replyingTo.value = null;
  store.activeConversation = null;
  await store.fetchConversations({
    mode,
    conversation_type: "all",
    status: "all",
    privacy: "all",
    initiated_by: "all",
  });
}

function onSearchInput() {
  if (searchTimer) clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    store.fetchConversations({ q: searchInput.value.trim() });
  }, 280);
}

function selectTypeChip(val: string) {
  store.fetchConversations({ conversation_type: val });
}

function selectStatusChip(val: string) {
  store.fetchConversations({ status: val });
}

function applyAdvancedFilters(payload: { privacy: string; initiated_by: string; customer: string }) {
  store.fetchConversations(payload);
}

async function selectConversation(conv: CommsConversation) {
  replyingTo.value = null;
  await store.openConversation(conv.name);
}

async function onConversationCreated(conv: CommsConversation) {
  replyingTo.value = null;
  await store.openConversation(conv.name);
}

async function handleSendText(text: string) {
  if (!store.activeConversation) return;
  sending.value = true;
  try {
    await store.sendText(text, replyingTo.value?.name || null);
    replyingTo.value = null;
  } catch (err) {
    createToast({ title: formatCommsError(err), icon: "x", iconClasses: "text-red-600" });
  } finally {
    sending.value = false;
  }
}

async function handleSendFile(payload: File | { file: File; text: string }) {
  if (!store.activeConversation) return;
  sending.value = true;
  try {
    const file = payload instanceof File ? payload : payload.file;
    const text = payload instanceof File ? "" : payload.text || "";
    await store.sendFile(file, text, replyingTo.value?.name || null);
    replyingTo.value = null;
  } catch (err) {
    createToast({ title: formatCommsError(err), icon: "x", iconClasses: "text-red-600" });
  } finally {
    sending.value = false;
  }
}

function openEscalateFromHeader() {
  escalateSourceMsgId.value = null;
  escalateInitialDesc.value = "";
  showEscalateModal.value = true;
}

function openEscalateFromMessage(msg: CommsMessage) {
  escalateSourceMsgId.value = msg.name;
  escalateInitialDesc.value = msg.text || "";
  showEscalateModal.value = true;
}

function onTicketEscalated(payload: { ticket_id: string; subject: string }) {
  createToast({
    title: `Ticket #${payload.ticket_id} created — conversation archived`,
    icon: "check",
    iconClasses: "text-green-600",
  });
}

function navigateToTicket(ticketId: string) {
  if (!ticketId) return;
  router.push({
    name: isCustomerPortal.value ? "TicketCustomer" : AGENT_PORTAL_TICKET,
    params: { ticketId: String(ticketId) },
  });
}

function typeIcon(t: string): string {
  if (t === "Issue") return "lucide:bug";
  if (t === "Request") return "lucide:clipboard-list";
  if (t === "Inquiry") return "lucide:help-circle";
  if (t === "Project") return "lucide:folder-kanban";
  if (t === "Task") return "lucide:check-square";
  return "lucide:message-square-text";
}

function typeBadgeClass(t: string): string {
  if (t === "Issue") return "bg-red-50 text-red-700";
  if (t === "Request") return "bg-[#008774]/10 text-[#008774]";
  if (t === "Inquiry") return "bg-teal-50 text-teal-700";
  if (t === "Project") return "bg-blue-50 text-blue-700";
  if (t === "Task") return "bg-amber-50 text-amber-700";
  return "bg-gray-100 text-gray-700";
}

function statusBadgeClass(s: string): string {
  if (s === "Open") return "bg-[#2bb9a9]/15 text-[#008774]";
  if (s === "Ticket Linked") return "bg-gray-900 text-white";
  if (s === "Solved") return "bg-green-50 text-green-700";
  if (s === "Cancelled") return "bg-red-50 text-red-700";
  return "bg-gray-100 text-gray-600";
}

function statusIcon(s: string): string {
  if (s === "Ticket Linked") return "lucide:ticket";
  if (s === "Solved") return "lucide:check-circle-2";
  if (s === "Closed") return "lucide:lock";
  if (s === "Cancelled") return "lucide:x-circle";
  return "";
}

function formatShortTime(raw: string): string {
  if (!raw) return "";
  const d = new Date(raw.replace(" ", "T"));
  if (Number.isNaN(d.getTime())) return "";
  const now = new Date();
  if (d.toDateString() === now.toDateString()) {
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }
  return d.toLocaleDateString([], { month: "short", day: "numeric" });
}
</script>

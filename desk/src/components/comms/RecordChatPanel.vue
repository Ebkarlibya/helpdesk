<template>
  <div class="flex h-full flex-col overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-xs">
    <!-- Panel Header -->
    <div
      class="flex flex-wrap items-center justify-between gap-2 border-b border-gray-200 px-4 py-3"
    >
      <div class="flex items-center gap-2.5">
        <div
          class="flex h-8 w-8 shrink-0 items-center justify-center overflow-hidden rounded-xl"
          :class="
            activeGroup?.group_image && activeScope !== 'Record Internal'
              ? 'bg-white ring-1 ring-gray-200'
              : activeScope === 'Record Internal'
              ? 'bg-amber-100 text-amber-700'
              : 'bg-emerald-50 text-emerald-700'
          "
        >
          <img
            v-if="activeGroup?.group_image && activeScope !== 'Record Internal'"
            :src="activeGroup.group_image"
            :alt="activeGroup.group_name"
            class="h-full w-full object-cover"
          />
          <Icon
            v-else
            :icon="activeScope === 'Record Internal' ? 'lucide:shield-alert' : 'lucide:message-square'"
            class="h-4 w-4"
          />
        </div>
        <div>
          <div class="flex items-center gap-2">
            <span class="text-sm font-semibold text-gray-900">
              {{ title || `${doctype} #${docname}` }}
            </span>
            <span
              class="inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-medium"
              :class="
                comms.commsState.status === 'connected'
                  ? 'bg-emerald-50 text-emerald-700'
                  : comms.commsState.status === 'error'
                  ? 'bg-rose-50 text-rose-700'
                  : 'bg-amber-50 text-amber-700'
              "
            >
              <span
                class="h-1.5 w-1.5 rounded-full"
                :class="
                  comms.commsState.status === 'connected'
                    ? 'bg-emerald-500 animate-pulse'
                    : comms.commsState.status === 'error'
                    ? 'bg-rose-500'
                    : 'bg-amber-500'
                "
              />
              {{ comms.commsState.status }}
            </span>
          </div>
          <p v-if="activeGroup" class="text-[11px] text-gray-500">
            {{ activeGroup.member_count || 0 }} member(s) · {{ activeScope === "Record Internal" ? "Agents Only" : "Customer & Support" }}
          </p>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <a
          v-if="!comms.session?.is_external && comms.session?.raven_url"
          :href="comms.session.raven_url"
          target="_blank"
          rel="noopener"
          class="inline-flex items-center gap-1 rounded-lg border border-gray-200 bg-white px-2.5 py-1 text-[11px] font-medium text-gray-700 transition hover:bg-gray-50"
          title="Open Frappe Raven"
        >
          <span>Open in Raven</span>
          <Icon icon="lucide:external-link" class="h-3 w-3" />
        </a>

        <span
          v-if="activeGroup?.is_muted"
          class="inline-flex items-center gap-1 rounded-full bg-gray-100 px-2.5 py-1 text-[11px] font-medium text-gray-600"
        >
          <Icon icon="lucide:lock" class="h-3 w-3" />
          Read-Only
        </span>

        <!-- Segmented Scope Switcher -->
        <div
          v-if="allowInternal && availableScopes.length > 1"
          class="inline-flex rounded-xl border border-gray-200 bg-gray-100 p-0.5"
        >
          <button
            v-for="sc in availableScopes"
            :key="sc"
            type="button"
            class="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium transition-all"
            :class="
              activeScope === sc
                ? 'bg-white text-gray-900 shadow-2xs'
                : 'text-gray-600 hover:text-gray-900'
            "
            @click="switchScope(sc)"
          >
            <Icon
              :icon="sc === 'Record Internal' ? 'lucide:lock' : 'lucide:users'"
              class="h-3 w-3"
            />
            <span>{{ sc === "Record Internal" ? "Internal Team" : "Customer Room" }}</span>
          </button>
        </div>
      </div>
    </div>

    <div
      v-if="panelError || comms.error"
      class="mx-4 mt-3 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700"
    >
      <Icon icon="lucide:alert-circle" class="h-4 w-4 shrink-0" />
      <span>{{ panelError || comms.error }}</span>
    </div>

    <div
      v-if="initializing"
      class="flex flex-1 flex-col items-center justify-center gap-2 bg-slate-50/70 p-6 text-sm text-gray-500"
    >
      <Icon icon="lucide:loader-2" class="h-5 w-5 animate-spin text-gray-400" />
      <span>Connecting to ETMS Comms Link...</span>
    </div>

    <div
      v-else-if="!eligible"
      class="flex flex-1 flex-col items-center justify-center gap-2 bg-slate-50/70 p-6 text-center text-sm text-gray-500"
    >
      <Icon icon="lucide:shield-off" class="h-6 w-6 text-gray-400" />
      <span>{{ ineligibleReason || "Live chat is not enabled for your account on this record." }}</span>
    </div>

    <template v-else>
      <div
        v-if="!activeGroup"
        class="flex flex-1 flex-col items-center justify-center gap-3 bg-slate-50/70 p-6 text-center"
      >
        <div class="flex h-12 w-12 items-center justify-center rounded-2xl bg-white shadow-sm ring-1 ring-gray-200">
          <Icon
            :icon="activeScope === 'Record Internal' ? 'lucide:lock' : 'lucide:message-circle-plus'"
            class="h-6 w-6 text-gray-600"
          />
        </div>
        <div>
          <p class="text-sm font-medium text-gray-800">
            {{ activeScope === "Record Internal" ? "Internal escalation room not started" : "Live chat room not started yet" }}
          </p>
          <p class="mt-0.5 text-xs text-gray-500">
            Initialize the live chat room to message and share files in real time.
          </p>
        </div>
        <Button
          label="Start Live Chat Room"
          variant="solid"
          theme="gray"
          :loading="startingGroup"
          @click="initGroupForScope(activeScope)"
        />
      </div>

      <template v-else>
        <CommsMessageFeed
          :messages="messages"
          :current-user-id="comms.commsState.userId"
          :allow-reply="!activeGroup.is_muted"
          @open-ticket="handleOpenTicket"
          @reply-to-message="(m) => (replyingTo = m)"
        />

        <div
          v-if="activeGroup.is_muted"
          class="flex items-center justify-center gap-2 border-t border-gray-200 bg-gray-50 px-4 py-3 text-xs font-medium text-gray-600"
        >
          <Icon icon="lucide:lock" class="h-3.5 w-3.5" />
          <span>This room is read-only because the record is closed.</span>
        </div>

        <div v-else class="border-t border-gray-200 bg-white p-3">
          <CommsComposer
            :doctype="doctype"
            :docname="docname"
            :channel-id="activeGroup.raven_channel"
            :sending="sending"
            :internal-warning="activeScope === 'Record Internal'"
            :replying-to="replyingTo"
            :placeholder="
              activeScope === 'Record Internal'
                ? 'Write an internal note, type # to link a ticket, or dictate with STT...'
                : 'Message customer, type # to link a ticket, or dictate with STT...'
            "
            @send-text="handleSendText"
            @send-file="handleSendFile"
            @cancel-reply="replyingTo = null"
          />
        </div>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { Button } from "frappe-ui";
import { Icon } from "@iconify/vue";
import { formatCommsError, type CommsMessage } from "@/composables/useRavenComms";
import { useCommsStore, type CommsChannel } from "@/stores/comms";
import { isCustomerPortal } from "@/utils";
import CommsComposer from "@/components/comms/CommsComposer.vue";
import CommsMessageFeed from "@/components/comms/CommsMessageFeed.vue";

const props = withDefaults(
  defineProps<{
    doctype: string;
    docname: string | number;
    sourceApp?: string;
    allowInternal?: boolean;
    title?: string;
  }>(),
  {
    sourceApp: "support_link",
    allowInternal: false,
    title: "",
  }
);

const router = useRouter();
const comms = useCommsStore();
const initializing = ref(true);
const startingGroup = ref(false);
const sending = ref(false);
const replyingTo = ref<CommsMessage | null>(null);
const eligible = ref(true);
const ineligibleReason = ref("");
const panelError = ref<string | null>(null);
const availableScopes = ref<string[]>(["Record External"]);
const activeScope = ref("Record External");
const groupsByScope = ref<Record<string, CommsChannel>>({});

const activeGroup = computed(
  () => groupsByScope.value[activeScope.value] || null
);

const messages = computed(() => {
  const gid = activeGroup.value?.raven_channel;
  if (!gid) return [];
  return comms.commsState.messagesByChannel[gid] || [];
});

async function initPanel() {
  initializing.value = true;
  panelError.value = null;
  try {
    await comms.ensureConnected();
    const ctx = await comms.getRecordChatContext({
      reference_doctype: props.doctype,
      reference_name: props.docname,
      source_app: props.sourceApp,
    });

    eligible.value = Boolean(ctx?.eligible);
    ineligibleReason.value = ctx?.reason || "";
    availableScopes.value = Array.isArray(ctx?.scopes)
      ? ctx.scopes
      : ["Record External"];

    if (!props.allowInternal) {
      availableScopes.value = availableScopes.value.filter(
        (s) => s !== "Record Internal"
      );
    }

    const mapped: Record<string, CommsChannel> = {};
    for (const g of ctx?.groups || []) {
      mapped[g.group_scope] = g;
    }
    groupsByScope.value = mapped;

    if (!availableScopes.value.includes(activeScope.value)) {
      activeScope.value = availableScopes.value[0] || "Record External";
    }

    if (activeGroup.value?.raven_channel) {
      await comms.loadMessages(activeGroup.value.raven_channel);
    }
  } catch (err: unknown) {
    panelError.value = formatCommsError(err);
  } finally {
    initializing.value = false;
  }
}

async function initGroupForScope(scope: string) {
  startingGroup.value = true;
  panelError.value = null;
  try {
    const grp = await comms.getOrCreateRecordGroup({
      reference_doctype: props.doctype,
      reference_name: props.docname,
      scope,
      source_app: props.sourceApp,
    });
    groupsByScope.value = {
      ...groupsByScope.value,
      [scope]: grp,
    };
    await comms.loadMessages(grp.raven_channel);
  } catch (err: unknown) {
    panelError.value = formatCommsError(err);
  } finally {
    startingGroup.value = false;
  }
}

async function switchScope(scope: string) {
  activeScope.value = scope;
  replyingTo.value = null;
  const grp = groupsByScope.value[scope];
  if (grp?.raven_channel) {
    await comms.loadMessages(grp.raven_channel);
  }
}

async function handleSendText(text: string) {
  if (!activeGroup.value?.raven_channel || sending.value) return;
  sending.value = true;
  panelError.value = null;
  const replyId = replyingTo.value?.name || null;
  try {
    await comms.sendTextMessage(activeGroup.value.raven_channel, text, replyId);
    replyingTo.value = null;
  } catch (err: unknown) {
    panelError.value = formatCommsError(err);
  } finally {
    sending.value = false;
  }
}

async function handleSendFile(file: File) {
  if (!activeGroup.value?.raven_channel) return;
  sending.value = true;
  panelError.value = null;
  const replyId = replyingTo.value?.name || null;
  try {
    await comms.uploadAndSendFile({
      channelId: activeGroup.value.raven_channel,
      file,
      doctype: props.doctype,
      docname: props.docname,
      replyTo: replyId,
    });
    replyingTo.value = null;
  } catch (err: unknown) {
    panelError.value = formatCommsError(err);
  } finally {
    sending.value = false;
  }
}

function handleOpenTicket(payload: { ticketId: string; openChat?: boolean }) {
  if (!payload.ticketId) return;
  const openChat = Boolean(payload.openChat);
  if (isCustomerPortal.value || comms.session?.is_external) {
    router.push({
      name: "TicketCustomer",
      params: { ticketId: payload.ticketId },
      query: openChat ? { chat: "1" } : {},
    });
  } else {
    router.push({
      name: "TicketAgent",
      params: { ticketId: payload.ticketId },
      query: openChat ? { tab: "live_chat" } : {},
    });
  }
}

watch(
  () => `${props.doctype}:${props.docname}`,
  () => {
    void initPanel();
  }
);

onMounted(() => {
  void initPanel();
});
</script>

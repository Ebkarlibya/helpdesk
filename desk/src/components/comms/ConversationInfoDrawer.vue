<template>
  <Dialog v-model="open" :options="{ title: 'Conversation Info', size: 'lg' }">
    <template #body-content>
      <div v-if="conversation" class="space-y-4">
        <!-- Metadata Card -->
        <div class="space-y-3 rounded-xl border border-gray-200 bg-white p-4">
          <div class="grid grid-cols-2 gap-3 text-xs">
            <div class="space-y-1">
              <span class="text-[11px] text-gray-400">{{ conversation.conversation_mode === "Support" ? "Type" : "Subject" }}</span>
              <div>
                <span class="inline-flex items-center gap-1 rounded-full bg-gray-100 px-2.5 py-0.5 font-semibold text-gray-700">
                  {{ conversation.conversation_type }}
                </span>
              </div>
            </div>
            <div class="space-y-1">
              <span class="text-[11px] text-gray-400">Current Status</span>
              <div>
                <span class="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-semibold" :class="statusBadgeClass">
                  {{ conversation.status }}
                </span>
              </div>
            </div>
            <div class="space-y-1">
              <span class="text-[11px] text-gray-400">Created On</span>
              <div class="font-medium text-gray-800">{{ formatDate(conversation.creation) }}</div>
            </div>
            <div v-if="conversation.linked_ticket" class="space-y-1">
              <span class="text-[11px] text-gray-400">Linked Ticket</span>
              <div>
                <button
                  type="button"
                  class="font-semibold text-[#008774] hover:underline"
                  @click="emit('open-ticket', conversation.linked_ticket)"
                >
                  #{{ conversation.linked_ticket }}
                </button>
              </div>
            </div>
            <div v-else-if="conversation.reference_name" class="space-y-1">
              <span class="text-[11px] text-gray-400">Linked {{ conversation.reference_doctype }}</span>
              <div class="truncate font-semibold text-[#008774]">
                {{ conversation.reference_label || conversation.reference_name }}
              </div>
            </div>
          </div>

          <!-- Edit Short Title (Agent in Support, Creator in Internal) -->
          <div v-if="conversation.permissions.can_edit_title" class="border-t border-gray-100 pt-3">
            <label class="mb-1 block text-[11px] font-semibold text-gray-600">Conversation Title</label>
            <div class="flex gap-2">
              <input
                v-model="draftTitle"
                type="text"
                class="flex-1 rounded-xl border border-gray-200 px-3 py-1.5 text-xs text-gray-900 focus:border-[#008774] focus:outline-none"
                dir="auto"
              />
              <Button
                variant="outline"
                theme="gray"
                size="sm"
                label="Save"
                :loading="savingTitle"
                @click="saveTitle"
              />
            </div>
          </div>

          <!-- Privacy Toggle (Support mode) -->
          <label
            v-if="conversation.conversation_mode === 'Support'"
            class="flex items-center justify-between gap-3 border-t border-gray-100 pt-3"
            :class="conversation.permissions.can_toggle_privacy ? 'cursor-pointer' : 'opacity-60'"
          >
            <div class="flex items-center gap-2.5">
              <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-gray-100 text-gray-700">
                <Icon icon="lucide:lock" class="h-4 w-4" />
              </div>
              <div>
                <div class="text-xs font-semibold text-gray-800">Private Conversation</div>
                <div class="text-[11px] text-gray-500">Only creator and support team can view</div>
              </div>
            </div>
            <input
              type="checkbox"
              :checked="conversation.is_private"
              :disabled="!conversation.permissions.can_toggle_privacy || togglingPrivacy"
              class="h-4 w-4 rounded border-gray-300 text-[#008774] focus:ring-[#008774]"
              @change="togglePrivacy"
            />
          </label>
        </div>

        <!-- Agent-only Ticket Conversion & Status Actions -->
        <div
          v-if="conversation.permissions.can_open_ticket"
          class="flex items-center justify-between gap-3 rounded-xl border border-[#008774]/25 bg-[#008774]/5 p-3.5"
        >
          <div class="text-xs text-gray-700">
            <div class="font-semibold text-gray-900">Escalate to Support Ticket</div>
            <div class="text-[11px] text-gray-500">Creates an HD Ticket and archives this conversation.</div>
          </div>
          <button
            type="button"
            class="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#008774] px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-[#009b85]"
            @click="emit('escalate')"
          >
            <Icon icon="lucide:ticket-plus" class="h-4 w-4" />
            <span>Open Ticket</span>
          </button>
        </div>

        <!-- Close / Reopen Controls -->
        <div
          v-if="conversation.permissions.can_close || conversation.permissions.can_reopen"
          class="flex flex-wrap items-center gap-2"
        >
          <button
            v-if="conversation.permissions.can_close"
            type="button"
            class="inline-flex items-center gap-1.5 rounded-xl border border-gray-200 bg-white px-3 py-1.5 text-xs font-semibold text-gray-700 transition hover:bg-gray-50"
            @click="confirmClose = true"
          >
            <Icon icon="lucide:lock" class="h-3.5 w-3.5" />
            <span>{{ conversation.conversation_mode === "Internal" ? "Close Internal Conversation" : "Close Conversation" }}</span>
          </button>

          <button
            v-if="conversation.permissions.can_close && conversation.conversation_mode === 'Support'"
            type="button"
            class="inline-flex items-center gap-1.5 rounded-xl border border-green-200 bg-green-50 px-3 py-1.5 text-xs font-semibold text-green-700 transition hover:bg-green-100"
            @click="changeStatus('Solved')"
          >
            <Icon icon="lucide:check-circle-2" class="h-3.5 w-3.5" />
            <span>Mark Solved</span>
          </button>

          <button
            v-if="conversation.permissions.can_reopen"
            type="button"
            class="inline-flex items-center gap-1.5 rounded-xl border border-[#008774]/30 bg-[#008774]/10 px-3 py-1.5 text-xs font-semibold text-[#008774] transition hover:bg-[#008774]/15"
            @click="changeStatus('Open')"
          >
            <Icon icon="lucide:rotate-ccw" class="h-3.5 w-3.5" />
            <span>Reopen Conversation</span>
          </button>
        </div>

        <!-- Participants Section -->
        <div class="space-y-3 rounded-xl border border-gray-200 bg-white p-4">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2 text-xs font-semibold text-gray-800">
              <Icon icon="lucide:users" class="h-4 w-4 text-[#008774]" />
              <span>
                {{ conversation.conversation_mode === "Support" ? "Customer Team & Support" : "Internal Team" }}
                ({{ conversation.participants?.length || conversation.participant_count }})
              </span>
            </div>
          </div>

          <div class="space-y-2">
            <div
              v-for="p in conversation.participants || []"
              :key="p.user"
              class="flex items-center justify-between gap-2 rounded-lg border border-gray-100 px-2.5 py-2"
            >
              <div class="flex min-w-0 items-center gap-2.5">
                <div class="flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-full bg-gray-100 text-xs font-semibold text-gray-700">
                  <img v-if="p.user_image" :src="p.user_image" :alt="p.full_name" class="h-full w-full object-cover" />
                  <Icon v-else-if="p.is_support_team" icon="lucide:headset" class="h-4 w-4 text-[#008774]" />
                  <span v-else>{{ (p.full_name || p.user).slice(0, 2).toUpperCase() }}</span>
                </div>
                <div class="min-w-0">
                  <div class="truncate text-xs font-semibold text-gray-900">
                    {{ p.full_name }}
                    <span v-if="p.is_you" class="text-gray-400">(You)</span>
                  </div>
                  <div class="truncate text-[11px] text-gray-500">
                    {{ p.designation || p.participant_kind }}
                  </div>
                </div>
              </div>
              <div class="flex items-center gap-1.5">
                <span
                  class="rounded-full px-2 py-0.5 text-[10px] font-semibold"
                  :class="
                    p.role === 'Creator' || p.role === 'Admin'
                      ? 'bg-[#008774]/10 text-[#008774]'
                      : 'bg-gray-100 text-gray-600'
                  "
                >
                  {{ p.role }}
                </span>
                <button
                  v-if="conversation.permissions.can_manage_participants && p.role !== 'Creator' && !p.is_support_team && !p.is_you"
                  type="button"
                  class="rounded p-1 text-gray-400 hover:bg-red-50 hover:text-red-600"
                  title="Remove participant"
                  @click="removeParticipant(p.user)"
                >
                  <Icon icon="lucide:x" class="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </div>

          <!-- Add Participant -->
          <div v-if="conversation.permissions.can_manage_participants" class="flex items-center gap-2 border-t border-gray-100 pt-3">
            <div class="flex-1">
              <LinkAutocomplete
                v-model="selectedNewUser"
                :options="addableUserOptions"
                placeholder="Search participant..."
                :empty-text="
                  conversation.reference_doctype === 'Project'
                    ? 'No other project members'
                    : conversation.reference_doctype === 'Task'
                    ? 'No other task members'
                    : 'No matching colleagues'
                "
              />
            </div>
            <Button
              variant="solid"
              theme="gray"
              size="sm"
              label="Add"
              :disabled="!selectedNewUser"
              @click="addParticipant"
            />
          </div>
        </div>

        <p v-if="errorMsg" class="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{{ errorMsg }}</p>
      </div>
    </template>
  </Dialog>

  <!-- Close Confirmation Dialog -->
  <Dialog
    v-model="confirmClose"
    :options="{
      title: conversation?.conversation_mode === 'Internal' ? 'Close Internal Conversation?' : 'Close Conversation?',
      size: 'sm',
    }"
  >
    <template #body-content>
      <div class="space-y-4">
        <p class="text-xs text-gray-600">
          Members will no longer be able to send new messages unless the conversation is reopened.
        </p>
        <div class="flex justify-end gap-2">
          <Button variant="outline" theme="gray" label="Cancel" @click="confirmClose = false" />
          <button
            type="button"
            class="rounded-xl bg-gray-900 px-4 py-2 text-xs font-semibold text-white hover:bg-gray-800"
            @click="confirmCloseAction"
          >
            Close Conversation
          </button>
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, Dialog } from "frappe-ui";
import { Icon } from "@iconify/vue";
import LinkAutocomplete from "@/components/comms/LinkAutocomplete.vue";
import { useConversationsStore, type CommsConversation } from "@/stores/conversations";
import { formatCommsError } from "@/composables/useRavenComms";

const props = defineProps<{
  modelValue: boolean;
  conversation: CommsConversation | null;
}>();

const emit = defineEmits<{
  (e: "update:modelValue", value: boolean): void;
  (e: "escalate"): void;
  (e: "open-ticket", ticketId: string): void;
}>();

const store = useConversationsStore();
const open = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const draftTitle = ref("");
const savingTitle = ref(false);
const togglingPrivacy = ref(false);
const confirmClose = ref(false);
const selectedNewUser = ref("");
const candidateUsers = ref<Array<{ user: string; full_name: string }>>([]);
const errorMsg = ref("");

const statusBadgeClass = computed(() => {
  const s = props.conversation?.status;
  if (s === "Open") return "bg-[#2bb9a9]/15 text-[#008774]";
  if (s === "Ticket Linked") return "bg-gray-900 text-white";
  if (s === "Solved") return "bg-green-50 text-green-700";
  if (s === "Cancelled") return "bg-red-50 text-red-700";
  return "bg-gray-100 text-gray-600";
});

const addableUsers = computed(() => {
  const existing = new Set((props.conversation?.participants || []).map((p) => p.user));
  return candidateUsers.value.filter((u) => !existing.has(u.user));
});

const addableUserOptions = computed(() =>
  addableUsers.value.map((u) => ({
    value: u.user,
    label: u.full_name || u.user,
    description: u.user,
  }))
);

watch(
  () => props.modelValue,
  async (val) => {
    if (!val || !props.conversation) return;
    draftTitle.value = props.conversation.title || "";
    errorMsg.value = "";
    selectedNewUser.value = "";
    if (props.conversation.permissions.can_manage_participants) {
      try {
        if (props.conversation.conversation_mode === "Support") {
          candidateUsers.value = await store.getCustomerColleagues(props.conversation.customer);
        } else {
          const opts = await store.getInternalFormOptions({
            reference_doctype: props.conversation.reference_doctype || undefined,
            reference_name: props.conversation.reference_name || undefined,
          });
          candidateUsers.value = opts.users || [];
        }
      } catch {
        candidateUsers.value = [];
      }
    }
  }
);

async function saveTitle() {
  if (!props.conversation || !draftTitle.value.trim()) return;
  savingTitle.value = true;
  errorMsg.value = "";
  try {
    await store.updateMeta({
      conversation_id: props.conversation.name,
      title: draftTitle.value.trim(),
    });
  } catch (err) {
    errorMsg.value = formatCommsError(err);
  } finally {
    savingTitle.value = false;
  }
}

async function togglePrivacy(e: Event) {
  if (!props.conversation) return;
  const checked = (e.target as HTMLInputElement).checked;
  togglingPrivacy.value = true;
  errorMsg.value = "";
  try {
    await store.updateMeta({
      conversation_id: props.conversation.name,
      is_private: checked,
    });
  } catch (err) {
    errorMsg.value = formatCommsError(err);
  } finally {
    togglingPrivacy.value = false;
  }
}

async function changeStatus(status: string) {
  if (!props.conversation) return;
  errorMsg.value = "";
  try {
    await store.updateMeta({
      conversation_id: props.conversation.name,
      status,
    });
  } catch (err) {
    errorMsg.value = formatCommsError(err);
  }
}

async function confirmCloseAction() {
  confirmClose.value = false;
  await changeStatus("Closed");
}

async function addParticipant() {
  if (!props.conversation || !selectedNewUser.value) return;
  errorMsg.value = "";
  try {
    await store.manageParticipant(props.conversation.name, "add", selectedNewUser.value);
    selectedNewUser.value = "";
  } catch (err) {
    errorMsg.value = formatCommsError(err);
  }
}

async function removeParticipant(user: string) {
  if (!props.conversation) return;
  errorMsg.value = "";
  try {
    await store.manageParticipant(props.conversation.name, "remove", user);
  } catch (err) {
    errorMsg.value = formatCommsError(err);
  }
}

function formatDate(raw: string): string {
  if (!raw) return "";
  const d = new Date(raw.replace(" ", "T"));
  if (Number.isNaN(d.getTime())) return raw;
  return d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
</script>

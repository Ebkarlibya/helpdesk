<template>
  <Dialog
    v-model="open"
    :options="{
      title: mode === 'Support' ? 'New Support Conversation' : 'New Internal Conversation',
      size: 'xl',
    }"
  >
    <template #body-content>
      <div class="space-y-4">
        <!-- Info Banner -->
        <div
          class="flex items-start gap-2.5 rounded-xl border p-3 text-xs"
          :class="
            mode === 'Support'
              ? 'border-[#008774]/20 bg-[#008774]/10 text-gray-800'
              : 'border-gray-200 bg-gray-50 text-gray-700'
          "
        >
          <Icon
            :icon="mode === 'Support' ? 'lucide:headphones' : 'lucide:users'"
            class="mt-0.5 h-4 w-4 shrink-0 text-[#008774]"
          />
          <p v-if="mode === 'Support'">
            Start a subject-based support conversation. Support specialists join automatically, and you can choose whether to share it with colleagues.
          </p>
          <p v-else>
            Start a structured internal discussion linked to a general topic, project, or task.
          </p>
        </div>

        <!-- Customer selector (Agent only in Support Mode) -->
        <div v-if="mode === 'Support' && isAgent" class="space-y-1">
          <label class="text-xs font-semibold text-gray-700">Customer <span class="text-red-500">*</span></label>
          <LinkAutocomplete
            v-model="selectedCustomer"
            :options="customerAutocompleteOptions"
            placeholder="Search customers..."
            empty-text="No matching customers"
            @change="loadSupportColleagues"
          />
        </div>

        <!-- Type / Subject Cards -->
        <div class="space-y-1.5">
          <div class="text-xs font-semibold text-gray-700">
            {{ mode === "Support" ? "Conversation Type" : "Subject" }}
            <span class="text-red-500">*</span>
          </div>
          <div class="grid grid-cols-3 gap-2.5">
            <button
              v-for="t in typeCards"
              :key="t.value"
              type="button"
              class="flex flex-col items-center gap-1.5 rounded-xl border p-3 text-center transition"
              :class="
                selectedType === t.value
                  ? t.activeClass
                  : 'border-gray-200 bg-white hover:border-[#008774]'
              "
              @click="onSelectType(t.value)"
            >
              <div class="flex h-9 w-9 items-center justify-center rounded-full" :class="t.iconBg">
                <Icon :icon="t.icon" class="h-5 w-5" :class="t.iconColor" />
              </div>
              <span class="text-xs font-semibold" :class="selectedType === t.value ? t.textColor : 'text-gray-800'">
                {{ t.label }}
              </span>
              <span class="text-[10px] text-gray-500">{{ t.hint }}</span>
            </button>
          </div>
        </div>

        <!-- Internal Project / Task Linker (User-scoped Autocomplete) -->
        <div v-if="mode === 'Internal' && selectedType === 'Project'" class="space-y-1">
          <label class="text-xs font-semibold text-gray-700">Project <span class="text-red-500">*</span></label>
          <LinkAutocomplete
            v-model="selectedReference"
            :options="projectAutocompleteOptions"
            :loading="loadingInternalOptions"
            placeholder="Search your projects..."
            empty-text="No accessible projects found"
            @search="searchInternalLinks"
            @change="onReferenceSelected"
          />
        </div>

        <div v-if="mode === 'Internal' && selectedType === 'Task'" class="space-y-1">
          <label class="text-xs font-semibold text-gray-700">Task <span class="text-red-500">*</span></label>
          <LinkAutocomplete
            v-model="selectedReference"
            :options="taskAutocompleteOptions"
            :loading="loadingInternalOptions"
            placeholder="Search your tasks..."
            empty-text="No accessible tasks found"
            @search="searchInternalLinks"
            @change="onReferenceSelected"
          />
        </div>

        <!-- Title (required for General internal; optional auto-title for Project/Task) -->
        <div v-if="mode === 'Internal'" class="space-y-1">
          <label class="text-xs font-semibold text-gray-700">
            Conversation Title
            <span v-if="selectedType === 'General'" class="text-red-500">*</span>
          </label>
          <input
            v-model="title"
            type="text"
            :readonly="selectedType !== 'General' && !!selectedReference"
            :placeholder="selectedType === 'General' ? 'Short conversation title...' : 'Auto-filled from selected record'"
            class="w-full rounded-xl border border-gray-200 px-3 py-2 text-xs text-gray-900 focus:border-[#008774] focus:outline-none disabled:bg-gray-50"
            :class="selectedType !== 'General' && selectedReference ? 'bg-gray-50 text-gray-600' : 'bg-white'"
            dir="auto"
          />
        </div>

        <!-- Initial Message + STT Dictation -->
        <div class="space-y-1.5">
          <div class="flex items-center justify-between">
            <label class="text-xs font-semibold text-gray-700">
              Initial Message <span class="text-red-500">*</span>
            </label>
            <SttButton
              doctype="HD Ticket"
              docname="__new__"
              :save-to-document="false"
              @transcribed="appendTranscript"
            />
          </div>
          <textarea
            v-model="initialMessage"
            rows="4"
            placeholder="Describe your inquiry, issue, or request in detail..."
            class="w-full rounded-xl border border-gray-200 bg-white p-3 text-sm text-gray-900 placeholder:text-gray-400 focus:border-[#008774] focus:outline-none"
            dir="auto"
          />
        </div>

        <!-- Optional Attachments -->
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <span class="text-xs font-semibold text-gray-700">Attachments (Optional)</span>
            <span class="text-[11px] text-gray-400">PDF, Excel, Word, Images</span>
          </div>
          <input
            ref="fileInputRef"
            type="file"
            multiple
            class="hidden"
            @change="onFilesPicked"
          />
          <button
            type="button"
            class="flex w-full items-center justify-center gap-2 rounded-xl border border-dashed border-gray-300 bg-white px-4 py-3 text-xs font-semibold text-[#008774] transition hover:border-[#008774] hover:bg-[#008774]/5"
            @click="fileInputRef?.click()"
          >
            <Icon icon="lucide:paperclip" class="h-4 w-4" />
            <span>Attach File or Photo</span>
          </button>

          <div v-if="stagedFiles.length" class="space-y-1.5">
            <div
              v-for="(f, idx) in stagedFiles"
              :key="f.name + idx"
              class="flex items-center justify-between gap-2 rounded-xl border border-gray-200 bg-white px-3 py-2 text-xs"
            >
              <div class="flex min-w-0 items-center gap-2">
                <Icon icon="lucide:file" class="h-4 w-4 shrink-0 text-[#008774]" />
                <span class="truncate font-medium text-gray-800">{{ f.name }}</span>
                <span class="shrink-0 text-[10px] text-gray-400">{{ formatBytes(f.size) }}</span>
              </div>
              <button
                type="button"
                class="rounded p-1 text-gray-400 hover:bg-red-50 hover:text-red-600"
                @click="stagedFiles.splice(idx, 1)"
              >
                <Icon icon="lucide:x" class="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>

        <!-- Privacy Toggle (Support Mode ONLY — hidden in Internal per video!) -->
        <label
          v-if="mode === 'Support'"
          class="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white px-3.5 py-2.5 transition hover:border-[#008774]"
        >
          <div class="flex items-center gap-2.5">
            <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-gray-100 text-gray-700">
              <Icon icon="lucide:lock" class="h-4 w-4" />
            </div>
            <div>
              <div class="text-xs font-semibold text-gray-800">Private Conversation</div>
              <div class="text-[11px] text-gray-500">Only you and support team can view this thread</div>
            </div>
          </div>
          <input
            v-model="isPrivate"
            type="checkbox"
            class="h-4 w-4 rounded border-gray-300 text-[#008774] focus:ring-[#008774]"
          />
        </label>

        <!-- Participants Section -->
        <div class="overflow-hidden rounded-xl border border-gray-200 bg-white">
          <div class="flex items-center justify-between border-b border-gray-100 bg-gray-50/70 px-3.5 py-2">
            <div class="flex items-center gap-2 text-xs font-semibold text-gray-700">
              <Icon icon="lucide:users" class="h-4 w-4 text-[#008774]" />
              <span>{{ mode === "Support" ? "Colleagues (Participants)" : "Team Participants" }}</span>
              <span class="rounded-full bg-[#008774]/10 px-2 py-0.5 text-[10px] font-semibold text-[#008774]">
                {{ isPrivate && mode === "Support" ? 1 : selectedParticipants.length + 1 }}
              </span>
            </div>
            <span
              v-if="isPrivate && mode === 'Support'"
              class="rounded-full bg-gray-200 px-2 py-0.5 text-[10px] font-medium text-gray-600"
            >
              Private (Read-only)
            </span>
          </div>

          <div
            class="max-h-40 space-y-1 overflow-y-auto p-2"
            :class="isPrivate && mode === 'Support' ? 'pointer-events-none opacity-50' : ''"
          >
            <div
              v-if="mode === 'Internal' && selectedType !== 'General' && !selectedReference"
              class="px-2 py-3 text-center text-[11px] text-gray-400"
            >
              {{ selectedType === 'Project' ? 'Select a project first to load its members.' : 'Select a task first to load its members.' }}
            </div>
            <div
              v-else-if="participantChoices.length === 0"
              class="px-2 py-3 text-center text-[11px] text-gray-400"
            >
              No additional colleagues available to select.
            </div>
            <label
              v-for="u in participantChoices"
              :key="u.user"
              class="flex cursor-pointer items-center justify-between gap-2 rounded-lg px-2 py-1.5 text-xs transition hover:bg-gray-50"
            >
              <div class="flex min-w-0 items-center gap-2">
                <div class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-gray-100 text-[10px] font-semibold text-gray-700">
                  {{ (u.full_name || u.user).slice(0, 2).toUpperCase() }}
                </div>
                <div class="min-w-0">
                  <div class="truncate font-medium text-gray-800">{{ u.full_name }}</div>
                  <div v-if="u.designation" class="truncate text-[10px] text-gray-400">{{ u.designation }}</div>
                </div>
              </div>
              <input
                v-model="selectedParticipants"
                type="checkbox"
                :value="u.user"
                :disabled="isPrivate && mode === 'Support'"
                class="h-4 w-4 rounded border-gray-300 text-[#008774] focus:ring-[#008774]"
              />
            </label>
          </div>
        </div>

        <p v-if="errorMsg" class="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">
          {{ errorMsg }}
        </p>

        <div class="flex items-center justify-end gap-2 border-t border-gray-100 pt-3">
          <Button variant="outline" theme="gray" label="Cancel" @click="open = false" />
          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-xl bg-[#008774] px-5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-[#009b85] disabled:opacity-60"
            :disabled="!canSubmit || submitting"
            @click="submit"
          >
            <Icon icon="lucide:send" class="h-4 w-4" />
            <span>{{ submitting ? "Starting..." : mode === "Support" ? "Start Conversation" : "Start Internal Conversation" }}</span>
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
import SttButton from "@/components/SttButton.vue";
import LinkAutocomplete from "@/components/comms/LinkAutocomplete.vue";
import { useConversationsStore, type CommsConversation } from "@/stores/conversations";
import { formatCommsError } from "@/composables/useRavenComms";

const props = defineProps<{
  modelValue: boolean;
  mode: "Support" | "Internal";
  isAgent: boolean;
  defaultCustomer?: string | null;
  customerOptions?: Array<{ name: string; customer_name: string }>;
}>();

const emit = defineEmits<{
  (e: "update:modelValue", value: boolean): void;
  (e: "created", conversation: CommsConversation): void;
}>();

const store = useConversationsStore();
const open = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const selectedType = ref("Issue");
const selectedCustomer = ref("");
const selectedReference = ref("");
const title = ref("");
const initialMessage = ref("");
const isPrivate = ref(false);
const selectedParticipants = ref<string[]>([]);
const stagedFiles = ref<File[]>([]);
const fileInputRef = ref<HTMLInputElement | null>(null);
const submitting = ref(false);
const loadingInternalOptions = ref(false);
const errorMsg = ref("");

const supportColleagues = ref<Array<{ user: string; full_name: string; designation?: string }>>([]);
const internalUsers = ref<Array<{ user: string; full_name: string; designation?: string }>>([]);
const internalProjects = ref<Array<{ name: string; project_name: string; status: string }>>([]);
const internalTasks = ref<Array<{ name: string; subject: string; project?: string; status: string }>>([]);

const customerAutocompleteOptions = computed(() =>
  (props.customerOptions || []).map((c) => ({
    value: c.name,
    label: c.customer_name || c.name,
    description: c.name !== c.customer_name ? c.name : "",
  }))
);

const projectAutocompleteOptions = computed(() =>
  internalProjects.value.map((p) => ({
    value: p.name,
    label: p.project_name || p.name,
    description: `${p.name} · ${p.status}`,
  }))
);

const taskAutocompleteOptions = computed(() =>
  internalTasks.value.map((tk) => ({
    value: tk.name,
    label: tk.subject || tk.name,
    description: [tk.name, tk.project, tk.status].filter(Boolean).join(" · "),
  }))
);

const typeCards = computed(() => {
  if (props.mode === "Support") {
    return [
      {
        value: "Inquiry",
        label: "Inquiry",
        hint: "General question",
        icon: "lucide:help-circle",
        iconBg: "bg-[#2bb9a9]/15",
        iconColor: "text-[#008774]",
        textColor: "text-[#008774]",
        activeClass: "border-2 border-[#008774] bg-[#008774]/10",
      },
      {
        value: "Issue",
        label: "Issue",
        hint: "Problem or bug",
        icon: "lucide:bug",
        iconBg: "bg-red-100",
        iconColor: "text-red-600",
        textColor: "text-red-600",
        activeClass: "border-2 border-red-500 bg-red-50",
      },
      {
        value: "Request",
        label: "Request",
        hint: "Service or setup",
        icon: "lucide:clipboard-list",
        iconBg: "bg-[#008774]/10",
        iconColor: "text-[#008774]",
        textColor: "text-[#008774]",
        activeClass: "border-2 border-[#008774] bg-[#008774]/10",
      },
    ];
  }
  return [
    {
      value: "General",
      label: "General",
      hint: "Team topic",
      icon: "lucide:message-square-text",
      iconBg: "bg-[#008774]/10",
      iconColor: "text-[#008774]",
      textColor: "text-[#008774]",
      activeClass: "border-2 border-[#008774] bg-[#008774]/10",
    },
    {
      value: "Project",
      label: "Project",
      hint: "Link project",
      icon: "lucide:folder-kanban",
      iconBg: "bg-blue-100",
      iconColor: "text-blue-600",
      textColor: "text-blue-700",
      activeClass: "border-2 border-blue-500 bg-blue-50",
    },
    {
      value: "Task",
      label: "Task",
      hint: "Link task",
      icon: "lucide:check-square",
      iconBg: "bg-amber-100",
      iconColor: "text-amber-600",
      textColor: "text-amber-700",
      activeClass: "border-2 border-amber-500 bg-amber-50",
    },
  ];
});

const participantChoices = computed(() => {
  const me = store.profile?.user;
  const list = props.mode === "Support" ? supportColleagues.value : internalUsers.value;
  return list.filter((u) => u.user !== me);
});

const canSubmit = computed(() => {
  if (!initialMessage.value.trim() && stagedFiles.value.length === 0) return false;
  if (props.mode === "Support" && props.isAgent && !selectedCustomer.value) return false;
  if (props.mode === "Internal" && selectedType.value === "General" && !title.value.trim()) return false;
  if (props.mode === "Internal" && selectedType.value !== "General" && !selectedReference.value) return false;
  return true;
});

watch(
  () => props.modelValue,
  async (val) => {
    if (!val) return;
    errorMsg.value = "";
    initialMessage.value = "";
    title.value = "";
    isPrivate.value = false;
    selectedParticipants.value = [];
    selectedReference.value = "";
    stagedFiles.value = [];
    selectedType.value = props.mode === "Support" ? "Issue" : "General";
    selectedCustomer.value = props.defaultCustomer || "";

    if (props.mode === "Support") {
      await loadSupportColleagues();
    } else {
      await loadInternalOptions();
    }
  }
);

async function loadSupportColleagues() {
  try {
    supportColleagues.value = await store.getCustomerColleagues(selectedCustomer.value || undefined);
  } catch {
    supportColleagues.value = [];
  }
}

async function loadInternalOptions(query = "") {
  loadingInternalOptions.value = true;
  try {
    const res = await store.getInternalFormOptions({
      query,
      reference_doctype:
        selectedType.value !== "General" && selectedReference.value
          ? selectedType.value
          : undefined,
      reference_name:
        selectedType.value !== "General" && selectedReference.value
          ? selectedReference.value
          : undefined,
    });
    if (selectedType.value === "General" || selectedReference.value) {
      internalUsers.value = res.users || [];
    } else {
      internalUsers.value = [];
    }
    internalProjects.value = res.projects || [];
    internalTasks.value = res.tasks || [];
  } catch {
    internalUsers.value = [];
  } finally {
    loadingInternalOptions.value = false;
  }
}

async function searchInternalLinks(query: string) {
  await loadInternalOptions(query);
}

async function onReferenceSelected() {
  selectedParticipants.value = [];
  autoFillTitleFromRef();
  await loadInternalOptions();
}

function onSelectType(val: string) {
  selectedType.value = val;
  selectedReference.value = "";
  selectedParticipants.value = [];
  if (val !== "General") {
    title.value = "";
    internalUsers.value = [];
  } else {
    loadInternalOptions();
  }
}

function autoFillTitleFromRef() {
  if (selectedType.value === "Project") {
    const p = internalProjects.value.find((x) => x.name === selectedReference.value);
    if (p) title.value = p.project_name;
  } else if (selectedType.value === "Task") {
    const tk = internalTasks.value.find((x) => x.name === selectedReference.value);
    if (tk) title.value = tk.subject;
  }
}

function appendTranscript(text: string) {
  if (!text) return;
  initialMessage.value = initialMessage.value
    ? `${initialMessage.value.trim()} ${text.trim()}`
    : text.trim();
}

function onFilesPicked(e: Event) {
  const input = e.target as HTMLInputElement;
  if (!input.files) return;
  stagedFiles.value.push(...Array.from(input.files));
  input.value = "";
}

function formatBytes(bytes: number): string {
  if (!bytes) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

async function submit() {
  if (!canSubmit.value) return;
  submitting.value = true;
  errorMsg.value = "";
  try {
    const uploadedUrls: string[] = [];
    for (const f of stagedFiles.value) {
      const up = await store.uploadFileGeneric(f);
      uploadedUrls.push(up.file_url);
    }

    const created = await store.createConversation({
      conversation_mode: props.mode,
      conversation_type: selectedType.value,
      initial_message: initialMessage.value.trim(),
      title: title.value.trim() || undefined,
      is_private: props.mode === "Support" ? isPrivate.value : false,
      customer: props.mode === "Support" ? selectedCustomer.value || undefined : undefined,
      participant_users: isPrivate.value && props.mode === "Support" ? [] : selectedParticipants.value,
      reference_doctype:
        props.mode === "Internal" && selectedType.value !== "General"
          ? selectedType.value
          : undefined,
      reference_name:
        props.mode === "Internal" && selectedType.value !== "General"
          ? selectedReference.value
          : undefined,
      file_urls: uploadedUrls,
    });

    emit("created", created);
    open.value = false;
  } catch (err) {
    errorMsg.value = formatCommsError(err);
  } finally {
    submitting.value = false;
  }
}
</script>

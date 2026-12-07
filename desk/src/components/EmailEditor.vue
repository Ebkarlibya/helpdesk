<template>
  <div dir="auto" class="w-full min-w-0">
    <TextEditor dir="auto" ref="editorRef" :editor-class="[
      'prose-sm max-w-none mx-4 sm:mx-6 lg:mx-8 max-h-[65vh] overflow-y-auto py-5 leading-7',
      'min-h-[14rem]',
      getFontFamily(newEmail),
    ]" :content="newEmail" :starterkit-options="{ heading: { levels: [2, 3, 4, 5, 6] } }" :placeholder="placeholder"
      :editable="editable" @change="editable ? (newEmail = $event) : null" :extensions="[PreserveVideoControls]">
      <template #top>
        <div class="mx-4 sm:mx-6 lg:mx-8 flex items-center gap-2 border-y py-2.5">
          <span class="text-xs text-gray-500">TO:</span>
          <MultiSelectInput v-model="toEmailsClone" class="flex-1" :validate="validateEmail"
            :error-message="(value) => `${value} is an invalid email address`" />
          <Button :label="'CC'" :class="[cc ? 'bg-gray-300 hover:bg-gray-200' : '']" @click="toggleCC()" />
          <Button :label="'BCC'" :class="[bcc ? 'bg-gray-300 hover:bg-gray-200' : '']" @click="toggleBCC()" />
        </div>
        <div v-if="showCC || cc" class="mx-4 sm:mx-6 lg:mx-8 flex items-center gap-2 py-2.5" :class="cc || showCC ? 'border-b' : ''">
          <span class="text-xs text-gray-500">CC:</span>
          <MultiSelectInput ref="ccInput" v-model="ccEmailsClone" class="flex-1" :validate="validateEmail"
            :error-message="(value) => `${value} is an invalid email address`" />
        </div>
        <div v-if="showBCC || bcc" class="mx-4 sm:mx-6 lg:mx-8 flex items-center gap-2 py-2.5"
          :class="bcc || showBCC ? 'border-b' : ''">
          <span class="text-xs text-gray-500">BCC:</span>
          <MultiSelectInput ref="bccInput" v-model="bccEmailsClone" class="flex-1" :validate="validateEmail"
            :error-message="(value) => `${value} is an invalid email address`" />
        </div>
      </template>
      <template #bottom>
        <div class="flex flex-wrap gap-2 px-4 sm:px-6 lg:px-8">
          <AttachmentItem v-for="a in attachments" :key="a.file_url" :label="a.file_name">
            <template #suffix>
              <FeatherIcon class="h-3.5" name="x" @click.stop="removeAttachment(a)" />
            </template>
          </AttachmentItem>
        </div>
        <div class="flex flex-col gap-3 px-4 py-3 sm:px-6 lg:flex-row lg:items-center lg:justify-between lg:px-8">
          <div class="flex min-w-0 flex-wrap items-center gap-1.5">
            <TextEditorFixedMenu class="-ml-1" :buttons="textEditorMenuButtons" />
            <Popover v-if="editable" placement="top-start">
              <template #target="{ open, togglePopover }">
                <Button
                  variant="ghost"
                  label="AI Assist"
                  :loading="aiLoading"
                  :disabled="aiLoading"
                  @click="togglePopover()"
                >
                  <template #prefix>
                    <LucideSparkles class="h-4 text-purple-600" />
                  </template>
                  <template #suffix>
                    <FeatherIcon :name="open ? 'chevron-up' : 'chevron-down'" class="h-3.5" />
                  </template>
                </Button>
              </template>
              <template #body="{ close }">
                <div
                  class="min-w-48 rounded-lg border border-outline-gray-2 bg-surface-modal p-1.5 shadow-xl"
                >
                  <div
                    v-for="option in aiOptions"
                    :key="option.action"
                    class="relative"
                    @mouseenter="hoveredAiOption = option.action"
                    @mouseleave="hoveredAiOption = null"
                  >
                    <button
                      type="button"
                      class="flex h-7 w-full items-center justify-between gap-2 rounded px-2 text-left text-base text-ink-gray-7 hover:bg-surface-gray-3"
                      @click="
                        () => {
                          hoveredAiOption = null;
                          close();
                          option.onClick();
                        }
                      "
                    >
                      <span class="whitespace-nowrap">{{ option.label }}</span>
                      <FeatherIcon
                        name="info"
                        class="h-3.5 w-3.5 shrink-0 text-ink-gray-4"
                      />
                    </button>
                    <div
                      v-if="hoveredAiOption === option.action"
                      class="pointer-events-none absolute left-full top-1/2 z-50 ml-2 w-60 -translate-y-1/2 rounded-lg border border-outline-gray-2 bg-surface-modal p-2.5 text-xs leading-5 text-ink-gray-6 shadow-xl"
                    >
                      <div class="mb-0.5 font-medium text-ink-gray-9">
                        {{ option.label }}
                      </div>
                      <p>{{ option.description }}</p>
                    </div>
                  </div>
                </div>
              </template>
            </Popover>
            <SttButton
              v-if="editable"
              :doctype="doctype"
              :docname="String(doc.name)"
              @transcribed="insertTranscript"
            />
            <div class="flex gap-1">
              <FileUploader :upload-args="{
                doctype: doctype,
                docname: modelValue?.name,
                private: true,
              }" @success="
                (f) => {
                  attachments.push(f);
                }
              ">
                <template #default="{ openFileSelector }">
                  <Button variant="ghost" @click="openFileSelector()">
                    <template #icon>
                      <AttachmentIcon class="h-4" style="color: #000000; stroke-width: 1.5 !important" />
                    </template>
                  </Button>
                </template>
              </FileUploader>
              <Button variant="ghost" @click="showCannedResponseSelectorModal = true">
                <template #icon>
                  <EmailIcon class="h-4" style="color: #000000; stroke-width: 1.2" />
                </template>
              </Button>
            </div>
          </div>
          <div class="mt-2 flex items-center justify-end space-x-2 sm:mt-0">
            <Button label="Discard" @click="handleDiscard" />
            <Button variant="solid" :disabled="emailEmpty" :loading="sendMail.loading" label="Send" @click="
              () => {
                openSubmitMailDialog();
              }
            " />
            <Dialog v-model="nextStatusDialog">
              <template #body-title>
                <h3>Next Status Transition</h3>
              </template>
              <template #body-content>
                <Dropdown class="w-full" v-model="nextStatus" :options="statusOptions">
                  <template #default="{ open }">
                    <Button :label="nextStatus">
                      <template #prefix>
                        <IndicatorIcon :class="ticketStatusStore.colorMap[nextStatus]" />
                      </template>
                      <template #suffix>
                        <FeatherIcon :name="open ? 'chevron-up' : 'chevron-down'" class="h-4" />
                      </template>
                    </Button>
                  </template>
                </Dropdown>
              </template>
              <template #actions>
                <Button v-if="nextStatus == `Non-SLA – Transferred for Evaluation`" variant="solid" class="bg-red-50"
                  @click="submitMail">
                  Confirm & Create Non SLA!
                </Button>
                <Button v-else variant="solid" @click="submitMail">
                  Confirm
                </Button>
                <Button class="ml-2" @click="nextStatusDialog = false">
                  Close
                </Button>
              </template>
            </Dialog>
          </div>
        </div>
      </template>
    </TextEditor>
  </div>
  <CannedResponseSelectorModal v-model="showCannedResponseSelectorModal" :doctype="doctype"
    @apply="applyCannedResponse" />
</template>

<script setup lang="ts">
import { ref, computed, nextTick, inject, onMounted } from "vue";
import { useStorage } from "@vueuse/core";
import {
  Dropdown,
  FileUploader,
  Popover,
  TextEditor,
  TextEditorFixedMenu,
  createResource,
  call,
} from "frappe-ui";
import LucideSparkles from "~icons/lucide/sparkles";
import {
  createToast,
  validateEmail,
  textEditorMenuButtons,
  isContentEmpty,
  getFontFamily,
  StatusEnum,
} from "@/utils";
import {
  MultiSelectInput,
  AttachmentItem,
  CannedResponseSelectorModal,
} from "@/components";
import { AttachmentIcon, EmailIcon } from "@/components/icons";
import SttButton from "@/components/SttButton.vue";
import { PreserveVideoControls } from "@/tiptap-extensions";
import { useTicketStatusStore } from "@/stores/ticketStatus";
import { Ticket } from "@/types";

const ticketStatusStore = useTicketStatusStore();
const updateTicket = inject<Function>("updateTicket")

const editorRef = ref(null);
const showCannedResponseSelectorModal = ref(false);
const nextStatusDialog = ref(false)

const props = defineProps({
  placeholder: {
    type: String,
    default: null,
  },
  editable: {
    type: Boolean,
    default: true,
  },
  doctype: {
    type: String,
    default: "HD Ticket",
  },
  toEmails: {
    type: Array,
    default: () => [],
  },
  ccEmails: {
    type: Array,
    default: () => [],
  },
  bccEmails: {
    type: Array,
    default: () => [],
  },
});
const emit = defineEmits(["submit", "discard"]);
const doc = defineModel<Ticket>();
console.log(doc);

const newEmail = useStorage("emailBoxContent" + doc.value.name, "");
const attachments = ref([]);
const agentSignature = ref("");
const aiLoading = ref(false);
const hoveredAiOption = ref<string | null>(null);

const aiOptions = [
  {
    action: "draft",
    label: "Draft smart reply",
    description:
      "Generates a complete reply from the ticket conversation, even if the editor is empty.",
    onClick: () => runAIAction("draft"),
  },
  {
    action: "professional",
    label: "Professional tone",
    description:
      "Rewrites your current draft in a formal, business-appropriate tone.",
    onClick: () => runAIAction("professional"),
  },
  {
    action: "friendly",
    label: "Friendly & empathetic",
    description:
      "Softens your current draft to sound warmer, supportive, and customer-friendly.",
    onClick: () => runAIAction("friendly"),
  },
  {
    action: "concise",
    label: "Concise & direct",
    description:
      "Removes filler words from your draft and keeps only the essential points.",
    onClick: () => runAIAction("concise"),
  },
  {
    action: "grammar",
    label: "Fix grammar & clarity",
    description:
      "Corrects spelling and grammar mistakes while improving readability.",
    onClick: () => runAIAction("grammar"),
  },
  {
    action: "expand",
    label: "Expand into steps",
    description:
      "Turns your brief draft into clear, structured steps for the customer.",
    onClick: () => runAIAction("expand"),
  },
  {
    action: "shorten",
    label: "Shorten text",
    description:
      "Condenses your current draft into a shorter version without losing meaning.",
    onClick: () => runAIAction("shorten"),
  },
];

function plainTextToHtml(text: string) {
  const escaped = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
  return escaped
    .split(/\n{2,}/)
    .map((paragraph) => `<p>${paragraph.replace(/\n/g, "<br>")}</p>`)
    .join("");
}

async function runAIAction(action: string) {
  const currentText = editorRef.value?.editor?.getText()?.trim() || "";
  if (action !== "draft" && !currentText) {
    createToast({
      title: "Write a reply first",
      icon: "alert-circle",
      iconClasses: "text-orange-500",
    });
    return;
  }

  aiLoading.value = true;
  try {
    const response = await call(
      action === "draft" ? "helpdesk.api.ai.generate_reply" : "helpdesk.api.ai.rephrase",
      action === "draft"
        ? { ticket_id: doc.value.name }
        : { text: currentText, action }
    );
    if (!response?.text) return;
    const html = plainTextToHtml(response.text);
    newEmail.value = html;
    await nextTick();
    editorRef.value?.editor?.commands.setContent(html);
    editorRef.value?.editor?.commands.focus("end");
  } catch (error) {
    createToast({
      title: "AI assistance failed",
      text: error.message || "Please check the AI provider settings and try again.",
      icon: "alert-triangle",
      iconClasses: "text-red-600",
    });
  } finally {
    aiLoading.value = false;
  }
}

async function loadAgentSignature() {
  try {
    const info = await call("helpdesk.api.auth.get_current_user_email_info");
    if (info && info.email_signature) {
      agentSignature.value = info.email_signature;
      if (!newEmail.value || isContentEmpty(newEmail.value)) {
        newEmail.value = "<p><br></p>" + info.email_signature;
      }
    }
  } catch (err) {
    console.warn("Could not load agent email signature:", err);
  }
}

const emailEmpty = computed(() => {
  return isContentEmpty(newEmail.value);
});

const toEmailsClone = ref([...props.toEmails]);
const ccEmailsClone = ref([...props.ccEmails]);
const bccEmailsClone = ref([...props.bccEmails]);
const showCC = ref(false);
const showBCC = ref(false);
const cc = computed(() => (ccEmailsClone.value?.length ? true : false));
const bcc = computed(() => (bccEmailsClone.value?.length ? true : false));
const ccInput = ref(null);
const bccInput = ref(null);
const nextStatus = ref(doc.value.status)

function applyCannedResponse(template) {
  newEmail.value = template.message;
  showCannedResponseSelectorModal.value = false;
}

const statusOptions = computed(() =>
  ticketStatusStore.options.map((mappedStatus) => ({
    label: mappedStatus,
    value: mappedStatus,
    onClick: () => {
      if (mappedStatus == StatusEnum.transferredToProj) {
        createToast({ title: "Transition to this status only allowed from Non SLA Form Workflow", icon: "check", iconClasses: "text-red-600", });
        return
      }

      if ([StatusEnum.nonSlaEval, StatusEnum.transferredToProj].includes(doc.value.status)) {
        createToast({ title: "Cannot Change Ticket with Linked Non-SLA Form", icon: "check", iconClasses: "text-red-600", });
        return
      }



      nextStatus.value = mappedStatus
    },
  }))
);

function openSubmitMailDialog() {
  if (doc.value.status == StatusEnum.nonSlaEval) {
    submitMail()
    return
  }
  nextStatusDialog.value = true
}

const sendMail = createResource({
  url: "run_doc_method",
  makeParams: () => ({
    dt: props.doctype,
    dn: doc.value.name,
    method: "reply_via_agent",
    args: {
      attachments: attachments.value.map((x) => x.name),
      to: toEmailsClone.value.join(","),
      cc: ccEmailsClone.value?.join(","),
      bcc: bccEmailsClone.value?.join(","),
      message: newEmail.value,
    },
  }),
  onSuccess: () => {
    resetState();
    doc.value.status = nextStatus.value
    updateTicket({ status: doc.value.status })
    emit("submit");
  },
  debounce: 300,
});

function submitMail() {
  if (isContentEmpty(newEmail.value)) {
    return;
  }
  if (!toEmailsClone.value.length) {
    createToast({
      text: "Please enter a recipient email address",
      icon: "x",
      iconClasses: "text-red-600",
    });
    return;
  }

  sendMail.submit();
  nextStatusDialog.value = false
}

function toggleCC() {
  showCC.value = !showCC.value;

  showCC.value &&
    nextTick(() => {
      ccInput.value.setFocus();
    });
}

function toggleBCC() {
  showBCC.value = !showBCC.value;
  showBCC.value &&
    nextTick(() => {
      bccInput.value.setFocus();
    });
}

function removeAttachment(attachment) {
  attachments.value = attachments.value.filter((a) => a !== attachment);
}

function addToReply(
  body: string,
  toEmails: string[],
  ccEmails: string[],
  bccEmails: string[]
) {
  toEmailsClone.value = toEmails;
  ccEmailsClone.value = ccEmails;
  bccEmailsClone.value = bccEmails;
  editorRef.value.editor
    .chain()
    .clearContent()
    .insertContent(body)
    .focus("all")
    .setBlockquote()
    .insertContentAt(0, { type: "paragraph" })
    .focus("start")
    .run();
}

function insertTranscript(text: string) {
  const currentEditor = editorRef.value?.editor;
  if (!currentEditor) return;
  const separator = currentEditor.getText().trimEnd() ? " " : "";
  currentEditor.chain().focus("end").insertContent(separator + text).run();
}

function insertArticle(article) {
  const url = new URL(article.url, window.location.origin).href;
  editorRef.value?.editor
    ?.chain()
    .focus("end")
    .insertContent({
      type: "paragraph",
      content: [
        {
          type: "text",
          text: article.title,
          marks: [{ type: "link", attrs: { href: url, target: "_blank" } }],
        },
      ],
    })
    .run();
}

function resetState() {
  newEmail.value = agentSignature.value ? "<p><br></p>" + agentSignature.value : null;
  attachments.value = [];
}

function handleDiscard() {
  attachments.value = [];
  newEmail.value = agentSignature.value ? "<p><br></p>" + agentSignature.value : null;

  ccEmailsClone.value = [];
  bccEmailsClone.value = [];
  ccEmailsClone.value = [];
  showCC.value = false;
  showBCC.value = false;

  emit("discard");
}

const editor = computed(() => {
  return editorRef.value.editor;
});

defineExpose({
  addToReply,
  editor,
  insertArticle,
  submitMail,
});

onMounted(() => {
  loadAgentSignature();
  setTimeout(() => {
    document.querySelectorAll("[contenteditable].tiptap").forEach(el => el.dir = "auto")
  })
})
</script>

<template>
  <Dialog v-model="open" :options="{ title: 'Convert Conversation to Ticket', size: 'lg' }">
    <template #body-content>
      <div class="space-y-4">
        <div class="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
          <Icon icon="lucide:archive" class="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <p>
            Once this ticket is created, the conversation will be
            <strong>linked to the ticket, closed, and archived (read-only)</strong>.
            All further follow-up continues inside the ticket.
          </p>
        </div>

        <div class="space-y-1">
          <label class="text-xs font-semibold text-gray-700">Ticket Subject <span class="text-red-500">*</span></label>
          <input
            v-model="subject"
            type="text"
            placeholder="Short ticket subject..."
            class="w-full rounded-xl border border-gray-200 px-3 py-2 text-sm text-gray-900 focus:border-[#008774] focus:outline-none"
            dir="auto"
          />
        </div>

        <div class="space-y-1">
          <label class="text-xs font-semibold text-gray-700">Description (optional)</label>
          <textarea
            v-model="description"
            rows="4"
            placeholder="Leave empty to auto-include the conversation transcript..."
            class="w-full rounded-xl border border-gray-200 px-3 py-2 text-sm text-gray-900 focus:border-[#008774] focus:outline-none"
            dir="auto"
          />
        </div>

        <label class="flex items-center gap-2 text-xs text-gray-700">
          <input
            v-model="copyAttachments"
            type="checkbox"
            class="h-4 w-4 rounded border-gray-300 text-[#008774] focus:ring-[#008774]"
          />
          <span>Copy conversation attachments to the new ticket</span>
        </label>

        <p v-if="errorMsg" class="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">
          {{ errorMsg }}
        </p>

        <div class="flex items-center justify-end gap-2 border-t border-gray-100 pt-3">
          <Button variant="outline" theme="gray" label="Cancel" @click="open = false" />
          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-xl bg-[#008774] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#009b85] disabled:opacity-60"
            :disabled="submitting || !subject.trim()"
            @click="submit"
          >
            <Icon icon="lucide:ticket-plus" class="h-4 w-4" />
            <span>{{ submitting ? "Creating..." : "Create Ticket & Archive Chat" }}</span>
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
import { useConversationsStore, type CommsConversation } from "@/stores/conversations";
import { formatCommsError } from "@/composables/useRavenComms";

const props = defineProps<{
  modelValue: boolean;
  conversation: CommsConversation | null;
  sourceMessageId?: string | null;
  initialDescription?: string;
}>();

const emit = defineEmits<{
  (e: "update:modelValue", value: boolean): void;
  (e: "created", payload: { ticket_id: string; subject: string }): void;
}>();

const store = useConversationsStore();
const open = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const subject = ref("");
const description = ref("");
const copyAttachments = ref(true);
const submitting = ref(false);
const errorMsg = ref("");

watch(
  () => props.modelValue,
  (val) => {
    if (val) {
      subject.value = props.conversation?.title || "";
      description.value = props.initialDescription || "";
      copyAttachments.value = true;
      errorMsg.value = "";
    }
  }
);

async function submit() {
  if (!props.conversation || !subject.value.trim()) return;
  submitting.value = true;
  errorMsg.value = "";
  try {
    const res = await store.escalateToTicket({
      conversation_id: props.conversation.name,
      subject: subject.value.trim(),
      description: description.value.trim(),
      source_message_id: props.sourceMessageId || null,
      copy_attachments: copyAttachments.value,
    });
    emit("created", { ticket_id: res.ticket_id, subject: res.subject });
    open.value = false;
  } catch (err) {
    errorMsg.value = formatCommsError(err);
  } finally {
    submitting.value = false;
  }
}
</script>

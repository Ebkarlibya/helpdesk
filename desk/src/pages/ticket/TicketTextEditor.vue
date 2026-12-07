<template>
  <HTextEditor v-if="expand" ref="e" :model-value="content" :placeholder="placeholder"
    @update:model-value="$emit('update:content', $event)" @clear="() => $emit('update:attachments', [])">
    <template #bottom-top>
      <div class="flex flex-wrap gap-2">
        <AttachmentItem v-for="a in attachments" :key="a.file_url" :label="a.file_name">
          <template #suffix>
            <Icon icon="lucide:x" @click.stop="
              $emit(
                'update:attachments',
                attachments.filter((b) => b.file_url !== a.file_url)
              )
              " />
          </template>
        </AttachmentItem>
      </div>
    </template>
    <template #bottom-left>
      <span class="flex items-center gap-1">
        <slot name="bottom-left" />
        <FileUploader :upload-args="{
          folder: 'Home/Helpdesk',
          private: true,
        }" @success="(f: File) => $emit('update:attachments', [...attachments, f])" @failure="
          () =>
            createToast({
              title: 'Error Uploading File',
              icon: 'x',
              iconClasses: 'text-red-600',
            })
        ">
          <template #default="{ openFileSelector }">
            <Button theme="gray" variant="ghost" @click="openFileSelector()">
              <template #icon>
                <Icon icon="lucide:paperclip" />
              </template>
            </Button>
          </template>
        </FileUploader>
        <SttButton
          :doctype="props.doctype"
          :docname="props.docname"
          @transcribed="insertTranscript"
        />
      </span>
    </template>
    <template #top-right>
      <slot name="top-right" />
    </template>
    <template #top-bottom>
      <slot name="top-bottom" />
    </template>
    <template #bottom-right>
      <slot name="bottom-right" />
    </template>
  </HTextEditor>
  <div v-else class="flex w-full cursor-pointer items-center gap-2 rounded-lg border border-transparent bg-gray-100 px-4 py-3 shadow-sm transition-colors hover:border-gray-200 hover:bg-gray-200"
    @click="() => $emit('update:expand', !expand)">
    <UserAvatar :name="authStore.userName" :image="authStore.userImage" size="sm" />
    <span class="text-base text-gray-700">
      {{ placeholder }}
    </span>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { FileUploader } from "frappe-ui";
import { Icon } from "@iconify/vue";
import { useAuthStore } from "@/stores/auth";
import { AttachmentItem, TextEditor as HTextEditor, UserAvatar } from "@/components";
import SttButton from "@/components/SttButton.vue";
import { File } from "@/types";
import { createToast } from "@/utils";

interface P {
  content: string;
  placeholder: string;
  attachments: File[];
  expand?: boolean;
  /** Frappe doctype — passed to SttButton for AI logging */
  doctype?: string;
  /** Frappe docname — "__new__" for unsaved tickets */
  docname?: string;
}

interface E {
  (event: "update:content", content: string): void;
  (event: "update:attachments", attachments: File[]): void;
  (event: "update:expand", expand: boolean): void;
}

const props = withDefaults(defineProps<P>(), {
  expand:  false,
  doctype: "HD Ticket",
  docname: "__new__",
});
defineEmits<E>();
const e = ref(null);
const editor = computed(() => e.value.editor);
const authStore = useAuthStore();

function insertTranscript(text: string) {
  const currentEditor = e.value?.editor;
  if (!currentEditor) return;
  const separator = currentEditor.getText().trimEnd() ? " " : "";
  currentEditor.chain().focus("end").insertContent(separator + text).run();
}
defineExpose({
  editor,
});
</script>

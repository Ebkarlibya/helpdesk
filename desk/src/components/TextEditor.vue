<template>
  <div class="rounded-lg border border-gray-200 bg-white p-4 shadow-sm transition-shadow focus-within:border-gray-300 focus-within:shadow-md sm:p-5">
    <FTextEditor
      ref="e"
      :extensions="[PreserveVideoControls]"
      v-bind="$attrs"
      :editor-class="[
        'prose-f my-4 min-h-[12rem] max-h-[55vh] max-w-none overflow-auto leading-7',
        getFontFamily(modelValue),
      ]"
      bubble-menu
      :content="modelValue"
      @change="$emit('update:modelValue', $event)"
    >
      <template #top>
        <span class="text-base">
          <span class="flex items-center justify-between">
            <UserAvatar
              :name="authStore.userName"
              :image="authStore.userImage"
              expand
              strong
            />
            <slot name="top-right" />
          </span>
          <slot name="top-bottom" />
        </span>
      </template>
      <template #bottom>
        <div class="flex flex-col gap-2">
          <slot name="bottom-top" />
          <div
            class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"
          >
            <div class="flex min-w-0 flex-wrap items-center gap-1.5">
              <TextEditorFixedMenu :buttons="fixedMenu" />
              <slot name="bottom-left" />
            </div>
            <div class="flex items-center justify-end gap-2">
              <Button
                label="Discard"
                theme="gray"
                variant="subtle"
                @click="
                  () => {
                    editor.commands.clearContent(true);
                    $emit('clear');
                  }
                "
              />
              <slot name="bottom-right" />
            </div>
          </div>
        </div>
      </template>
    </FTextEditor>
  </div>
</template>
<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import { TextEditor as FTextEditor, TextEditorFixedMenu } from "frappe-ui";
import { useAuthStore } from "@/stores/auth";
import { UserAvatar } from "@/components";
import { PreserveVideoControls } from "@/tiptap-extensions";
import { getFontFamily } from "@/utils";

interface P {
  modelValue: string;
  autofocus?: boolean;
}

interface E {
  (event: "clear"): void;
  (event: "update:modelValue", any): string;
}

const props = withDefaults(defineProps<P>(), {
  autofocus: false,
});

defineEmits<E>();

const e = ref(null);
const editor = computed(() => e.value.editor);
const authStore = useAuthStore();
const fixedMenu = [
  "Paragraph",
  ["Heading 2", "Heading 3", "Heading 4", "Heading 5"],
  "Bullet List",
  "Numbered List",
  "Image",
  "Video",
  "Link",
  "Blockquote",
  "Code",
];

defineExpose({
  editor,
});

if (props.autofocus) {
  nextTick(() => e.value.editor.commands.focus());
}
</script>

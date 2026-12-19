<template>
  <Dialog v-model="open" :options="{ title: fileName || 'Attachment Preview', size: '2xl' }">
    <template #body-content>
      <div class="space-y-4">
        <div class="flex items-center justify-between rounded-xl border border-gray-200 bg-gray-50 px-3 py-2 text-xs text-gray-600">
          <div class="flex items-center gap-2 min-w-0">
            <Icon :icon="categoryMeta.icon" class="h-4 w-4 shrink-0" :class="categoryMeta.color" />
            <span class="truncate font-semibold text-gray-800">{{ fileName }}</span>
            <span class="rounded-full px-2 py-0.5 text-[10px] font-semibold" :class="categoryMeta.badge">
              {{ categoryMeta.label }}
            </span>
          </div>
          <span v-if="sharedBy" class="shrink-0 text-[11px] text-gray-500">
            Shared by {{ sharedBy }}
          </span>
        </div>

        <div v-if="category === 'image'" class="overflow-hidden rounded-xl border border-gray-200 bg-gray-100 p-2 text-center">
          <img :src="url" :alt="fileName" class="mx-auto max-h-[60vh] rounded-lg object-contain" />
        </div>

        <div v-else-if="category === 'pdf'" class="overflow-hidden rounded-xl border border-gray-200 bg-white">
          <iframe :src="url" class="h-[60vh] w-full" title="PDF Preview" />
        </div>

        <div v-else class="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-gray-300 bg-gray-50 p-10 text-center">
          <div class="flex h-14 w-14 items-center justify-center rounded-2xl" :class="categoryMeta.badge">
            <Icon :icon="categoryMeta.icon" class="h-7 w-7" />
          </div>
          <div>
            <p class="text-sm font-semibold text-gray-800">{{ fileName }}</p>
            <p class="text-xs text-gray-500">Click below to download or open this document.</p>
          </div>
        </div>

        <div class="flex items-center justify-end gap-2 border-t border-gray-100 pt-3">
          <Button variant="outline" theme="gray" label="Close" @click="open = false" />
          <a
            :href="url"
            target="_blank"
            rel="noopener"
            download
            class="inline-flex items-center gap-1.5 rounded-xl bg-[#008774] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#009b85]"
          >
            <Icon icon="lucide:download" class="h-4 w-4" />
            <span>Save to Device</span>
          </a>
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { Button, Dialog } from "frappe-ui";
import { Icon } from "@iconify/vue";

const props = defineProps<{
  modelValue: boolean;
  url: string;
  fileName: string;
  sharedBy?: string;
}>();

const emit = defineEmits<{ (e: "update:modelValue", value: boolean): void }>();
const open = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const category = computed(() => {
  const name = (props.fileName || props.url || "").toLowerCase();
  if (/\.(jpg|jpeg|png|gif|webp|bmp|heic|svg)(\?|$)/.test(name)) return "image";
  if (/\.pdf(\?|$)/.test(name)) return "pdf";
  if (/\.(xlsx|xls|csv|ods)(\?|$)/.test(name)) return "excel";
  if (/\.(docx|doc|odt|rtf)(\?|$)/.test(name)) return "word";
  return "other";
});

const categoryMeta = computed(() => {
  if (category.value === "pdf") {
    return { label: "PDF", icon: "lucide:file-text", color: "text-red-600", badge: "bg-red-50 text-red-700" };
  }
  if (category.value === "excel") {
    return { label: "Excel", icon: "lucide:table", color: "text-green-600", badge: "bg-green-50 text-green-700" };
  }
  if (category.value === "word") {
    return { label: "Word", icon: "lucide:file-type-2", color: "text-teal-600", badge: "bg-teal-50 text-teal-700" };
  }
  if (category.value === "image") {
    return { label: "Image", icon: "lucide:image", color: "text-gray-600", badge: "bg-gray-100 text-gray-700" };
  }
  return { label: "File", icon: "lucide:paperclip", color: "text-gray-600", badge: "bg-gray-100 text-gray-700" };
});
</script>

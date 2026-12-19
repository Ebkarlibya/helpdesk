<template>
  <div ref="rootRef" class="relative w-full">
    <div class="relative flex items-center">
      <Icon
        icon="lucide:search"
        class="pointer-events-none absolute start-3 h-3.5 w-3.5 text-gray-400"
      />
      <input
        v-model="queryText"
        type="text"
        :disabled="disabled"
        :placeholder="placeholder"
        class="w-full rounded-xl border border-gray-200 bg-white py-2 ps-8 pe-14 text-xs text-gray-900 placeholder:text-gray-400 focus:border-[#008774] focus:outline-none disabled:cursor-not-allowed disabled:bg-gray-50 disabled:text-gray-500"
        dir="auto"
        @focus="onFocus"
        @input="onInput"
        @keydown.esc.stop="isOpen = false"
      />
      <div class="absolute end-2 flex items-center gap-1">
        <button
          v-if="modelValue && !disabled && clearable"
          type="button"
          class="rounded p-0.5 text-gray-400 hover:bg-gray-100 hover:text-gray-700"
          title="Clear"
          @mousedown.prevent="clearSelection"
        >
          <Icon icon="lucide:x" class="h-3.5 w-3.5" />
        </button>
        <Icon
          icon="lucide:chevron-down"
          class="pointer-events-none h-3.5 w-3.5 text-gray-400 transition-transform"
          :class="isOpen ? 'rotate-180' : ''"
        />
      </div>
    </div>

    <div
      v-if="isOpen && !disabled"
      class="absolute start-0 end-0 top-full z-40 mt-1 max-h-56 overflow-y-auto rounded-xl border border-gray-200 bg-white p-1 shadow-lg"
    >
      <div v-if="loading" class="px-3 py-2.5 text-center text-xs text-gray-400">
        Searching...
      </div>
      <div
        v-else-if="filteredOptions.length === 0"
        class="px-3 py-2.5 text-center text-xs text-gray-400"
      >
        {{ emptyText }}
      </div>
      <button
        v-for="opt in filteredOptions"
        :key="opt.value"
        type="button"
        class="flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-start text-xs transition"
        :class="
          opt.value === modelValue
            ? 'bg-[#008774]/10 font-semibold text-[#008774]'
            : 'text-gray-800 hover:bg-gray-100'
        "
        @mousedown.prevent="selectOption(opt)"
      >
        <div class="min-w-0 flex-1">
          <div class="truncate" dir="auto">{{ opt.label }}</div>
          <div v-if="opt.description" class="truncate text-[10px] text-gray-500" dir="auto">
            {{ opt.description }}
          </div>
        </div>
        <Icon v-if="opt.value === modelValue" icon="lucide:check" class="h-3.5 w-3.5 shrink-0 text-[#008774]" />
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { Icon } from "@iconify/vue";

export interface AutocompleteOption {
  value: string;
  label: string;
  description?: string;
}

const props = withDefaults(
  defineProps<{
    modelValue: string;
    options: AutocompleteOption[];
    placeholder?: string;
    disabled?: boolean;
    loading?: boolean;
    clearable?: boolean;
    emptyText?: string;
  }>(),
  {
    placeholder: "Search...",
    disabled: false,
    loading: false,
    clearable: true,
    emptyText: "No matches found",
  }
);

const emit = defineEmits<{
  (e: "update:modelValue", value: string): void;
  (e: "search", query: string): void;
  (e: "change", option: AutocompleteOption | null): void;
}>();

const rootRef = ref<HTMLElement | null>(null);
const isOpen = ref(false);
const queryText = ref("");
let timer: ReturnType<typeof setTimeout> | null = null;

function syncLabelFromValue() {
  if (!props.modelValue) {
    queryText.value = "";
    return;
  }
  const match = props.options.find((o) => o.value === props.modelValue);
  if (match) {
    queryText.value = match.label;
  } else if (!queryText.value) {
    queryText.value = props.modelValue;
  }
}

watch(() => props.modelValue, syncLabelFromValue, { immediate: true });
watch(() => props.options, () => {
  if (!isOpen.value) syncLabelFromValue();
});

const filteredOptions = computed(() => {
  const q = queryText.value.trim().toLowerCase();
  const currentMatch = props.options.find((o) => o.value === props.modelValue);
  if (!q || (currentMatch && currentMatch.label.toLowerCase() === q)) {
    return props.options;
  }
  return props.options.filter(
    (o) =>
      o.label.toLowerCase().includes(q) ||
      o.value.toLowerCase().includes(q) ||
      (o.description || "").toLowerCase().includes(q)
  );
});

function onFocus() {
  isOpen.value = true;
  emit("search", "");
}

function onInput() {
  isOpen.value = true;
  if (timer) clearTimeout(timer);
  timer = setTimeout(() => {
    emit("search", queryText.value.trim());
  }, 220);
}

function selectOption(opt: AutocompleteOption) {
  queryText.value = opt.label;
  isOpen.value = false;
  emit("update:modelValue", opt.value);
  emit("change", opt);
}

function clearSelection() {
  queryText.value = "";
  emit("update:modelValue", "");
  emit("change", null);
  emit("search", "");
}

function handleOutsideClick(e: MouseEvent) {
  if (rootRef.value && !rootRef.value.contains(e.target as Node)) {
    isOpen.value = false;
    syncLabelFromValue();
  }
}

onMounted(() => document.addEventListener("mousedown", handleOutsideClick));
onBeforeUnmount(() => document.removeEventListener("mousedown", handleOutsideClick));
</script>

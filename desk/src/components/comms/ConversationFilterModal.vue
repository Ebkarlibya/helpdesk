<template>
  <Dialog v-model="open" :options="{ title: 'Filter Conversations', size: 'md' }">
    <template #body-content>
      <div class="space-y-4">
        <!-- Privacy Filter (Support Mode only) -->
        <div v-if="mode === 'Support'" class="space-y-2">
          <div class="text-xs font-semibold text-gray-700">Privacy</div>
          <div class="grid grid-cols-3 gap-2">
            <button
              v-for="opt in privacyOptions"
              :key="opt.value"
              type="button"
              class="flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-medium transition"
              :class="
                localPrivacy === opt.value
                  ? 'border-[#008774] bg-[#008774] text-white'
                  : 'border-gray-200 bg-white text-gray-600 hover:border-[#008774]'
              "
              @click="localPrivacy = opt.value"
            >
              <Icon v-if="opt.icon" :icon="opt.icon" class="h-3.5 w-3.5" />
              <span>{{ opt.label }}</span>
            </button>
          </div>
        </div>

        <!-- Initiated By Filter -->
        <div class="space-y-2">
          <div class="text-xs font-semibold text-gray-700">Initiated By</div>
          <div class="flex flex-wrap gap-1.5">
            <button
              type="button"
              class="rounded-full border px-3 py-1 text-xs font-medium transition"
              :class="
                localInitiator === 'all'
                  ? 'border-[#008774] bg-[#008774] text-white'
                  : 'border-gray-200 bg-white text-gray-600 hover:border-[#008774]'
              "
              @click="localInitiator = 'all'"
            >
              Anyone
            </button>
            <button
              type="button"
              class="rounded-full border px-3 py-1 text-xs font-medium transition"
              :class="
                localInitiator === 'me'
                  ? 'border-[#008774] bg-[#008774] text-white'
                  : 'border-gray-200 bg-white text-gray-600 hover:border-[#008774]'
              "
              @click="localInitiator = 'me'"
            >
              Me
            </button>
            <button
              v-for="u in initiatorOptions"
              :key="u.user"
              type="button"
              class="rounded-full border px-3 py-1 text-xs font-medium transition"
              :class="
                localInitiator === u.user
                  ? 'border-[#008774] bg-[#008774] text-white'
                  : 'border-gray-200 bg-white text-gray-600 hover:border-[#008774]'
              "
              @click="localInitiator = u.user"
            >
              {{ u.full_name }}
            </button>
          </div>
        </div>

        <!-- Customer Filter (Agent only in Support Mode) -->
        <div v-if="isAgent && mode === 'Support'" class="space-y-2">
          <label class="text-xs font-semibold text-gray-700">Customer</label>
          <LinkAutocomplete
            v-model="localCustomer"
            :options="customerAutocompleteOptions"
            placeholder="Search customers..."
            empty-text="No matching customers"
          />
        </div>

        <div class="flex items-center gap-2 border-t border-gray-100 pt-3">
          <Button
            class="flex-1"
            variant="outline"
            theme="gray"
            label="Reset"
            @click="reset"
          />
          <button
            type="button"
            class="flex-1 rounded-xl bg-[#008774] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#009b85]"
            @click="apply"
          >
            Apply Filters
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

const props = defineProps<{
  modelValue: boolean;
  mode: "Support" | "Internal";
  privacy: string;
  initiatedBy: string;
  customer: string;
  isAgent: boolean;
  initiatorOptions: Array<{ user: string; full_name: string }>;
  customerOptions: Array<{ name: string; customer_name: string }>;
}>();

const emit = defineEmits<{
  (e: "update:modelValue", value: boolean): void;
  (e: "apply", value: { privacy: string; initiated_by: string; customer: string }): void;
}>();

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const localPrivacy = ref(props.privacy);
const localInitiator = ref(props.initiatedBy);
const localCustomer = ref(props.customer);

watch(
  () => props.modelValue,
  (val) => {
    if (val) {
      localPrivacy.value = props.privacy;
      localInitiator.value = props.initiatedBy;
      localCustomer.value = props.customer;
    }
  }
);

const customerAutocompleteOptions = computed(() =>
  props.customerOptions.map((c) => ({
    value: c.name,
    label: c.customer_name || c.name,
    description: c.name !== c.customer_name ? c.name : "",
  }))
);

const privacyOptions = [
  { value: "all", label: "All", icon: "" },
  { value: "private", label: "Private", icon: "lucide:lock" },
  { value: "shared", label: "Shared", icon: "lucide:users" },
];

function reset() {
  localPrivacy.value = "all";
  localInitiator.value = "all";
  localCustomer.value = "";
}

function apply() {
  emit("apply", {
    privacy: localPrivacy.value,
    initiated_by: localInitiator.value,
    customer: localCustomer.value,
  });
  open.value = false;
}
</script>

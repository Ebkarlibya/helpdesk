<template>
  <div class="flex h-full flex-col">
    <LayoutHeader>
      <template #left-header>
        <div class="flex items-center gap-2.5">
          <div class="flex h-7 w-7 items-center justify-center rounded-lg bg-gray-900 text-white">
            <Icon icon="lucide:messages-square" class="h-4 w-4" />
          </div>
          <span class="text-base font-semibold text-gray-900">
            {{ isCustomerPortal ? "Live Support" : "Communications" }}
          </span>
        </div>
      </template>
      <template #right-header>
        <div class="flex items-center gap-2">
          <a
            v-if="!isCustomerPortal && !comms.session?.is_external && comms.session?.raven_url"
            :href="comms.session.raven_url"
            target="_blank"
            rel="noopener"
            class="inline-flex items-center gap-1 rounded-lg border border-gray-200 bg-white px-2.5 py-1 text-xs font-medium text-gray-700 transition hover:bg-gray-50"
          >
            <span>Open Raven</span>
            <Icon icon="lucide:external-link" class="h-3 w-3" />
          </a>

          <span
            class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium"
            :class="
              comms.commsState.status === 'connected'
                ? 'bg-green-50 text-green-700'
                : comms.commsState.status === 'error'
                ? 'bg-red-50 text-red-700'
                : 'bg-amber-50 text-amber-700'
            "
          >
            <span
              class="h-1.5 w-1.5 rounded-full"
              :class="
                comms.commsState.status === 'connected'
                  ? 'bg-green-500 animate-pulse'
                  : comms.commsState.status === 'error'
                  ? 'bg-red-500'
                  : 'bg-amber-500'
              "
            />
            {{ comms.commsState.status }}
          </span>
          <Button
            variant="outline"
            theme="gray"
            size="sm"
            label="Refresh"
            :loading="conversations.loading"
            @click="conversations.fetchConversations()"
          />
        </div>
      </template>
    </LayoutHeader>
    <div class="flex-1 overflow-hidden">
      <CommsWorkspace :initial-group-id="groupId" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { Icon } from "@iconify/vue";
import { LayoutHeader } from "@/components";
import CommsWorkspace from "@/components/comms/CommsWorkspace.vue";
import { useCommsStore } from "@/stores/comms";
import { useConversationsStore } from "@/stores/conversations";
import { isCustomerPortal } from "@/utils";

defineProps<{
  groupId?: string;
}>();

const comms = useCommsStore();
const conversations = useConversationsStore();
</script>

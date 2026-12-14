<template>
  <Dialog :options="options">
    <template #body-main>
      <div class="flex flex-col items-center gap-4 p-6">
        <div class="text-xl font-medium text-gray-900">
          {{ customer.doc?.name }}
        </div>
        <Avatar
          size="lg"
          :label="customer.doc?.name"
          :image="customer.doc?.image"
          class="cursor-pointer hover:opacity-80"
        />
        <div class="flex gap-2">
          <FileUploader @success="(file) => updateImage(file)">
            <template #default="{ uploading, openFileSelector }">
              <Button
                :label="customer.doc?.image ? 'Change photo' : 'Upload photo'"
                :loading="uploading"
                @click="openFileSelector"
              />
            </template>
          </FileUploader>
          <Button
            v-if="customer.doc?.image"
            label="Remove photo"
            @click="updateImage(null)"
          />
          <Button
            label="Customer Group Chat"
            theme="gray"
            variant="outline"
            :loading="openingChat"
            @click="openCustomerGroupChat"
          />
        </div>
        <form class="w-full" @submit.prevent="update">
          <Input v-model="domain" label="Domain" placeholder="example.com" />
        </form>
      </div>
    </template>
  </Dialog>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import {
  createDocumentResource,
  Avatar,
  Button,
  Dialog,
  FileUploader,
} from "frappe-ui";
import { AGENT_PORTAL_COMMS } from "@/router";
import { useCommsStore } from "@/stores/comms";
import { createToast } from "@/utils";
import { useError } from "@/composables/error";

const props = defineProps({
  name: {
    type: String,
    required: true,
  },
});

const emit = defineEmits(["customer-updated"]);
const router = useRouter();
const commsStore = useCommsStore();
const openingChat = ref(false);

async function openCustomerGroupChat() {
  openingChat.value = true;
  try {
    const grp = await commsStore.createCustomerGroup({
      customer: props.name,
    });
    emit("customer-updated");
    router.push({
      name: AGENT_PORTAL_COMMS,
      params: { groupId: grp.raven_channel },
    });
  } catch (err) {
    createToast({
      title: String(err || "Failed to open customer group"),
      icon: "x",
      iconClasses: "text-red-600",
    });
  } finally {
    openingChat.value = false;
  }
}

const domain = computed({
  get() {
    return customer.doc?.domain;
  },
  set(d: string) {
    customer.doc.domain = d;
  },
});

const customer = createDocumentResource({
  doctype: "HD Customer",
  name: props.name,
  auto: true,
  setValue: {
    onSuccess() {
      createToast({
        title: "Customer updated",
        icon: "check",
        iconClasses: "text-green-500",
      });
    },
    onError: useError({ title: "Error updating customer" }),
  },
});

const options = computed(() => ({
  title: customer.doc?.name,
  actions: [
    {
      label: "Save",
      theme: "gray",
      variant: "solid",
      onClick: () => update(),
    },
  ],
}));

async function update() {
  await customer.setValue.submit({
    domain: domain.value,
  });
  emit("customer-updated");
}

function updateImage(file) {
  customer.setValue.submit({
    image: file?.file_url || null,
  });
  emit("customer-updated");
}
</script>

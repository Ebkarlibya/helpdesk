<template>
  <div v-if="ticket.data" class="flex flex-col">
    <LayoutHeader>
      <template #left-header>
        <Breadcrumbs :items="breadcrumbs" />
      </template>
      <template #right-header>
        <CustomActions v-if="ticket.data._customActions" :actions="ticket.data._customActions" />
        <Dropdown :options="statusOptions">
          <template #default="{ open }">
            <Button :label="ticket.data.status">
              <template #prefix>
                <IndicatorIcon :class="ticketStatusStore.textColorMap[ticket.data.status]" />
              </template>
            </Button>
          </template>
        </Dropdown>
        <Button
          v-if="sourceConversation"
          label="Source Conversation"
          theme="gray"
          variant="outline"
          @click="openSourceConversation"
        >
          <template #prefix>
            <Icon icon="lucide:archive" class="h-3.5 w-3.5 text-[#008774]" />
          </template>
        </Button>
        <Button v-if="ticket.data.status !== 'Closed'" label="Close" theme="gray" variant="solid"
          @click="handleClose()">
          <template #prefix>
            <Icon icon="lucide:check" />
          </template>
        </Button>
      </template>
    </LayoutHeader>

    <!-- Outside Working Hours Banner -->
    <div
      v-if="outsideHoursBanner"
      class="flex items-center gap-2.5 bg-amber-50 border-b border-amber-200 px-5 py-2.5 text-sm text-amber-800"
      dir="auto"
    >
      <FeatherIcon name="clock" class="h-4 w-4 text-amber-600 shrink-0" />
      <span v-html="outsideHoursBanner"></span>
    </div>

    <div class="flex overflow-hidden h-full">
      <!-- Main Ticket Comm -->
      <section class="flex flex-col flex-1">
        <!-- show for only mobile -->
        <TicketCustomerTemplateFields v-if="isMobileView" />

        <TicketConversation class="grow" />
        <div class="m-3 sm:m-4" @keydown.ctrl.enter.capture.stop="sendEmail" @keydown.meta.enter.capture.stop="sendEmail">
          <TicketTextEditor v-if="showEditor" ref="editor" v-model:attachments="attachments"
            v-model:content="editorContent" v-model:expand="isExpanded" :placeholder="placeholder"
            doctype="HD Ticket" :docname="props.ticketId" autofocus @clear="() => (isExpanded = false)">
            <template #bottom-right>
              <Button label="Send" theme="gray" variant="solid" :disabled="$refs.editor?.editor.isEmpty || send.loading"
                :loading="send.loading" @click="sendEmail" />
            </template>
          </TicketTextEditor>
        </div>
      </section>
      <!-- Ticket Sidebar only for desktop view-->
      <TicketCustomerSidebar v-if="!isMobileView" @open="isExpanded = true" />
    </div>
    <TicketFeedback v-model:open="showFeedbackDialog" />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, provide, ref, watch } from "vue";
import { createResource, Button, Breadcrumbs, call, FeatherIcon } from "frappe-ui";
import { useConfigStore } from "@/stores/config";
import { globalStore } from "@/stores/globalStore";
import { Icon } from "@iconify/vue";
import { ITicket } from "./symbols";
import { useRoute, useRouter } from "vue-router";
import { createToast, isContentEmpty, StatusEnum } from "@/utils";
import { setupCustomizations } from "@/composables/formCustomisation";
import { IndicatorIcon } from "@/components/icons";
import { socket } from "@/socket";
import { LayoutHeader } from "@/components";
import { useScreenSize } from "@/composables/screen";
import TicketConversation from "./TicketConversation.vue";
import TicketCustomerTemplateFields from "./TicketCustomerTemplateFields.vue";
import TicketTextEditor from "./TicketTextEditor.vue";
import TicketFeedback from "./TicketFeedback.vue";
import TicketCustomerSidebar from "@/components/ticket/TicketCustomerSidebar.vue";
import { useConversationsStore, type CommsConversation } from "@/stores/conversations";
import { CUSTOMER_PORTAL_COMMS } from "@/router";
import { useTicket } from "./data";
import { useTicketStatusStore } from "@/stores/ticketStatus";

interface P {
  ticketId: string;
}
const route = useRoute();
const router = useRouter();
const ticketStatusStore = useTicketStatusStore();

const convStore = useConversationsStore();
const sourceConversation = ref<CommsConversation | null>(null);
function openSourceConversation() {
  if (!sourceConversation.value) return;
  router.push({
    name: CUSTOMER_PORTAL_COMMS,
    params: { groupId: sourceConversation.value.name },
  });
}

const props = defineProps<P>();
const ticket = useTicket(
  props.ticketId,
  true,
  null,
  (data) => {
    setupCustomizations(ticket, {
      doc: data,
      call,
      router,
      $dialog,
      updateField,
      createToast,
    });
  },
  () => {
    createToast({
      title: "Ticket not found",
      icon: "x",
      iconClasses: "text-red-600",
    });
    router.replace("/my-tickets");
  }
);
provide(ITicket, ticket);
const editor = ref(null);
const placeholder = "Type a message";
const editorContent = ref("");
const attachments = ref([]);
const showFeedbackDialog = ref(false);
const showCloseTicketDialog = ref(true);
const isExpanded = ref(false);
const outsideHoursBanner = ref("");

async function checkOutsideHoursBanner() {
  try {
    const res = await call(
      "helpdesk.helpdesk.doctype.hd_ticket.api.show_outside_hours_banner",
      { ticket_name: props.ticketId }
    );
    if (res && res.show && res.msg) {
      outsideHoursBanner.value = res.msg;
    }
  } catch (err) {
    console.warn("Could not check outside hours banner:", err);
  }
}

const { isMobileView } = useScreenSize();
const { $dialog } = globalStore();

const statusOptions = computed(() =>
  ticketStatusStore.options.map((o) => ({
    label: o,
    value: o,
   
   
  }))
);

const send = createResource({
  url: "run_doc_method",
  debounce: 300,
  makeParams: () => ({
    dt: "HD Ticket",
    dn: props.ticketId,
    method: "create_communication_via_contact",
    args: {
      message: editorContent.value,
      attachments: attachments.value,
    },
  }),
  onSuccess: () => {
    editor.value.editor.commands.clearContent(true);
    attachments.value = [];
    isExpanded.value = false;
    ticket.reload();
  },
});

function updateField(name, value, callback = () => { }) {
  updateTicket(name, value);
  callback();
}

function sendEmail() {
  if (isContentEmpty(editorContent.value) || send.loading) {
    return;
  }
  send.submit();
}

function updateTicket(fieldname: string, value: string) {
  createResource({
    url: "frappe.client.set_value",
    params: {
      doctype: "HD Ticket",
      name: props.ticketId,
      fieldname,
      value,
    },
    auto: true,
    onSuccess: () => {
      ticket.reload();
      createToast({
        title: "Ticket updated",
        icon: "check",
        iconClasses: "text-green-600",
      });
    },
  });
}

function handleClose() {
  if (ticket.data.status !== StatusEnum.resolved) {
    createToast({
      text: `
 فقط التذاكر (التي تم حلها) يمكن إغلاقها, لإغلاق هذه التذكرة، يُرجى إرسال رد لإعلام فريق الدعم، وسيقومون بإغلاقها وفقًا لذلك.
<br><br><br>
Only (Resolved) can be closed, To close this ticket, please reply to notify the support team, and they will proceed to close it accordingly.    
      `,
      icon: "x",
      iconClasses: "text-red-600",
    });
    return
  }
  if (showFeedback.value) {
    showFeedbackDialog.value = true;
  } else {
    showConfirmationDialog();
  }
}

function showConfirmationDialog() {
  $dialog({
    title: "Close Ticket",
    message: "Are you sure you want to close this ticket?",
    actions: [
      {
        label: "Confirm",
        variant: "solid",
        onClick(close: Function) {
          ticket.data.status = "Closed";
          setValue.submit(
            { fieldname: "status", value: StatusEnum.closed },
            {
              onSuccess: () => {
                createToast({
                  title: "Ticket closed successfully",
                  icon: "check",
                  iconClasses: "text-green-600",
                  position: "top-right",
                });
              },
            }
          );
          close();
        },
      },
    ],
  });
}

const setValue = createResource({
  url: "frappe.client.set_value",
  debounce: 300,
  makeParams: (params) => {
    return {
      doctype: "HD Ticket",
      name: props.ticketId,
      fieldname: params.fieldname,
      value: params.value,
    };
  },
  onSuccess: () => {
    showFeedbackDialog.value = false;
    ticket.reload();
  },
});

const breadcrumbs = computed(() => {
  let items = [{ label: "Tickets", route: { name: "TicketsCustomer" } }];
  items.push({
    label: ticket.data?.subject,
    route: { name: "TicketCustomer" },
  });
  return items;
});

const showEditor = computed(() => ticket.data.status !== "Closed");

// this handles whether the ticket was raised and then was closed without any reply from the agent.
const { isFeedbackMandatory } = useConfigStore();
const showFeedback = computed(() => {
  const hasAgentCommunication = ticket.data?.communications?.some(
    (c) => c.sender !== ticket.data.raised_by
  );
  return hasAgentCommunication && isFeedbackMandatory;
});

onMounted(async () => {
  document.title = props.ticketId;
  checkOutsideHoursBanner();
  try {
    sourceConversation.value = await convStore.getTicketSourceConversation(props.ticketId);
  } catch {
    sourceConversation.value = null;
  }
  socket.on("helpdesk:ticket-update", (ticketID) => {
    if (ticketID === Number(props.ticketId)) {
      ticket.reload();
      checkOutsideHoursBanner();
    }
  });
});

onUnmounted(() => {
  document.title = "Helpdesk";
  socket.off("helpdesk:ticket-update");
});
</script>

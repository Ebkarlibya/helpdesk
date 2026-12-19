import { defineStore } from "pinia";
import { ref, reactive } from "vue";
import { call } from "frappe-ui";
import { socket } from "@/socket";
import {
  commsState,
  formatCommsError,
  initRealtimeListener,
  loadChannelMessages,
  sendChannelText,
  uploadAndSendChannelFile,
  upsertMessage,
  type CommsMessage,
} from "@/composables/useRavenComms";

export interface ConversationPermissions {
  can_reply: boolean;
  can_open_ticket: boolean;
  can_edit_title: boolean;
  can_toggle_privacy: boolean;
  can_manage_participants: boolean;
  can_close: boolean;
  can_reopen: boolean;
  is_creator: boolean;
  is_agent: boolean;
}

export interface ConversationParticipant {
  user: string;
  full_name: string;
  designation?: string;
  user_image?: string;
  participant_kind: "Customer Contact" | "Support Agent" | "Internal Staff" | string;
  role: "Creator" | "Admin" | "Member" | string;
  is_you: boolean;
  is_support_team: boolean;
}

export interface LinkedTicketInfo {
  ticket_id: string;
  subject: string;
  status: string;
  priority?: string;
}

export interface CommsConversation {
  name: string;
  title: string;
  conversation_mode: "Support" | "Internal";
  conversation_type: "Inquiry" | "Issue" | "Request" | "General" | "Project" | "Task" | string;
  status: "Open" | "Ticket Linked" | "Solved" | "Closed" | "Cancelled" | string;
  is_private: boolean;
  is_archived: boolean;
  initiator: string;
  initiator_name: string;
  initiator_image?: string;
  customer: string;
  customer_name: string;
  customer_image?: string;
  assigned_team?: string;
  raven_channel: string;
  linked_ticket: string;
  linked_ticket_info: LinkedTicketInfo | null;
  reference_doctype: string;
  reference_name: string;
  reference_label: string;
  source_app: string;
  last_message_preview: string;
  last_message_by_name: string;
  last_message_at: string;
  closed_by?: string;
  closed_at?: string;
  creation: string;
  participant_count: number;
  unread_count: number;
  permissions: ConversationPermissions;
  participants?: ConversationParticipant[];
  messages?: CommsMessage[];
}

export interface ConversationProfile {
  user: string;
  role_kind: "customer" | "agent" | "internal_staff" | "guest";
  is_external: boolean;
  is_agent: boolean;
  modes: Array<"Support" | "Internal">;
  customers: Array<{ name: string; customer_name: string; image?: string }>;
  default_customer: string | null;
  support_unread: number;
  internal_unread: number;
  max_attachment_size_mb: number;
}

export const useConversationsStore = defineStore("conversations", () => {
  const profile = ref<ConversationProfile | null>(null);
  const items = ref<CommsConversation[]>([]);
  const activeConversation = ref<CommsConversation | null>(null);
  const total = ref(0);
  const supportUnread = ref(0);
  const internalUnread = ref(0);
  const loading = ref(false);
  const loadingDetail = ref(false);
  const error = ref<string | null>(null);

  const filters = reactive({
    mode: "Support" as "Support" | "Internal",
    conversation_type: "all",
    status: "all",
    privacy: "all",
    initiated_by: "all",
    customer: "",
    q: "",
  });

  let listenersBound = false;

  function bindRealtime() {
    if (listenersBound) return;
    listenersBound = true;
    socket.on("etms_comms_conversation_updated", (payload: { event: string; conversation: CommsConversation }) => {
      const updated = payload?.conversation;
      if (!updated || !updated.name) return;

      const idx = items.value.findIndex((c) => c.name === updated.name);
      if (idx >= 0) {
        items.value[idx] = { ...items.value[idx], ...updated };
      } else if (updated.conversation_mode === filters.mode) {
        items.value.unshift(updated);
      }

      if (activeConversation.value?.name === updated.name) {
        activeConversation.value = {
          ...activeConversation.value,
          ...updated,
        };
      }
    });

    socket.on("etms_comms_message", (msg: CommsMessage) => {
      if (!msg?.channel_id) return;
      const idx = items.value.findIndex((c) => c.raven_channel === msg.channel_id);
      if (idx >= 0) {
        const current = items.value[idx];
        items.value[idx] = {
          ...current,
          last_message_preview: msg.text || msg.file_name || "Attachment",
          last_message_by_name: msg.sender_name,
          last_message_at: msg.creation || new Date().toISOString(),
          unread_count:
            activeConversation.value?.raven_channel === msg.channel_id
              ? 0
              : (current.unread_count || 0) + (msg.sender === profile.value?.user ? 0 : 1),
        };
        // Move to top
        const [moved] = items.value.splice(idx, 1);
        items.value.unshift(moved);
      }
    });
  }

  async function init() {
    if (!profile.value) {
      try {
        const p = (await call("etms_comms_link.api.conversations.get_profile")) as ConversationProfile;
        profile.value = p;
        supportUnread.value = p.support_unread || 0;
        internalUnread.value = p.internal_unread || 0;
        if (p.modes.length > 0 && !p.modes.includes(filters.mode)) {
          filters.mode = p.modes[0];
        }
        initRealtimeListener(p.user);
        bindRealtime();
      } catch (err) {
        error.value = formatCommsError(err);
      }
    }
    return profile.value;
  }

  async function fetchConversations(overrides?: Partial<typeof filters>) {
    if (overrides) {
      Object.assign(filters, overrides);
    }
    loading.value = true;
    error.value = null;
    try {
      const res = await call("etms_comms_link.api.conversations.get_conversations", {
        mode: filters.mode,
        conversation_type: filters.conversation_type,
        status: filters.status,
        privacy: filters.privacy,
        initiated_by: filters.initiated_by,
        customer: filters.customer || null,
        q: filters.q || null,
        page: 1,
        page_size: 50,
      });
      items.value = Array.isArray(res?.items) ? res.items : [];
      total.value = Number(res?.total || items.value.length);
      supportUnread.value = Number(res?.support_unread ?? supportUnread.value);
      internalUnread.value = Number(res?.internal_unread ?? internalUnread.value);
    } catch (err) {
      error.value = formatCommsError(err);
    } finally {
      loading.value = false;
    }
  }

  async function openConversation(conversationId: string): Promise<CommsConversation | null> {
    if (!conversationId) return null;
    loadingDetail.value = true;
    error.value = null;
    try {
      const detail = (await call("etms_comms_link.api.conversations.get_conversation_detail", {
        conversation_id: conversationId,
        include_messages: 1,
        limit: 80,
      })) as CommsConversation;
      activeConversation.value = detail;
      if (detail.raven_channel) {
        commsState.messagesByChannel[detail.raven_channel] = detail.messages || [];
      }
      await markRead(detail.name);
      return detail;
    } catch (err) {
      error.value = formatCommsError(err);
      return null;
    } finally {
      loadingDetail.value = false;
    }
  }

  async function markRead(conversationId: string) {
    try {
      const res = await call("etms_comms_link.api.conversations.mark_conversation_read", {
        conversation_id: conversationId,
      });
      if (res) {
        supportUnread.value = Number(res.support_unread ?? supportUnread.value);
        internalUnread.value = Number(res.internal_unread ?? internalUnread.value);
      }
      const row = items.value.find((c) => c.name === conversationId);
      if (row) row.unread_count = 0;
      if (activeConversation.value?.name === conversationId) {
        activeConversation.value.unread_count = 0;
      }
    } catch {
      // non-fatal
    }
  }

  async function createConversation(payload: {
    conversation_mode: "Support" | "Internal";
    conversation_type: string;
    initial_message: string;
    title?: string;
    is_private?: boolean;
    customer?: string;
    assigned_team?: string;
    participant_users?: string[];
    reference_doctype?: string;
    reference_name?: string;
    file_urls?: string[];
  }): Promise<CommsConversation> {
    const created = (await call("etms_comms_link.api.conversations.create_conversation", {
      conversation_mode: payload.conversation_mode,
      conversation_type: payload.conversation_type,
      initial_message: payload.initial_message,
      title: payload.title || null,
      is_private: payload.is_private ? 1 : 0,
      customer: payload.customer || null,
      assigned_team: payload.assigned_team || null,
      participant_users: payload.participant_users || [],
      reference_doctype: payload.reference_doctype || null,
      reference_name: payload.reference_name || null,
      file_urls: payload.file_urls || [],
    })) as CommsConversation & { initial_messages?: CommsMessage[] };

    if (created.raven_channel && Array.isArray(created.initial_messages)) {
      commsState.messagesByChannel[created.raven_channel] = created.initial_messages;
    }
    await fetchConversations({ mode: payload.conversation_mode });
    activeConversation.value = created;
    return created;
  }

  async function updateMeta(payload: {
    conversation_id: string;
    title?: string;
    is_private?: boolean;
    status?: string;
  }): Promise<CommsConversation> {
    const updated = (await call("etms_comms_link.api.conversations.update_conversation_meta", {
      conversation_id: payload.conversation_id,
      title: payload.title,
      is_private: payload.is_private === undefined ? undefined : payload.is_private ? 1 : 0,
      status: payload.status,
    })) as CommsConversation;

    if (activeConversation.value?.name === updated.name) {
      activeConversation.value = { ...activeConversation.value, ...updated };
    }
    const idx = items.value.findIndex((c) => c.name === updated.name);
    if (idx >= 0) items.value[idx] = { ...items.value[idx], ...updated };
    return updated;
  }

  async function manageParticipant(conversationId: string, action: "add" | "remove", targetUser: string) {
    const updated = (await call("etms_comms_link.api.conversations.manage_conversation_participants", {
      conversation_id: conversationId,
      action,
      target_user: targetUser,
    })) as CommsConversation;
    if (activeConversation.value?.name === updated.name) {
      activeConversation.value = { ...activeConversation.value, ...updated };
    }
    const idx = items.value.findIndex((c) => c.name === updated.name);
    if (idx >= 0) items.value[idx] = { ...items.value[idx], ...updated };
    return updated;
  }

  async function escalateToTicket(payload: {
    conversation_id: string;
    subject?: string;
    description?: string;
    source_message_id?: string | null;
    agent_group?: string | null;
    priority?: string | null;
    copy_attachments?: boolean;
  }) {
    const res = await call("etms_comms_link.api.conversations.escalate_conversation_to_ticket", {
      conversation_id: payload.conversation_id,
      subject: payload.subject || null,
      description: payload.description || null,
      source_message_id: payload.source_message_id || null,
      agent_group: payload.agent_group || null,
      priority: payload.priority || null,
      copy_attachments: payload.copy_attachments === false ? 0 : 1,
    });
    if (res?.card_message) {
      upsertMessage(res.card_message);
    }
    if (res?.conversation) {
      activeConversation.value = { ...activeConversation.value, ...res.conversation };
      const idx = items.value.findIndex((c) => c.name === res.conversation.name);
      if (idx >= 0) items.value[idx] = { ...items.value[idx], ...res.conversation };
    }
    return res;
  }

  async function uploadFileGeneric(file: File): Promise<{ file_url: string; file_name: string; file_size: number }> {
    const formData = new FormData();
    formData.append("file", file, file.name);
    formData.append("is_private", "1");
    const csrfToken = (window as unknown as { csrf_token?: string }).csrf_token || "";
    const resp = await fetch("/api/method/upload_file", {
      method: "POST",
      credentials: "include",
      headers: csrfToken ? { "X-Frappe-CSRF-Token": csrfToken } : {},
      body: formData,
    });
    const data = await resp.json();
    if (!resp.ok || data?.exc || !data?.message?.file_url) {
      throw new Error(formatCommsError(data));
    }
    return {
      file_url: data.message.file_url,
      file_name: data.message.file_name || file.name,
      file_size: Number(data.message.file_size || file.size),
    };
  }

  async function getCustomerColleagues(customer?: string) {
    return (await call("etms_comms_link.api.conversations.get_customer_colleagues", {
      customer: customer || null,
    })) as Array<{ user: string; full_name: string; designation?: string; user_image?: string; email?: string }>;
  }

  async function getInternalFormOptions(params?: {
    query?: string;
    reference_doctype?: string;
    reference_name?: string;
    project?: string;
  }) {
    return (await call("etms_comms_link.api.conversations.get_internal_form_options", {
      query: params?.query || "",
      reference_doctype: params?.reference_doctype || null,
      reference_name: params?.reference_name || null,
      project: params?.project || null,
    })) as {
      users: Array<{ user: string; full_name: string; designation?: string; user_image?: string }>;
      projects: Array<{ name: string; project_name: string; status: string }>;
      tasks: Array<{ name: string; subject: string; project?: string; status: string }>;
      is_agent: boolean;
    };
  }

  async function getTicketSourceConversation(ticketId: string): Promise<CommsConversation | null> {
    try {
      const res = await call("etms_comms_link.api.conversations.get_ticket_source_conversation", {
        ticket_id: ticketId,
      });
      return res || null;
    } catch {
      return null;
    }
  }

  async function sendText(text: string, replyTo?: string | null) {
    if (!activeConversation.value?.raven_channel) return null;
    return await sendChannelText(activeConversation.value.raven_channel, text, replyTo);
  }

  async function sendFile(file: File, text = "", replyTo?: string | null) {
    if (!activeConversation.value?.raven_channel) return null;
    return await uploadAndSendChannelFile({
      channelId: activeConversation.value.raven_channel,
      file,
      text,
      replyTo,
    });
  }

  async function reloadMessages(channelId: string) {
    return await loadChannelMessages(channelId, 80);
  }

  return {
    profile,
    items,
    activeConversation,
    total,
    supportUnread,
    internalUnread,
    loading,
    loadingDetail,
    error,
    filters,
    commsState,
    init,
    fetchConversations,
    openConversation,
    markRead,
    createConversation,
    updateMeta,
    manageParticipant,
    escalateToTicket,
    uploadFileGeneric,
    getCustomerColleagues,
    getInternalFormOptions,
    getTicketSourceConversation,
    sendText,
    sendFile,
    reloadMessages,
  };
});

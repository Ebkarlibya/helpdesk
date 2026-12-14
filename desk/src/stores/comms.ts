import { defineStore } from "pinia";
import { ref } from "vue";
import { call } from "frappe-ui";
import {
  commsState,
  formatCommsError,
  initRealtimeListener,
  loadChannelMessages,
  sendChannelText,
  uploadAndSendChannelFile,
  upsertMessage,
  type CommsMessage,
  type MentionedTicketInfo,
} from "@/composables/useRavenComms";

export interface CommsChannel {
  name: string;
  raven_channel: string;
  group_name: string;
  group_image?: string;
  source_app: string;
  group_scope: string;
  reference_doctype: string;
  reference_name: string;
  is_muted: number;
  member_count: number;
  sync_status: string;
  last_message_preview?: string;
  last_message_timestamp?: string;
}

export interface CommsSessionConfig {
  user_id: string;
  nickname: string;
  user_image: string;
  user_scope: string;
  is_external: boolean;
  source_app: string;
  raven_url: string | null;
  max_attachment_size_mb: number;
  enabled_apps: Array<{ app_name: string }>;
}

export interface CommsMemberInfo {
  user: string;
  full_name: string;
  user_image: string;
  is_external: boolean;
  role_label: string;
}

export interface CustomerSearchItem {
  name: string;
  customer_name: string;
  image: string;
  domain: string;
  subscription_status: string;
  existing_channel_id: string;
  contacts: Array<{ user: string; full_name: string; email: string }>;
}

export interface CustomerTicketSummary {
  ticket_id: string;
  subject: string;
  status: string;
  priority: string;
  ticket_channel_id: string;
  modified: string;
}

export const useCommsStore = defineStore("comms", () => {
  const session = ref<CommsSessionConfig | null>(null);
  const channels = ref<CommsChannel[]>([]);
  const loading = ref(false);
  const error = ref<string | null>(null);

  async function ensureConnected(): Promise<CommsSessionConfig | null> {
    if (
      session.value &&
      commsState.status === "connected" &&
      commsState.userId === session.value.user_id
    ) {
      return session.value;
    }

    loading.value = true;
    error.value = null;
    try {
      const data: CommsSessionConfig = await call(
        "etms_comms_link.api.channels.get_session_info"
      );
      session.value = data;
      initRealtimeListener(data.user_id);
      await fetchChannels();
      return data;
    } catch (err: unknown) {
      error.value = formatCommsError(err);
      commsState.status = "error";
      commsState.error = error.value;
      return null;
    } finally {
      loading.value = false;
    }
  }

  async function fetchChannels(sourceApp?: string) {
    try {
      const list = await call("etms_comms_link.api.groups.get_my_channels", {
        source_app: sourceApp || null,
      });
      channels.value = Array.isArray(list) ? list : [];
    } catch (err: unknown) {
      error.value = formatCommsError(err);
    }
  }

  async function getRecordChatContext(params: {
    reference_doctype: string;
    reference_name: string | number;
    source_app?: string;
  }) {
    return await call("etms_comms_link.api.channels.get_record_chat_context", {
      reference_doctype: params.reference_doctype,
      reference_name: String(params.reference_name),
      source_app: params.source_app || null,
    });
  }

  async function getOrCreateRecordGroup(params: {
    reference_doctype: string;
    reference_name: string | number;
    scope: string;
    source_app?: string;
  }): Promise<CommsChannel> {
    const group = await call(
      "etms_comms_link.api.groups.get_or_create_record_group",
      {
        reference_doctype: params.reference_doctype,
        reference_name: String(params.reference_name),
        scope: params.scope,
        source_app: params.source_app || null,
      }
    );
    await fetchChannels();
    return group;
  }

  async function createCustomGroup(params: {
    group_name: string;
    member_users: string[];
  }): Promise<CommsChannel> {
    const group = await call("etms_comms_link.api.groups.create_custom_group", {
      group_name: params.group_name,
      member_users: params.member_users,
    });
    await fetchChannels();
    return group;
  }

  async function createCustomerGroup(params: {
    customer: string;
    agent_users?: string[];
    team_name?: string;
    contact_users?: string[];
  }): Promise<CommsChannel> {
    const group = await call(
      "etms_comms_link.api.groups.create_customer_group",
      {
        customer: params.customer,
        agent_users: params.agent_users || [],
        team_name: params.team_name || null,
        contact_users: params.contact_users || [],
      }
    );
    await fetchChannels();
    return group;
  }

  async function getChannelMembers(
    channelId: string
  ): Promise<CommsMemberInfo[]> {
    const list = await call("etms_comms_link.api.groups.get_channel_members", {
      channel_id: channelId,
    });
    return Array.isArray(list) ? list : [];
  }

  async function manageChannelMembers(params: {
    channel_id: string;
    add_users?: string[];
    remove_users?: string[];
  }): Promise<{ mapping: CommsChannel; members: CommsMemberInfo[] }> {
    const res = await call(
      "etms_comms_link.api.groups.manage_channel_members",
      {
        channel_id: params.channel_id,
        add_users: params.add_users || [],
        remove_users: params.remove_users || [],
      }
    );
    await fetchChannels();
    return res;
  }

  async function createTicketFromChat(params: {
    channel_id: string;
    subject: string;
    description?: string;
    source_message_id?: string | null;
    customer?: string | null;
    agent_group?: string | null;
    priority?: string | null;
  }): Promise<{
    ticket_id: string;
    subject: string;
    status: string;
    customer: string;
    ticket_channel_id: string;
    ticket_group: CommsChannel | null;
    card_message: CommsMessage;
  }> {
    const res = await call(
      "etms_comms_link.api.tickets.create_ticket_from_chat",
      {
        channel_id: params.channel_id,
        subject: params.subject,
        description: params.description || "",
        source_message_id: params.source_message_id || null,
        customer: params.customer || null,
        agent_group: params.agent_group || null,
        priority: params.priority || null,
      }
    );
    if (res?.card_message) {
      upsertMessage(res.card_message);
    }
    await fetchChannels();
    return res;
  }

  async function getCustomerTickets(
    customer: string
  ): Promise<CustomerTicketSummary[]> {
    if (!customer) return [];
    const list = await call(
      "etms_comms_link.api.tickets.get_customer_tickets",
      {
        customer,
        limit: 15,
      }
    );
    return Array.isArray(list) ? list : [];
  }

  async function getOrCreateDM(targetUser: string): Promise<CommsChannel> {
    const dm = await call("etms_comms_link.api.groups.get_or_create_dm", {
      target_user: targetUser,
    });
    await fetchChannels();
    return dm;
  }

  async function searchInternalUsers(query = "") {
    return await call("etms_comms_link.api.channels.search_users", {
      query,
      limit: 20,
    });
  }

  async function searchCustomers(query = ""): Promise<CustomerSearchItem[]> {
    const list = await call("etms_comms_link.api.channels.search_customers", {
      query,
      limit: 20,
    });
    return Array.isArray(list) ? list : [];
  }

  async function searchPortalContacts(customer?: string, query = "") {
    const list = await call(
      "etms_comms_link.api.channels.search_portal_contacts",
      {
        customer: customer || null,
        query,
        limit: 25,
      }
    );
    return Array.isArray(list) ? list : [];
  }

  async function getSupportTeams(): Promise<
    Array<{ name: string; team_name: string }>
  > {
    const list = await call("etms_comms_link.api.channels.get_support_teams");
    return Array.isArray(list) ? list : [];
  }

  async function searchMentionableTickets(params: {
    channel_id?: string;
    query?: string;
  }): Promise<MentionedTicketInfo[]> {
    const list = await call(
      "etms_comms_link.api.tickets.search_mentionable_tickets",
      {
        channel_id: params.channel_id || null,
        query: params.query || "",
        limit: 10,
      }
    );
    return Array.isArray(list) ? list : [];
  }

  return {
    session,
    channels,
    loading,
    error,
    commsState,
    ensureConnected,
    fetchChannels,
    getRecordChatContext,
    getOrCreateRecordGroup,
    createCustomGroup,
    createCustomerGroup,
    getChannelMembers,
    manageChannelMembers,
    createTicketFromChat,
    getCustomerTickets,
    searchMentionableTickets,
    getOrCreateDM,
    searchInternalUsers,
    searchCustomers,
    searchPortalContacts,
    getSupportTeams,
    loadMessages: loadChannelMessages,
    sendTextMessage: sendChannelText,
    uploadAndSendFile: uploadAndSendChannelFile,
  };
});

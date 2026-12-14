<template>
  <div class="flex h-full overflow-hidden bg-slate-50/40">
    <!-- Left Sidebar -->
    <aside class="flex w-80 shrink-0 flex-col border-r border-gray-200 bg-white">
      <div class="space-y-2.5 border-b border-gray-200 p-3.5">
        <div
          v-if="!isExternalUser"
          class="flex items-center justify-between gap-1.5"
        >
          <span class="text-xs font-semibold uppercase tracking-wider text-gray-400">
            Channels
          </span>
          <div class="flex items-center gap-1.5">
            <button
              type="button"
              class="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1 text-[11px] font-medium text-white shadow-2xs transition hover:bg-emerald-700"
              title="Create or manage a permanent Customer Group"
              @click="openCustomerGroupModal"
            >
              <Icon icon="lucide:building-2" class="h-3.5 w-3.5" />
              <span>Customer Group</span>
            </button>
            <button
              type="button"
              class="inline-flex items-center gap-1 rounded-lg bg-gray-900 px-2 py-1 text-[11px] font-medium text-white shadow-2xs transition hover:bg-gray-800"
              title="Create an internal team group"
              @click="openCreateGroupModal"
            >
              <Icon icon="lucide:plus" class="h-3.5 w-3.5" />
              <span>Group</span>
            </button>
          </div>
        </div>

        <!-- Unified Search / DM Finder -->
        <div class="relative">
          <Icon
            icon="lucide:search"
            class="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-gray-400"
          />
          <input
            v-model="searchQuery"
            type="text"
            :placeholder="isExternalUser ? 'Filter your support rooms...' : 'Search rooms or colleagues...'"
            class="w-full rounded-xl border border-gray-200 bg-gray-50 py-1.5 pl-8 pr-3 text-xs text-gray-900 placeholder:text-gray-400 focus:border-gray-400 focus:bg-white focus:outline-none"
            @input="onSearchInput"
          />

          <!-- Colleague DM Dropdown -->
          <div
            v-if="!isExternalUser && dmUsers.length > 0 && searchQuery.trim()"
            class="absolute left-0 right-0 top-full z-20 mt-1.5 max-h-48 overflow-y-auto rounded-xl border border-gray-200 bg-white p-1 shadow-lg"
          >
            <div class="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-gray-400">
              Start Direct Message
            </div>
            <button
              v-for="u in dmUsers"
              :key="u.user"
              type="button"
              class="flex w-full items-center gap-2.5 rounded-lg px-2 py-1.5 text-left text-xs transition hover:bg-gray-100"
              @click="openDirectChat(u)"
            >
              <span class="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-gray-900 text-[10px] font-semibold text-white">
                {{ initials(u.full_name) }}
              </span>
              <span class="min-w-0 flex-1 truncate font-medium text-gray-800">
                {{ u.full_name }}
              </span>
              <span class="rounded bg-gray-100 px-1.5 py-0.5 text-[10px] text-gray-500">
                DM
              </span>
            </button>
          </div>
        </div>

        <!-- App Filter Pills -->
        <div class="flex gap-1.5 overflow-x-auto pb-0.5">
          <button
            v-for="app in appFilters"
            :key="app"
            type="button"
            class="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-medium whitespace-nowrap transition"
            :class="
              selectedApp === app
                ? 'bg-gray-900 text-white shadow-2xs'
                : 'border border-gray-200 bg-gray-50 text-gray-600 hover:bg-gray-100'
            "
            @click="selectedApp = app"
          >
            <span>{{ appLabel(app) }}</span>
            <span
              class="rounded-full px-1.5 text-[10px]"
              :class="selectedApp === app ? 'bg-white/20 text-white' : 'bg-gray-200/80 text-gray-600'"
            >
              {{ countForApp(app) }}
            </span>
          </button>
        </div>
      </div>

      <!-- Categorized Channels -->
      <div class="flex-1 space-y-4 overflow-y-auto p-2.5">
        <div
          v-if="filteredChannels.length === 0"
          class="flex flex-col items-center justify-center gap-2 px-4 py-10 text-center text-xs text-gray-500"
        >
          <Icon icon="lucide:inbox" class="h-6 w-6 text-gray-300" />
          <span>No channels match your filter.</span>
        </div>

        <div v-for="section in groupedSections" :key="section.key" class="space-y-1">
          <div class="flex items-center justify-between px-2 text-[11px] font-semibold uppercase tracking-wider text-gray-400">
            <span class="flex items-center gap-1.5">
              <Icon :icon="section.icon" class="h-3.5 w-3.5" />
              {{ section.label }}
            </span>
            <span>{{ section.items.length }}</span>
          </div>

          <button
            v-for="ch in section.items"
            :key="ch.raven_channel"
            type="button"
            class="group flex w-full items-center gap-2.5 rounded-xl px-2.5 py-2 text-left transition-all"
            :class="
              activeChannel?.raven_channel === ch.raven_channel
                ? 'bg-gray-900 text-white shadow-sm'
                : 'text-gray-800 hover:bg-gray-100'
            "
            @click="openGroupChannel(ch)"
          >
            <div
              class="flex h-8 w-8 shrink-0 items-center justify-center overflow-hidden rounded-xl text-xs font-semibold"
              :class="
                ch.group_image
                  ? 'bg-white ring-1 ring-gray-200'
                  : activeChannel?.raven_channel === ch.raven_channel
                  ? 'bg-white/15 text-white'
                  : ch.group_scope === 'Record Internal'
                  ? 'bg-amber-100 text-amber-700'
                  : ch.group_scope === 'Customer Channel'
                  ? 'bg-emerald-100 text-emerald-700'
                  : ch.group_scope === 'Team'
                  ? 'bg-emerald-50 text-emerald-700'
                  : 'bg-slate-100 text-slate-700'
              "
            >
              <img
                v-if="ch.group_image"
                :src="ch.group_image"
                :alt="ch.group_name"
                class="h-full w-full object-cover"
              />
              <Icon
                v-else
                :icon="
                  ch.group_scope === 'Record Internal'
                    ? 'lucide:lock'
                    : ch.group_scope === 'Customer Channel'
                    ? 'lucide:building-2'
                    : ch.group_scope === 'Team'
                    ? 'lucide:users'
                    : ch.group_scope === 'Direct Message'
                    ? 'lucide:user'
                    : ch.group_scope === 'Custom'
                    ? 'lucide:hash'
                    : 'lucide:ticket'
                "
                class="h-4 w-4"
              />
            </div>

            <div class="min-w-0 flex-1">
              <div class="flex items-center justify-between gap-1.5">
                <span class="truncate text-xs font-semibold" dir="auto">
                  {{ ch.group_name }}
                </span>
                <Icon
                  v-if="ch.is_muted"
                  icon="lucide:lock"
                  class="h-3 w-3 shrink-0 opacity-60"
                  title="Read-only"
                />
              </div>
              <div
                class="mt-0.5 truncate text-[11px]"
                :class="activeChannel?.raven_channel === ch.raven_channel ? 'text-gray-300' : 'text-gray-500'"
              >
                <template v-if="ch.last_message_preview">
                  {{ ch.last_message_preview }}
                </template>
                <template v-else>
                  {{ ch.reference_doctype ? `${ch.reference_doctype} #${ch.reference_name}` : ch.group_scope }} · {{ ch.member_count || 0 }}
                </template>
              </div>
            </div>
          </button>
        </div>
      </div>
    </aside>

    <!-- Right Conversation Stage -->
    <section class="flex flex-1 flex-col overflow-hidden bg-white">
      <div
        v-if="!activeChannel"
        class="flex flex-1 flex-col items-center justify-center gap-3 bg-slate-50/70 p-6 text-center"
      >
        <div class="flex h-14 w-14 items-center justify-center rounded-2xl bg-white shadow-sm ring-1 ring-gray-200">
          <Icon icon="lucide:message-square" class="h-7 w-7 text-gray-400" />
        </div>
        <div>
          <h3 class="text-sm font-semibold text-gray-800">Welcome to ETMS Comms Link</h3>
          <p class="mt-1 max-w-sm text-xs text-gray-500">
            Select a permanent customer group, team channel, or ticket room to collaborate, open tickets from conversations, and share files.
          </p>
        </div>
      </div>

      <template v-else>
        <!-- Active Chat Header -->
        <header
          class="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 bg-white px-5 py-3"
        >
          <div class="flex min-w-0 items-center gap-3">
            <div
              class="flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-xl text-xs font-semibold"
              :class="
                activeChannel.group_image && activeChannel.group_scope !== 'Record Internal'
                  ? 'bg-white ring-1 ring-gray-200'
                  : activeChannel.group_scope === 'Record Internal'
                  ? 'bg-amber-100 text-amber-700'
                  : activeChannel.group_scope === 'Direct Message'
                  ? 'bg-gray-900 text-white'
                  : 'bg-emerald-50 text-emerald-700'
              "
            >
              <img
                v-if="activeChannel.group_image && activeChannel.group_scope !== 'Record Internal'"
                :src="activeChannel.group_image"
                :alt="activeChannel.group_name"
                class="h-full w-full object-cover"
              />
              <Icon
                v-else-if="activeChannel.group_scope !== 'Direct Message'"
                :icon="
                  activeChannel.group_scope === 'Record Internal'
                    ? 'lucide:lock'
                    : activeChannel.group_scope === 'Customer Channel'
                    ? 'lucide:building-2'
                    : activeChannel.group_scope === 'Team'
                    ? 'lucide:users'
                    : activeChannel.group_scope === 'Custom'
                    ? 'lucide:hash'
                    : 'lucide:ticket'
                "
                class="h-4 w-4"
              />
              <span v-else>{{ initials(activeChannel.group_name) }}</span>
            </div>

            <div class="min-w-0">
              <div class="flex flex-wrap items-center gap-2">
                <!-- Clickable Title when channel is an HD Ticket -->
                <button
                  v-if="activeChannel.reference_doctype === 'HD Ticket' && activeChannel.reference_name"
                  type="button"
                  class="inline-flex items-center gap-1.5 truncate text-left text-sm font-semibold text-gray-900 underline-offset-2 hover:text-emerald-700 hover:underline"
                  title="Click to open Ticket directly"
                  dir="auto"
                  @click="navigateToTicket(activeChannel.reference_name)"
                >
                  <span>{{ activeChannel.group_name }}</span>
                  <Icon icon="lucide:arrow-up-right" class="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                </button>
                <h3 v-else class="truncate text-sm font-semibold text-gray-900" dir="auto">
                  {{ activeChannel.group_name }}
                </h3>

                <span
                  v-if="activeChannel.group_scope"
                  class="rounded-full px-2 py-0.5 text-[10px] font-medium"
                  :class="
                    activeChannel.group_scope === 'Record Internal'
                      ? 'bg-amber-100 text-amber-800'
                      : activeChannel.group_scope === 'Customer Channel'
                      ? 'bg-emerald-100 text-emerald-800'
                      : 'bg-gray-100 text-gray-600'
                  "
                >
                  {{ activeChannel.group_scope === "Customer Channel" ? "Permanent Customer Group" : activeChannel.group_scope }}
                </span>
                <span
                  v-if="activeChannel.is_muted"
                  class="inline-flex items-center gap-1 rounded-full bg-gray-100 px-2 py-0.5 text-[10px] font-medium text-gray-600"
                >
                  <Icon icon="lucide:lock" class="h-3 w-3" />
                  Read-Only
                </span>
              </div>
              <p class="truncate text-xs text-gray-500">
                {{ channelSubtitle(activeChannel) }}
              </p>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-2">
            <!-- Direct Jump Button when viewing an HD Ticket room -->
            <button
              v-if="activeChannel.reference_doctype === 'HD Ticket' && activeChannel.reference_name"
              type="button"
              class="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-semibold text-emerald-800 transition hover:bg-emerald-100"
              @click="navigateToTicket(activeChannel.reference_name)"
            >
              <Icon icon="lucide:ticket" class="h-3.5 w-3.5" />
              <span>Go to Ticket #{{ activeChannel.reference_name }}</span>
              <Icon icon="lucide:arrow-up-right" class="h-3.5 w-3.5" />
            </button>

            <!-- Open Ticket from Chat Button (both Agents & Customers) -->
            <button
              v-if="!activeChannel.is_muted && activeChannel.reference_doctype !== 'HD Ticket'"
              type="button"
              class="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-xs font-semibold text-white shadow-2xs transition hover:bg-emerald-700"
              @click="openTicketModal()"
            >
              <Icon icon="lucide:ticket-plus" class="h-3.5 w-3.5" />
              <span>Open Ticket</span>
            </button>

            <!-- Manage / View Members Button -->
            <button
              v-if="activeChannel.group_scope !== 'Direct Message'"
              type="button"
              class="inline-flex items-center gap-1.5 rounded-lg border border-gray-200 bg-white px-2.5 py-1.5 text-xs font-medium text-gray-700 transition hover:bg-gray-50"
              title="View or manage group members"
              @click="openMembersModal"
            >
              <Icon icon="lucide:users" class="h-3.5 w-3.5" />
              <span>Members ({{ activeChannel.member_count || 0 }})</span>
            </button>

            <a
              v-if="!isExternalUser && comms.session?.raven_url"
              :href="comms.session.raven_url"
              target="_blank"
              rel="noopener"
              class="inline-flex items-center gap-1.5 rounded-lg border border-gray-200 bg-white px-2.5 py-1.5 text-xs font-medium text-gray-700 transition hover:bg-gray-50"
              title="Open full Raven workspace"
            >
              <span>Raven</span>
              <Icon icon="lucide:external-link" class="h-3.5 w-3.5" />
            </a>

            <button
              type="button"
              class="inline-flex items-center gap-1.5 rounded-lg border border-gray-200 bg-gray-50 px-2.5 py-1.5 text-xs font-medium text-gray-700 transition hover:bg-gray-100"
              title="Refresh message history"
              @click="refreshActiveHistory"
            >
              <Icon icon="lucide:refresh-cw" class="h-3.5 w-3.5" />
            </button>
          </div>
        </header>

        <!-- Linked Customer Tickets Strip (inside Permanent Customer Group) -->
        <div
          v-if="activeChannel.group_scope === 'Customer Channel' && customerTickets.length > 0"
          class="flex items-center gap-2 overflow-x-auto border-b border-gray-100 bg-emerald-50/40 px-5 py-2"
        >
          <span class="inline-flex shrink-0 items-center gap-1 text-[11px] font-semibold text-emerald-800">
            <Icon icon="lucide:ticket" class="h-3.5 w-3.5" />
            <span>Tickets:</span>
          </span>
          <button
            v-for="t in customerTickets"
            :key="t.ticket_id"
            type="button"
            class="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-emerald-200 bg-white px-2.5 py-0.5 text-[11px] font-medium text-gray-800 shadow-2xs transition hover:border-emerald-400 hover:text-emerald-800"
            :title="`${t.subject} (${t.status}) — Click to open ticket`"
            @click="navigateToTicket(t.ticket_id)"
          >
            <span class="font-semibold text-emerald-700">#{{ t.ticket_id }}</span>
            <span class="max-w-[160px] truncate" dir="auto">{{ t.subject }}</span>
            <span class="rounded bg-gray-100 px-1.5 text-[10px] text-gray-600">{{ t.status }}</span>
          </button>
        </div>

        <div
          v-if="workspaceError || comms.error"
          class="mx-4 mt-3 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700"
        >
          <Icon icon="lucide:alert-circle" class="h-4 w-4 shrink-0" />
          <span>{{ workspaceError || comms.error }}</span>
        </div>

        <CommsMessageFeed
          :messages="activeMessages"
          :current-user-id="comms.commsState.userId"
          :allow-create-ticket="!activeChannel.is_muted"
          :allow-reply="!activeChannel.is_muted"
          :show-inline-room-switch="true"
          @open-ticket="onFeedOpenTicket"
          @open-ticket-chat="onFeedOpenTicketChat"
          @create-ticket-from-message="openTicketModal"
          @reply-to-message="(m) => (replyingTo = m)"
        />

        <footer
          v-if="activeChannel.is_muted"
          class="flex items-center justify-center gap-2 border-t border-gray-200 bg-gray-50 px-4 py-3 text-xs font-medium text-gray-600"
        >
          <Icon icon="lucide:lock" class="h-3.5 w-3.5" />
          <span>This channel is archived / read-only.</span>
        </footer>

        <footer v-else class="border-t border-gray-200 bg-white p-3.5">
          <CommsComposer
            :doctype="activeChannel.reference_doctype || 'HD Ticket'"
            :docname="activeChannel.reference_name || '__new__'"
            :channel-id="activeChannel.raven_channel"
            :sending="sending"
            :internal-warning="activeChannel.group_scope === 'Record Internal'"
            :replying-to="replyingTo"
            :placeholder="`Message ${activeChannel.group_name}, type # to link a ticket, or dictate with STT...`"
            @send-text="sendActiveText"
            @send-file="sendActiveFile"
            @cancel-reply="replyingTo = null"
          />
        </footer>
      </template>
    </section>

    <!-- 1. Create / Configure Permanent Customer Group Dialog -->
    <Dialog v-model="showCustomerGroupModal" :options="{ title: 'Permanent Customer Group' }">
      <template #body-content>
        <div class="space-y-4">
          <div class="space-y-1.5">
            <label class="text-xs font-medium text-gray-700">Select Customer (HD Customer)</label>
            <input
              v-model="customerSearchQuery"
              type="text"
              dir="auto"
              placeholder="Search customer account..."
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-xs focus:border-gray-500 focus:outline-none"
              @input="onSearchCustomers"
            />
            <div
              v-if="customerResults.length > 0 && !selectedCustomerObj"
              class="max-h-40 overflow-y-auto rounded-lg border border-gray-200 bg-gray-50 p-1"
            >
              <button
                v-for="cust in customerResults"
                :key="cust.name"
                type="button"
                class="flex w-full items-center justify-between gap-2.5 rounded-md px-2.5 py-1.5 text-left text-xs hover:bg-white"
                @click="selectCustomerForGroup(cust)"
              >
                <div class="flex min-w-0 items-center gap-2.5">
                  <div class="flex h-7 w-7 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-white ring-1 ring-gray-200">
                    <img
                      v-if="cust.image"
                      :src="cust.image"
                      :alt="cust.customer_name"
                      class="h-full w-full object-cover"
                    />
                    <Icon v-else icon="lucide:building-2" class="h-3.5 w-3.5 text-gray-400" />
                  </div>
                  <div class="min-w-0">
                    <div class="truncate font-semibold text-gray-800" dir="auto">{{ cust.customer_name }}</div>
                    <div class="text-[11px] text-gray-500">
                      {{ cust.contacts.length }} linked contact(s)
                      <span v-if="cust.existing_channel_id" class="ml-1 text-emerald-700">· Group exists</span>
                    </div>
                  </div>
                </div>
                <Icon icon="lucide:chevron-right" class="h-4 w-4 shrink-0 text-gray-400" />
              </button>
            </div>

            <div
              v-if="selectedCustomerObj"
              class="flex items-center justify-between gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50/60 px-3 py-2 text-xs"
            >
              <div class="flex min-w-0 items-center gap-2.5">
                <div class="flex h-8 w-8 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-white ring-1 ring-emerald-200">
                  <img
                    v-if="selectedCustomerObj.image"
                    :src="selectedCustomerObj.image"
                    :alt="selectedCustomerObj.customer_name"
                    class="h-full w-full object-cover"
                  />
                  <Icon v-else icon="lucide:building-2" class="h-4 w-4 text-emerald-600" />
                </div>
                <div class="min-w-0">
                  <div class="truncate font-semibold text-gray-900" dir="auto">{{ selectedCustomerObj.customer_name }}</div>
                  <div class="text-[11px] text-emerald-700">
                    {{ selectedCustomerObj.existing_channel_id ? "Existing permanent group (will update members)" : "New permanent customer group" }}
                  </div>
                </div>
              </div>
              <button
                type="button"
                class="rounded-lg px-2 py-1 text-[11px] font-medium text-gray-600 hover:bg-white"
                @click="selectedCustomerObj = null"
              >
                Change
              </button>
            </div>
          </div>

          <!-- Customer Contacts Checkboxes -->
          <div v-if="selectedCustomerObj" class="space-y-1.5">
            <label class="text-xs font-medium text-gray-700">
              Customer Portal Contacts ({{ selectedCustomerContacts.length }})
            </label>
            <div
              v-if="selectedCustomerObj.contacts.length === 0"
              class="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] text-amber-800"
            >
              No portal user contacts are linked to this customer yet. You can still create the group and add contacts later.
            </div>
            <div v-else class="max-h-32 space-y-1 overflow-y-auto rounded-lg border border-gray-200 bg-gray-50 p-2">
              <label
                v-for="ct in selectedCustomerObj.contacts"
                :key="ct.user"
                class="flex cursor-pointer items-center gap-2 rounded px-1.5 py-1 text-xs hover:bg-white"
              >
                <input
                  v-model="selectedCustomerContacts"
                  type="checkbox"
                  :value="ct.user"
                  class="rounded border-gray-300 text-emerald-600 focus:ring-emerald-500"
                />
                <span class="font-medium text-gray-800">{{ ct.full_name }}</span>
                <span class="text-[11px] text-gray-400">{{ ct.email }}</span>
              </label>
            </div>
          </div>

          <!-- Assign Support Team / Agents -->
          <div class="space-y-1.5">
            <label class="text-xs font-medium text-gray-700">Assign Support Team (Optional)</label>
            <select
              v-model="selectedCustomerTeam"
              class="w-full rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs focus:border-gray-500 focus:outline-none"
            >
              <option value="">— No whole team (only selected agents) —</option>
              <option v-for="tm in supportTeams" :key="tm.name" :value="tm.name">
                {{ tm.team_name || tm.name }}
              </option>
            </select>
          </div>

          <div class="space-y-1.5">
            <label class="text-xs font-medium text-gray-700">Additional Support Agents</label>
            <input
              v-model="custAgentSearch"
              type="text"
              placeholder="Search agents by name or email..."
              class="w-full rounded-lg border border-gray-300 px-3 py-1.5 text-xs focus:border-gray-500 focus:outline-none"
              @input="searchCustAgents"
            />
            <div v-if="selectedCustAgents.length > 0" class="flex flex-wrap gap-1.5 pt-1">
              <span
                v-for="a in selectedCustAgents"
                :key="a.user"
                class="inline-flex items-center gap-1 rounded-full bg-gray-900 px-2.5 py-1 text-[11px] font-medium text-white"
              >
                <span>{{ a.full_name }}</span>
                <button type="button" @click="removeCustAgent(a.user)">
                  <Icon icon="lucide:x" class="h-3 w-3" />
                </button>
              </span>
            </div>
            <div
              v-if="custAgentResults.length > 0"
              class="max-h-32 overflow-y-auto rounded-lg border border-gray-200 bg-gray-50 p-1"
            >
              <button
                v-for="u in custAgentResults"
                :key="u.user"
                type="button"
                class="flex w-full items-center justify-between rounded-md px-2.5 py-1.5 text-left text-xs hover:bg-white"
                @click="addCustAgent(u)"
              >
                <span class="truncate font-medium text-gray-800">{{ u.full_name }}</span>
                <span class="text-[11px] text-gray-400">{{ u.user }}</span>
              </button>
            </div>
          </div>

          <div v-if="customerGroupError" class="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {{ customerGroupError }}
          </div>

          <div class="flex justify-end gap-2 pt-1">
            <Button label="Cancel" variant="outline" theme="gray" @click="showCustomerGroupModal = false" />
            <Button
              :label="selectedCustomerObj?.existing_channel_id ? 'Open & Update Group' : 'Create Customer Group'"
              variant="solid"
              theme="gray"
              :loading="creatingCustomerGroup"
              :disabled="!selectedCustomerObj"
              @click="submitCustomerGroup"
            />
          </div>
        </div>
      </template>
    </Dialog>

    <!-- 2. Open Ticket From Conversation / Message Dialog (Agents & Customers) -->
    <Dialog v-model="showTicketModal" :options="{ title: 'Open Support Ticket from Chat' }">
      <template #body-content>
        <div class="space-y-3.5">
          <div
            v-if="ticketSourceMessage"
            class="rounded-xl border border-gray-200 bg-gray-50 p-2.5 text-xs text-gray-700"
          >
            <div class="mb-1 flex items-center justify-between text-[11px] font-semibold text-gray-500">
              <span>From message by {{ ticketSourceMessage.sender_name }}</span>
            </div>
            <p class="line-clamp-3 whitespace-pre-wrap" dir="auto">{{ ticketSourceMessage.text || ticketSourceMessage.file_name }}</p>
          </div>

          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-700">Ticket Subject *</label>
            <input
              v-model="newTicketSubject"
              type="text"
              dir="auto"
              placeholder="Brief summary of the issue..."
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-gray-500 focus:outline-none"
            />
          </div>

          <div class="space-y-1">
            <label class="text-xs font-medium text-gray-700">Details / Initial Conversation Context</label>
            <textarea
              v-model="newTicketDescription"
              rows="3"
              dir="auto"
              placeholder="Describe the request or issue..."
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-xs focus:border-gray-500 focus:outline-none"
            />
          </div>

          <!-- Optional Customer & Team pickers for internal Agents when not in a Customer Channel -->
          <template v-if="!isExternalUser">
            <div
              v-if="activeChannel?.reference_doctype !== 'HD Customer'"
              class="space-y-1"
            >
              <label class="text-xs font-medium text-gray-700">Customer (Optional)</label>
              <select
                v-model="newTicketCustomer"
                class="w-full rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs focus:border-gray-500 focus:outline-none"
              >
                <option value="">— Auto / None —</option>
                <option v-for="c in ticketCustomerOptions" :key="c.name" :value="c.name">
                  {{ c.customer_name }}
                </option>
              </select>
            </div>

            <div class="space-y-1">
              <label class="text-xs font-medium text-gray-700">Support Team (Optional)</label>
              <select
                v-model="newTicketTeam"
                class="w-full rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs focus:border-gray-500 focus:outline-none"
              >
                <option value="">— Default —</option>
                <option v-for="tm in supportTeams" :key="tm.name" :value="tm.name">
                  {{ tm.team_name || tm.name }}
                </option>
              </select>
            </div>
          </template>

          <div v-if="createTicketError" class="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {{ createTicketError }}
          </div>

          <div class="flex flex-wrap justify-end gap-2 pt-1">
            <Button label="Cancel" variant="outline" theme="gray" @click="showTicketModal = false" />
            <Button
              label="Create & Post Card"
              variant="outline"
              theme="gray"
              :loading="creatingTicket && !openTicketAfterCreate"
              :disabled="!newTicketSubject.trim() || creatingTicket"
              @click="submitCreateTicket(false)"
            />
            <Button
              label="Create & Go to Ticket ↗"
              variant="solid"
              theme="gray"
              :loading="creatingTicket && openTicketAfterCreate"
              :disabled="!newTicketSubject.trim() || creatingTicket"
              @click="submitCreateTicket(true)"
            />
          </div>
        </div>
      </template>
    </Dialog>

    <!-- 3. View & Manage Channel Members Dialog -->
    <Dialog v-model="showMembersModal" :options="{ title: `Group Members — ${activeChannel?.group_name || ''}` }">
      <template #body-content>
        <div class="space-y-4">
          <div class="max-h-56 space-y-1.5 overflow-y-auto rounded-xl border border-gray-200 bg-gray-50 p-2">
            <div v-if="loadingMembers" class="py-4 text-center text-xs text-gray-500">
              Loading members...
            </div>
            <div
              v-for="m in channelMembers"
              :key="m.user"
              class="flex items-center justify-between gap-2 rounded-lg bg-white px-3 py-2 shadow-2xs"
            >
              <div class="flex min-w-0 items-center gap-2.5">
                <span
                  class="flex h-7 w-7 shrink-0 items-center justify-center overflow-hidden rounded-full text-[11px] font-semibold"
                  :class="
                    m.user_image
                      ? 'bg-white ring-1 ring-gray-200'
                      : m.is_external
                      ? 'bg-emerald-100 text-emerald-800'
                      : 'bg-gray-900 text-white'
                  "
                >
                  <img
                    v-if="m.user_image"
                    :src="m.user_image"
                    :alt="m.full_name"
                    class="h-full w-full object-cover"
                  />
                  <span v-else>{{ initials(m.full_name) }}</span>
                </span>
                <div class="min-w-0">
                  <div class="truncate text-xs font-semibold text-gray-900" dir="auto">{{ m.full_name }}</div>
                  <div
                    v-if="m.user !== '__support_team__'"
                    class="truncate text-[11px] text-gray-400"
                  >
                    {{ m.user }}
                  </div>
                </div>
              </div>

              <div class="flex shrink-0 items-center gap-2">
                <span
                  class="rounded-full px-2 py-0.5 text-[10px] font-medium"
                  :class="m.is_external ? 'bg-emerald-50 text-emerald-700' : 'bg-gray-100 text-gray-700'"
                >
                  {{ m.role_label }}
                </span>
                <button
                  v-if="!isExternalUser"
                  type="button"
                  class="rounded-md p-1 text-gray-400 transition hover:bg-rose-50 hover:text-rose-600"
                  title="Remove from group"
                  :disabled="updatingMembers"
                  @click="removeMemberFromActiveChannel(m.user)"
                >
                  <Icon icon="lucide:user-minus" class="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </div>

          <!-- Add Members Section (Agents Only) -->
          <div v-if="!isExternalUser" class="space-y-2 border-t border-gray-200 pt-3">
            <div class="flex items-center justify-between">
              <label class="text-xs font-semibold text-gray-700">Add Member</label>
              <div
                v-if="canActiveChannelIncludeCustomers"
                class="inline-flex rounded-lg border border-gray-200 bg-gray-100 p-0.5 text-[11px]"
              >
                <button
                  type="button"
                  class="rounded-md px-2 py-0.5 font-medium"
                  :class="memberAddTab === 'agents' ? 'bg-white text-gray-900 shadow-2xs' : 'text-gray-600'"
                  @click="switchMemberAddTab('agents')"
                >
                  Support Agents
                </button>
                <button
                  type="button"
                  class="rounded-md px-2 py-0.5 font-medium"
                  :class="memberAddTab === 'contacts' ? 'bg-white text-gray-900 shadow-2xs' : 'text-gray-600'"
                  @click="switchMemberAddTab('contacts')"
                >
                  Customer Contacts
                </button>
              </div>
            </div>

            <input
              v-model="manageMemberQuery"
              type="text"
              :placeholder="memberAddTab === 'contacts' ? 'Search customer contacts...' : 'Search support agents...'"
              class="w-full rounded-lg border border-gray-300 px-3 py-1.5 text-xs focus:border-gray-500 focus:outline-none"
              @input="searchMembersToAdd"
            />

            <div
              v-if="manageMemberCandidates.length > 0"
              class="max-h-36 overflow-y-auto rounded-lg border border-gray-200 bg-gray-50 p-1"
            >
              <button
                v-for="cand in manageMemberCandidates"
                :key="cand.user"
                type="button"
                class="flex w-full items-center justify-between rounded-md px-2.5 py-1.5 text-left text-xs hover:bg-white"
                :disabled="updatingMembers"
                @click="addMemberToActiveChannel(cand.user)"
              >
                <div>
                  <span class="font-medium text-gray-800">{{ cand.full_name }}</span>
                  <span class="ml-1.5 text-[11px] text-gray-400">{{ cand.user }}</span>
                </div>
                <span class="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700">
                  <Icon icon="lucide:plus" class="h-3 w-3" />
                  Add
                </span>
              </button>
            </div>
          </div>

          <div v-if="membersModalError" class="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {{ membersModalError }}
          </div>
        </div>
      </template>
    </Dialog>

    <!-- 4. Create Internal Custom Group Dialog -->
    <Dialog v-model="showCreateGroup" :options="{ title: 'Create Internal Team Group' }">
      <template #body-content>
        <div class="space-y-4">
          <div class="space-y-1.5">
            <label class="text-xs font-medium text-gray-700">Group Name</label>
            <input
              v-model="newGroupName"
              type="text"
              dir="auto"
              placeholder="e.g. Infrastructure Escalation"
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-gray-500 focus:outline-none"
            />
          </div>

          <div class="space-y-1.5">
            <label class="text-xs font-medium text-gray-700">Add Internal Members</label>
            <input
              v-model="memberSearchQuery"
              type="text"
              placeholder="Search colleagues by name or email..."
              class="w-full rounded-lg border border-gray-300 px-3 py-1.5 text-xs focus:border-gray-500 focus:outline-none"
              @input="searchGroupCandidates"
            />

            <div v-if="selectedGroupMembers.length > 0" class="flex flex-wrap gap-1.5 pt-1">
              <span
                v-for="m in selectedGroupMembers"
                :key="m.user"
                class="inline-flex items-center gap-1 rounded-full bg-gray-900 px-2.5 py-1 text-[11px] font-medium text-white"
              >
                <span>{{ m.full_name }}</span>
                <button
                  type="button"
                  class="rounded-full hover:text-gray-300"
                  @click="removeCandidateMember(m.user)"
                >
                  <Icon icon="lucide:x" class="h-3 w-3" />
                </button>
              </span>
            </div>

            <div
              v-if="groupCandidateResults.length > 0"
              class="max-h-40 overflow-y-auto rounded-lg border border-gray-200 bg-gray-50 p-1"
            >
              <button
                v-for="u in groupCandidateResults"
                :key="u.user"
                type="button"
                class="flex w-full items-center justify-between rounded-md px-2.5 py-1.5 text-left text-xs hover:bg-white"
                @click="addCandidateMember(u)"
              >
                <span class="truncate font-medium text-gray-800">{{ u.full_name }}</span>
                <span class="text-[11px] text-gray-400">{{ u.user }}</span>
              </button>
            </div>
          </div>

          <div
            v-if="createGroupError"
            class="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700"
          >
            {{ createGroupError }}
          </div>

          <div class="flex justify-end gap-2 pt-1">
            <Button
              label="Cancel"
              variant="outline"
              theme="gray"
              @click="showCreateGroup = false"
            />
            <Button
              label="Create Group"
              variant="solid"
              theme="gray"
              :loading="creatingGroup"
              :disabled="!newGroupName.trim()"
              @click="submitCreateGroup"
            />
          </div>
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { Button, Dialog } from "frappe-ui";
import { Icon } from "@iconify/vue";
import { formatCommsError, type CommsMessage } from "@/composables/useRavenComms";
import {
  useCommsStore,
  type CommsChannel,
  type CommsMemberInfo,
  type CustomerSearchItem,
  type CustomerTicketSummary,
} from "@/stores/comms";
import { isCustomerPortal } from "@/utils";
import CommsComposer from "@/components/comms/CommsComposer.vue";
import CommsMessageFeed from "@/components/comms/CommsMessageFeed.vue";

interface UserCandidate {
  user: string;
  full_name: string;
  user_image?: string;
  is_external?: boolean;
}

const props = defineProps<{
  initialGroupId?: string;
}>();

const router = useRouter();
const comms = useCommsStore();
const selectedApp = ref("all");
const searchQuery = ref("");
const dmUsers = ref<UserCandidate[]>([]);
const activeChannel = ref<CommsChannel | null>(null);
const replyingTo = ref<CommsMessage | null>(null);
const sending = ref(false);
const workspaceError = ref<string | null>(null);
const customerTickets = ref<CustomerTicketSummary[]>([]);
const supportTeams = ref<Array<{ name: string; team_name: string }>>([]);

const isExternalUser = computed(
  () => Boolean(isCustomerPortal.value || comms.session?.is_external)
);

// 1. Permanent Customer Group modal state
const showCustomerGroupModal = ref(false);
const customerSearchQuery = ref("");
const customerResults = ref<CustomerSearchItem[]>([]);
const selectedCustomerObj = ref<CustomerSearchItem | null>(null);
const selectedCustomerContacts = ref<string[]>([]);
const selectedCustomerTeam = ref("");
const custAgentSearch = ref("");
const custAgentResults = ref<UserCandidate[]>([]);
const selectedCustAgents = ref<UserCandidate[]>([]);
const creatingCustomerGroup = ref(false);
const customerGroupError = ref<string | null>(null);

// 2. Open Ticket modal state
const showTicketModal = ref(false);
const ticketSourceMessage = ref<CommsMessage | null>(null);
const newTicketSubject = ref("");
const newTicketDescription = ref("");
const newTicketCustomer = ref("");
const newTicketTeam = ref("");
const ticketCustomerOptions = ref<CustomerSearchItem[]>([]);
const creatingTicket = ref(false);
const openTicketAfterCreate = ref(false);
const createTicketError = ref<string | null>(null);

// 3. Manage Channel Members modal state
const showMembersModal = ref(false);
const loadingMembers = ref(false);
const updatingMembers = ref(false);
const channelMembers = ref<CommsMemberInfo[]>([]);
const memberAddTab = ref<"agents" | "contacts">("agents");
const manageMemberQuery = ref("");
const rawMemberCandidates = ref<UserCandidate[]>([]);
const membersModalError = ref<string | null>(null);

// 4. Create Custom Internal Group modal state
const showCreateGroup = ref(false);
const newGroupName = ref("");
const memberSearchQuery = ref("");
const groupCandidateResults = ref<UserCandidate[]>([]);
const selectedGroupMembers = ref<UserCandidate[]>([]);
const creatingGroup = ref(false);
const createGroupError = ref<string | null>(null);

const canActiveChannelIncludeCustomers = computed(() =>
  Boolean(
    activeChannel.value &&
      ["Customer Channel", "Record External"].includes(
        activeChannel.value.group_scope
      )
  )
);

const manageMemberCandidates = computed(() => {
  const existingSet = new Set(channelMembers.value.map((m) => m.user));
  return rawMemberCandidates.value.filter((c) => !existingSet.has(c.user));
});

const appFilters = computed(() => {
  const apps = new Set<string>(["all"]);
  for (const ch of comms.channels) {
    if (ch.source_app) apps.add(ch.source_app);
  }
  return Array.from(apps);
});

function appLabel(app: string) {
  if (app === "all") return "All Apps";
  if (app === "support_link") return "Support Link";
  if (app === "etms_project_tracker") return "Project Tracker";
  if (app === "core") return "General";
  return app;
}

function countForApp(app: string) {
  if (app === "all") return comms.channels.length;
  return comms.channels.filter((c) => c.source_app === app).length;
}

const filteredChannels = computed(() => {
  const q = searchQuery.value.trim().toLowerCase();
  return comms.channels.filter((c) => {
    if (selectedApp.value !== "all" && c.source_app !== selectedApp.value) {
      return false;
    }
    if (!q) return true;
    return (
      c.group_name.toLowerCase().includes(q) ||
      String(c.reference_name || "").toLowerCase().includes(q) ||
      String(c.reference_doctype || "").toLowerCase().includes(q)
    );
  });
});

const groupedSections = computed(() => {
  const customers = filteredChannels.value.filter(
    (c) => c.group_scope === "Customer Channel"
  );
  const teams = filteredChannels.value.filter((c) => c.group_scope === "Team");
  const custom = filteredChannels.value.filter((c) => c.group_scope === "Custom");
  const dms = filteredChannels.value.filter(
    (c) => c.group_scope === "Direct Message"
  );
  const records = filteredChannels.value.filter((c) =>
    ["Record External", "Record Internal"].includes(c.group_scope)
  );

  const sections = [];
  if (customers.length) {
    sections.push({
      key: "customers",
      label: "Customer Groups",
      icon: "lucide:building-2",
      items: customers,
    });
  }
  if (teams.length) {
    sections.push({ key: "teams", label: "Teams", icon: "lucide:users", items: teams });
  }
  if (custom.length) {
    sections.push({ key: "custom", label: "Custom Groups", icon: "lucide:hash", items: custom });
  }
  if (dms.length) {
    sections.push({ key: "dms", label: "Direct Messages", icon: "lucide:user", items: dms });
  }
  if (records.length) {
    sections.push({
      key: "records",
      label: "Tickets & Records",
      icon: "lucide:ticket",
      items: records,
    });
  }
  return sections;
});

const activeMessages = computed(() => {
  const cid = activeChannel.value?.raven_channel;
  if (!cid) return [];
  return comms.commsState.messagesByChannel[cid] || [];
});

function channelSubtitle(ch: CommsChannel) {
  if (ch.group_scope === "Direct Message") {
    return `Direct Message · ${ch.reference_name || ""}`;
  }
  const ref = ch.reference_doctype
    ? `${ch.reference_doctype} #${ch.reference_name}`
    : "Custom Group";
  return `${appLabel(ch.source_app)} · ${ref} · ${ch.member_count || 0} member(s)`;
}

function initials(name: string) {
  const parts = (name || "").trim().split(/[\s@._-]+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return (name || "U").slice(0, 2).toUpperCase();
}

function navigateToTicket(ticketId: string | number, openChat = false) {
  const id = String(ticketId || "").trim();
  if (!id) return;
  if (isExternalUser.value) {
    router.push({
      name: "TicketCustomer",
      params: { ticketId: id },
      query: openChat ? { chat: "1" } : {},
    });
  } else {
    router.push({
      name: "TicketAgent",
      params: { ticketId: id },
      query: openChat ? { tab: "live_chat" } : {},
    });
  }
}

function onFeedOpenTicket(payload: { ticketId: string; openChat?: boolean }) {
  navigateToTicket(payload.ticketId, Boolean(payload.openChat));
}

async function onFeedOpenTicketChat(payload: {
  ticketId: string;
  ticketChannelId: string;
}) {
  await comms.fetchChannels();
  const match = comms.channels.find(
    (c) => c.raven_channel === payload.ticketChannelId
  );
  if (match) {
    await openGroupChannel(match);
  } else {
    navigateToTicket(payload.ticketId);
  }
}

async function onSearchInput() {
  if (isExternalUser.value || !searchQuery.value.trim()) {
    dmUsers.value = [];
    return;
  }
  dmUsers.value = await comms.searchInternalUsers(searchQuery.value);
}

async function openGroupChannel(ch: CommsChannel) {
  activeChannel.value = ch;
  replyingTo.value = null;
  workspaceError.value = null;
  customerTickets.value = [];
  try {
    await comms.loadMessages(ch.raven_channel);
    if (
      ch.group_scope === "Customer Channel" &&
      ch.reference_doctype === "HD Customer" &&
      ch.reference_name
    ) {
      customerTickets.value = await comms.getCustomerTickets(ch.reference_name);
    }
  } catch (err: unknown) {
    workspaceError.value = formatCommsError(err);
  }
}

// --- 1. Permanent Customer Group Dialog ---
async function ensureSupportTeamsLoaded() {
  if (!isExternalUser.value && supportTeams.value.length === 0) {
    supportTeams.value = await comms.getSupportTeams();
  }
}

async function openCustomerGroupModal() {
  customerSearchQuery.value = "";
  selectedCustomerObj.value = null;
  selectedCustomerContacts.value = [];
  selectedCustomerTeam.value = "";
  custAgentSearch.value = "";
  selectedCustAgents.value = [];
  customerGroupError.value = null;
  showCustomerGroupModal.value = true;
  const [customers, agents] = await Promise.all([
    comms.searchCustomers(""),
    comms.searchInternalUsers(""),
    ensureSupportTeamsLoaded(),
  ]);
  customerResults.value = customers;
  custAgentResults.value = agents;
}

async function onSearchCustomers() {
  selectedCustomerObj.value = null;
  customerResults.value = await comms.searchCustomers(customerSearchQuery.value);
}

function selectCustomerForGroup(cust: CustomerSearchItem) {
  selectedCustomerObj.value = cust;
  selectedCustomerContacts.value = cust.contacts.map((c) => c.user);
}

async function searchCustAgents() {
  custAgentResults.value = await comms.searchInternalUsers(custAgentSearch.value);
}

function addCustAgent(u: UserCandidate) {
  if (!selectedCustAgents.value.some((a) => a.user === u.user)) {
    selectedCustAgents.value.push(u);
  }
}

function removeCustAgent(userId: string) {
  selectedCustAgents.value = selectedCustAgents.value.filter(
    (a) => a.user !== userId
  );
}

async function submitCustomerGroup() {
  if (!selectedCustomerObj.value || creatingCustomerGroup.value) return;
  creatingCustomerGroup.value = true;
  customerGroupError.value = null;
  try {
    const grp = await comms.createCustomerGroup({
      customer: selectedCustomerObj.value.name,
      agent_users: selectedCustAgents.value.map((a) => a.user),
      team_name: selectedCustomerTeam.value || undefined,
      contact_users: selectedCustomerContacts.value,
    });
    showCustomerGroupModal.value = false;
    await openGroupChannel(grp);
  } catch (err: unknown) {
    customerGroupError.value = formatCommsError(err);
  } finally {
    creatingCustomerGroup.value = false;
  }
}

// --- 2. Open Ticket From Chat Dialog ---
async function openTicketModal(msg?: CommsMessage) {
  if (!activeChannel.value) return;
  ticketSourceMessage.value = msg || null;
  const rawText = (msg?.text || "").trim();
  const firstLine = rawText.split("\n")[0]?.trim() || "";
  newTicketSubject.value = firstLine ? firstLine.slice(0, 100) : "";
  newTicketDescription.value = rawText;
  newTicketCustomer.value =
    activeChannel.value.reference_doctype === "HD Customer"
      ? activeChannel.value.reference_name
      : "";
  newTicketTeam.value = "";
  createTicketError.value = null;
  showTicketModal.value = true;

  if (!isExternalUser.value) {
    await ensureSupportTeamsLoaded();
    if (activeChannel.value.reference_doctype !== "HD Customer") {
      ticketCustomerOptions.value = await comms.searchCustomers("");
    }
  }
}

async function submitCreateTicket(navigateImmediately: boolean) {
  if (!activeChannel.value?.raven_channel || !newTicketSubject.value.trim()) return;
  creatingTicket.value = true;
  openTicketAfterCreate.value = navigateImmediately;
  createTicketError.value = null;
  try {
    const res = await comms.createTicketFromChat({
      channel_id: activeChannel.value.raven_channel,
      subject: newTicketSubject.value.trim(),
      description: newTicketDescription.value.trim(),
      source_message_id: ticketSourceMessage.value?.name || null,
      customer: newTicketCustomer.value || null,
      agent_group: newTicketTeam.value || null,
    });
    showTicketModal.value = false;
    if (
      activeChannel.value.group_scope === "Customer Channel" &&
      activeChannel.value.reference_name
    ) {
      customerTickets.value = await comms.getCustomerTickets(
        activeChannel.value.reference_name
      );
    }
    if (navigateImmediately && res?.ticket_id) {
      navigateToTicket(res.ticket_id, true);
    }
  } catch (err: unknown) {
    createTicketError.value = formatCommsError(err);
  } finally {
    creatingTicket.value = false;
  }
}

// --- 3. Manage Channel Members Dialog ---
async function openMembersModal() {
  if (!activeChannel.value?.raven_channel) return;
  showMembersModal.value = true;
  loadingMembers.value = true;
  membersModalError.value = null;
  memberAddTab.value = "agents";
  manageMemberQuery.value = "";
  try {
    channelMembers.value = await comms.getChannelMembers(
      activeChannel.value.raven_channel
    );
    if (!isExternalUser.value) {
      await searchMembersToAdd();
    }
  } catch (err: unknown) {
    membersModalError.value = formatCommsError(err);
  } finally {
    loadingMembers.value = false;
  }
}

async function switchMemberAddTab(tab: "agents" | "contacts") {
  memberAddTab.value = tab;
  manageMemberQuery.value = "";
  await searchMembersToAdd();
}

async function searchMembersToAdd() {
  if (isExternalUser.value || !activeChannel.value) return;
  if (memberAddTab.value === "contacts") {
    const custFilter =
      activeChannel.value.reference_doctype === "HD Customer"
        ? activeChannel.value.reference_name
        : undefined;
    rawMemberCandidates.value = await comms.searchPortalContacts(
      custFilter,
      manageMemberQuery.value
    );
  } else {
    rawMemberCandidates.value = await comms.searchInternalUsers(
      manageMemberQuery.value
    );
  }
}

async function addMemberToActiveChannel(userId: string) {
  if (!activeChannel.value?.raven_channel || updatingMembers.value) return;
  updatingMembers.value = true;
  membersModalError.value = null;
  try {
    const res = await comms.manageChannelMembers({
      channel_id: activeChannel.value.raven_channel,
      add_users: [userId],
    });
    channelMembers.value = res.members;
    activeChannel.value = res.mapping;
  } catch (err: unknown) {
    membersModalError.value = formatCommsError(err);
  } finally {
    updatingMembers.value = false;
  }
}

async function removeMemberFromActiveChannel(userId: string) {
  if (!activeChannel.value?.raven_channel || updatingMembers.value) return;
  updatingMembers.value = true;
  membersModalError.value = null;
  try {
    const res = await comms.manageChannelMembers({
      channel_id: activeChannel.value.raven_channel,
      remove_users: [userId],
    });
    channelMembers.value = res.members;
    activeChannel.value = res.mapping;
  } catch (err: unknown) {
    membersModalError.value = formatCommsError(err);
  } finally {
    updatingMembers.value = false;
  }
}

// --- 4. Internal Custom Group Dialog ---
async function openCreateGroupModal() {
  newGroupName.value = "";
  memberSearchQuery.value = "";
  selectedGroupMembers.value = [];
  createGroupError.value = null;
  showCreateGroup.value = true;
  groupCandidateResults.value = await comms.searchInternalUsers("");
}

async function searchGroupCandidates() {
  groupCandidateResults.value = await comms.searchInternalUsers(
    memberSearchQuery.value
  );
}

function addCandidateMember(u: UserCandidate) {
  if (!selectedGroupMembers.value.some((m) => m.user === u.user)) {
    selectedGroupMembers.value.push(u);
  }
}

function removeCandidateMember(userId: string) {
  selectedGroupMembers.value = selectedGroupMembers.value.filter(
    (m) => m.user !== userId
  );
}

async function submitCreateGroup() {
  if (!newGroupName.value.trim() || creatingGroup.value) return;
  creatingGroup.value = true;
  createGroupError.value = null;
  try {
    const grp = await comms.createCustomGroup({
      group_name: newGroupName.value.trim(),
      member_users: selectedGroupMembers.value.map((m) => m.user),
    });
    showCreateGroup.value = false;
    await openGroupChannel(grp);
  } catch (err: unknown) {
    createGroupError.value = formatCommsError(err);
  } finally {
    creatingGroup.value = false;
  }
}

async function openDirectChat(u: UserCandidate) {
  searchQuery.value = "";
  dmUsers.value = [];
  workspaceError.value = null;
  try {
    const dm = await comms.getOrCreateDM(u.user);
    await openGroupChannel(dm);
  } catch (err: unknown) {
    workspaceError.value = formatCommsError(err);
  }
}

async function refreshActiveHistory() {
  if (!activeChannel.value?.raven_channel) return;
  workspaceError.value = null;
  try {
    await comms.loadMessages(activeChannel.value.raven_channel);
    if (
      activeChannel.value.group_scope === "Customer Channel" &&
      activeChannel.value.reference_name
    ) {
      customerTickets.value = await comms.getCustomerTickets(
        activeChannel.value.reference_name
      );
    }
  } catch (err: unknown) {
    workspaceError.value = formatCommsError(err);
  }
}

async function sendActiveText(text: string) {
  if (!activeChannel.value?.raven_channel || sending.value) return;
  sending.value = true;
  workspaceError.value = null;
  const replyId = replyingTo.value?.name || null;
  try {
    await comms.sendTextMessage(activeChannel.value.raven_channel, text, replyId);
    replyingTo.value = null;
  } catch (err: unknown) {
    workspaceError.value = formatCommsError(err);
  } finally {
    sending.value = false;
  }
}

async function sendActiveFile(file: File) {
  if (!activeChannel.value?.raven_channel) return;
  sending.value = true;
  workspaceError.value = null;
  const replyId = replyingTo.value?.name || null;
  try {
    await comms.uploadAndSendFile({
      channelId: activeChannel.value.raven_channel,
      file,
      doctype: activeChannel.value.reference_doctype,
      docname: activeChannel.value.reference_name,
      replyTo: replyId,
    });
    replyingTo.value = null;
  } catch (err: unknown) {
    workspaceError.value = formatCommsError(err);
  } finally {
    sending.value = false;
  }
}

async function initWorkspace() {
  await comms.ensureConnected();
  if (props.initialGroupId) {
    const match = comms.channels.find(
      (c) => c.raven_channel === props.initialGroupId
    );
    if (match) {
      await openGroupChannel(match);
    }
  } else if (!activeChannel.value && comms.channels.length > 0) {
    await openGroupChannel(comms.channels[0]);
  }
}

watch(
  () => props.initialGroupId,
  (gid) => {
    if (!gid) return;
    const match = comms.channels.find((c) => c.raven_channel === gid);
    if (match) void openGroupChannel(match);
  }
);

onMounted(() => {
  void initWorkspace();
});
</script>

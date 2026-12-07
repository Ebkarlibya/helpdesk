<template>
  <section class="border-b px-5 py-4">
    <div class="mb-3 flex items-center justify-between">
      <div class="flex items-center gap-2 font-medium text-ink-gray-9">
        <LucideSparkles class="h-4 w-4 text-purple-600" />
        <span>AI Insights</span>
      </div>
      <div class="flex items-center gap-1">
        <Tooltip
          v-if="hasCopyableInsights"
          :text="copied ? 'Copied' : 'Copy insights'"
        >
          <Button
            variant="ghost"
            size="sm"
            :icon="copied ? 'check' : 'copy'"
            @click="copyInsights"
          />
        </Tooltip>
        <Tooltip text="Refresh insights">
          <Button
            variant="ghost"
            size="sm"
            icon="refresh-cw"
            :loading="analysis.loading"
            @click="analysis.submit()"
          />
        </Tooltip>
      </div>
    </div>

    <div
      v-if="insights.loading && !insights.data"
      class="py-3 text-sm text-ink-gray-5"
    >
      Loading insights...
    </div>
    <div v-else class="space-y-4">
      <div>
        <div class="mb-1.5 text-xs font-medium uppercase text-ink-gray-5">
          Customer sentiment
        </div>
        <Badge
          v-if="insights.data?.sentiment"
          :theme="sentimentTheme"
          variant="subtle"
        >
          {{ insights.data.sentiment }}
        </Badge>
        <span v-else class="text-sm text-ink-gray-5">Not analyzed yet</span>
      </div>

      <div>
        <div class="mb-1.5 flex items-center justify-between">
          <span class="text-xs font-medium uppercase text-ink-gray-5">
            Ticket summary
          </span>
          <Tooltip
            v-if="insights.data?.summary"
            :text="summaryCopied ? 'Copied' : 'Copy summary'"
          >
            <Button
              variant="ghost"
              size="sm"
              :icon="summaryCopied ? 'check' : 'copy'"
              @click="copySummary"
            />
          </Tooltip>
        </div>
        <p
          v-if="insights.data?.summary"
          class="whitespace-pre-wrap text-sm leading-6 text-ink-gray-8"
        >
          {{ insights.data.summary }}
        </p>
        <div v-else class="space-y-2">
          <p class="text-sm text-ink-gray-5">
            Generate a summary, sentiment and triage suggestions.
          </p>
          <Button
            size="sm"
            label="Analyze ticket"
            :loading="analysis.loading"
            @click="analysis.submit()"
          />
        </div>
        <div
          v-if="insights.data?.last_analyzed_on"
          class="mt-1 text-xs text-ink-gray-4"
        >
          Updated {{ formattedDate }}
        </div>
      </div>

      <div v-if="insights.data?.articles?.length">
        <div class="mb-1.5 text-xs font-medium uppercase text-ink-gray-5">
          Recommended articles
        </div>
        <div class="space-y-2">
          <div
            v-for="article in insights.data.articles"
            :key="article.name"
            class="rounded border border-outline-gray-2 p-2.5"
          >
            <RouterLink
              :to="{ name: 'Article', params: { articleId: article.name } }"
              target="_blank"
              class="flex items-start gap-2 text-sm font-medium text-ink-gray-8 hover:text-ink-gray-9"
            >
              <FeatherIcon
                name="book-open"
                class="mt-0.5 h-3.5 w-3.5 shrink-0"
              />
              <span>{{ article.title }}</span>
            </RouterLink>
            <p
              v-if="article.excerpt"
              class="mt-1 line-clamp-2 text-xs leading-5 text-ink-gray-5"
            >
              {{ article.excerpt }}
            </p>
            <Button
              size="sm"
              variant="ghost"
              class="mt-1"
              label="Insert link in reply"
              @click="emit('insert-article', article)"
            />
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { createResource, Tooltip } from "frappe-ui";
import LucideSparkles from "~icons/lucide/sparkles";
import { copyToClipboard, createToast } from "@/utils";
import { socket } from "@/socket";

const props = defineProps<{ ticketId: string }>();
const emit = defineEmits(["insert-article", "analyzed"]);

const insights = createResource({
  url: "helpdesk.api.ai.get_ticket_insights",
  auto: true,
  makeParams: () => ({ ticket_id: props.ticketId }),
  onError: showError,
});

const analysis = createResource({
  url: "helpdesk.api.ai.analyze_ticket",
  makeParams: () => ({ ticket_id: props.ticketId }),
  onSuccess: (data) => {
    insights.data = { ...(insights.data || {}), ...data };
    emit("analyzed");
    createToast({
      title: "Ticket analysis updated",
      icon: "check",
      iconClasses: "text-green-600",
    });
  },
  onError: showError,
});

const sentimentTheme = computed(() => {
  const sentiment = insights.data?.sentiment;
  if (sentiment === "Positive") return "green";
  if (sentiment === "Negative") return "orange";
  if (sentiment === "Frustrated") return "red";
  return "gray";
});

const formattedDate = computed(() => {
  if (!insights.data?.last_analyzed_on) return "";
  return new Date(insights.data.last_analyzed_on).toLocaleString();
});

const copied = ref(false);
const summaryCopied = ref(false);
let copyTimeout: ReturnType<typeof setTimeout> | null = null;
let summaryCopyTimeout: ReturnType<typeof setTimeout> | null = null;

const hasCopyableInsights = computed(() => {
  const data = insights.data;
  return Boolean(data?.sentiment || data?.summary || data?.articles?.length);
});

function formatInsightsText() {
  const data = insights.data;
  if (!data) return "";
  const parts: string[] = [];
  if (data.sentiment) {
    parts.push(`Customer sentiment: ${data.sentiment}`);
  }
  if (data.summary) {
    parts.push(`Ticket summary:\n${data.summary}`);
  }
  if (data.articles?.length) {
    const titles = data.articles.map((article) => `- ${article.title}`).join("\n");
    parts.push(`Recommended articles:\n${titles}`);
  }
  return parts.join("\n\n");
}

async function copyInsights() {
  const text = formatInsightsText();
  if (!text) return;
  await copyToClipboard(text);
  copied.value = true;
  if (copyTimeout) clearTimeout(copyTimeout);
  copyTimeout = setTimeout(() => {
    copied.value = false;
  }, 2000);
}

async function copySummary() {
  if (!insights.data?.summary) return;
  await copyToClipboard(insights.data.summary);
  summaryCopied.value = true;
  if (summaryCopyTimeout) clearTimeout(summaryCopyTimeout);
  summaryCopyTimeout = setTimeout(() => {
    summaryCopied.value = false;
  }, 2000);
}

function showError(error) {
  createToast({
    title: "AI insights unavailable",
    text:
      error.message || "Please check the AI provider settings and try again.",
    icon: "alert-triangle",
    iconClasses: "text-red-600",
  });
}

function handleAIUpdate(ticketId) {
  if (String(ticketId) === String(props.ticketId)) insights.reload();
}

watch(
  () => props.ticketId,
  () => insights.reload(),
);

onMounted(() => socket.on("helpdesk:ticket-ai-update", handleAIUpdate));
onUnmounted(() => {
  socket.off("helpdesk:ticket-ai-update", handleAIUpdate);
  if (copyTimeout) clearTimeout(copyTimeout);
  if (summaryCopyTimeout) clearTimeout(summaryCopyTimeout);
});
</script>

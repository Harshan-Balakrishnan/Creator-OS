"use client";

import Link from "next/link";
import { Activity, ArrowRight, Bookmark, CheckCircle2, CircleUserRound, Copy, LayoutDashboard, LogOut, Plus, ShieldCheck, Sparkles, Globe2, Play, Pause, RefreshCw, ExternalLink, CalendarDays } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { VoiceComposer } from "@/components/voice-composer";
import { apiRequest } from "@/lib/api";

type Language =
  | "en" | "si" | "ta" | "es" | "fr" | "de" | "pt" | "ar" | "hi" | "zh" | "ja"
  | "ko" | "ru" | "id" | "tr" | "sw" | "bn" | "ur" | "it" | "nl" | "vi" | "th";
type SpeechLanguage = "en" | "si" | "ta";
type ResearchLanguage = Language;
const LANGUAGE_OPTIONS: { code: Language; label: string }[] = [
  { code: "en", label: "English" }, { code: "si", label: "සිංහල" }, { code: "ta", label: "தமிழ்" },
  { code: "es", label: "Español" }, { code: "fr", label: "Français" }, { code: "de", label: "Deutsch" },
  { code: "pt", label: "Português" }, { code: "ar", label: "العربية" }, { code: "hi", label: "हिन्दी" },
  { code: "zh", label: "中文" }, { code: "ja", label: "日本語" }, { code: "ko", label: "한국어" },
  { code: "ru", label: "Русский" }, { code: "id", label: "Bahasa Indonesia" }, { code: "tr", label: "Türkçe" },
  { code: "sw", label: "Kiswahili" }, { code: "bn", label: "বাংলা" }, { code: "ur", label: "اردو" },
  { code: "it", label: "Italiano" }, { code: "nl", label: "Nederlands" }, { code: "vi", label: "Tiếng Việt" },
  { code: "th", label: "ไทย" },
];
const RESEARCH_LANGUAGE_CODES: ResearchLanguage[] = LANGUAGE_OPTIONS.map((item) => item.code);
type Workspace = {
  id: string;
  name: string;
  workspace_type: string;
  default_language: Language;
  timezone: string;
};
type User = { id: string; email: string; display_name: string | null };
type Brief = {
  id: string;
  topic: string;
  content_format: string;
  target_platform: string;
  language: Language;
  status: string;
  created_at: string;
};
type CarouselSlide = { slide_number: number; headline: string; body: string; visual_direction: string };
type ContentItem = {
  id: string;
  title: string;
  content_type: string;
  status: string;
  version_id: string;
  version_number: number;
  language: Language;
  target_platform: string;
  hook: string;
  caption: string;
  body: string;
  call_to_action: string;
  hashtags: string[];
  script: string;
  metadata: {
    carousel_slides?: CarouselSlide[];
    alternative_hooks?: string[];
    fact_check_notes?: string[];
    creative_direction?: string;
    generation?: { model?: string; generated_at?: string };
  };
  created_at: string;
};
type IntelligenceSettings = { workspace_id: string; enabled: boolean; topics: string[]; regions: string[]; languages: ResearchLanguage[]; cadence_minutes: number; autonomy_mode: "manual" | "research"; max_items_per_day: number; next_check_at: string | null; last_checked_at: string | null; last_status: string; };
type MarketCoverage = {
  markets: { market: string; publisher_records: number; indicator_records: number; status: string }[];
  languages: { language: string; records: number }[];
  note: string;
};
type IntelligenceCoverage = {
  total_records: number;
  unknown_geography_records: number;
  unknown_language_records: number;
  provider_coverage: {
    provider_key: string;
    provider_name: string;
    source_family: string;
    records: number;
    countries_observed: number;
    languages_observed: number;
    unknown_geography_records: number;
    unknown_language_records: number;
    latest_indexed_at: string | null;
  }[];
  country_coverage: { country: string; records: number }[];
  language_coverage: { language: string; records: number }[];
  coverage_note: string;
  audience_market_coverage?: MarketCoverage;
  research_scope_coverage?: MarketCoverage;
  market_coverage_window_days?: number;
};
type IntelligenceEvidence = {
  id?: string;
  title: string;
  url: string;
  domain: string;
  provider_key?: string;
  provider_name?: string;
  source_family?: string;
  evidence_kind?: string;
  source_country?: string | null;
  source_language?: string | null;
  metadata?: Record<string, unknown>;
  indexed_at: string | null;
};
type SourceReliability = {
  consistent_records: number;
  inconsistent_records: number;
  news_publisher_domains: number;
  possible_syndicated_headlines: number;
  recent_news_leads: number;
  recent_preprint_leads: number;
  usable_official_observations: number;
};
type IntelligenceItem = {
  id: string;
  title: string;
  topic: string;
  source_count: number;
  evidence_status: string;
  relevance_score: number;
  workflow_state: string;
  first_seen_at: string;
  last_seen_at: string;
  provider_name: string;
  source_family: string;
  source_families: string[];
  provider_type: string;
  evidence: IntelligenceEvidence[];
  source_reliability?: SourceReliability;
};
type BrandProfile = {
  brand_name: string;
  description: string | null;
  tone_of_voice: Record<string, string>;
  visual_identity: Record<string, string>;
  preferred_languages: Language[];
  audience_regions: string[];
  niche: string;
  target_audience: string;
  creator_goals: string[];
  preferred_platforms: string[];
  content_pillars: string[];
  preferred_formats: string[];
  avoid_topics: string[];
};
type AudienceAssessment = {
  need: string;
  question: string;
  desired_outcome: string;
  respectful_approach: string;
  validation_question: string;
  basis: string;
  reported_questions_referenced: number;
  public_conversation_refs: number;
  limitations: string;
};
type ContentGapAssessment = {
  relation: string;
  difference: string;
  pillar: string | null;
  history_sample_size: number;
  matched_history: { ref: string; title: string }[];
  closest_lexical_title: string | null;
  originality_cap: number;
  adjusted_originality: number;
  limitations: string;
};
type CreatorIdea = {
  id: string;
  generation_batch_id: string;
  batch_rank: number;
  title: string;
  concept: string;
  why_it_fits: string;
  audience_value: string;
  audience_problem: string;
  audience_assessment?: AudienceAssessment | null;
  content_gap_assessment?: ContentGapAssessment | null;
  unique_angle: string;
  practical_takeaway: string;
  risks_and_caveats: string;
  regional_relevance: string;
  opportunity_type: string;
  perspective_tags: string[];
  content_effort: "low" | "medium" | "high";
  evidence_status: string;
  source_family_counts: Record<string, number>;
  content_format: string;
  target_platform: string;
  language: Language;
  hook: string;
  timing_reason: string;
  sources: IntelligenceEvidence[];
  relevance_score: number;
  freshness_score: number;
  confidence_score: number;
  priority_score: number;
  opportunity_assessment?: {
    version: string;
    components: Record<string, number>;
    weights: Record<string, number>;
    source_type_gate: string;
    claim_verification: string;
    priority_cap: number | null;
    source_reliability?: SourceReliability;
  } | null;
  workflow_state: "suggested" | "saved" | "dismissed" | "converted";
  generated_at: string;
  expires_at: string | null;
};

function SourceReliabilityNote({ assessment }: { assessment: SourceReliability }) {
  return (
    <div className="creator-idea__evidence-note">
      <strong>Source metadata assessment — claims not verified</strong>
      <p>{assessment.consistent_records} consistent record(s) · {assessment.inconsistent_records} inconsistent record(s) · {assessment.recent_news_leads} recent news index record(s) · {assessment.recent_preprint_leads} recent preprint(s) · {assessment.usable_official_observations} usable historical indicator(s).</p>
      <p>{assessment.news_publisher_domains} reported publisher domain(s); independent corroboration not established.</p>
      {assessment.possible_syndicated_headlines > 0 && <p>Possible syndication: {assessment.possible_syndicated_headlines} matching headline(s) across publisher domains.</p>}
    </div>
  );
}

function parsePreferenceList(value: string, lowercase = false, maxItems = 20): string[] {
  const entries = value.split(/[,\n]/).map((entry) => entry.trim()).filter(Boolean);
  const normalized = lowercase ? entries.map((entry) => entry.toLowerCase()) : entries;
  const unique = new Map(normalized.map((entry) => [entry.toLowerCase(), entry]));
  return [...unique.values()].slice(0, maxItems);
}


type CalendarItem = {
  id: string;
  objective: string;
  topic: string;
  content_format: string;
  target_platform: string;
  language: Language;
  planned_date: string | null;
  planning_status: "backlog" | "planned" | "in_progress" | "ready" | "completed" | "cancelled";
  planning_notes: string;
  created_at: string;
  content_item_id: string | null;
  draft_title: string | null;
  draft_status: string | null;
};
type QualityAssessment = {
  assessment_id: string;
  content_item_id: string;
  content_version_id: string;
  version_number: number;
  result: "pass" | "needs_review" | "fail";
  score: number;
  score_type: string;
  summary: string;
  human_review_required: boolean;
  factual_accuracy: string;
  language_fluency: string;
  dimensions: Record<string, number>;
  checks: { id: string; status: "pass" | "needs_review" | "fail"; message: string }[];
};

type DraftVersion = {
  id: string;
  version_number: number;
  title: string;
  hook: string;
  caption: string;
  body: string;
  call_to_action: string;
  hashtags: string[];
  script: string;
  created_at: string;
};

function DraftEditor({ item, onSaved }: { item: ContentItem; onSaved: () => Promise<void> }) {
  const [title, setTitle] = useState(item.title);
  const [hook, setHook] = useState(item.hook);
  const [caption, setCaption] = useState(item.caption);
  const [body, setBody] = useState(item.body);
  const [callToAction, setCallToAction] = useState(item.call_to_action);
  const [hashtags, setHashtags] = useState(item.hashtags.join(" "));
  const [script, setScript] = useState(item.script);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [versions, setVersions] = useState<DraftVersion[]>([]);
  const [showVersions, setShowVersions] = useState(false);
  const [loadingVersions, setLoadingVersions] = useState(false);

  async function save() {
    setSaving(true);
    setMessage("");
    try {
      const result = await apiRequest<{ version: { version_number: number }; message: string }>(
        "/content/items/" + item.id,
        {
          method: "PATCH",
          body: JSON.stringify({
            title,
            hook,
            caption,
            body,
            call_to_action: callToAction,
            hashtags: hashtags.split(/\s+/).filter(Boolean).slice(0, 15),
            script,
          }),
        },
      );
      setMessage("Saved as version " + result.version.version_number + ".");
      setVersions([]);
      await onSaved();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Your edits could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  async function loadVersions() {
    const next = !showVersions;
    setShowVersions(next);
    if (!next || versions.length) return;
    setLoadingVersions(true);
    try {
      const result = await apiRequest<{ versions: DraftVersion[] }>(
        "/content/items/" + item.id + "/versions",
      );
      setVersions(result.versions);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Version history could not be loaded.");
    } finally {
      setLoadingVersions(false);
    }
  }

  return (
    <details className="draft-editor">
      <summary>Edit draft and view history</summary>
      <div className="draft-editor__fields">
        <label>Draft title<input value={title} maxLength={160} onChange={(event) => setTitle(event.target.value)} /></label>
        <label>Opening hook<textarea rows={2} maxLength={300} value={hook} onChange={(event) => setHook(event.target.value)} /></label>
        <label>Caption<textarea rows={4} maxLength={4000} value={caption} onChange={(event) => setCaption(event.target.value)} /></label>
        <label>Post body<textarea rows={5} maxLength={8000} value={body} onChange={(event) => setBody(event.target.value)} /></label>
        <label>Call to action<input maxLength={600} value={callToAction} onChange={(event) => setCallToAction(event.target.value)} /></label>
        <label>Hashtags (separate with spaces)<input value={hashtags} onChange={(event) => setHashtags(event.target.value)} /></label>
        <label>Video / reel script<textarea rows={5} maxLength={8000} value={script} onChange={(event) => setScript(event.target.value)} /></label>
      </div>
      <div className="draft-editor__actions">
        <button type="button" className="button button--primary button--small" disabled={saving} onClick={() => void save()}>
          {saving ? "Saving version…" : "Save new version"}
        </button>
        <button type="button" className="button button--muted button--small" onClick={() => void loadVersions()}>
          {showVersions ? "Hide history" : "Version history"}
        </button>
      </div>
      {message && <p className="draft-editor__message" role="status">{message}</p>}
      {showVersions && (
        <div className="draft-editor__history">
          {loadingVersions ? <p>Loading versions…</p> : versions.map((version) => (
            <article key={version.id}>
              <strong>Version {version.version_number} · {version.title}</strong>
              <p>{version.caption || version.body || version.hook}</p>
              <small>{new Date(version.created_at).toLocaleString()}</small>
            </article>
          ))}
        </div>
      )}
    </details>
  );
}

export default function StudioPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedWorkspace, setSelectedWorkspace] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [workspaceName, setWorkspaceName] = useState("");
  const [organisationType, setOrganisationType] = useState<"individual" | "business" | "agency">("individual");
  const [language, setLanguage] = useState<Language>("en");
  const [speechLanguage, setSpeechLanguage] = useState<SpeechLanguage>("en");
  const [idea, setIdea] = useState("");
  const [format, setFormat] = useState("text_post");
  const [targetPlatform, setTargetPlatform] = useState("facebook");
  const [briefs, setBriefs] = useState<Brief[]>([]);
  const [contentItems, setContentItems] = useState<ContentItem[]>([]);
  const [loadingBriefs, setLoadingBriefs] = useState(false);
  const [generatingBriefId, setGeneratingBriefId] = useState<string | null>(null);
  const [aiConsent, setAiConsent] = useState(false);
  const [copiedItemId, setCopiedItemId] = useState<string | null>(null);
  const [briefError, setBriefError] = useState("");
  const [savingWorkspace, setSavingWorkspace] = useState(false);
  const [savingIdea, setSavingIdea] = useState(false);
  const [success, setSuccess] = useState("");
  const [brandName, setBrandName] = useState("");
  const [brandDescription, setBrandDescription] = useState("");
  const [brandTone, setBrandTone] = useState("");
  const [brandAvoid, setBrandAvoid] = useState("");
  const [brandVisual, setBrandVisual] = useState("");
  const [brandLanguages, setBrandLanguages] = useState<Language[]>(["en"]);
  const [brandAudienceRegions, setBrandAudienceRegions] = useState("");
  const [brandNiche, setBrandNiche] = useState("");
  const [brandAudience, setBrandAudience] = useState("");
  const [brandGoals, setBrandGoals] = useState("");
  const [brandPlatforms, setBrandPlatforms] = useState("facebook, instagram");
  const [brandPillars, setBrandPillars] = useState("");
  const [brandFormats, setBrandFormats] = useState("carousel, reel, text_post");
  const [brandAvoidTopics, setBrandAvoidTopics] = useState("");
  const [creatorIdeas, setCreatorIdeas] = useState<CreatorIdea[]>([]);
  const [loadingCreatorIdeas, setLoadingCreatorIdeas] = useState(false);
  const [generatingCreatorIdeas, setGeneratingCreatorIdeas] = useState(false);
  const [ideaConsent, setIdeaConsent] = useState(false);
  const [reportedQuestions, setReportedQuestions] = useState("");
  const [ideaMessage, setIdeaMessage] = useState("");
  const [updatingIdeaId, setUpdatingIdeaId] = useState<string | null>(null);
  const [watchSettings, setWatchSettings] = useState<IntelligenceSettings | null>(null);
  const [watchTopics, setWatchTopics] = useState("");
  const [watchRegions, setWatchRegions] = useState("global");
  const [watchLanguages, setWatchLanguages] = useState("en, si, ta");
  const [watchCadence, setWatchCadence] = useState(360);
  const [watchAutonomy, setWatchAutonomy] = useState<"manual" | "research">("manual");
  const [watchItems, setWatchItems] = useState<IntelligenceItem[]>([]);
  const [watchCoverage, setWatchCoverage] = useState<IntelligenceCoverage | null>(null);
  const [watchMessage, setWatchMessage] = useState("");
  const [watchBusy, setWatchBusy] = useState(false);
  const [brandLoading, setBrandLoading] = useState(false);
  const [savingBrand, setSavingBrand] = useState(false);
  const [brandMessage, setBrandMessage] = useState("");
  const [calendarItems, setCalendarItems] = useState<CalendarItem[]>([]);
  const [calendarMonth, setCalendarMonth] = useState(() => {
    const now = new Date();
    return now.getFullYear() + "-" + String(now.getMonth() + 1).padStart(2, "0");
  });
  const [calendarMessage, setCalendarMessage] = useState("");
  const [calendarBusyId, setCalendarBusyId] = useState<string | null>(null);
  const [qualityResults, setQualityResults] = useState<Record<string, QualityAssessment>>({});
  const [qualityBusyId, setQualityBusyId] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const me = await apiRequest<{ user: User }>("/auth/me");
        const result = await apiRequest<{ workspaces: Workspace[] }>("/workspaces");
        setUser(me.user);
        setWorkspaces(result.workspaces);
        if (result.workspaces.length) {
          const initialWorkspace = result.workspaces[0];
          setSelectedWorkspace(initialWorkspace.id);
          setLanguage(initialWorkspace.default_language);
          const [briefResult, brandResult, contentResult] = await Promise.all([
            apiRequest<{ briefs: Brief[] }>(
              `/content/briefs?workspace_id=${initialWorkspace.id}&limit=25`,
            ),
            apiRequest<{ profile: BrandProfile | null }>(
              `/workspaces/${initialWorkspace.id}/brand-profile`,
            ),
            apiRequest<{ items: ContentItem[] }>(
              `/content/items?workspace_id=${initialWorkspace.id}&limit=25`,
            ),
          ]);
          setBriefs(briefResult.briefs);
          setContentItems(contentResult.items);
          setBrandName(brandResult.profile?.brand_name || initialWorkspace.name);
          setBrandDescription(brandResult.profile?.description || "");
          setBrandTone(brandResult.profile?.tone_of_voice.voice || "");
          setBrandAvoid(brandResult.profile?.tone_of_voice.avoid || "");
          setBrandVisual(brandResult.profile?.visual_identity.guidance || "");
          setBrandLanguages(brandResult.profile?.preferred_languages || [initialWorkspace.default_language]);
          setBrandAudienceRegions((brandResult.profile?.audience_regions || []).join(", "));
          setBrandNiche(brandResult.profile?.niche || "");
          setBrandAudience(brandResult.profile?.target_audience || "");
          setBrandGoals((brandResult.profile?.creator_goals || []).join(", "));
          setBrandPlatforms((brandResult.profile?.preferred_platforms || ["facebook", "instagram"]).join(", "));
          setBrandPillars((brandResult.profile?.content_pillars || []).join(", "));
          setBrandFormats((brandResult.profile?.preferred_formats || ["carousel", "reel", "text_post"]).join(", "));
          setBrandAvoidTopics((brandResult.profile?.avoid_topics || []).join(", "));
          await Promise.all([
            loadIntelligence(initialWorkspace.id),
            loadCreatorIdeas(initialWorkspace.id),
            loadEditorialCalendar(initialWorkspace.id),
          ]);
        }
      } catch {
        router.replace("/login");
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [router]);

  async function loadIntelligence(workspaceId: string) {
    try {
      const [settingsResult, itemsResult, coverageResult] = await Promise.all([
        apiRequest<{ settings: IntelligenceSettings | null }>(`/intelligence/settings?workspace_id=${workspaceId}`),
        apiRequest<{ items: IntelligenceItem[] }>(`/intelligence/items?workspace_id=${workspaceId}`),
        apiRequest<IntelligenceCoverage>(`/intelligence/coverage?workspace_id=${workspaceId}`),
      ]);
      const saved = settingsResult.settings;
      setWatchSettings(saved);
      setWatchTopics(saved?.topics.join(", ") || "");
      setWatchRegions(saved?.regions.join(", ") || "global");
      setWatchLanguages(saved?.languages.join(", ") || "en, si, ta");
      setWatchCadence(saved?.cadence_minutes || 360);
      setWatchAutonomy(saved?.autonomy_mode || "manual");
      setWatchItems(itemsResult.items);
      setWatchCoverage(coverageResult);
    } catch (err) {
      setWatchMessage(err instanceof Error ? err.message : "Global Intelligence settings could not be loaded.");
    }
  }

  function localDateString(value: Date) {
    const year = value.getFullYear();
    const month = String(value.getMonth() + 1).padStart(2, "0");
    const day = String(value.getDate()).padStart(2, "0");
    return year + "-" + month + "-" + day;
  }

  async function loadEditorialCalendar(workspaceId: string, month = calendarMonth) {
    try {
      const [year, monthNumber] = month.split("-").map(Number);
      const start = new Date(year, monthNumber - 1, 1);
      const end = new Date(year, monthNumber, 0);
      const result = await apiRequest<{ items: CalendarItem[] }>(
        "/editorial/calendar?workspace_id=" + workspaceId
          + "&start_date=" + localDateString(start)
          + "&end_date=" + localDateString(end)
          + "&include_backlog=true",
      );
      setCalendarItems(result.items);
    } catch (err) {
      setCalendarMessage(err instanceof Error ? err.message : "The editorial calendar could not be loaded.");
    }
  }

  async function saveCalendarPlan(item: CalendarItem) {
    if (!selectedWorkspace) return;
    setCalendarBusyId(item.id);
    setCalendarMessage("");
    try {
      await apiRequest("/editorial/calendar/briefs/" + item.id, {
        method: "PATCH",
        body: JSON.stringify({
          workspace_id: selectedWorkspace,
          planned_date: item.planned_date || null,
          planning_status: item.planning_status,
          planning_notes: item.planning_notes,
        }),
      });
      await loadEditorialCalendar(selectedWorkspace);
      setCalendarMessage("Editorial plan saved. This does not approve or publish the content.");
    } catch (err) {
      setCalendarMessage(err instanceof Error ? err.message : "The editorial plan could not be saved.");
    } finally {
      setCalendarBusyId(null);
    }
  }

  async function runQualityCheck(contentItemId: string) {
    if (!selectedWorkspace) return;
    setQualityBusyId(contentItemId);
    try {
      const result = await apiRequest<QualityAssessment>(
        "/editorial/content/" + contentItemId + "/assess?workspace_id=" + selectedWorkspace,
        { method: "POST" },
      );
      setQualityResults((current) => ({ ...current, [contentItemId]: result }));
    } catch (err) {
      setBriefError(err instanceof Error ? err.message : "The quality check could not be completed.");
    } finally {
      setQualityBusyId(null);
    }
  }

  async function loadCreatorIdeas(workspaceId: string) {
    setLoadingCreatorIdeas(true);
    try {
      const result = await apiRequest<{ ideas: CreatorIdea[] }>(
        `/ideas?workspace_id=${workspaceId}&limit=20`,
      );
      setCreatorIdeas(result.ideas);
    } catch (err) {
      setIdeaMessage(err instanceof Error ? err.message : "Personalised ideas could not be loaded.");
    } finally {
      setLoadingCreatorIdeas(false);
    }
  }

  async function generateCreatorIdeas() {
    if (!selectedWorkspace) return;
    if (!ideaConsent) {
      setIdeaMessage("Please confirm the AI data-sharing notice before generating personalised ideas.");
      return;
    }
    if (!brandNiche.trim() || !brandAudience.trim()) {
      setIdeaMessage("Add your niche and target audience to Brand memory first.");
      return;
    }
    const questions = reportedQuestions.split(/\r?\n/).map((value) => value.trim()).filter(Boolean);
    if (questions.length > 5 || questions.some((value) => value.length > 300)) {
      setIdeaMessage("Enter up to five anonymised audience questions, each at most 300 characters.");
      return;
    }
    setGeneratingCreatorIdeas(true);
    setIdeaMessage("");
    try {
      const result = await apiRequest<{ message: string; ideas: CreatorIdea[] }>(
        "/ideas/generate",
        {
          method: "POST",
          body: JSON.stringify({ workspace_id: selectedWorkspace, consent: true, count: 5, reported_questions: questions }),
        },
      );
      await loadCreatorIdeas(selectedWorkspace);
      setIdeaMessage(result.message);
    } catch (err) {
      setIdeaMessage(err instanceof Error ? err.message : "Creator OS could not generate ideas.");
    } finally {
      setGeneratingCreatorIdeas(false);
    }
  }

  async function updateCreatorIdea(ideaId: string, state: "saved" | "dismissed") {
    if (!selectedWorkspace) return;
    setUpdatingIdeaId(ideaId);
    setIdeaMessage("");
    try {
      await apiRequest(
        `/ideas/${ideaId}?workspace_id=${selectedWorkspace}&state=${state}`,
        { method: "PATCH" },
      );
      await loadCreatorIdeas(selectedWorkspace);
      setIdeaMessage(state === "saved" ? "Idea saved to your workspace." : "Idea dismissed. Future suggestions will learn from this feedback.");
    } catch (err) {
      setIdeaMessage(err instanceof Error ? err.message : "Your feedback could not be saved.");
    } finally {
      setUpdatingIdeaId(null);
    }
  }

  async function convertCreatorIdea(ideaId: string) {
    if (!selectedWorkspace) return;
    setUpdatingIdeaId(ideaId);
    setIdeaMessage("");
    try {
      const result = await apiRequest<{ brief: { message: string } }>(
        `/ideas/${ideaId}/convert?workspace_id=${selectedWorkspace}`,
        { method: "POST" },
      );
      await Promise.all([
        loadCreatorIdeas(selectedWorkspace),
        refreshBriefs(selectedWorkspace),
        loadEditorialCalendar(selectedWorkspace),
      ]);
      setIdeaMessage(result.brief.message);
    } catch (err) {
      setIdeaMessage(err instanceof Error ? err.message : "This idea could not be added to your content library.");
    } finally {
      setUpdatingIdeaId(null);
    }
  }

  async function saveWatchSettings(enabled: boolean) {
    if (!selectedWorkspace) return;
    setWatchBusy(true);
    setWatchMessage("");
    try {
      const topics = watchTopics.split(",").map((v) => v.trim()).filter(Boolean);
      const regions = watchRegions.split(",").map((v) => v.trim()).filter(Boolean);
      const requestedLanguages = parsePreferenceList(watchLanguages, true, 12);
      const languages = requestedLanguages.filter(
        (language): language is ResearchLanguage =>
          RESEARCH_LANGUAGE_CODES.includes(language as ResearchLanguage),
      );
      if (!languages.length || languages.length !== requestedLanguages.length) {
        setWatchMessage("Use supported two-letter research language codes, for example en, si, ta, hi, ar, fr or es.");
        setWatchBusy(false);
        return;
      }
      const result = await apiRequest<{ settings: IntelligenceSettings }>("/intelligence/settings", {
        method: "PUT",
        body: JSON.stringify({
          workspace_id: selectedWorkspace, enabled, topics, regions,
          languages, cadence_minutes: watchCadence,
          autonomy_mode: watchAutonomy, max_items_per_day: 30,
        }),
      });
      setWatchSettings(result.settings);
      setWatchMessage(enabled ? "Global Intelligence monitoring is enabled for this workspace." : "Monitoring is paused.");
    } catch (err) {
      setWatchMessage(err instanceof Error ? err.message : "Settings could not be saved.");
    } finally {
      setWatchBusy(false);
    }
  }

  async function runIntelligenceScan() {
    if (!selectedWorkspace) return;
    setWatchBusy(true);
    setWatchMessage("");
    try {
      await apiRequest(`/intelligence/scan?workspace_id=${selectedWorkspace}`, { method: "POST" });
      setWatchMessage("Your research scan has been queued. Refresh the page in a moment to see discoveries.");
    } catch (err) {
      setWatchMessage(err instanceof Error ? err.message : "A scan could not be started.");
    } finally {
      setWatchBusy(false);
    }
  }

  async function updateIntelligenceItem(itemId: string, state: "saved" | "dismissed") {
    if (!selectedWorkspace) return;
    try {
      await apiRequest(`/intelligence/items/${itemId}?workspace_id=${selectedWorkspace}&state=${state}`, { method: "PATCH" });
      setWatchItems((items) => items.filter((item) => item.id !== itemId));
    } catch (err) {
      setWatchMessage(err instanceof Error ? err.message : "The discovery could not be updated.");
    }
  }

  async function refreshBriefs(workspaceId: string) {
    setLoadingBriefs(true);
    setBriefError("");
    try {
      const result = await apiRequest<{ briefs: Brief[] }>(
        `/content/briefs?workspace_id=${workspaceId}&limit=25`,
      );
      setBriefs(result.briefs);
    } catch (err) {
      setBriefError(err instanceof Error ? err.message : "Saved ideas could not be loaded.");
    } finally {
      setLoadingBriefs(false);
    }
  }

  async function refreshContentItems(workspaceId: string) {
    try {
      const result = await apiRequest<{ items: ContentItem[] }>(
        `/content/items?workspace_id=${workspaceId}&limit=25`,
      );
      setContentItems(result.items);
    } catch (err) {
      setBriefError(err instanceof Error ? err.message : "Generated drafts could not be loaded.");
    }
  }

  async function loadBrandProfile(workspaceId: string, availableWorkspaces: Workspace[]) {
    setBrandLoading(true);
    setBrandMessage("");
    try {
      const { profile } = await apiRequest<{ profile: BrandProfile | null }>(
        `/workspaces/${workspaceId}/brand-profile`,
      );
      const selected = availableWorkspaces.find((item) => item.id === workspaceId);
      setBrandName(profile?.brand_name || selected?.name || "");
      setBrandDescription(profile?.description || "");
      setBrandTone(profile?.tone_of_voice.voice || "");
      setBrandAvoid(profile?.tone_of_voice.avoid || "");
      setBrandVisual(profile?.visual_identity.guidance || "");
      setBrandLanguages(profile?.preferred_languages || [selected?.default_language || "en"]);
      setBrandAudienceRegions((profile?.audience_regions || []).join(", "));
      setBrandNiche(profile?.niche || "");
      setBrandAudience(profile?.target_audience || "");
      setBrandGoals((profile?.creator_goals || []).join(", "));
      setBrandPlatforms((profile?.preferred_platforms || ["facebook", "instagram"]).join(", "));
      setBrandPillars((profile?.content_pillars || []).join(", "));
      setBrandFormats((profile?.preferred_formats || ["carousel", "reel", "text_post"]).join(", "));
      setBrandAvoidTopics((profile?.avoid_topics || []).join(", "));
    } catch (err) {
      setBrandMessage(err instanceof Error ? err.message : "Brand memory could not be loaded.");
    } finally {
      setBrandLoading(false);
    }
  }

  async function selectWorkspace(workspaceId: string) {
    setAiConsent(false);
    setIdeaConsent(false);
    setReportedQuestions("");
    setIdeaMessage("");
    setCreatorIdeas([]);
    setBrandNiche("");
    setBrandAudience("");
    setBrandAudienceRegions("");
    setCalendarItems([]);
    setQualityResults({});
    setWatchCoverage(null);
    setSelectedWorkspace(workspaceId);
    const selected = workspaces.find((item) => item.id === workspaceId);
    if (selected) setLanguage(selected.default_language);
    await Promise.all([
      refreshBriefs(workspaceId),
      refreshContentItems(workspaceId),
      loadBrandProfile(workspaceId, workspaces),
      loadIntelligence(workspaceId),
      loadCreatorIdeas(workspaceId),
      loadEditorialCalendar(workspaceId),
    ]);
  }

  async function saveBrandProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedWorkspace) return;
    setBrandMessage("");
    setSavingBrand(true);
    const toneOfVoice = Object.fromEntries(
      Object.entries({ voice: brandTone.trim(), avoid: brandAvoid.trim() }).filter(([, value]) => value),
    );
    const visualIdentity = brandVisual.trim() ? { guidance: brandVisual.trim() } : {};
    try {
      await apiRequest(`/workspaces/${selectedWorkspace}/brand-profile`, {
        method: "PUT",
        body: JSON.stringify({
          brand_name: brandName,
          description: brandDescription,
          tone_of_voice: toneOfVoice,
          visual_identity: visualIdentity,
          preferred_languages: brandLanguages,
          audience_regions: parsePreferenceList(brandAudienceRegions, false, 8),
          niche: brandNiche,
          target_audience: brandAudience,
          creator_goals: parsePreferenceList(brandGoals, false, 8),
          preferred_platforms: parsePreferenceList(brandPlatforms, true, 6).length
            ? parsePreferenceList(brandPlatforms, true, 6) : ["facebook"],
          content_pillars: parsePreferenceList(brandPillars, false, 8),
          preferred_formats: parsePreferenceList(brandFormats, true, 8).length
            ? parsePreferenceList(brandFormats, true, 8) : ["carousel", "reel", "text_post"],
          avoid_topics: parsePreferenceList(brandAvoidTopics, false, 20),
        }),
      });
      setBrandMessage("Your private brand memory has been saved.");
    } catch (err) {
      setBrandMessage(err instanceof Error ? err.message : "Brand memory could not be saved.");
    } finally {
      setSavingBrand(false);
    }
  }

  function toggleBrandLanguage(value: Language, checked: boolean) {
    setBrandLanguages((current) => {
      if (checked) {
        if (current.includes(value)) return current;
        if (current.length >= 12) {
          setBrandMessage("Choose up to 12 preferred content languages.");
          return current;
        }
        setBrandMessage("");
        return [...current, value];
      }
      if (current.length === 1) return current;
      setBrandMessage("");
      return current.filter((item) => item !== value);
    });
  }

  async function createWorkspace(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSavingWorkspace(true);
    try {
      const result = await apiRequest<{ workspace: Workspace }>("/workspaces", {
        method: "POST",
        body: JSON.stringify({
          name: workspaceName,
          organisation_type: organisationType,
          default_language: language,
          timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
        }),
      });
      setWorkspaces([result.workspace]);
      setAiConsent(false);
      setSelectedWorkspace(result.workspace.id);
      setSuccess("Your private workspace is ready.");
      await Promise.all([
        refreshBriefs(result.workspace.id),
        refreshContentItems(result.workspace.id),
        loadBrandProfile(result.workspace.id, [result.workspace]),
        loadCreatorIdeas(result.workspace.id),
        loadEditorialCalendar(result.workspace.id),
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create your workspace.");
    } finally {
      setSavingWorkspace(false);
    }
  }

  async function saveIdea(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedWorkspace) return;
    setError("");
    setSuccess("");
    setSavingIdea(true);
    try {
      const result = await apiRequest<{ brief: { message: string } }>("/content/briefs", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: selectedWorkspace,
          objective: "Create useful and original social content from the customer's idea.",
          topic: idea,
          content_format: format,
          target_platform: targetPlatform,
          language,
        }),
      });
      setSuccess(result.brief.message);
      setIdea("");
      await Promise.all([
        refreshBriefs(selectedWorkspace),
        loadEditorialCalendar(selectedWorkspace),
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Your idea could not be saved.");
    } finally {
      setSavingIdea(false);
    }
  }

  async function generateBrief(briefId: string) {
    if (!selectedWorkspace) return;
    if (!aiConsent) {
      setError("Please confirm the AI data-sharing notice before generating a draft.");
      return;
    }
    setError("");
    setSuccess("");
    setGeneratingBriefId(briefId);
    try {
      const result = await apiRequest<{
        item: { id: string; title: string };
        usage: { requests_remaining_today: number; daily_limit: number };
      }>(`/content/briefs/${briefId}/generate`, {
        method: "POST",
        body: JSON.stringify({ consent: true }),
      });
      setSuccess(
        `“${result.item.title}” is saved as a private draft. ${result.usage.requests_remaining_today} of ${result.usage.daily_limit} daily AI drafts remain.`,
      );
      await refreshContentItems(selectedWorkspace);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The AI draft could not be generated.");
    } finally {
      setGeneratingBriefId(null);
    }
  }

  async function copyDraft(item: ContentItem) {
    const text = [
      item.hook,
      item.caption,
      item.body,
      item.script,
      item.call_to_action,
      item.hashtags.join(" "),
    ].filter(Boolean).join("\n\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopiedItemId(item.id);
    } catch {
      setBriefError("Clipboard access was unavailable. Select and copy the draft text instead.");
    }
  }

  async function signOut() {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
    } finally {
      router.replace("/");
    }
  }

  if (loading) {
    return <main className="studio-loading"><span className="loading-orb" />Preparing your private studio…</main>;
  }

  return (
    <main className="studio-shell">
      <aside className="studio-sidebar">
        <Link href="/" className="brand-mark"><span className="brand-symbol">C</span><span>creator<span className="brand-light">OS</span></span></Link>
        <div className="workspace-chip"><span className="workspace-chip__dot" /> PRIVATE WORKSPACE</div>
        <nav className="studio-nav" aria-label="Studio navigation">
          <a className="studio-nav__item studio-nav__item--active" href="#overview"><LayoutDashboard size={18} /> Overview</a>
          <a className="studio-nav__item" href="#brand-memory"><ShieldCheck size={18} /> Brand memory</a>
          <a className="studio-nav__item" href="#idea-engine"><Sparkles size={18} /> Ideas for you</a>
          <a className="studio-nav__item" href="#create"><Sparkles size={18} /> Create content</a>
          <a className="studio-nav__item" href="#saved-ideas"><LayoutDashboard size={18} /> Saved ideas</a>
          <a className="studio-nav__item" href="#editorial-calendar"><CalendarDays size={18} /> Editorial calendar</a>
          <a className="studio-nav__item" href="#global-intelligence"><Globe2 size={18} /> Global intelligence</a>
        </nav>
        <div className="sidebar-bottom">
          <div className="privacy-mini"><ShieldCheck size={17} /><span>Your work is private.<br />You stay in control.</span></div>
          <button type="button" className="sidebar-account" onClick={signOut}>
            <span className="avatar"><CircleUserRound size={19} /></span>
            <span className="account-text"><strong>{user?.display_name || "Your account"}</strong><small>Sign out</small></span>
            <LogOut size={16} />
          </button>
        </div>
      </aside>

      <nav className="mobile-dock" aria-label="Quick studio navigation">
        <a href="#overview"><LayoutDashboard /><span>Home</span></a>
        <a href="#create"><Sparkles /><span>Create</span></a>
        <a href="#brand-memory"><ShieldCheck /><span>Brand</span></a>
        <a href="#idea-engine"><Sparkles /><span>Ideas</span></a>
        <a href="#global-intelligence"><Globe2 /><span>Explore</span></a>
        <a href="#saved-ideas"><Bookmark /><span>Library</span></a>
        <a href="#editorial-calendar"><CalendarDays /><span>Plan</span></a>
      </nav>

      <section className="studio-main" id="overview">
        <header className="studio-topbar">
          <div><span className="eyebrow">YOUR CREATIVE SPACE</span><h1>Your ideas, in motion.</h1></div>
          <span className="profile-pill"><span className="online-dot" /> {user?.email}</span>
        </header>

        {workspaces.length === 0 ? (
          <section className="setup-card">
            <div className="setup-number">01</div>
            <span className="eyebrow">Let&apos;s set up your space</span>
            <h2>What are you creating for?</h2>
            <p>Choose the closest fit. You can change and add workspaces later.</p>
            <form onSubmit={createWorkspace} className="form-stack workspace-form">
              <label>Workspace name
                <input value={workspaceName} onChange={(event) => setWorkspaceName(event.target.value)} placeholder="Your name or business name" minLength={2} maxLength={100} required />
              </label>
              <label>This workspace is for
                <select value={organisationType} onChange={(event) => setOrganisationType(event.target.value as typeof organisationType)}>
                  <option value="individual">My personal creator profile</option>
                  <option value="business">My business</option>
                  <option value="agency">My agency</option>
                </select>
              </label>
              <label>Preferred content language
                <select value={language} onChange={(event) => setLanguage(event.target.value as Language)}>
                  {LANGUAGE_OPTIONS.map((item) => <option key={item.code} value={item.code}>{item.label}</option>)}
                </select>
              </label>
              {error && <p className="form-error" role="alert">{error}</p>}
              <button className="button" type="submit" disabled={savingWorkspace}>
                {savingWorkspace ? "Creating workspace…" : "Create my workspace"} <ArrowRight size={17} />
              </button>
            </form>
          </section>
        ) : (
          <>
            <section className="welcome-banner">
              <div className="welcome-banner__glow" aria-hidden="true" />
              <div>
                <span className="eyebrow">YOUR NEXT IDEA STARTS HERE</span>
                <h2>Big ideas can start<br />with a simple conversation.</h2>
                <p>No marketing jargon. No need to write perfect English. Just tell us what you have in mind.</p>
              </div>
              <div className="banner-art"><div className="banner-ring banner-ring--one" /><div className="banner-ring banner-ring--two" /><div className="banner-star"><Sparkles size={27} /></div></div>
            </section>

            <div className="studio-metrics" aria-label="Workspace overview">
              <article className="studio-metric">
                <span className="studio-metric__icon"><Bookmark size={16} /></span>
                <span className="studio-metric__label">SAVED IDEAS</span>
                <strong>{briefs.length}</strong>
                <small>Your private content library</small>
              </article>
              <article className="studio-metric">
                <span className="studio-metric__icon studio-metric__icon--violet"><Globe2 size={16} /></span>
                <span className="studio-metric__label">DISCOVERIES</span>
                <strong>{watchItems.length}</strong>
                <small>Recent research items</small>
              </article>
              <article className="studio-metric">
                <span className="studio-metric__icon studio-metric__icon--blue"><ShieldCheck size={16} /></span>
                <span className="studio-metric__label">BRAND MEMORY</span>
                <strong>{brandName.trim() ? "Ready" : "Set up"}</strong>
                <small>{brandName.trim() ? brandName : "Add your brand details"}</small>
              </article>
              <article className="studio-metric">
                <span className="studio-metric__icon studio-metric__icon--gold"><Activity size={16} /></span>
                <span className="studio-metric__label">RESEARCH MODE</span>
                <strong>{watchSettings?.enabled ? "On" : "Paused"}</strong>
                <small>{watchSettings?.autonomy_mode === "research" ? "Automatic research opted in" : "Manual control"}</small>
              </article>
            </div>

            <section className="create-card" id="brand-memory">
              <div className="create-card__heading">
                <div><span className="eyebrow">YOUR BRAND MEMORY</span><h2>Teach Creator OS about your brand</h2></div>
                <span className="step-pill">PRIVATE SETTINGS</span>
              </div>
              <p className="brand-memory-intro">
                Save your preferred voice, words to avoid and visual direction. These settings stay in your workspace and can guide future AI drafts when generation is enabled.
              </p>
              {brandLoading ? (
                <p className="inline-message" role="status">Loading your saved brand memory…</p>
              ) : (
                <form onSubmit={saveBrandProfile} className="form-stack">
                  <label>Brand or creator name
                    <input value={brandName} onChange={(event) => setBrandName(event.target.value)} minLength={2} maxLength={120} required />
                  </label>
                  <label>What do you do? (optional)
                    <textarea className="brand-textarea" value={brandDescription} onChange={(event) => setBrandDescription(event.target.value)} rows={3} maxLength={2000} placeholder="Describe your page, business, audience or the value you provide." />
                  </label>
                  <div className="field-row">
                    <label>Your niche <span className="field-hint">Required for personalised ideas</span>
                      <input value={brandNiche} onChange={(event) => setBrandNiche(event.target.value)} maxLength={300} placeholder="e.g. personal finance, education, food, technology" />
                    </label>
                    <label>Who is your target audience? <span className="field-hint">Required for personalised ideas</span>
                      <input value={brandAudience} onChange={(event) => setBrandAudience(event.target.value)} maxLength={1200} placeholder="e.g. first-time entrepreneurs in Sri Lanka" />
                    </label>
                  </div>
                  <label>Audience markets or regions (comma separated)
                    <input value={brandAudienceRegions} onChange={(event) => setBrandAudienceRegions(event.target.value)} maxLength={500} placeholder="e.g. Sri Lanka, South Asia, United Kingdom" />
                    <span className="field-hint">These are audience markets, not precise location tracking.</span>
                  </label>
                  <div className="field-row">
                    <label>Your goals (comma separated)
                      <input value={brandGoals} onChange={(event) => setBrandGoals(event.target.value)} maxLength={1200} placeholder="education, community, awareness, leads" />
                    </label>
                    <label>Your regular content pillars (comma separated)
                      <input value={brandPillars} onChange={(event) => setBrandPillars(event.target.value)} maxLength={1200} placeholder="tutorials, behind the scenes, customer stories" />
                    </label>
                  </div>
                  <div className="field-row">
                    <label>Preferred platforms (facebook, instagram, youtube, tiktok, linkedin, x)
                      <input value={brandPlatforms} onChange={(event) => setBrandPlatforms(event.target.value)} maxLength={500} placeholder="facebook, instagram" />
                    </label>
                    <label>Preferred formats (carousel, reel, video, text_post, image_post, story, article, other)
                      <input value={brandFormats} onChange={(event) => setBrandFormats(event.target.value)} maxLength={500} placeholder="carousel, reel, text_post" />
                    </label>
                  </div>
                  <label>Topics or subjects to avoid (comma separated)
                    <input value={brandAvoidTopics} onChange={(event) => setBrandAvoidTopics(event.target.value)} maxLength={1200} placeholder="political persuasion, unverified health claims, competitor attacks" />
                  </label>
                  <div className="field-row">
                    <label>How should your content sound?
                      <textarea className="brand-textarea" value={brandTone} onChange={(event) => setBrandTone(event.target.value)} rows={3} maxLength={500} placeholder="Friendly, simple, confident, funny, educational…" />
                    </label>
                    <label>What should it avoid?
                      <textarea className="brand-textarea" value={brandAvoid} onChange={(event) => setBrandAvoid(event.target.value)} rows={3} maxLength={500} placeholder="False promises, aggressive sales language, jargon…" />
                    </label>
                  </div>
                  <label>Visual direction (optional)
                    <textarea className="brand-textarea" value={brandVisual} onChange={(event) => setBrandVisual(event.target.value)} rows={2} maxLength={500} placeholder="Colours, photography style, design preferences…" />
                  </label>
                  <div className="brand-language-group">
                    <span className="brand-language-title">Languages you want to create in (choose up to 12)</span>
                    <div className="brand-language-options">
                      {LANGUAGE_OPTIONS.map(({ code, label }) => (
                        <label key={code}>
                          <input
                            type="checkbox"
                            checked={brandLanguages.includes(code)}
                            onChange={(event) => toggleBrandLanguage(code, event.target.checked)}
                            disabled={brandLanguages.length === 1 && brandLanguages.includes(code)}
                          />
                          {label}
                        </label>
                      ))}
                    </div>
                  </div>
                  {brandMessage && <p className="inline-message" role="status">{brandMessage}</p>}
                  <div className="create-card__footer">
                    <span><ShieldCheck size={16} /> Your brand memory is private to this workspace.</span>
                    <button className="button" type="submit" disabled={savingBrand || brandName.trim().length < 2}>
                      {savingBrand ? "Saving brand memory…" : "Save brand memory"} <CheckCircle2 size={17} />
                    </button>
                  </div>
                </form>
              )}
            </section>

            <section className="create-card" id="idea-engine">
              <div className="create-card__heading">
                <div><span className="eyebrow">PROACTIVE CREATOR INTELLIGENCE</span><h2>Ideas selected for your creator profile</h2></div>
                <span className="step-pill">{creatorIdeas.length} SUGGESTIONS</span>
              </div>
              <p className="brand-memory-intro">
                You do not need to enter a topic. Creator OS uses your niche, audience, goals, content pillars, platform and language preferences, recent drafts and available research to recommend what to create next.
              </p>
              <label>Optional: audience questions you have actually received
                <textarea className="brand-textarea" rows={4} maxLength={1520} disabled={generatingCreatorIdeas} value={reportedQuestions} onChange={(event) => { setReportedQuestions(event.target.value); setIdeaConsent(false); }} placeholder="One anonymised, paraphrased question per line (up to five)." />
                <span className="field-hint">Do not include names, handles, contact details, personal health information or private messages. Questions are sent with this generation; generated ideas may reflect them. Leave blank to generate profile-based hypotheses.</span>
              </label>
              <label className="ai-consent">
                <input type="checkbox" checked={ideaConsent} onChange={(event) => setIdeaConsent(event.target.checked)} />
                <span>
                  I agree to send my saved creator profile, preferences, recent content history, available research headlines and any optional anonymised audience questions entered above to OpenAI to generate personalised ideas. Ideas remain private and are never published automatically.
                </span>
              </label>
              <div className="create-card__footer">
                <span><ShieldCheck size={16} /> Your profile and feedback stay within this workspace.</span>
                <button type="button" className="button" disabled={!ideaConsent || !brandNiche.trim() || !brandAudience.trim() || brandLoading || generatingCreatorIdeas} onClick={() => void generateCreatorIdeas()}>
                  {generatingCreatorIdeas ? "Thinking about your next ideas…" : "Generate ideas for me"} <Sparkles size={17} />
                </button>
              </div>
              {(!brandNiche.trim() || !brandAudience.trim()) && (
                <p className="inline-message">Complete your niche and target audience in Brand memory to unlock personalised recommendations.</p>
              )}
              {ideaMessage && <p className="inline-message" role="status">{ideaMessage}</p>}
              <div className="creator-ideas-list">
                {loadingCreatorIdeas ? (
                  <p className="inline-message" role="status">Loading your personalised ideas…</p>
                ) : creatorIdeas.length === 0 ? (
                  <div className="idea-empty-state">
                    <Sparkles size={24} />
                    <strong>Your idea strategist is ready.</strong>
                    <p>Once your profile is complete and you approve AI processing, Creator OS can suggest ideas without you having to provide a topic.</p>
                  </div>
                ) : creatorIdeas.map((item) => (
                  <article className="creator-idea" key={item.id}>
                    <div className="creator-idea__top">
                      <div>
                        <span className="eyebrow">IDEA {item.batch_rank} · {item.target_platform} · {item.content_format.replaceAll("_", " ")}</span>
                        <h3>{item.title}</h3>
                      </div>
                      <span className="idea-score">{item.priority_score}/100 priority estimate</span>
                    </div>
                    <p className="creator-idea__concept">{item.concept}</p>
                    <div className="creator-idea__reason">
                      <strong>Why this fits your profile</strong>
                      <p>{item.why_it_fits}</p>
                    </div>
                    <div className="creator-idea__reason">
                      <strong>Value for your audience</strong>
                      <p>{item.audience_value}</p>
                    </div>
                    <div className="creator-idea__reason">
                      <strong>Proposed audience problem</strong>
                      <p>{item.audience_problem}</p>
                    </div>
                    {item.audience_assessment && (
                      <div className="creator-idea__reason">
                        <strong>Audience need hypothesis · {item.audience_assessment.need.replaceAll("_", " ")}</strong>
                        <p>{item.audience_assessment.question}</p>
                        <p><strong>Intended outcome:</strong> {item.audience_assessment.desired_outcome}</p>
                        <p><strong>Respectful approach:</strong> {item.audience_assessment.respectful_approach}</p>
                        <p><strong>Optional feedback question:</strong> {item.audience_assessment.validation_question}</p>
                        <p className="creator-idea__evidence-note">{item.audience_assessment.reported_questions_referenced ? item.audience_assessment.reported_questions_referenced + " creator-reported question(s) referenced" : "Profile-based hypothesis"} · {item.audience_assessment.public_conversation_refs} public conversation reference(s) · Audience demand not measured.</p>
                        <p className="creator-idea__evidence-note">{item.audience_assessment.limitations}</p>
                      </div>
                    )}
                    <div className="creator-idea__reason">
                      <strong>What makes this angle different</strong>
                      <p>{item.unique_angle}</p>
                    </div>
                    {item.content_gap_assessment && (
                      <div className="creator-idea__reason">
                        <strong>Content gap assessment · {item.content_gap_assessment.relation.replaceAll("_", " ")}</strong>
                        <p>{item.content_gap_assessment.difference}</p>
                        {item.content_gap_assessment.pillar && <p>Content pillar: {item.content_gap_assessment.pillar}</p>}
                        <p>Compared with {item.content_gap_assessment.history_sample_size} recent workspace records.</p>
                        {item.content_gap_assessment.matched_history.map((record) => <p key={record.ref}>Related: {record.title}</p>)}
                        {item.content_gap_assessment.closest_lexical_title && <p>Closest wording: {item.content_gap_assessment.closest_lexical_title}</p>}
                        {item.content_gap_assessment.originality_cap < 100 && <p>Originality estimate capped at {item.content_gap_assessment.originality_cap}/100.</p>}
                        <p className="creator-idea__evidence-note">{item.content_gap_assessment.limitations}</p>
                      </div>
                    )}
                    <div className="creator-idea__reason">
                      <strong>Practical takeaway</strong>
                      <p>{item.practical_takeaway}</p>
                    </div>
                    {item.risks_and_caveats && (
                      <div className="creator-idea__caveat">
                        <strong>Risks and caveats</strong><p>{item.risks_and_caveats}</p>
                      </div>
                    )}
                    {item.regional_relevance && (
                      <p className="creator-idea__timing"><strong>Regional relevance:</strong> {item.regional_relevance}</p>
                    )}
                    <div className="creator-idea__scores">
                      <span>{item.opportunity_type.replaceAll("_", " ")}</span>
                      <span>{item.content_effort} effort</span>
                      <span>Evidence: {item.evidence_status.replaceAll("_", " ")}</span>
                      {item.perspective_tags.map((tag) => <span key={tag}>{tag}</span>)}
                    </div>
                    <blockquote className="creator-idea__hook">{item.hook}</blockquote>
                    {item.timing_reason && <p className="creator-idea__timing">{item.timing_reason}</p>}
                    <div className="creator-idea__scores">
                      <span>Relevance estimate {item.relevance_score}</span>
                      <span>Freshness estimate {item.freshness_score}</span>
                      {item.opportunity_assessment ? (
                        <>
                          <span>Audience value estimate {item.opportunity_assessment.components.audience_value}</span>
                          <span>Originality against history estimate {item.opportunity_assessment.components.originality}</span>
                          <span>Timeliness contribution input {item.opportunity_assessment.components.timeliness}</span>
                          <span>Feasibility estimate {item.opportunity_assessment.components.feasibility}</span>
                        </>
                      ) : <span>Legacy model confidence estimate {item.confidence_score}</span>}
                      <span>{item.language.toUpperCase()}</span>
                    </div>
                    {item.opportunity_assessment?.source_type_gate === "limited" && (
                      <p className="creator-idea__evidence-note">Priority capped: this time-dependent idea lacks qualifying recent source metadata or a usable historical indicator. Verify before using it as a factual claim.</p>
                    )}
                    {item.opportunity_assessment?.source_reliability && <SourceReliabilityNote assessment={item.opportunity_assessment.source_reliability} />}
                    {item.sources.length > 0 && (
                      <div className="creator-idea__sources">
                        <strong>Evidence and discovery references</strong>
                        {item.sources.map((source) => (
                          <a key={source.id} href={source.url} target="_blank" rel="noreferrer">
                            {source.provider_name || source.domain} · {(source.evidence_kind || "source").replaceAll("_", " ")}
                            {source.source_country ? ` · ${source.source_country}` : ""} · {source.title} <ExternalLink size={12} />
                          </a>
                        ))}
                      </div>
                    )}
                    <p className="creator-idea__evidence-note">
                      Scores are editorial estimates, not probabilities or performance guarantees. Originality is estimated against available creator history, not the entire web. Source types do not verify claims; research references may be headlines or metadata rather than full text.
                    </p>
                    <div className="creator-idea__actions">
                      <span className="saved-idea__status">{item.workflow_state}</span>
                      <button type="button" disabled={updatingIdeaId === item.id || item.workflow_state === "converted"} onClick={() => void updateCreatorIdea(item.id, "saved")}>Save idea</button>
                      <button type="button" disabled={updatingIdeaId === item.id || item.workflow_state === "converted"} onClick={() => void updateCreatorIdea(item.id, "dismissed")}>Not for me</button>
                      <button type="button" className="button button--small" disabled={updatingIdeaId === item.id || item.workflow_state === "converted"} onClick={() => void convertCreatorIdea(item.id)}>
                        {updatingIdeaId === item.id ? "Working…" : item.workflow_state === "converted" ? "Added to library" : "Use this idea"} <ArrowRight size={14} />
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            </section>

            <section className="create-card" id="create">
              <div className="create-card__heading">
                <div><span className="eyebrow">CONTENT STARTER</span><h2>What would you like to create?</h2></div>
                <span className="step-pill">STEP 01 / 03</span>
              </div>
              <form onSubmit={saveIdea} className="form-stack">
                <div className="field-row field-row--three">
                  <label>Workspace
                    <select value={selectedWorkspace} onChange={(event) => void selectWorkspace(event.target.value)}>
                      {workspaces.map((workspace) => <option key={workspace.id} value={workspace.id}>{workspace.name}</option>)}
                    </select>
                  </label>
                  <label>Content type
                    <select value={format} onChange={(event) => setFormat(event.target.value)}>
                      <option value="text_post">A post with a caption</option>
                      <option value="image_post">An image post</option>
                      <option value="carousel">A carousel</option>
                      <option value="video">A video idea</option>
                    </select>
                  </label>
                  <label>Platform
                    <select value={targetPlatform} onChange={(event) => setTargetPlatform(event.target.value)}>
                      <option value="facebook">Facebook</option>
                      <option value="instagram">Instagram</option>
                      <option value="youtube">YouTube</option>
                      <option value="tiktok">TikTok</option>
                      <option value="linkedin">LinkedIn</option>
                      <option value="x">X</option>
                    </select>
                  </label>
                </div>
                <VoiceComposer value={idea} onChange={setIdea} language={speechLanguage} onLanguageChange={setSpeechLanguage} />
                <label className="ai-consent">
                  <input type="checkbox" checked={aiConsent} onChange={(event) => setAiConsent(event.target.checked)} />
                  <span>
                    I understand that generating a draft sends this idea and my saved brand profile to OpenAI for processing. I will not include sensitive personal information. Nothing is published automatically.
                  </span>
                </label>
                {error && <p className="form-error" role="alert">{error}</p>}
                {success && <p className="success-message" role="status"><CheckCircle2 size={18} /> {success}</p>}
                <div className="create-card__footer">
                  <span><ShieldCheck size={16} /> Nothing is published without your approval.</span>
                  <button className="button" type="submit" disabled={savingIdea || idea.trim().length < 3}>
                    {savingIdea ? "Saving your idea…" : "Save my idea"} <Plus size={17} />
                  </button>
                </div>
              </form>
            </section>

            <section className="create-card" id="global-intelligence">
              <div className="create-card__heading">
                <div><span className="eyebrow">GLOBAL WATCHTOWER</span><h2>Understand what is happening in your world</h2></div>
                <span className="step-pill">{watchSettings?.enabled ? "MONITORING ON" : "MONITORING OFF"}</span>
              </div>
              <p className="brand-memory-intro">Choose topics that matter to your audience. Creator OS checks multilingual news discovery, public social discussion samples and academic preprint metadata, then preserves source provenance. News indexing is not fact verification; social samples are not representative polls; preprints are not necessarily peer reviewed; and regional coverage is uneven. No system can monitor every source or conversation worldwide.</p>
              <div className="research-coverage-panel">
                <div className="research-coverage-panel__heading">
                  <div><strong>Observed research coverage</strong><span>Workspace evidence footprint, not a claim of total global coverage</span></div>
                  <div className="research-coverage-panel__actions">
                    <span className="idea-score">{watchCoverage?.total_records ?? 0} records</span>
                    <button type="button" onClick={() => selectedWorkspace && void loadIntelligence(selectedWorkspace)}>Refresh coverage</button>
                  </div>
                </div>
                {watchCoverage ? (
                  <>
                    <div className="research-coverage-stats">
                      <div><strong>{watchCoverage.country_coverage.length}</strong><span>source-country labels shown</span></div>
                      <div><strong>{watchCoverage.language_coverage.length}</strong><span>source language labels shown</span></div>
                      <div><strong>{watchCoverage.unknown_geography_records}</strong><span>records without source-country metadata</span></div>
                      <div><strong>{watchCoverage.unknown_language_records}</strong><span>records without language</span></div>
                    </div>
                    <div className="research-coverage-columns">
                      <div><strong>Top observed countries / regions</strong>
                        {watchCoverage.country_coverage.length ? watchCoverage.country_coverage.slice(0, 8).map((item) => <span key={item.country}>{item.country} <b>{item.records}</b></span>) : <small>No country metadata yet.</small>}
                      </div>
                      <div><strong>Top source language labels</strong>
                        {watchCoverage.language_coverage.length ? watchCoverage.language_coverage.slice(0, 8).map((item) => <span key={item.language}>{item.language} <b>{item.records}</b></span>) : <small>No language metadata yet.</small>}
                      </div>
                    </div>
                    <div className="research-provider-coverage">
                      {watchCoverage.provider_coverage.map((item) => (
                        <span key={item.provider_key}>{item.provider_name}: {item.records} · {item.countries_observed} countries · {item.languages_observed} languages</span>
                      ))}
                    </div>
                    {[{ label: "Creator audience markets", data: watchCoverage.audience_market_coverage }, { label: "Configured research scope", data: watchCoverage.research_scope_coverage }].map(({ label, data }) => data && (
                      <div key={label} className="research-coverage-columns">
                        <div><strong>{label} — last {watchCoverage.market_coverage_window_days} days of stored observations</strong>
                          {data.markets.length ? data.markets.map((market) => <span key={market.market}>{market.market}: {market.status === "global_scope" ? "Unfiltered scope, not global coverage" : `${market.publisher_records} publisher records · ${market.indicator_records} indicator records${market.status === "no_matching_metadata" ? " · No matching metadata" : ""}`}</span>) : <small>No markets configured.</small>}
                        </div>
                        <div><strong>Source language labels</strong>
                          {data.languages.length ? data.languages.map((language) => <span key={language.language}>{language.language}: {language.records} record(s)</span>) : <small>No languages configured.</small>}
                        </div>
                        <p className="field-hint">{data.note}</p>
                      </div>
                    ))}
                    <p className="field-hint">{watchCoverage.coverage_note}</p>
                  </>
                ) : <p className="field-hint">Loading observed coverage metadata…</p>}
              </div>
              <div className="form-stack">
                <label>Topics (comma separated, up to 5)
                  <input value={watchTopics} onChange={(event) => setWatchTopics(event.target.value)} placeholder="Artificial intelligence, small business, education" maxLength={500} />
                </label>
                <label>Audience-market search context (comma separated)
                  <input value={watchRegions} onChange={(event) => setWatchRegions(event.target.value)} placeholder="global, Sri Lanka, India" maxLength={500} />
                  <span className="field-hint">Country names filter GDELT publisher country, not story location. Broad regions are context terms only; Bluesky and academic samples may not have reliable geography.</span>
                </label>
                <label>Research languages (up to 12 two-letter codes)
                  <input value={watchLanguages} onChange={(event) => setWatchLanguages(event.target.value)} placeholder="en, si, ta, hi, ar, fr, es, zh" maxLength={120} />
                  <span className="field-hint">News discovery supports 22 languages. Social samples use language filters where available; academic search is English-only.</span>
                </label>
                <div className="field-row">
                  <label>Check frequency
                    <select value={watchCadence} onChange={(event) => setWatchCadence(Number(event.target.value))}>
                      <option value={60}>Every hour</option><option value={360}>Every 6 hours</option><option value={720}>Every 12 hours</option><option value={1440}>Daily</option>
                    </select>
                  </label>
                  <label>Autonomy
                    <select value={watchAutonomy} onChange={(event) => setWatchAutonomy(event.target.value as "manual" | "research")}>
                      <option value="manual">Manual research only</option>
                      <option value="research">Automatic research (opt-in)</option>
                    </select>
                  </label>
                </div>
                <div className="create-card__footer">
                  <span><ShieldCheck size={16} /> Research only. No publishing or external account access.</span>
                  <div className="watch-actions">
                    <button type="button" className="button button--small" disabled={watchBusy} onClick={() => void saveWatchSettings(true)}><Play size={15}/> Enable</button>
                    <button type="button" className="button button--small button--muted" disabled={watchBusy} onClick={() => void saveWatchSettings(false)}><Pause size={15}/> Pause</button>
                    <button type="button" className="button button--small button--muted" disabled={watchBusy} onClick={() => void runIntelligenceScan()}><RefreshCw size={15}/> Scan now</button>
                  </div>
                </div>
                {watchMessage && <p className="inline-message" role="status">{watchMessage}</p>}
                <p className="watch-meta">Status: {watchSettings?.last_status || "Not configured"} · Last scan: {watchSettings?.last_checked_at ? new Date(watchSettings.last_checked_at).toLocaleString() : "Never"} · Daily discovery limit: 30</p>
                <div className="watch-discoveries">
                  <h3>Recent discoveries ({watchItems.length})</h3>
                  {watchItems.length === 0 ? <p className="inline-message">No discoveries yet. Add topics and start your first scan.</p> : watchItems.map((item) => (
                    <article className="watch-item" key={item.id}>
                      <div className="watch-item__body">
                        <h4>{item.title}</h4>
                        <p>{item.topic} · {item.provider_name} · {item.source_count} reported news publisher domain(s) · Independent corroboration not established</p>
                        <p className="watch-item__caveat">
                          {[
                            ...(item.source_families.includes("news") ? ["News headlines are discovery leads, not fact verification"] : []),
                            ...(item.source_families.includes("social") ? ["Public social samples are not representative or geographically verified"] : []),
                            ...(item.source_families.includes("academic") ? ["Academic preprints are not necessarily peer reviewed"] : []),
                            ...(item.source_families.includes("official_data") ? ["Official indicator data is historical or periodic; latest year may lag and definitions can vary"] : []),
                          ].join(" · ") || "Source metadata only; independently verify important claims"}
                        </p>
                        {item.source_reliability && <SourceReliabilityNote assessment={item.source_reliability} />}
                        {item.evidence.slice(0, 4).map((evidence) => (
                          <a key={evidence.url} href={evidence.url} target="_blank" rel="noreferrer">
                            {evidence.provider_name || evidence.domain} · {(evidence.evidence_kind || "source").replaceAll("_", " ")}
                            {evidence.source_country ? ` · ${evidence.source_country}` : ""} <ExternalLink size={12}/>
                          </a>
                        ))}
                      </div>
                      <div className="watch-item__actions">
                        <button type="button" onClick={() => void updateIntelligenceItem(item.id, "saved")}>Save</button>
                        <button type="button" onClick={() => void updateIntelligenceItem(item.id, "dismissed")}>Dismiss</button>
                      </div>
                    </article>
                  ))}
                </div>
              </div>
            </section>

            <section className="create-card" id="saved-ideas">
              <div className="create-card__heading">
                <div><span className="eyebrow">YOUR PRIVATE LIBRARY</span><h2>Saved ideas</h2></div>
                <span className="step-pill">{briefs.length} SAVED</span>
              </div>
              <p className="brand-memory-intro">Your ideas are stored in this workspace. They are drafts, not published posts.</p>
              {loadingBriefs ? (
                <p className="inline-message" role="status">Loading your ideas…</p>
              ) : briefError ? (
                <p className="form-error" role="alert">{briefError}</p>
              ) : briefs.length === 0 ? (
                <p className="inline-message">No saved ideas yet. Your first idea will appear here.</p>
              ) : (
                <div className="saved-ideas-list">
                  {briefs.map((brief) => (
                    <article className="saved-idea" key={brief.id}>
                      <div className="saved-idea__main">
                        <h3>{brief.topic}</h3>
                        <p>{brief.target_platform} · {brief.content_format.replaceAll("_", " ")} · {brief.language.toUpperCase()}</p>
                      </div>
                      <div className="saved-idea__actions">
                        <span className="saved-idea__status">{brief.status}</span>
                        <button
                          type="button"
                          className="button button--small button--muted"
                          disabled={!aiConsent || generatingBriefId !== null}
                          onClick={() => void generateBrief(brief.id)}
                        >
                          {generatingBriefId === brief.id ? "Creating draft…" : "Generate AI draft"} <Sparkles size={14} />
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              )}
              <div className="generated-drafts">
                <div className="generated-drafts__heading">
                  <h3>AI-generated drafts</h3>
                  <span>{contentItems.length} saved</span>
                </div>
                {contentItems.length === 0 ? (
                  <p className="inline-message">Your generated drafts will appear here. They remain private until you choose what to do next.</p>
                ) : contentItems.map((item) => (
                  <article className="generated-draft" key={item.id}>
                    <div className="generated-draft__top">
                      <div>
                        <span className="eyebrow">{item.target_platform} · {item.content_type.replaceAll("_", " ")} · VERSION {item.version_number}</span>
                        <h3>{item.title}</h3>
                      </div>
                      <button type="button" className="button button--small button--muted" onClick={() => void copyDraft(item)}>
                        <Copy size={14} /> {copiedItemId === item.id ? "Copied" : "Copy draft"}
                      </button>
                    </div>
                    {item.hook && <p className="generated-draft__hook">{item.hook}</p>}
                    {item.caption && <p className="generated-draft__text">{item.caption}</p>}
                    {item.body && item.body !== item.caption && <p className="generated-draft__text">{item.body}</p>}
                    {item.script && <details><summary>Video script</summary><p className="generated-draft__text">{item.script}</p></details>}
                    {item.metadata.carousel_slides?.length ? (
                      <details><summary>{item.metadata.carousel_slides.length} carousel slides</summary>
                        <ol>{item.metadata.carousel_slides.map((slide) => <li key={slide.slide_number}><strong>{slide.headline}</strong><p>{slide.body}</p><small>{slide.visual_direction}</small></li>)}</ol>
                      </details>
                    ) : null}
                    {item.metadata.fact_check_notes?.length ? (
                      <div className="generated-draft__checks"><strong>Claims to verify before publishing</strong><ul>{item.metadata.fact_check_notes.map((note, index) => <li key={index}>{note}</li>)}</ul></div>
                    ) : null}
                    {item.call_to_action && <p className="generated-draft__cta"><strong>Suggested action:</strong> {item.call_to_action}</p>}
                    {item.metadata.alternative_hooks?.length ? (
                      <details><summary>{item.metadata.alternative_hooks.length} alternative hooks</summary>
                        <ul>{item.metadata.alternative_hooks.map((hook, index) => <li key={index}>{hook}</li>)}</ul>
                      </details>
                    ) : null}
                    {item.metadata.creative_direction && <p className="generated-draft__visual"><strong>Visual direction:</strong> {item.metadata.creative_direction}</p>}
                    <div className="quality-check-panel">
                      <button type="button" className="button button--small button--muted" disabled={qualityBusyId === item.id} onClick={() => void runQualityCheck(item.id)}>
                        {qualityBusyId === item.id ? "Checking this version…" : "Run editorial quality check"} <ShieldCheck size={14} />
                      </button>
                      {qualityResults[item.id] && (
                        <div className="quality-check-result">
                          <div className="quality-check-result__top">
                            <strong>Version {qualityResults[item.id].version_number} · {qualityResults[item.id].result.replaceAll("_", " ")}</strong>
                            <span>{qualityResults[item.id].score}/100 advisory score</span>
                          </div>
                          <p>{qualityResults[item.id].summary}</p>
                          <p className="field-hint">Facts are not verified and language fluency is not independently assessed. Human review remains required.</p>
                          <ul>{qualityResults[item.id].checks.filter((check) => check.status !== "pass").map((check) => <li key={check.id}>{check.message}</li>)}</ul>
                        </div>
                      )}
                    </div>
                    <DraftEditor key={item.version_id} item={item} onSaved={async () => {
                      await refreshContentItems(selectedWorkspace);
                      setQualityResults((current) => { const next = { ...current }; delete next[item.id]; return next; });
                    }} />
                    {item.hashtags.length > 0 && <p className="generated-draft__hashtags">{item.hashtags.join(" ")}</p>}
                    <div className="generated-draft__footer">
                      <span><ShieldCheck size={13} /> Draft only · Not published</span>
                      <span>{item.metadata.generation?.model || "AI model"}</span>
                    </div>
                  </article>
                ))}
              </div>
            </section>

            <section className="create-card" id="editorial-calendar">
              <div className="create-card__heading">
                <div><span className="eyebrow">EDITORIAL PLANNING</span><h2>Turn ideas into a realistic publishing plan</h2></div>
                <span className="step-pill">{calendarItems.length} ITEMS</span>
              </div>
              <p className="brand-memory-intro">
                Plan what to create and when. This is an editorial calendar only: it does not connect to social accounts, approve posts or publish anything.
              </p>
              <div className="editorial-calendar-controls">
                <label>Calendar month
                  <input type="month" value={calendarMonth} onChange={(event) => {
                    setCalendarMonth(event.target.value);
                    if (selectedWorkspace && event.target.value) void loadEditorialCalendar(selectedWorkspace, event.target.value);
                  }} />
                </label>
                <span>Showing this month and your undated backlog.</span>
              </div>
              {calendarMessage && <p className="inline-message" role="status">{calendarMessage}</p>}
              {calendarItems.length === 0 ? (
                <div className="idea-empty-state">
                  <CalendarDays size={24} />
                  <strong>Your planning board is ready.</strong>
                  <p>Save an idea or convert a recommendation into a brief. It will appear here for planning.</p>
                </div>
              ) : (
                <div className="editorial-calendar-list">
                  {calendarItems.map((item) => (
                    <article className="editorial-calendar-item" key={item.id}>
                      <div className="editorial-calendar-item__top">
                        <div>
                          <span className="eyebrow">{item.target_platform} · {item.content_format.replaceAll("_", " ")} · {item.language.toUpperCase()}</span>
                          <h3>{item.draft_title || item.topic}</h3>
                          <p>{item.objective}</p>
                        </div>
                        <span className="saved-idea__status">{item.planning_status.replaceAll("_", " ")}</span>
                      </div>
                      <div className="field-row">
                        <label>Planned date
                          <input type="date" value={item.planned_date || ""} onChange={(event) => setCalendarItems((current) => current.map((entry) => entry.id === item.id ? { ...entry, planned_date: event.target.value || null, planning_status: event.target.value && entry.planning_status === "backlog" ? "planned" : entry.planning_status } : entry))} />
                        </label>
                        <label>Planning status
                          <select value={item.planning_status} onChange={(event) => setCalendarItems((current) => current.map((entry) => entry.id === item.id ? { ...entry, planning_status: event.target.value as CalendarItem["planning_status"] } : entry))}>
                            <option value="backlog">Backlog</option>
                            <option value="planned">Planned</option>
                            <option value="in_progress">In progress</option>
                            <option value="ready">Ready for review</option>
                            <option value="completed">Completed</option>
                            <option value="cancelled">Cancelled</option>
                          </select>
                        </label>
                      </div>
                      <label>Planning notes
                        <input value={item.planning_notes} maxLength={1000} onChange={(event) => setCalendarItems((current) => current.map((entry) => entry.id === item.id ? { ...entry, planning_notes: event.target.value } : entry))} placeholder="Research, design, review or asset requirements…" />
                      </label>
                      <div className="editorial-calendar-item__footer">
                        <span>{item.draft_status ? "Draft: " + item.draft_status : "No draft generated yet"}</span>
                        <button type="button" className="button button--small" disabled={calendarBusyId === item.id || (["planned", "in_progress", "ready"].includes(item.planning_status) && !item.planned_date)} onClick={() => void saveCalendarPlan(item)}>
                          {calendarBusyId === item.id ? "Saving…" : "Save plan"}
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          </>
        )}
      </section>
    </main>
  );
}

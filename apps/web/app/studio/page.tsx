"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, CircleUserRound, LayoutDashboard, LogOut, Plus, ShieldCheck, Sparkles } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { VoiceComposer } from "@/components/voice-composer";
import { apiRequest } from "@/lib/api";

type Language = "en" | "si" | "ta";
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
type BrandProfile = {
  brand_name: string;
  description: string | null;
  tone_of_voice: Record<string, string>;
  visual_identity: Record<string, string>;
  preferred_languages: Language[];
};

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
  const [idea, setIdea] = useState("");
  const [format, setFormat] = useState("text_post");
  const [targetPlatform, setTargetPlatform] = useState("facebook");
  const [briefs, setBriefs] = useState<Brief[]>([]);
  const [loadingBriefs, setLoadingBriefs] = useState(false);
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
  const [brandLoading, setBrandLoading] = useState(false);
  const [savingBrand, setSavingBrand] = useState(false);
  const [brandMessage, setBrandMessage] = useState("");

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
          const [briefResult, brandResult] = await Promise.all([
            apiRequest<{ briefs: Brief[] }>(
              `/content/briefs?workspace_id=${initialWorkspace.id}&limit=25`,
            ),
            apiRequest<{ profile: BrandProfile | null }>(
              `/workspaces/${initialWorkspace.id}/brand-profile`,
            ),
          ]);
          setBriefs(briefResult.briefs);
          setBrandName(brandResult.profile?.brand_name || initialWorkspace.name);
          setBrandDescription(brandResult.profile?.description || "");
          setBrandTone(brandResult.profile?.tone_of_voice.voice || "");
          setBrandAvoid(brandResult.profile?.tone_of_voice.avoid || "");
          setBrandVisual(brandResult.profile?.visual_identity.guidance || "");
          setBrandLanguages(brandResult.profile?.preferred_languages || [initialWorkspace.default_language]);
        }
      } catch {
        router.replace("/login");
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [router]);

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
    } catch (err) {
      setBrandMessage(err instanceof Error ? err.message : "Brand memory could not be loaded.");
    } finally {
      setBrandLoading(false);
    }
  }

  async function selectWorkspace(workspaceId: string) {
    setSelectedWorkspace(workspaceId);
    const selected = workspaces.find((item) => item.id === workspaceId);
    if (selected) setLanguage(selected.default_language);
    await Promise.all([
      refreshBriefs(workspaceId),
      loadBrandProfile(workspaceId, workspaces),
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
      if (checked) return current.includes(value) ? current : [...current, value];
      if (current.length === 1) return current;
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
      setSelectedWorkspace(result.workspace.id);
      setSuccess("Your private workspace is ready.");
      await Promise.all([
        refreshBriefs(result.workspace.id),
        loadBrandProfile(result.workspace.id, [result.workspace]),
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
      await refreshBriefs(selectedWorkspace);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Your idea could not be saved.");
    } finally {
      setSavingIdea(false);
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
          <a className="studio-nav__item" href="#create"><Sparkles size={18} /> Create content</a>
          <a className="studio-nav__item" href="#saved-ideas"><LayoutDashboard size={18} /> Saved ideas</a>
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

      <section className="studio-main" id="overview">
        <header className="studio-topbar">
          <div><span className="eyebrow">YOUR CREATIVE SPACE</span><h1>Good to have you here.</h1></div>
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
              <label>Preferred language
                <select value={language} onChange={(event) => setLanguage(event.target.value as Language)}>
                  <option value="en">English</option>
                  <option value="si">සිංහල</option>
                  <option value="ta">தமிழ்</option>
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
              <div>
                <span className="eyebrow">YOUR NEXT IDEA STARTS HERE</span>
                <h2>Big ideas can start<br />with a simple conversation.</h2>
                <p>No marketing jargon. No need to write perfect English. Just tell us what you have in mind.</p>
              </div>
              <div className="banner-art"><div className="banner-ring banner-ring--one" /><div className="banner-ring banner-ring--two" /><div className="banner-star"><Sparkles size={27} /></div></div>
            </section>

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
                    <span className="brand-language-title">Languages you want to create in</span>
                    <div className="brand-language-options">
                      {([
                        ["en", "English"],
                        ["si", "සිංහල"],
                        ["ta", "தமிழ்"],
                      ] as const).map(([value, label]) => (
                        <label key={value}>
                          <input
                            type="checkbox"
                            checked={brandLanguages.includes(value)}
                            onChange={(event) => toggleBrandLanguage(value, event.target.checked)}
                            disabled={brandLanguages.length === 1 && brandLanguages.includes(value)}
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
                <VoiceComposer value={idea} onChange={setIdea} language={language} onLanguageChange={setLanguage} />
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
                      <span className="saved-idea__status">{brief.status}</span>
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

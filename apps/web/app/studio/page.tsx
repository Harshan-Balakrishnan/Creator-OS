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
  const [savingWorkspace, setSavingWorkspace] = useState(false);
  const [savingIdea, setSavingIdea] = useState(false);
  const [success, setSuccess] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const me = await apiRequest<{ user: User }>("/auth/me");
        const result = await apiRequest<{ workspaces: Workspace[] }>("/workspaces");
        setUser(me.user);
        setWorkspaces(result.workspaces);
        if (result.workspaces.length) {
          setSelectedWorkspace(result.workspaces[0].id);
          setLanguage(result.workspaces[0].default_language);
        }
      } catch {
        router.replace("/login");
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [router]);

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
          target_platform: "facebook",
          language,
        }),
      });
      setSuccess(result.brief.message);
      setIdea("");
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
          <a className="studio-nav__item" href="#create"><Sparkles size={18} /> Create content</a>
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

            <section className="create-card" id="create">
              <div className="create-card__heading">
                <div><span className="eyebrow">CONTENT STARTER</span><h2>What would you like to create?</h2></div>
                <span className="step-pill">STEP 01 / 03</span>
              </div>
              <form onSubmit={saveIdea} className="form-stack">
                <div className="field-row">
                  <label>Workspace
                    <select value={selectedWorkspace} onChange={(event) => setSelectedWorkspace(event.target.value)}>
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
          </>
        )}
      </section>
    </main>
  );
}

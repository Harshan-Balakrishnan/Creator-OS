import Link from "next/link";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  AudioLines,
  CheckCircle2,
  Fingerprint,
  Globe2,
  Languages,
  LockKeyhole,
  Mic,
  ShieldCheck,
  Sparkles,
  WandSparkles,
} from "lucide-react";

const features = [
  {
    number: "01",
    icon: Mic,
    title: "Start with your voice",
    description:
      "Share the thought, story or question in the language that feels natural. No copywriting skills or perfect typing required.",
    tag: "VOICE FIRST",
  },
  {
    number: "02",
    icon: Globe2,
    title: "Create with the world in view",
    description:
      "Build toward a smarter research layer that follows relevant developments and helps turn useful signals into original ideas.",
    tag: "GLOBAL INTELLIGENCE",
  },
  {
    number: "03",
    icon: Fingerprint,
    title: "A brand that remembers",
    description:
      "Keep your tone, audience, visual direction and boundaries in a private workspace that belongs to you.",
    tag: "BRAND MEMORY",
  },
  {
    number: "04",
    icon: ShieldCheck,
    title: "You stay in command",
    description:
      "Review every draft. Publishing, account changes and other consequential actions stay behind your explicit approval.",
    tag: "HUMAN CONTROL",
  },
];

const steps = [
  ["Tell us", "Speak or type the idea you want to share."],
  ["Shape it", "Build a useful brief around your voice, audience and platform."],
  ["Review it", "Refine the result and decide what happens next."],
];

export default function HomePage() {
  return (
    <main className="landing landing--immersive">
      <div className="landing-atmosphere" aria-hidden="true">
        <span className="atmosphere-orb atmosphere-orb--violet" />
        <span className="atmosphere-orb atmosphere-orb--lime" />
        <span className="atmosphere-grid" />
      </div>

      <header className="landing-header">
        <Link href="/" className="brand-mark" aria-label="Creator OS home">
          <span className="brand-symbol"><Sparkles size={18} /></span>
          <span>creator<span className="brand-light">OS</span></span>
        </Link>
        <nav className="landing-nav" aria-label="Main navigation">
          <a href="#platform">Platform</a>
          <a href="#how-it-works">How it works</a>
          <a href="#privacy">Privacy</a>
          <Link href="/login" className="landing-signin">Sign in</Link>
          <Link href="/register" className="button button--small landing-cta">
            Get started <ArrowUpRight size={15} />
          </Link>
        </nav>
      </header>

      <section className="hero hero--command">
        <div className="hero-copy">
          <span className="hero-kicker"><span className="hero-kicker__pulse" /> PRIVATE PREVIEW · THE CREATOR OPERATING SYSTEM</span>
          <h1>Make room for the ideas <span>only you can bring.</span></h1>
          <p className="hero-lede">
            Your voice, your knowledge, your brand — turned into thoughtful content.
            Creator OS helps people and businesses create with confidence, even when
            writing, design or social media feels complicated.
          </p>
          <div className="hero-actions">
            <Link href="/register" className="button button--hero">
              Build your workspace <ArrowRight size={17} />
            </Link>
            <a href="#platform" className="hero-secondary">
              Explore the platform <span>↓</span>
            </a>
          </div>
          <div className="hero-assurances">
            <span><ShieldCheck size={15} /> Private by design</span>
            <i />
            <span><Languages size={15} /> English · සිංහල · தமிழ்</span>
            <i />
            <span><LockKeyhole size={14} /> Approval stays yours</span>
          </div>
        </div>

        <div className="hero-visual" aria-label="Illustration of the Creator OS creative workspace">
          <div className="visual-halo visual-halo--outer" />
          <div className="visual-halo visual-halo--inner" />
          <div className="visual-orbit visual-orbit--one"><span /></div>
          <div className="visual-orbit visual-orbit--two"><span /></div>

          <div className="command-window">
            <div className="command-window__top">
              <div className="window-controls"><i /><i /><i /></div>
              <span>CREATOR OS / YOUR STUDIO</span>
              <span className="window-private"><LockKeyhole size={11} /> PRIVATE</span>
            </div>
            <div className="command-window__body">
              <div className="command-greeting">
                <div>
                  <span className="mini-label">YOUR CREATIVE SPACE</span>
                  <h2>One idea can<br />go a long way.</h2>
                </div>
                <span className="command-spark"><Sparkles size={20} /></span>
              </div>

              <div className="voice-capture">
                <div className="voice-capture__icon"><AudioLines size={20} /></div>
                <div className="voice-capture__copy">
                  <strong>Start with what you know.</strong>
                  <span>Speak naturally. We&apos;ll help shape it.</span>
                </div>
                <span className="voice-capture__wave" aria-hidden="true">
                  {Array.from({ length: 13 }, (_, index) => <i key={index} />)}
                </span>
              </div>

              <div className="creation-flow">
                <div className="creation-flow__heading"><span>YOUR CREATION FLOW</span><span>01 — 03</span></div>
                <div className="creation-flow__steps">
                  <div className="flow-step flow-step--done"><span><Mic size={13} /></span><strong>Idea</strong><small>Captured</small></div>
                  <div className="flow-connector"><i /></div>
                  <div className="flow-step flow-step--current"><span><WandSparkles size={13} /></span><strong>Shape</strong><small>In progress</small></div>
                  <div className="flow-connector"><i /></div>
                  <div className="flow-step"><span><ShieldCheck size={13} /></span><strong>Approve</strong><small>Your choice</small></div>
                </div>
              </div>

              <div className="command-window__bottom">
                <span><span className="status-dot" /> WORKSPACE READY</span>
                <span>BUILT AROUND YOU</span>
              </div>
            </div>
          </div>

          <div className="float-chip float-chip--research">
            <span className="float-chip__icon"><Globe2 size={15} /></span>
            <span><strong>World-aware</strong><small>Research-led ideas</small></span>
          </div>
          <div className="float-chip float-chip--privacy">
            <span className="float-chip__icon"><Fingerprint size={15} /></span>
            <span><strong>Your space</strong><small>Your data. Your rules.</small></span>
          </div>
          <div className="visual-caption"><Activity size={12} /> A calmer way to create consistently</div>
        </div>
      </section>

      <section className="signal-strip" aria-label="Creator OS principles">
        <span>BUILT FOR THE PEOPLE BEHIND THE POSTS</span>
        <div><Mic size={15} /> Voice-first</div>
        <div><Globe2 size={15} /> Global perspective</div>
        <div><Fingerprint size={15} /> Private workspace</div>
        <div><ShieldCheck size={15} /> Human-approved</div>
      </section>

      <section className="capability-section" id="platform">
        <div className="section-heading section-heading--left">
          <span className="section-kicker">MORE THAN A CAPTION GENERATOR</span>
          <h2>Your creative work,<br /><span>finally in one place.</span></h2>
          <p>From the first spoken thought to a polished, review-ready idea — built around how real people work.</p>
        </div>
        <div className="capability-grid">
          {features.map(({ number, icon: Icon, title, description, tag }) => (
            <article className="capability-card" key={number}>
              <div className="capability-card__top">
                <span className="capability-icon"><Icon size={19} /></span>
                <span className="capability-number">{number}</span>
              </div>
              <span className="capability-tag">{tag}</span>
              <h3>{title}</h3>
              <p>{description}</p>
              <span className="capability-card__arrow"><ArrowUpRight size={17} /></span>
            </article>
          ))}
        </div>
      </section>

      <section className="workflow-section" id="how-it-works">
        <div className="workflow-intro">
          <span className="section-kicker">SIMPLE BY DESIGN</span>
          <h2>From “I have an idea”<br />to “I&apos;m ready to share.”</h2>
          <p>No complicated marketing language. No pressure to become a designer or copywriter. Just a clear path from thought to content.</p>
          <Link href="/register" className="inline-arrow">Start your first workspace <ArrowRight size={16} /></Link>
        </div>
        <div className="workflow-list">
          {steps.map(([title, description], index) => (
            <article className="workflow-step" key={title}>
              <span className="workflow-step__number">0{index + 1}</span>
              <div><h3>{title}</h3><p>{description}</p></div>
              <span className="workflow-step__mark">{index === 2 ? <ShieldCheck size={18} /> : <ArrowUpRight size={17} />}</span>
            </article>
          ))}
        </div>
      </section>

      <section className="control-section" id="privacy">
        <div className="control-visual">
          <div className="privacy-orbit privacy-orbit--one" />
          <div className="privacy-orbit privacy-orbit--two" />
          <div className="privacy-core"><Fingerprint size={36} /></div>
          <div className="privacy-tag privacy-tag--top"><LockKeyhole size={13} /> PRIVATE WORKSPACE</div>
          <div className="privacy-tag privacy-tag--bottom"><ShieldCheck size={13} /> HUMAN IN CONTROL</div>
        </div>
        <div className="control-copy">
          <span className="section-kicker">YOUR TRUST IS THE PRODUCT</span>
          <h2>AI should make you more powerful. <span>Never less in control.</span></h2>
          <p>Your ideas and brand deserve careful handling. Creator OS is being built around private workspaces, clear permissions and meaningful human approval.</p>
          <ul>
            <li><CheckCircle2 size={17} /> Your workspace is separated from other customers.</li>
            <li><CheckCircle2 size={17} /> AI prepares. You review and approve.</li>
            <li><CheckCircle2 size={17} /> Autonomous research is opt-in and permission-scoped.</li>
            <li><CheckCircle2 size={17} /> No automatic publishing or account changes by default.</li>
          </ul>
        </div>
      </section>

      <section className="closing-cta">
        <div className="closing-cta__glow" aria-hidden="true" />
        <span className="section-kicker">YOUR NEXT IDEA STARTS HERE</span>
        <h2>You don&apos;t need to be a content expert.<br /><span>You just need something to say.</span></h2>
        <p>Bring your ideas. Creator OS will help you shape the next step.</p>
        <Link href="/register" className="button button--hero">Create your private workspace <ArrowRight size={17} /></Link>
      </section>

      <footer className="landing-footer landing-footer--immersive">
        <Link href="/" className="brand-mark"><span className="brand-symbol"><Sparkles size={15} /></span><span>creator<span className="brand-light">OS</span></span></Link>
        <span>Created by Harshan Balakrishnan</span>
        <span>Build with intention. Create with confidence.</span>
      </footer>
    </main>
  );
}

import Link from "next/link";
import { ArrowRight, AudioLines, Fingerprint, Languages, ShieldCheck, Sparkles } from "lucide-react";

const features = [
  {
    icon: AudioLines,
    title: "Speak. Don't struggle to type.",
    description: "Describe your idea naturally and use a language that feels comfortable.",
  },
  {
    icon: Languages,
    title: "Built for more voices",
    description: "English, Sinhala and Tamil are the first language priorities.",
  },
  {
    icon: ShieldCheck,
    title: "Your work stays yours",
    description: "Privacy-first foundations, clear permissions and human approval.",
  },
];

export default function HomePage() {
  return (
    <main className="landing">
      <header className="landing-header">
        <Link href="/" className="brand-mark" aria-label="Creator OS home">
          <span className="brand-symbol">C</span>
          <span>creator<span className="brand-light">OS</span></span>
        </Link>
        <nav className="landing-nav" aria-label="Main navigation">
          <Link href="/login">Sign in</Link>
          <Link href="/register" className="button button--small">Get started <ArrowRight size={16} /></Link>
        </nav>
      </header>

      <section className="hero">
        <div className="hero-copy">
          <span className="eyebrow"><Sparkles size={14} /> A new way to create</span>
          <h1>Your ideas deserve<br /><span>a bigger voice.</span></h1>
          <p className="hero-lede">
            A creative operating system for people and businesses. Speak naturally, shape your
            ideas and stay in control of every post.
          </p>
          <div className="hero-actions">
            <Link href="/register" className="button">Start creating <ArrowRight size={18} /></Link>
            <Link href="/login" className="text-link">I already have an account</Link>
          </div>
          <div className="trust-line">
            <ShieldCheck size={16} />
            <span>Private by design. Human-approved by default.</span>
          </div>
        </div>
        <div className="hero-panel" aria-label="Creator OS voice composer preview">
          <div className="panel-top">
            <div className="panel-dots"><i /><i /><i /></div>
            <span>CREATOR STUDIO</span>
            <span className="panel-status"><span /> Ready</span>
          </div>
          <div className="panel-content">
            <span className="eyebrow">A simple starting point</span>
            <h2>What would you like to create today?</h2>
            <div className="voice-preview">
              <div className="voice-orb"><AudioLines size={24} /></div>
              <div>
                <strong>Just tell us your idea.</strong>
                <span>In English, සිංහල or தமிழ்.</span>
              </div>
            </div>
            <div className="preview-lines"><i /><i /><i /></div>
            <div className="preview-footer">
              <span><Fingerprint size={15} /> Your workspace is private</span>
              <span>01 / 03</span>
            </div>
          </div>
        </div>
      </section>

      <section className="feature-section">
        <div className="section-heading">
          <span className="eyebrow">Made for real people</span>
          <h2>Professional creation.<br />Without the complicated parts.</h2>
        </div>
        <div className="feature-grid">
          {features.map(({ icon: Icon, title, description }) => (
            <article className="feature-card" key={title}>
              <span className="feature-icon"><Icon size={21} /></span>
              <h3>{title}</h3>
              <p>{description}</p>
            </article>
          ))}
        </div>
      </section>
      <footer className="landing-footer">
        <span>Creator OS</span>
        <span>Created by Harshan Balakrishnan</span>
      </footer>
    </main>
  );
}

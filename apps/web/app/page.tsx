"use client";

import { useEffect, useState } from "react";

type IconName = "activity" | "arrow" | "calendar" | "clock" | "close" | "github" | "grid" | "inbox" | "info" | "link" | "lock" | "mail" | "menu" | "moon" | "shield" | "sparkles" | "tasks" | "telescope";

function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  const paths: Record<IconName, React.ReactNode> = {
    activity: <><path d="M3 12h4l3-8 4 16 3-8h4" /></>,
    arrow: <><path d="M5 12h14M12 5l7 7-7 7" /></>,
    calendar: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18" /></>,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    close: <><path d="m18 6-12 12M6 6l12 12" /></>,
    github: <><path d="M9 19c-4.3 1.4-4.3-2.5-6-3m12 6v-3.9a3.4 3.4 0 0 0-.9-2.7c3-.3 6.1-1.5 6.1-6.7a5.2 5.2 0 0 0-1.4-3.6 4.8 4.8 0 0 0-.1-3.6S17.5.9 14 3a13 13 0 0 0-7 0C3.5.9 2.3 1.5 2.3 1.5a4.8 4.8 0 0 0-.1 3.6A5.2 5.2 0 0 0 .8 8.7c0 5.2 3.1 6.4 6.1 6.7A3.4 3.4 0 0 0 6 18v4" transform="translate(2 0) scale(.83 1)" /></>,
    grid: <><rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" /><rect x="3" y="14" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" /></>,
    inbox: <><path d="M4 4h16l2 12v4H2v-4L4 4Z" /><path d="M2 14h5l2 3h6l2-3h5" /></>,
    info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h.01" /></>,
    link: <><path d="M10 13a5 5 0 0 0 7.1 0l3-3A5 5 0 0 0 13 2.9l-1.7 1.7" /><path d="M14 11a5 5 0 0 0-7.1 0l-3 3A5 5 0 0 0 11 21.1l1.7-1.7" /></>,
    lock: <><rect x="4" y="10" width="16" height="11" rx="2" /><path d="M8 10V7a4 4 0 1 1 8 0v3M12 14v3" /></>,
    mail: <><rect x="3" y="5" width="18" height="14" rx="2" /><path d="m3 7 9 6 9-6" /></>,
    menu: <><path d="M4 7h16M4 12h16M4 17h16" /></>,
    moon: <><path d="M20.8 14A8.5 8.5 0 0 1 10 3.2 8.5 8.5 0 1 0 20.8 14Z" /></>,
    shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /><path d="m9 12 2 2 4-4" /></>,
    sparkles: <><path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z" /><path d="m19 15 .9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z" /></>,
    tasks: <><rect x="4" y="3" width="16" height="18" rx="2" /><path d="M9 3.5h6M8 10h8M8 14h8M8 18h5" /></>,
    telescope: <><path d="m3 8 12-5 3 7-12 5-3-7Z" /><path d="m8 14 3 7M16 12l3 7M5 16l-2 4" /></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

const navItems: { label: string; icon: IconName; soon?: boolean }[] = [
  { label: "Overview", icon: "grid" },
  { label: "Inbox", icon: "inbox", soon: true },
  { label: "Briefings", icon: "calendar", soon: true },
  { label: "Tasks & deadlines", icon: "tasks", soon: true },
  { label: "Research watch", icon: "telescope", soon: true },
];
const sources: { name: string; detail: string; icon: IconName; category: string }[] = [
  { name: "Gmail", detail: "Important messages, opportunities and follow-ups", icon: "mail", category: "Google" },
  { name: "Google Calendar", detail: "Classes, events and upcoming deadlines", icon: "calendar", category: "Google" },
  { name: "GitHub", detail: "Updates from the projects you choose", icon: "github", category: "Developer" },
];

type DialogKind = "setup" | "Gmail" | "Google Calendar" | "GitHub";

const dialogText: Record<DialogKind, { eyebrow: string; title: string; copy: string; note: string }> = {
  setup: {
    eyebrow: "WORKSPACE SETUP",
    title: "Connect your tools, on your terms.",
    copy: "Salsabil will begin with read-only access. You will review every permission before an account is connected. Sending email, changing calendar events and placing calls will remain approval-gated.",
    note: "Authentication and encrypted token storage are being built before account connections are enabled.",
  },
  Gmail: {
    eyebrow: "GMAIL CONNECTION",
    title: "Your inbox stays private until you connect it.",
    copy: "The planned connection uses Google's read-only Gmail permissions to identify important messages, opportunities and follow-ups. Salsabil will not send, archive or delete email.",
    note: "Google sign-in is not enabled in this build. No access has been requested.",
  },
  "Google Calendar": {
    eyebrow: "CALENDAR CONNECTION",
    title: "Bring your schedule into focus.",
    copy: "The planned connection reads calendar events to identify classes, meetings and approaching deadlines. It will not create, edit or cancel events.",
    note: "Google sign-in is not enabled in this build. No access has been requested.",
  },
  GitHub: {
    eyebrow: "GITHUB CONNECTION",
    title: "Follow the work that matters.",
    copy: "You will be able to choose which repositories Salsabil monitors for releases, pull requests and project activity. Access will be limited to repositories you select.",
    note: "GitHub OAuth is not enabled in this build. No repository access has been requested.",
  },
};

function getDateLabel() {
  return new Intl.DateTimeFormat("en-NG", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "Africa/Lagos" }).format(new Date());
}

export default function Home() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [dialog, setDialog] = useState<DialogKind | null>(null);
  const [today, setToday] = useState("Your personal workspace");

  useEffect(() => { setToday(getDateLabel()); }, []);
  useEffect(() => {
    if (!dialog) return;
    const onKeyDown = (event: KeyboardEvent) => { if (event.key === "Escape") setDialog(null); };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [dialog]);

  return (
    <main className="app-shell">
      {menuOpen && <button className="mobile-scrim" aria-label="Close menu" onClick={() => setMenuOpen(false)} />}
      <aside className={"sidebar" + (menuOpen ? " sidebar-open" : "")} id="primary-navigation">
        <div className="sidebar-head">
          <a className="brand" href="#overview" onClick={() => setMenuOpen(false)} aria-label="Salsabil home">
            <span className="brand-mark">s</span><span className="brand-name">salsabil<span>.</span><small>PERSONAL INTELLIGENCE</small></span>
          </a>
          <button className="icon-button mobile-close" aria-label="Close navigation" onClick={() => setMenuOpen(false)}><Icon name="close" /></button>
        </div>
        <div className="workspace-switch"><span className="workspace-avatar">P</span><span><strong>Personal workspace</strong><small>Private environment</small></span><span className="switch-chevron">⌄</span></div>
        <div className="nav-caption">WORKSPACE</div>
        <nav className="nav-list" aria-label="Workspace navigation">
          {navItems.map((item, index) => <button key={item.label} className={"nav-item" + (index === 0 ? " active" : "")} type="button" disabled={index !== 0} aria-current={index === 0 ? "page" : undefined}><Icon name={item.icon} /><span>{item.label}</span>{item.soon && <small>SOON</small>}</button>)}
        </nav>
        <div className="nav-caption nav-gap">MANAGE</div>
        <nav className="nav-list" aria-label="Management navigation">
          <button className="nav-item" type="button" onClick={() => { setDialog("setup"); setMenuOpen(false); }}><Icon name="link" /><span>Connections</span></button>
          <button className="nav-item" type="button" disabled><Icon name="activity" /><span>Activity log</span><small>SOON</small></button>
        </nav>
        <div className="sidebar-bottom">
          <div className="privacy-tile"><span className="privacy-icon"><Icon name="shield" size={17} /></span><strong>Your data. Your control.</strong><p>Connections are opt-in. Sensitive actions require your approval.</p><button type="button" onClick={() => setDialog("setup")}>Explore privacy <Icon name="arrow" size={13} /></button></div>
          <div className="account-row"><span className="account-avatar">M</span><span><strong>Personal account</strong><small>Local preview</small></span><b>···</b></div>
        </div>
      </aside>

      <section className="main-column" id="overview">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" aria-label="Open navigation" aria-expanded={menuOpen} aria-controls="primary-navigation" onClick={() => setMenuOpen(true)}><Icon name="menu" size={20} /></button>
            <div className="breadcrumbs"><span>Workspace</span><b>/</b><strong>Overview</strong></div>
          </div>
          <div className="topbar-right"><span className="date-label"><Icon name="calendar" size={14} />{today}</span><span className="setup-pill"><i /> Setup mode</span><button className="icon-button notification-button" aria-label="Notifications are not connected"><span className="bell">♧</span></button></div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow"><i /> YOUR PERSONAL WORKSPACE</div><h1>Your day, <em>in focus.</em></h1><p>A quieter way to stay on top of the things that matter.</p></div>
            <span className="timezone"><Icon name="clock" size={14} /> AFRICA / LAGOS</span>
          </div>

          <section className="hero-card">
            <div className="hero-copy">
              <div className="hero-kicker"><Icon name="sparkles" size={14} /> YOUR PERSONAL AI CHIEF OF STAFF</div>
              <h2>Clarity for everything<br /><span>you&apos;re carrying.</span></h2>
              <p>Important emails, opportunities, research, deadlines and project updates — thoughtfully brought into one private space.</p>
              <div className="hero-actions"><button className="primary-button" onClick={() => setDialog("setup")}>Set up your workspace <Icon name="arrow" size={15} /></button><button className="quiet-button" onClick={() => setDialog("setup")}>How it works</button></div>
            </div>
            <div className="hero-art" aria-hidden="true">
              <div className="glow" /><div className="orbit orbit-a" /><div className="orbit orbit-b" />
              <div className="core"><span>s</span><i /></div>
              <div className="float-chip chip-mail"><Icon name="mail" size={16} /> Inbox</div>
              <div className="float-chip chip-calendar"><Icon name="calendar" size={16} /> Schedule</div>
              <div className="float-chip chip-shield"><Icon name="shield" size={16} /></div>
              <div className="art-caption">INTELLIGENCE, WITH YOU IN CONTROL</div>
            </div>
          </section>

          <section className="metrics" aria-label="Workspace status">
            <article className="metric-card"><div className="metric-top"><span className="metric-icon green"><Icon name="link" /></span><span>CONNECTED SOURCES</span><b>···</b></div><div className="metric-value">0 <small>/ 3</small></div><div className="metric-foot"><span>Nothing connected yet</span><i className="progress"><b /></i></div></article>
            <article className="metric-card"><div className="metric-top"><span className="metric-icon sand"><Icon name="calendar" /></span><span>DAILY BRIEFINGS</span><small className="inactive">Inactive</small></div><div className="metric-value word">Not scheduled</div><div className="metric-foot">Suggested: 08:00 and 20:00 WAT</div></article>
            <article className="metric-card"><div className="metric-top"><span className="metric-icon blue"><Icon name="shield" /></span><span>ACTION PROTECTION</span><small className="enabled">Enabled</small></div><div className="metric-value word">Approval first</div><div className="metric-foot">External actions stay gated</div></article>
          </section>

          <section className="content-grid">
            <article className="panel priorities">
              <div className="panel-head"><div><small>YOUR OVERVIEW</small><h3>Today&apos;s priorities</h3></div><span className="live-tag">LIVE VIEW</span></div>
              <div className="empty-state"><span className="empty-symbol"><Icon name="sparkles" size={22} /></span><h4>Your focus list starts here.</h4><p>Once your sources are connected, Salsabil will surface important messages, deadlines and follow-ups in one clear list.</p><button className="inline-action" onClick={() => setDialog("setup")}>See how setup works <Icon name="arrow" size={14} /></button></div>
              <div className="panel-foot"><span><i /> Private workspace</span><span>No source data loaded</span></div>
            </article>
            <article className="panel routine">
              <div className="panel-head"><div><small>A PROPOSED ROUTINE</small><h3>Daily rhythm</h3></div><span className="metric-icon sand"><Icon name="clock" /></span></div>
              <p className="routine-intro">A starting point for your briefings. Nothing is scheduled or active yet.</p>
              <div className="routine-row"><span className="routine-icon morning"><Icon name="sparkles" size={16} /></span><span className="routine-copy"><strong>Morning briefing</strong><small>Start the day with context</small></span><b>08:00 <small>WAT</small></b></div>
              <div className="routine-row"><span className="routine-icon evening"><Icon name="moon" size={16} /></span><span className="routine-copy"><strong>Evening review</strong><small>Close the loop on your day</small></span><b>20:00 <small>WAT</small></b></div>
              <div className="quiet-row"><span><Icon name="moon" size={13} /> Quiet hours</span><strong>22:00 – 07:00</strong></div>
              <div className="routine-note"><Icon name="info" size={13} /> Proposed defaults · Not enabled</div>
            </article>
          </section>

          <section className="sources-section" id="connections">
            <div className="section-heading"><div><small>BUILD YOUR CONTEXT</small><h3>Connect your sources</h3><p>Start with read-only access. Choose what Salsabil can see.</p></div><button className="outline-button" onClick={() => setDialog("setup")}>Connection guide <Icon name="arrow" size={14} /></button></div>
            <div className="source-grid">{sources.map((source) => <article className="source-card" key={source.name}><span className={"source-icon " + source.icon}><Icon name={source.icon} size={20} /></span><div className="source-body"><div className="source-title"><h4>{source.name}</h4><span>{source.category}</span></div><p>{source.detail}</p><div className="source-foot"><span><i /> Not connected</span><button onClick={() => setDialog(source.name as DialogKind)}>Details <Icon name="arrow" size={13} /></button></div></div></article>)}</div>
          </section>

          <section className="bottom-grid">
            <article className="panel activity-panel"><div className="panel-head"><div><small>YOUR WORKSPACE</small><h3>Recent activity</h3></div><span className="metric-icon blue"><Icon name="activity" /></span></div><div className="activity-empty"><span><Icon name="activity" size={17} /></span><div><strong>No activity to show</strong><small>Connection and briefing events will appear here.</small></div></div></article>
            <article className="panel privacy-panel"><span className="privacy-large"><Icon name="lock" size={19} /></span><div><small>BUILT AROUND YOUR CONSENT</small><h3>Nothing happens behind your back.</h3><p>Read access is opt-in. Sending email, changing events or placing calls will always need your approval.</p><button className="inline-action" onClick={() => setDialog("setup")}>Read our privacy principles <Icon name="arrow" size={14} /></button></div></article>
          </section>
          <footer className="page-footer"><span>© 2026 SALSABIL · OPEN-SOURCE PERSONAL INTELLIGENCE</span><span><i /> PRIVATE BY DEFAULT</span></footer>
        </div>
      </section>

      {dialog && <div className="dialog-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setDialog(null); }}><section className="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title" aria-describedby="dialog-copy"><button className="dialog-x icon-button" aria-label="Close dialog" onClick={() => setDialog(null)}><Icon name="close" /></button><span className="dialog-symbol"><Icon name="shield" size={21} /></span><small>{dialogText[dialog].eyebrow}</small><h2 id="dialog-title">{dialogText[dialog].title}</h2><p id="dialog-copy">{dialogText[dialog].copy}</p><div className="dialog-note"><Icon name="lock" size={15} />{dialogText[dialog].note}</div><button className="primary-button dialog-button" onClick={() => setDialog(null)}>Understood <Icon name="arrow" size={15} /></button></section></div>}
    </main>
  );
}

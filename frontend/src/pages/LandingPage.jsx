import React, { useState } from "react";
import { Link } from "react-router-dom";
import Wordmark from "../components/public/Wordmark";
import HeroAssembly from "../components/public/HeroAssembly";
import ScrollStory from "../components/public/ScrollStory";
import MiniReport from "../components/public/MiniReport";
import { DEMO_NOTICE, STANDARD_TEMPLATES } from "../components/public/catalogPreview";

const NAV = [
  ["Product", "#product"],
  ["How It Works", "#how-it-works"],
  ["Templates", "#templates"],
  ["Sample Reports", "#sample-report"],
];

export default function LandingPage({ authed = false, onLogout }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [selected, setSelected] = useState(0);
  const [page, setPage] = useState(0);
  const template = STANDARD_TEMPLATES[selected];
  const sheet = template.pages[page];
  const createHref = authed ? "/events/new" : "/signup";
  const studioHref = authed ? "/templates" : "/signin?next=%2Ftemplates";

  const chooseTemplate = (index) => {
    setSelected(index);
    setPage(0);
    document.getElementById("sample-report")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <div className="marketing">
      <header className="site-nav">
        <Link to="/" aria-label="EventScribe AI home"><Wordmark light /></Link>
        <button
          type="button"
          className="btn btn-secondary nav-toggle"
          aria-expanded={menuOpen}
          aria-controls="site-menu"
          onClick={() => setMenuOpen((open) => !open)}
        >
          {menuOpen ? "Close" : "Menu"}
        </button>
        <div id="site-menu" className={`nav-panel${menuOpen ? " is-open" : ""}`}>
          <nav className="site-links" aria-label="Product">
            {NAV.map(([label, href]) => (
              <a key={label} href={href} onClick={() => setMenuOpen(false)}>{label}</a>
            ))}
          </nav>
          <div className="site-actions">
            {authed ? (
              <>
                <Link to="/dashboard" className="btn btn-secondary" onClick={() => setMenuOpen(false)}>Dashboard</Link>
                <button type="button" className="btn btn-primary" onClick={onLogout}>Log out</button>
              </>
            ) : (
              <>
                <Link to="/signin" className="btn btn-secondary" onClick={() => setMenuOpen(false)}>Sign In</Link>
                <Link to="/signup" className="btn btn-primary" onClick={() => setMenuOpen(false)}>Get Started</Link>
              </>
            )}
          </div>
        </div>
      </header>

      <section className="hero-dark">
        <div className="hero-copy">
          <p className="eyebrow">Institutional documentation</p>
          <h1>From information to impact.</h1>
          <p className="hero-support-title">Every event. Professionally documented.</p>
          <p className="hero-lede">
            Turn event details, documents, attendance records, and feedback into verified, professionally formatted institutional reports.
          </p>
          <div className="hero-actions">
            <Link to={createHref} className="btn btn-primary">Create Your First Report</Link>
            <a href="#sample-report" className="btn btn-secondary">Explore Sample Report</a>
          </div>
        </div>
        <HeroAssembly />
      </section>

      <section className="band band-ivory" id="product">
        <div className="intro-grid">
          <div>
            <p className="eyebrow">Product</p>
            <h2>A report that can be checked against the file it came from.</h2>
          </div>
          <div className="intro-points">
            <article>
              <span>01</span>
              <h3>Fifteen standard templates</h3>
              <p>Academic, workshop, lab, seminar, conference, internship, visit, and executive outlines, each with its own sections.</p>
            </article>
            <article>
              <span>02</span>
              <h3>College format</h3>
              <p>Upload a DOCX, PDF, HTML, or TXT reference. DOCX keeps the most formatting. PDF and TXT contribute headings.</p>
            </article>
            <article>
              <span>03</span>
              <h3>Custom template</h3>
              <p>Write your own section list, then set type, alignment, spacing, margins, header, and footer.</p>
            </article>
          </div>
        </div>
      </section>

      <ScrollStory />

      <section className="band band-night">
        <div className="evidence-grid">
          <div>
            <p className="eyebrow">Evidence</p>
            <h2>The paragraph and the passage stay on the same page.</h2>
            <p className="band-intro">
              Citations point at an uploaded passage, a spreadsheet row, or a photograph. Missing facts stay missing.
            </p>
          </div>
          <div className="evidence-board">
            <article>
              <p className="proof-label">Report paragraph · demonstration</p>
              <q>The session was held in Seminar Hall B, as recorded in the programme brief.<sup>[1]</sup></q>
            </article>
            <article>
              <p className="proof-label">Source 1 · brochure</p>
              <p>Programme brief, venue line. Sample excerpt, not a live event.</p>
            </article>
            <article className="conflict-note">
              <p className="proof-label">Unresolved sample</p>
              <p>Profile date 12 March 2026. Brochure date 14 March 2026. Neither value is chosen until you review it.</p>
            </article>
          </div>
        </div>
      </section>

      <section className="band band-ivory analytics-editorial">
        <div>
          <p className="eyebrow">Analytics</p>
          <h2>Attendance and feedback, calculated from the sheets.</h2>
          <p className="band-intro">These bars are a labeled sample for the demonstration workshop. A live chart uses the uploaded attendance file and stays empty until that file exists.</p>
        </div>
        <div className="editorial-chart" aria-hidden="true">
          {[
            ["CSE", "46"],
            ["ECE", "31"],
            ["ME", "22"],
            ["Civil", "14"],
          ].map(([name, count]) => (
            <div key={name}>
              <b style={{ height: `${Number(count) * 2}px` }} />
              <span>{count}</span>
              <em>{name}</em>
            </div>
          ))}
        </div>
      </section>

      <section className="band band-gallery" id="templates">
        <div className="gallery-head">
          <div>
            <p className="eyebrow">Templates</p>
            <h2>Fifteen outlines, each with its own page.</h2>
            <p className="band-intro">Select a template to open its demonstration pages. The sentences are previews, not a generated report.</p>
          </div>
          <Link to={studioHref} className="btn btn-secondary">Open Template Studio</Link>
        </div>
        <div className="template-gallery">
          {STANDARD_TEMPLATES.map((item, index) => (
            <button
              key={item.name}
              type="button"
              className={`template-pick${index === selected ? " is-selected" : ""}`}
              onClick={() => chooseTemplate(index)}
            >
              <MiniReport template={item} quiet />
              <small>{item.name}</small>
            </button>
          ))}
        </div>
      </section>

      <section className="band band-ivory" id="sample-report">
        <p className="eyebrow">Sample report</p>
        <h2>{template.name}</h2>
        <p className="band-intro">{template.note}</p>
        <div className="sample-reader">
          <div>
            <p className="demo-flag">{DEMO_NOTICE}</p>
            <p className="page-count">Page {page + 1} of {template.pages.length}</p>
            <div className="sample-controls">
              <button type="button" className="btn btn-secondary" onClick={() => setPage((value) => Math.max(0, value - 1))} disabled={page === 0}>Previous page</button>
              <button type="button" className="btn btn-secondary" onClick={() => setPage((value) => Math.min(template.pages.length - 1, value + 1))} disabled={page === template.pages.length - 1}>Next page</button>
            </div>
          </div>
          <article className="sample-sheet" style={{ fontFamily: template.font }}>
            <header>
              <em>Department of Computer Science · demonstration</em>
              <h3>{sheet.kind === "cover" ? template.name : sheet.blocks[0]?.title}</h3>
            </header>
            {sheet.kind === "cover" ? (
              <>
                <p className="sheet-lead">{DEMO_NOTICE}</p>
                <p>Research Writing Workshop · 12 March 2026 · Seminar Hall B. A generated report replaces this page with the event you select.</p>
                <table className="sheet-table">
                  <thead><tr><th>Section</th><th>In this template</th></tr></thead>
                  <tbody>
                    {template.sections.slice(0, 4).map((title) => (
                      <tr key={title}><td>{title}</td><td>Demonstration</td></tr>
                    ))}
                  </tbody>
                </table>
              </>
            ) : (
              sheet.blocks.map((block) => (
                <section key={block.title}>
                  <h4>{block.title}</h4>
                  <p>{block.body}</p>
                </section>
              ))
            )}
            <footer><span>Demonstration</span><span>{page + 1}</span></footer>
          </article>
        </div>
      </section>

      <section className="closing">
        <p className="eyebrow">Begin</p>
        <h2>Start from the records you already have.</h2>
        <Link to={createHref} className="btn btn-primary">Start Creating Reports</Link>
      </section>

      <footer className="site-footer">
        <div>
          <Wordmark light />
          <p>EventScribe AI prepares institutional reports from event details and uploaded documents, then keeps formatting and export in the same document.</p>
        </div>
        <div>
          <strong>Product</strong>
          {NAV.map(([label, href]) => <a key={label} href={href}>{label}</a>)}
        </div>
        <div>
          <strong>Supported files</strong>
          <p>PDF, DOCX, TXT, HTML, CSV, XLSX, JPG, and PNG. Scanned pages without a text layer are not read.</p>
        </div>
      </footer>
    </div>
  );
}

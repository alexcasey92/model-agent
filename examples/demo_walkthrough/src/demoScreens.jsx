import { useState } from "react";
import {
  AGENT_CHAIN_NODES,
  SYNTHETIC_ATTACH_CHART,
  SYNTHETIC_EBITDA_CHART,
  SYNTHETIC_REVENUE_CHART,
  SYNTHETIC_RULE40_CHART,
} from "./demoContent";
import {
  InteractiveComboChart,
  InteractiveGroupedBarChart,
  InteractiveLineChart,
  InteractiveSingleLineChart,
} from "./demoCharts";
import { AgentChainDiagram, ChartCard, Reveal } from "./demoUi";

function IntroScreen({ elapsed }) {
  const [hoveredNodeId, setHoveredNodeId] = useState(null);
  const order = AGENT_CHAIN_NODES.map((node) => node.id);
  const autoIndex = Math.min(order.length - 1, Math.floor(elapsed / 760));
  const activeNodeId = hoveredNodeId || order[autoIndex];
  const activeNode = AGENT_CHAIN_NODES.find((node) => node.id === activeNodeId) || AGENT_CHAIN_NODES[0];

  const principles = [
    {
      label: "Specialized agents",
      value: "Planner, auditor, analyst, builder, and adversarial audit each own a distinct job.",
      delay: 120,
    },
    {
      label: "Human control",
      value: "Approval is an explicit gate. Build and audit cannot move forward on silent reinterpretation.",
      delay: 220,
    },
    {
      label: "Decision package",
      value: "The answer, the evidence, the approvals, and the audit trail travel together.",
      delay: 320,
    },
  ];

  return (
    <div className="iwf-screen-grid iwf-screen-grid-overview">
      <section className="iwf-card iwf-card-hero iwf-card-overview">
        <div className="iwf-eyebrow">Governed workflow overview</div>
        <h2>From seller assumptions to leadership-ready judgment.</h2>
        <p>
          This is not an agent demo reel. It is a governed decision workflow: specialists surface risk, human reviewers lock judgment, and
          an independent audit clears the final package before leadership sees it.
        </p>
        <div className="iwf-summary-strip">
          <span>Specialized agents with clear ownership</span>
          <span>Approval required to proceed</span>
          <span>Independent audit before handoff</span>
        </div>

        <div className="iwf-metric-grid iwf-overview-kpis">
          <Reveal elapsed={elapsed} delay={120}>
            <div className="iwf-metric-card">
              <div className="iwf-metric-label">Governed handoffs</div>
              <div className="iwf-metric-value">8</div>
            </div>
          </Reveal>
          <Reveal elapsed={elapsed} delay={200}>
            <div className="iwf-metric-card">
              <div className="iwf-metric-label">Human approval gates</div>
              <div className="iwf-metric-value">2</div>
            </div>
          </Reveal>
          <Reveal elapsed={elapsed} delay={280}>
            <div className="iwf-metric-card">
              <div className="iwf-metric-label">Independent release audit</div>
              <div className="iwf-metric-value">1</div>
            </div>
          </Reveal>
        </div>

        <div className="iwf-overview-panel">
          <AgentChainDiagram
            activeNodeId={activeNodeId}
            onNodeEnter={setHoveredNodeId}
            onNodeLeave={() => setHoveredNodeId(null)}
          />
          <div
            className={`iwf-overview-tooltip${activeNode.x > 1030 ? " is-right" : ""}`}
            style={{
              left: `${(activeNode.x / 1280) * 100}%`,
              top: `${(activeNode.y / 430) * 100}%`,
            }}
          >
            <div className="iwf-overview-tooltip-role">{activeNode.role}</div>
            <div className="iwf-overview-tooltip-label">{activeNode.label}</div>
            <div className="iwf-overview-tooltip-owner">{activeNode.owner}</div>
          </div>
        </div>
      </section>

      <section className="iwf-card">
        <div className="iwf-section-title">Selected role</div>
        <div className="iwf-overview-detail">
          <div className="iwf-overview-detail-kicker">{activeNode.role}</div>
          <h3>{activeNode.label}</h3>
          <p>{activeNode.detail}</p>
        </div>

        <div className="iwf-metric-grid iwf-metric-grid-tight">
          <div className="iwf-metric-card">
            <div className="iwf-metric-label">Owner</div>
            <div className="iwf-metric-value iwf-metric-value-lg">{activeNode.owner}</div>
          </div>
          <div className="iwf-metric-card">
            <div className="iwf-metric-label">Hands off to</div>
            <div className="iwf-metric-value iwf-metric-value-lg">{activeNode.next}</div>
          </div>
        </div>

        <div className="iwf-callout">{activeNode.value}</div>

        <div className="iwf-step-list">
          {principles.map((item) => (
            <Reveal key={item.label} elapsed={elapsed} delay={item.delay}>
              <div className="iwf-step-row">
                <div className="iwf-step-badge">{item.label}</div>
                <div className="iwf-step-copy">{item.value}</div>
              </div>
            </Reveal>
          ))}
        </div>

        <Reveal elapsed={elapsed} delay={520}>
          <div className="iwf-callout">
            Next, one synthetic diligence packet moves through this same governed spine from intake to leadership package.
          </div>
        </Reveal>
      </section>
    </div>
  );
}

function DealScreen({ elapsed }) {
  const files = [
    { label: "Seller model", name: "seller_model_gs.xlsx", meta: "30 tabs | tier 1 workbook", delay: 120 },
    { label: "Customer cube", name: "customer_cube_export.csv", meta: "147,291 rows | 18 months", delay: 220 },
    { label: "Forecast memo", name: "gs_forecast_memo.pdf", meta: "32 pages | management framing", delay: 320 },
    { label: "VDR index", name: "data_room_index.xlsx", meta: "File manifest and owner map", delay: 420 },
  ];

  const whyItMatters = [
    { label: "Structured intake", value: "Inputs are staged once, with lineage preserved.", delay: 140 },
    { label: "No repackaging", value: "The planner sees the same raw packet Corp Dev receives.", delay: 220 },
    { label: "Both tracks present", value: "Workbook and customer evidence can be routed together.", delay: 300 },
    { label: "Decision ready", value: "The system starts from source materials, not a polished story.", delay: 380 },
  ];

  return (
    <div className="iwf-screen-grid">
      <section className="iwf-card iwf-card-hero">
        <div className="iwf-eyebrow">Deal intake</div>
        <h2>The workflow starts with the raw packet, not a polished narrative.</h2>
        <p>
          Corp Dev gets the same materials it always gets: a seller model, customer-level evidence, and management framing. The difference
          is that lineage stays intact and the packet enters a governed workflow immediately.
        </p>
        <div className="iwf-summary-strip">
          <span>Seller model included</span>
          <span>Customer evidence available</span>
          <span>Lineage preserved at intake</span>
        </div>
        <div className="iwf-metric-grid">
          {whyItMatters.map((item) => (
            <Reveal key={item.label} elapsed={elapsed} delay={item.delay}>
              <div className="iwf-metric-card">
                <div className="iwf-metric-label">{item.label}</div>
                <div className="iwf-metric-value iwf-metric-value-lg">{item.value}</div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="iwf-card">
        <div className="iwf-section-title">Files staged for review</div>
        <div className="iwf-list">
          {files.map((file) => (
            <Reveal key={file.name} elapsed={elapsed} delay={file.delay}>
              <div className="iwf-list-row">
                <div>
                  <div className="iwf-list-label">{file.label}</div>
                  <div className="iwf-list-name">{file.name}</div>
                </div>
                <div className="iwf-list-meta">{file.meta}</div>
              </div>
            </Reveal>
          ))}
        </div>
        <Reveal elapsed={elapsed} delay={520}>
          <div className="iwf-callout">
            This matters because the workflow begins from the evidence set itself. Nothing is lost in translation before the first judgment is
            made.
          </div>
        </Reveal>
      </section>
    </div>
  );
}

function PlannerScreen({ elapsed }) {
  const cards = [
    { label: "Economic archetype", value: "Payments and deposits", delay: 100 },
    { label: "Input tier", value: "Tier 1 seller model", delay: 180 },
    { label: "Calendar logic", value: "August to July bridge", delay: 260 },
    { label: "Cross-sell base", value: "[Core Product] US installed base", delay: 340 },
  ];

  const agents = [
    { label: "Phase 0", value: "Interrogate the workbook before modeling starts.", delay: 140 },
    { label: "Phase 0.5", value: "Calibrate assumptions from customer evidence.", delay: 220 },
    { label: "Phase 1", value: "Build only from approved assumptions.", delay: 300 },
    { label: "Phase 3", value: "Audit independently before leadership handoff.", delay: 380 },
  ];

  return (
    <div className="iwf-screen-grid">
      <section className="iwf-card">
        <div className="iwf-section-title">Planner determinations</div>
        <div className="iwf-metric-grid">
          {cards.map((card) => (
            <Reveal key={card.label} elapsed={elapsed} delay={card.delay}>
              <div className="iwf-metric-card">
                <div className="iwf-metric-label">{card.label}</div>
                <div className="iwf-metric-value iwf-metric-value-lg">{card.value}</div>
              </div>
            </Reveal>
          ))}
        </div>
        <Reveal elapsed={elapsed} delay={440}>
          <div className="iwf-callout">
            The planner narrows ambiguity before any specialist begins. That is what keeps the rest of the workflow coherent.
          </div>
        </Reveal>
      </section>

      <div className="iwf-stack">
        <section className="iwf-card">
          <div className="iwf-section-title">Execution spine</div>
          <div className="iwf-step-list">
            {agents.map((agent) => (
              <Reveal key={agent.label} elapsed={elapsed} delay={agent.delay}>
                <div className="iwf-step-row">
                  <div className="iwf-step-badge">{agent.label}</div>
                  <div className="iwf-step-copy">{agent.value}</div>
                </div>
              </Reveal>
            ))}
          </div>
        </section>

        <ChartCard
          elapsed={elapsed}
          delay={500}
          eyebrow="Seller story snapshot"
          title="Synthetic revenue quality view"
          insight="Leadership takeaway: the reported growth story still needs calibration before it informs the build."
          caption="Synthetic chart data keeps the finance-native shape without exposing any real deal numbers."
        >
          <InteractiveLineChart labels={SYNTHETIC_REVENUE_CHART.labels} series={SYNTHETIC_REVENUE_CHART.series} format="currency" />
        </ChartCard>
      </div>
    </div>
  );
}

function Phase0Screen({ elapsed }) {
  const evidence = [
    { label: "Workbook scan", text: "30 tabs mapped and 4,218 formulas profiled.", tone: "info", delay: 100 },
    { label: "Dependency check", text: "12 cross-tab dependency chains reconciled.", tone: "neutral", delay: 180 },
    { label: "Contradiction", text: "Logo attrition and balance decay disagree materially.", tone: "critical", delay: 280 },
    { label: "Assumption risk", text: "Treasury attach is modeled at a flat 100 percent.", tone: "critical", delay: 380 },
    { label: "Calibration signal", text: "Customer evidence points closer to 23 percent attach.", tone: "warning", delay: 480 },
    { label: "Decision prep", text: "A severity-ranked risk register is assembled for manager review.", tone: "info", delay: 580 },
  ];

  const findings = [
    { label: "Critical risks", value: "3", delay: 140 },
    { label: "High risks", value: "5", delay: 220 },
    { label: "Disconnected assumptions", value: "2", delay: 300 },
    { label: "Highest risk", value: "Treasury attach", delay: 380 },
  ];

  return (
    <div className="iwf-screen-grid">
      <section className="iwf-card">
        <div className="iwf-section-title">Interrogation trace</div>
        <div className="iwf-evidence-feed">
          {evidence.map((item) => (
            <Reveal key={item.text} elapsed={elapsed} delay={item.delay}>
              <div className={`iwf-evidence-row tone-${item.tone}`}>
                <div className="iwf-evidence-tag">{item.label}</div>
                <div className="iwf-evidence-copy">{item.text}</div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="iwf-card">
        <div className="iwf-section-title">What changes the decision basis</div>
        <div className="iwf-metric-grid iwf-metric-grid-tight">
          {findings.map((finding) => (
            <Reveal key={finding.label} elapsed={elapsed} delay={finding.delay}>
              <div className="iwf-metric-card">
                <div className="iwf-metric-label">{finding.label}</div>
                <div className="iwf-metric-value">{finding.value}</div>
              </div>
            </Reveal>
          ))}
        </div>
        <Reveal elapsed={elapsed} delay={500}>
          <div className="iwf-callout iwf-callout-critical">
            The system is not merely parsing the workbook. It is exposing contradictions that would otherwise pass straight into the build.
          </div>
        </Reveal>
        <Reveal elapsed={elapsed} delay={620}>
          <div className="iwf-pill-row">
            <span className="iwf-pill">risk_register_draft.md</span>
            <span className="iwf-pill">assumption_flags.xlsx</span>
            <span className="iwf-pill">owner_map.md</span>
          </div>
        </Reveal>
      </section>
    </div>
  );
}

function Phase05Screen({ elapsed }) {
  const steps = [
    { name: "Profile", detail: "Cube schema and field quality are profiled.", delay: 100 },
    { name: "Segment", detail: "SMB, mid-market, and enterprise cohorts are separated.", delay: 180 },
    { name: "Retention", detail: "M12 retention and decay curves are derived from observed behavior.", delay: 260 },
    { name: "Unit economics", detail: "ARPC and lifetime value are reconstructed from customer evidence.", delay: 340 },
    { name: "Concentration", detail: "Revenue dependence on the top customer cohort is measured.", delay: 420 },
    { name: "Output bundle", detail: "Calibration outputs are packaged for the review gate.", delay: 500 },
  ];

  const stats = [
    { label: "M12 retention", value: "78.3%", delay: 160 },
    { label: "Pooled ARPC", value: "$142/mo", delay: 240 },
    { label: "LTV-36", value: "$4,108", delay: 320 },
    { label: "Top-10 mix", value: "34%", delay: 400 },
  ];

  return (
    <div className="iwf-screen-grid">
      <section className="iwf-card">
        <div className="iwf-section-title">Customer evidence calibration</div>
        <div className="iwf-step-list">
          {steps.map((step, index) => (
            <Reveal key={step.name} elapsed={elapsed} delay={step.delay}>
              <div className="iwf-pipeline-row">
                <div className="iwf-pipeline-index">{index + 1}</div>
                <div>
                  <div className="iwf-list-name">{step.name}</div>
                  <div className="iwf-list-meta iwf-list-meta-left">{step.detail}</div>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="iwf-card">
        <div className="iwf-section-title">Calibration outputs</div>
        <div className="iwf-metric-grid iwf-metric-grid-tight">
          {stats.map((stat) => (
            <Reveal key={stat.label} elapsed={elapsed} delay={stat.delay}>
              <div className="iwf-metric-card">
                <div className="iwf-metric-label">{stat.label}</div>
                <div className="iwf-metric-value">{stat.value}</div>
              </div>
            </Reveal>
          ))}
        </div>
        <Reveal elapsed={elapsed} delay={500}>
          <div className="iwf-callout">
            Customer evidence now constrains the decision. It does not sit in an appendix waiting to be ignored.
          </div>
        </Reveal>
        <Reveal elapsed={elapsed} delay={620}>
          <div className="iwf-pill-row">
            <span className="iwf-pill">cube_profile.json</span>
            <span className="iwf-pill">calibration.xlsx</span>
            <span className="iwf-pill">cube_analysis_report.md</span>
          </div>
        </Reveal>
      </section>
    </div>
  );
}

function GateScreen({ elapsed }) {
  const decisions = [
    { text: "Treasury attach overridden from 100 percent to 23 percent.", delay: 100 },
    { text: "Cube-derived churn replaces the seller attrition curve.", delay: 180 },
    { text: "Cross-sell base is constrained to the approved install base.", delay: 260 },
    { text: "Builder and audit are both authorized on the same locked packet.", delay: 340 },
  ];

  return (
    <div className="iwf-screen-grid">
      <section className="iwf-card iwf-card-gate">
        <div className="iwf-section-title">Manager review packet</div>
        <h3>Human approval is a control point, not a formality.</h3>
        <p className="iwf-support-copy">
          This is where analysis turns into explicit judgment. Those decisions become the reviewed basis for both the build and the
          independent audit.
        </p>
        <div className="iwf-step-list">
          {decisions.map((item) => (
            <Reveal key={item.text} elapsed={elapsed} delay={item.delay}>
              <div className="iwf-review-row">
                <span className="iwf-review-dot" />
                <span>{item.text}</span>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <div className="iwf-stack">
        <section className="iwf-card">
          <div className="iwf-section-title">Approved decision packet</div>
          <div className="iwf-approval-box">
            <div className="iwf-approval-header">
              <span className="iwf-chip">Approved assumptions</span>
              <span className="iwf-chip iwf-chip-muted">Shared downstream basis</span>
            </div>
            <Reveal elapsed={elapsed} delay={220}>
              <div className="iwf-metric-grid iwf-metric-grid-tight">
                <div className="iwf-metric-card">
                  <div className="iwf-metric-label">Approved by</div>
                  <div className="iwf-metric-value iwf-metric-value-lg">Corp Dev manager</div>
                </div>
                <div className="iwf-metric-card">
                  <div className="iwf-metric-label">Recipients</div>
                  <div className="iwf-metric-value iwf-metric-value-lg">Builder and audit</div>
                </div>
              </div>
            </Reveal>
            <Reveal elapsed={elapsed} delay={360}>
              <div className="iwf-callout">
                No downstream agent can silently reinterpret the assumptions after this point. The build is anchored to a reviewed decision
                packet.
              </div>
            </Reveal>
          </div>
        </section>

        <ChartCard
          elapsed={elapsed}
          delay={440}
          eyebrow="Evidence behind the override"
          title="Observed attach replaces a flat seller default"
          insight="Leadership takeaway: the mid-market attach assumption falls 77 points when grounded in customer evidence."
          caption="Synthetic and interactive, but intentionally clear: the build follows observed behavior instead of a flat 100 percent assumption."
        >
          <InteractiveGroupedBarChart
            labels={SYNTHETIC_ATTACH_CHART.labels}
            series={SYNTHETIC_ATTACH_CHART.series}
            format="percent"
            defaultIndex={1}
          />
        </ChartCard>
      </div>
    </div>
  );
}

function Phase1Screen({ elapsed }) {
  const tabs = ["Control", "Synergy", "Integration", "EVP P&L", "DCF"];
  const tableRows = [
    { label: "Cross-sell penetration", base: "1.2%", upside: "1.4%", stretch: "1.7%", delay: 140 },
    { label: "Treasury attach", base: "23%", upside: "25%", stretch: "28%", delay: 220 },
    { label: "Integration costs", base: "$5.0m", upside: "$5.0m", stretch: "$6.2m", delay: 300 },
    { label: "Integrity checks", base: "Passed", upside: "Passed", stretch: "Passed", delay: 380 },
  ];

  return (
    <div className="iwf-screen-grid">
      <section className="iwf-card iwf-card-spreadsheet">
        <div className="iwf-sheet-topbar">
          <div>
            <div className="iwf-section-title">Model build</div>
            <div className="iwf-list-name">acquirer_model_v1.xlsx</div>
          </div>
          <span className="iwf-chip">Scenario-ready</span>
        </div>

        <div className="iwf-tab-row">
          {tabs.map((tab, index) => (
            <div key={tab} className={`iwf-tab${index === 1 ? " is-active" : ""}`}>
              {tab}
            </div>
          ))}
        </div>

        <div className="iwf-sheet-table">
          <div className="iwf-sheet-header">
            <span>Driver</span>
            <span>Base</span>
            <span>Upside</span>
            <span>Stretch</span>
          </div>
          {tableRows.map((row) => (
            <Reveal key={row.label} elapsed={elapsed} delay={row.delay}>
              <div className="iwf-sheet-row">
                <span>{row.label}</span>
                <span>{row.base}</span>
                <span>{row.upside}</span>
                <span>{row.stretch}</span>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="iwf-card">
        <div className="iwf-section-title">Why the build is reviewable</div>
        <div className="iwf-step-list">
          <Reveal elapsed={elapsed} delay={140}>
            <div className="iwf-step-row">
              <div className="iwf-step-badge">Inputs</div>
              <div className="iwf-step-copy">Only approved assumptions flow into scenario controls.</div>
            </div>
          </Reveal>
          <Reveal elapsed={elapsed} delay={220}>
            <div className="iwf-step-row">
              <div className="iwf-step-badge">Checks</div>
              <div className="iwf-step-copy">Integrity tests remain visible while the builder works.</div>
            </div>
          </Reveal>
          <Reveal elapsed={elapsed} delay={300}>
            <div className="iwf-step-row">
              <div className="iwf-step-badge">Outputs</div>
              <div className="iwf-step-copy">The workbook is structured for executive review, not only for calculation.</div>
            </div>
          </Reveal>
        </div>
        <Reveal elapsed={elapsed} delay={420}>
          <div className="iwf-callout">
            The build is trustworthy because the approved basis is visible inside the model, not hidden in a side conversation.
          </div>
        </Reveal>
      </section>
    </div>
  );
}

function Phase3Screen({ elapsed }) {
  const checks = [
    { label: "Sign conventions verified across the package.", tone: "info", delay: 100 },
    { label: "Bridge logic reconciles across operating tabs.", tone: "info", delay: 180 },
    { label: "Terminal value remains inside policy bounds.", tone: "info", delay: 260 },
    { label: "Downside sensitivity is missing one live connection.", tone: "critical", delay: 340 },
    { label: "Builder receives a targeted patch request before release.", tone: "warning", delay: 420 },
  ];

  const verdict = [
    { label: "Checks run", value: "17", delay: 140 },
    { label: "Blocking issues", value: "1", delay: 220 },
    { label: "Release status", value: "Held", delay: 300 },
    { label: "Fix owner", value: "Builder", delay: 380 },
  ];

  return (
    <div className="iwf-screen-grid">
      <section className="iwf-card">
        <div className="iwf-section-title">Independent audit queue</div>
        <div className="iwf-step-list">
          {checks.map((check) => (
            <Reveal key={check.label} elapsed={elapsed} delay={check.delay}>
              <div className={`iwf-audit-row tone-${check.tone}`}>
                <span className="iwf-audit-bar" />
                <span>{check.label}</span>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="iwf-card">
        <div className="iwf-section-title">Audit verdict</div>
        <div className="iwf-metric-grid iwf-metric-grid-tight">
          {verdict.map((item) => (
            <Reveal key={item.label} elapsed={elapsed} delay={item.delay}>
              <div className="iwf-metric-card">
                <div className="iwf-metric-label">{item.label}</div>
                <div className="iwf-metric-value">{item.value}</div>
              </div>
            </Reveal>
          ))}
        </div>
        <Reveal elapsed={elapsed} delay={480}>
          <div className="iwf-callout iwf-callout-critical">
            The audit blocks release until the downside case is fully wired. That is the point of independent review.
          </div>
        </Reveal>
        <Reveal elapsed={elapsed} delay={620}>
          <div className="iwf-callout iwf-callout-warning">
            This is what makes the workflow credible in front of leadership: the audit is independent, specific, and able to stop the handoff.
          </div>
        </Reveal>
      </section>
    </div>
  );
}

function OutputScreen({ elapsed }) {
  const metrics = [
    { label: "Critical seller risks surfaced", value: "3", delay: 120 },
    { label: "Attach corrected", value: "100% -> 23%", delay: 200 },
    { label: "Human approval gates", value: "2", delay: 280 },
    { label: "Audit issues caught before release", value: "1 high", delay: 360 },
  ];

  const deliverables = [
    { label: "Leadership model", file: "acquirer_model_final.xlsx", delay: 160 },
    { label: "Risk register", file: "risk_register_final.md", delay: 240 },
    { label: "Calibration package", file: "calibration.xlsx", delay: 320 },
    { label: "Executive summary", file: "executive_summary.md", delay: 400 },
  ];

  return (
    <div className="iwf-screen-grid">
      <section className="iwf-card iwf-card-hero">
        <div className="iwf-eyebrow">Leadership package</div>
        <h2>The decision lands as an answer, not a black box.</h2>
        <p>
          Leadership receives a calibrated recommendation, the key shifts from the seller case, the approval record, and the audit status in
          one reviewable package.
        </p>

        <Reveal elapsed={elapsed} delay={120}>
          <div className="iwf-recommendation-card">
            <div className="iwf-recommendation-label">Leadership recommendation</div>
            <div className="iwf-recommendation-title">Proceed on the calibrated base case, not the seller case.</div>
            <p>
              Cross-sell is materially lower than the seller framing implied, the downside case is fully wired, and the package is ready for
              executive review with assumptions locked and audited.
            </p>
          </div>
        </Reveal>

        <div className="iwf-step-list">
          <Reveal elapsed={elapsed} delay={220}>
            <div className="iwf-step-row">
              <div className="iwf-step-badge">Changed</div>
              <div className="iwf-step-copy">The workflow corrected the economic story before the model was finalized.</div>
            </div>
          </Reveal>
          <Reveal elapsed={elapsed} delay={300}>
            <div className="iwf-step-row">
              <div className="iwf-step-badge">Trusted</div>
              <div className="iwf-step-copy">Human approvals and an independent audit now travel with the answer.</div>
            </div>
          </Reveal>
          <Reveal elapsed={elapsed} delay={380}>
            <div className="iwf-step-row">
              <div className="iwf-step-badge">Ready</div>
              <div className="iwf-step-copy">Leadership can review the calibrated case without reconstructing how it was produced.</div>
            </div>
          </Reveal>
        </div>

        <div className="iwf-metric-grid iwf-output-metrics">
          {metrics.map((metric) => (
            <Reveal key={metric.label} elapsed={elapsed} delay={metric.delay}>
              <div className="iwf-metric-card">
                <div className="iwf-metric-label">{metric.label}</div>
                <div className="iwf-metric-value">{metric.value}</div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <div className="iwf-stack">
        <section className="iwf-card">
          <div className="iwf-section-title">Packet contents</div>
          <div className="iwf-list">
            {deliverables.map((output) => (
              <Reveal key={output.file} elapsed={elapsed} delay={output.delay}>
                <div className="iwf-list-row">
                  <div>
                    <div className="iwf-list-label">{output.label}</div>
                    <div className="iwf-list-name">{output.file}</div>
                  </div>
                  <span className="iwf-chip">Ready</span>
                </div>
              </Reveal>
            ))}
          </div>
        </section>

        <div className="iwf-dual-charts">
          <ChartCard
            elapsed={elapsed}
            delay={440}
            eyebrow="Forecast evidence"
            title="EBITDA and margin view"
            insight="Leadership takeaway: EBITDA turns positive by FY26E on the calibrated path."
            caption="Synthetic but finance-native: the current trough, the forecast path, and the margin turn are visible in one view."
          >
            <InteractiveComboChart
              labels={SYNTHETIC_EBITDA_CHART.labels}
              actual={SYNTHETIC_EBITDA_CHART.actual}
              forecast={SYNTHETIC_EBITDA_CHART.forecast}
              margin={SYNTHETIC_EBITDA_CHART.margin}
            />
          </ChartCard>
          <ChartCard
            elapsed={elapsed}
            delay={520}
            eyebrow="Operating quality"
            title="Rule of 40 proof point"
            insight="Leadership takeaway: the operating profile stays above the threshold once calibrated."
            caption="A clean synthetic signal that leadership can scan quickly without reusing any sensitive deal visual."
          >
            <InteractiveSingleLineChart labels={SYNTHETIC_RULE40_CHART.labels} values={SYNTHETIC_RULE40_CHART.values} format="percent" />
          </ChartCard>
        </div>
      </div>
    </div>
  );
}

export const SCREENS = {
  overview: IntroScreen,
  deal: DealScreen,
  planner: PlannerScreen,
  phase0: Phase0Screen,
  phase05: Phase05Screen,
  gate1: GateScreen,
  phase1: Phase1Screen,
  phase3: Phase3Screen,
  output: OutputScreen,
};

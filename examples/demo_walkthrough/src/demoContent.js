export const DEFAULT_PHASE_DURATION = 5400;
export const LOOP_DELAY = 1800;

export const PHASES = [
  {
    id: "overview",
    label: "Governed workflow overview",
    badge: "Overview",
    icon: "overview",
    subtitle: "Show how a planner coordinates specialists without hiding human judgment.",
    question: "How do specialized agents stay coordinated without turning into a black box?",
    outcome: "A visible orchestration spine with explicit approval and audit control.",
    duration: 6200,
  },
  {
    id: "deal",
    label: "New deal intake",
    badge: "Intake",
    icon: "deal",
    subtitle: "A raw diligence packet enters with source lineage intact.",
    question: "What exactly enters the system before any interpretation begins?",
    outcome: "The seller model, customer evidence, and management framing are staged together.",
    duration: 4600,
  },
  {
    id: "planner",
    label: "Planner session",
    badge: "Planner",
    icon: "planner",
    subtitle: "Classify the deal and route the right specialist work.",
    question: "What work should happen, in what order, and on what basis?",
    outcome: "The planner locks the execution spine before specialists begin.",
    duration: 5000,
  },
  {
    id: "phase0",
    label: "Phase 0 interrogation",
    badge: "Auditor",
    icon: "phase0",
    subtitle: "Challenge seller assumptions before the build begins.",
    question: "Which assumptions are unsafe to carry into the build?",
    outcome: "Contradictions and weak seller logic are turned into explicit risks.",
    duration: 5200,
  },
  {
    id: "phase05",
    label: "Phase 0.5 calibration",
    badge: "Analyst",
    icon: "phase05",
    subtitle: "Use customer evidence to calibrate the model basis.",
    question: "What does customer-level evidence imply instead of management narrative?",
    outcome: "Observed retention, attach, and concentration become decision inputs.",
    duration: 5000,
  },
  {
    id: "gate1",
    label: "Human review gate",
    badge: "Manager",
    icon: "gate",
    subtitle: "Lock the judgment calls before build and audit proceed.",
    question: "Which assumptions should leadership actually authorize?",
    outcome: "A reviewed decision packet becomes the only approved basis downstream.",
    duration: 5600,
  },
  {
    id: "phase1",
    label: "Phase 1 model build",
    badge: "Builder",
    icon: "phase1",
    subtitle: "Assemble a scenario-ready model from approved inputs.",
    question: "How do approved assumptions become a reviewable model, not just a spreadsheet?",
    outcome: "Scenario controls, integrity checks, and outputs are assembled on the locked basis.",
    duration: 5000,
  },
  {
    id: "phase3",
    label: "Phase 3 audit",
    badge: "Adversarial",
    icon: "phase3",
    subtitle: "Run an independent review before leadership sees the package.",
    question: "What still fails when an independent reviewer tries to break the build?",
    outcome: "Release is blocked until the auditor clears the final package.",
    duration: 4800,
  },
  {
    id: "output",
    label: "Leadership-ready package",
    badge: "Final",
    icon: "output",
    subtitle: "Deliver the answer, the evidence, and the approval record together.",
    question: "What does leadership actually receive at the end of the workflow?",
    outcome: "A calibrated recommendation with evidence, approvals, and audit status attached.",
    duration: 6200,
  },
];

export const OVERVIEW_BANDS = [
  { label: "Intake", x: 24, y: 54, width: 180, height: 322 },
  { label: "Orchestrate", x: 222, y: 54, width: 194, height: 322 },
  { label: "Challenge", x: 438, y: 54, width: 230, height: 322 },
  { label: "Approve", x: 694, y: 54, width: 170, height: 322 },
  { label: "Build and audit", x: 884, y: 54, width: 236, height: 322 },
  { label: "Deliver", x: 1140, y: 54, width: 116, height: 322 },
];

export const AGENT_CHAIN_NODES = [
  {
    id: "intake",
    label: "Deal intake",
    role: "Input packet",
    detail:
      "Seller model, customer data, and management framing enter one governed packet instead of being repackaged in email or chat.",
    owner: "Data room intake",
    next: "Planner session",
    value: "Leadership begins from source materials with lineage preserved.",
    x: 114,
    y: 228,
  },
  {
    id: "planner",
    label: "Planner",
    role: "Router",
    detail:
      "The planner classifies the deal, chooses the right specialist tracks, and keeps the orchestration spine stable across the review.",
    owner: "Orchestrator",
    next: "Phase 0 and Phase 0.5",
    value: "Specialists stay coordinated because routing logic is explicit and repeatable.",
    x: 320,
    y: 228,
  },
  {
    id: "phase0",
    label: "Phase 0",
    role: "Auditor",
    detail:
      "The workbook is interrogated before modeling so weak seller logic is exposed before it can contaminate the build.",
    owner: "Auditor agent",
    next: "Human review gate",
    value: "Contradictions are surfaced early enough to change the decision basis.",
    x: 558,
    y: 126,
  },
  {
    id: "phase05",
    label: "Phase 0.5",
    role: "Analyst",
    detail:
      "Customer-level evidence is turned into calibrated assumptions so the build is anchored in observed behavior rather than narrative claims.",
    owner: "Cube analyst",
    next: "Human review gate",
    value: "Evidence becomes decision-quality input, not appendix detail.",
    x: 558,
    y: 330,
  },
  {
    id: "gate",
    label: "Human gate",
    role: "Approval",
    detail:
      "Judgment calls are locked here. Builder and auditor inherit the same reviewed decision packet, not a moving target.",
    owner: "Corp Dev manager",
    next: "Builder and audit",
    value: "Human judgment is preserved as an explicit control point.",
    x: 778,
    y: 228,
  },
  {
    id: "phase1",
    label: "Phase 1",
    role: "Builder",
    detail:
      "The model is assembled from approved drivers, visible scenario logic, and integrity checks designed for review.",
    owner: "Builder agent",
    next: "Leadership package",
    value: "The model is reviewable because the basis is locked and traceable.",
    x: 1020,
    y: 144,
  },
  {
    id: "phase3",
    label: "Phase 3",
    role: "Adversarial",
    detail:
      "The build is challenged independently so live issues are caught before leadership sees the output.",
    owner: "Audit agent",
    next: "Leadership package",
    value: "Trust comes from an audit that can block release, not from the builder self-certifying.",
    x: 1020,
    y: 312,
  },
  {
    id: "output",
    label: "Leadership package",
    role: "Deliverable",
    detail:
      "The final packet carries the answer, the evidence, the approvals, and the audit trail together.",
    owner: "Decision packet",
    next: "Leadership review",
    value: "Leadership sees a recommendation with the governance record attached.",
    x: 1198,
    y: 228,
  },
];

export const AGENT_CHAIN_EDGES = [
  { from: "intake", to: "planner", label: "classify" },
  { from: "planner", to: "phase0", label: "challenge" },
  { from: "planner", to: "phase05", label: "calibrate" },
  { from: "phase0", to: "gate", label: "findings" },
  { from: "phase05", to: "gate", label: "evidence" },
  { from: "gate", to: "phase1", label: "approved basis" },
  { from: "gate", to: "phase3", label: "same basis" },
  { from: "phase1", to: "output", label: "build" },
  { from: "phase3", to: "output", label: "audit" },
];

export const SYNTHETIC_REVENUE_CHART = {
  labels: ["FY24A", "FY25A", "FY26E", "FY27E", "FY28E"],
  series: [
    { key: "seller", label: "Seller revenue", color: "#6B6C72", values: [42, 58, 79, 112, 148] },
    { key: "net", label: "Adjusted net revenue", color: "#236CFF", values: [31, 46, 63, 92, 128] },
    { key: "gp", label: "Gross profit", color: "#7FD000", values: [18, 27, 39, 61, 88] },
  ],
};

export const SYNTHETIC_ATTACH_CHART = {
  labels: ["SMB", "Mid-market", "Enterprise"],
  series: [
    { key: "seller", label: "Seller assumption", color: "#CDD5E0", values: [100, 100, 100] },
    { key: "observed", label: "Observed attach", color: "#236CFF", values: [14, 23, 37] },
  ],
};

export const SYNTHETIC_EBITDA_CHART = {
  labels: ["FY24A", "FY25A", "FY26E", "FY27E", "FY28E"],
  actual: [-18, -11, null, null, null],
  forecast: [null, null, 6, 28, 54],
  margin: [-22, -9, 5, 16, 24],
};

export const SYNTHETIC_RULE40_CHART = {
  labels: ["FY24A", "FY25A", "FY26E", "FY27E", "FY28E"],
  values: [41, 57, 72, 86, 94],
};

# model-agent

**A multi-agent framework for building investment-banking-grade acquisition models using AI.**

---

## The Problem

Corporate Development teams rely on manual Excel workflows that take weeks to build a single acquisition model. The seller's advisor sends a forecast model, and the acquirer's team must interrogate it, build their own layer on top (synergies, integration costs, DCF), audit everything, and deliver a CEO-ready package — all under deal-speed timelines.

AI can do the mechanical work, but only if you separate *thinking* from *building* from *auditing*. Mixing these cognitive modes in a single session produces models that trust seller assumptions they should question, or audit their own work without adversarial rigor.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Corp Dev Manager                      │
│              (human-in-the-loop at every gate)           │
└────────────┬──────────────┬──────────────┬──────────────┘
             │              │              │
      ┌──────▼──────┐ ┌────▼─────┐ ┌──────▼──────┐
      │   Planner   │ │ Builder  │ │   Auditor   │
      │  (Phase 0)  │ │(Phase 1) │ │  (Phase 3)  │
      │  Questions  │ │Constructs│ │Finds faults │
      │  everything │ │the model │ │adversarially│
      └─────────────┘ └──────────┘ └─────────────┘
```

**Three cognitive modes. Separate sessions. Human as router.**

- **Phase 0 — Interrogation** (Auditor mode): Structural mapping, assumption deep dive, risk register. Self-contained — does not need the Model Spec.
- **Phase 0.5 — Customer Cube Analysis** (conditional): Segmentation, retention curves, unit economics derivation from raw customer data.
- **Phase 1 — Acquirer Layer Build** (Builder mode): Control_Toggle → Synergy_Waterfall → Integration_Costs → EVP_PL → DCF. Full acquisition model.
- **Phase 2 — Charting & IC Deck** (planned): Chart PNGs + PPTX assembly.
- **Phase 3 — Audit & Delivery** (Adversarial mode): Two-tier audit — continuous (every iteration) + terminal (formula, structural, calibration, narrative).

## What It Produces

From seller data + deal thesis, the system builds:

- **Full acquisition model** (Excel): Dynamic_Time, Control_Toggle, Calibration, Revenue Engine, Synergy_Waterfall, Integration_Costs, Detailed_PL, BU Impact output, DCF, UE Dashboard
- **Risk register** with deal-specific flags
- **Numbered handoff docs** carrying context between phases
- **Audit trail** with formula verification and structural checks

## Key Design Principles

| Principle | Why It Matters |
|-----------|---------------|
| **Cognitive mode separation** | Builder agents trust; auditor agents question. Never mix in one session. |
| **Locked decisions** | 66+ design decisions with provenance, rationale, and lesson-learned. Prevents regression. |
| **Numbered handoffs** | Context travels between sessions via structured docs, not memory. |
| **Read-only audit** | Phase 3 never edits the model — it flags issues for the human to resolve. |
| **Human-in-the-loop** | Every phase gate requires Corp Dev Manager approval. Agents cannot self-approve. |

## Deal Archetypes

The framework handles targets across economic archetypes:

| Archetype | Depth | Notes |
|-----------|-------|-------|
| SaaS / Subscription | Deep | Full synergy waterfall, retention modeling, cross-sell engine |
| Payments / Interchange | Deep | Take rate modeling, TPV-based revenue, multi-product attach |
| Deposits / Banking | Deep | NIM modeling, balance-based revenue, regulatory considerations |
| Lending / Credit | Starter | Extensible — contributions welcome |
| Marketplace / Platform | Starter | Extensible — contributions welcome |
| Ad / Lead-Gen | Starter | Extensible — contributions welcome |

A single target can span multiple archetypes. The Planner identifies which apply during deal intake.

## Getting Started

```bash
git clone https://github.com/your-org/model-agent.git
cd model-agent
```

See [QUICKSTART.md](QUICKSTART.md) for the step-by-step operational guide.

**Quick validation** (no deal data needed):

```bash
python3 tools/run_synthetic_validation.py
```

This runs the full test suite, synthetic deal flow, Phase 0.5 eval harness, and demo build path.

## Repo Structure

| Path | Purpose |
|------|---------|
| `instructions/` | Dispatch-ready instruction docs for each phase agent |
| `planner_skill/` | Master orchestration skill + reference files |
| `spec/model_spec_v1.md` | Reference architecture — tab structure, conventions, business type modules |
| `tools/` | Python pipeline tools (Phase 0, Phase 0.5, shared utilities) |
| `tests/` | pytest suite — unit tests + generalization holdout set |
| `templates/` | Blank-fillable handoffs, risk registers, dispatch packages |
| `examples/` | Synthetic deal pack for safe workflow rehearsal |

## Stats

- **173+ tests** (unit + generalization holdout)
- **66 locked decisions** with provenance
- **6 economic archetypes** (3 deep, 3 starter)
- Battle-tested on real deal workflows

## Setup

Works with **Claude Code**, **Cursor**, or **Claude.ai** (via zip upload). See [QUICKSTART.md](QUICKSTART.md) for setup instructions per tool.

## Contributing

The framework gets stronger with every deal and every piece of input:

- **Point me to great models** — especially Lending, Marketplace, and Ad/Lead-Gen archetypes
- **Share domain knowledge** — each archetype has its own modeling patterns
- **Flag what's missing** — see [How to Give Feedback](wiki/How-to-Give-Feedback.md)

## License

[BSL 1.1](LICENSE) — free for non-production use. Commercial use requires a separate license. Converts to Apache 2.0 after 3 years.

## Version

Current: **v1.3.23** (2026-03-30). See [CHANGELOG.md](CHANGELOG.md) for full history.

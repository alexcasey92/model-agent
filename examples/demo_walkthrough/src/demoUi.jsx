import { AGENT_CHAIN_EDGES, AGENT_CHAIN_NODES, OVERVIEW_BANDS } from "./demoContent";

function iconPath(name) {
  switch (name) {
    case "overview":
      return (
        <>
          <circle cx="5.5" cy="12" r="2" />
          <circle cx="12" cy="6" r="2" />
          <circle cx="12" cy="18" r="2" />
          <circle cx="18.5" cy="12" r="2" />
          <path d="M7.5 12h9" />
          <path d="M12 8v8" />
        </>
      );
    case "deal":
      return (
        <>
          <path d="M3.5 7.5a2 2 0 0 1 2-2h4l2 2H18.5a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z" />
          <path d="M3.5 10.5h17" />
        </>
      );
    case "planner":
      return (
        <>
          <path d="M4 6.5h8a3 3 0 0 1 3 3v8" />
          <path d="M7.5 17.5H4v-3.5" />
          <path d="M20 17.5h-8a3 3 0 0 1-3-3v-8" />
          <path d="M16.5 6.5H20V10" />
        </>
      );
    case "phase0":
      return (
        <>
          <path d="M12 3.5 18.5 6v5.7c0 4.2-2.7 7.7-6.5 8.8-3.8-1.1-6.5-4.6-6.5-8.8V6z" />
          <path d="m9.5 10.5 2 2 3-4" />
        </>
      );
    case "phase05":
      return (
        <>
          <path d="M5 18.5V10.5" />
          <path d="M10 18.5V6.5" />
          <path d="M15 18.5v-4" />
          <path d="M20 18.5V8.5" />
          <path d="M3.5 18.5h18" />
        </>
      );
    case "gate":
      return (
        <>
          <path d="M7.5 20.5v-4a2.5 2.5 0 0 1 5 0v4" />
          <circle cx="12" cy="8.5" r="3.5" />
          <path d="m16.5 14.5 1.8 1.8 3.2-3.6" />
        </>
      );
    case "phase1":
      return (
        <>
          <rect x="4" y="4.5" width="16" height="15" rx="2" />
          <path d="M4 9.5h16" />
          <path d="M8 9.5v10" />
          <path d="M12 9.5v10" />
          <path d="M16 9.5v10" />
        </>
      );
    case "phase3":
      return (
        <>
          <path d="M12 3.5 18.5 6v5.7c0 4.2-2.7 7.7-6.5 8.8-3.8-1.1-6.5-4.6-6.5-8.8V6z" />
          <path d="M14.5 13.5 17.5 16.5" />
          <circle cx="11" cy="11" r="2.5" />
        </>
      );
    case "output":
      return (
        <>
          <path d="M8 4.5h6l4 4v11a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2z" />
          <path d="M14 4.5v4h4" />
          <path d="m9.5 15 1.8 1.8 4.2-4.6" />
        </>
      );
    default:
      return null;
  }
}

export function PhaseIcon({ name, active = false }) {
  return (
    <div className={`iwf-icon-wrap${active ? " is-active" : ""}`}>
      <svg
        viewBox="0 0 24 24"
        className="iwf-icon"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        {iconPath(name)}
      </svg>
    </div>
  );
}

export function Reveal({ elapsed, delay = 0, children, className = "" }) {
  const visible = elapsed >= delay;
  return <div className={`iwf-reveal ${visible ? "is-visible" : ""} ${className}`.trim()}>{children}</div>;
}

export function ChartCard({ elapsed, delay = 0, eyebrow, title, insight, caption, children }) {
  return (
    <Reveal elapsed={elapsed} delay={delay}>
      <section className="iwf-card iwf-card-chart">
        <div className="iwf-chart-header">
          <div className="iwf-chart-headings">
            <div className="iwf-section-title">{eyebrow}</div>
            <div className="iwf-chart-title">{title}</div>
          </div>
          {insight ? <div className="iwf-chart-insight">{insight}</div> : null}
        </div>
        <div className="iwf-chart-frame">{children}</div>
        <p className="iwf-chart-caption">{caption}</p>
      </section>
    </Reveal>
  );
}

export function AgentChainDiagram({ activeNodeId, onNodeEnter, onNodeLeave }) {
  const nodeLookup = Object.fromEntries(AGENT_CHAIN_NODES.map((node) => [node.id, node]));

  const edgePath = (from, to) => {
    const start = nodeLookup[from];
    const end = nodeLookup[to];
    const dx = (end.x - start.x) * 0.5;
    return `M ${start.x} ${start.y} C ${start.x + dx} ${start.y}, ${end.x - dx} ${end.y}, ${end.x} ${end.y}`;
  };

  return (
    <svg viewBox="0 0 1280 430" className="iwf-overview-svg" role="img" aria-label="Governed workflow overview">
      <defs>
        <linearGradient id="iwfEdge" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#BFD0F5" />
          <stop offset="100%" stopColor="#236CFF" />
        </linearGradient>
      </defs>

      {OVERVIEW_BANDS.map((band) => (
        <g key={band.label}>
          <rect x={band.x} y={band.y} width={band.width} height={band.height} rx="28" className="iwf-overview-band" />
          <text x={band.x + 18} y={band.y + 28} className="iwf-overview-band-label">
            {band.label}
          </text>
        </g>
      ))}

      {AGENT_CHAIN_EDGES.map((edge) => {
        const active = edge.from === activeNodeId || edge.to === activeNodeId;
        const from = nodeLookup[edge.from];
        const to = nodeLookup[edge.to];
        const labelX = (from.x + to.x) / 2;
        const labelY = (from.y + to.y) / 2 - (from.y === to.y ? 18 : 10);

        return (
          <g key={`${edge.from}-${edge.to}`}>
            <path d={edgePath(edge.from, edge.to)} className={`iwf-overview-edge${active ? " is-active" : ""}`} />
            <text x={labelX} y={labelY} textAnchor="middle" className={`iwf-overview-edge-label${active ? " is-active" : ""}`}>
              {edge.label}
            </text>
          </g>
        );
      })}

      {AGENT_CHAIN_NODES.map((node) => {
        const active = node.id === activeNodeId;
        const width = node.id === "output" ? 186 : 170;
        const height = 82;
        return (
          <g
            key={node.id}
            transform={`translate(${node.x - width / 2} ${node.y - height / 2})`}
            className={`iwf-overview-node${active ? " is-active" : ""}`}
            onMouseEnter={() => onNodeEnter(node.id)}
            onMouseLeave={onNodeLeave}
            onFocus={() => onNodeEnter(node.id)}
            onBlur={onNodeLeave}
            tabIndex={0}
          >
            <rect width={width} height={height} rx="24" className="iwf-overview-node-card" />
            <text x="18" y="30" className="iwf-overview-node-role">
              {node.role}
            </text>
            <text x="18" y="56" className="iwf-overview-node-label">
              {node.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

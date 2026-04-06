import { useEffect, useRef, useState } from "react";
import { DEFAULT_PHASE_DURATION, LOOP_DELAY, PHASES } from "./demoContent";
import { SCREENS } from "./demoScreens";
import { PhaseIcon } from "./demoUi";
import "./acquirerWorkflowDemo.css";

function getPhaseDuration(index) {
  return PHASES[index]?.duration ?? DEFAULT_PHASE_DURATION;
}

function calculateOverallProgress(step, elapsed) {
  const totalDuration = PHASES.reduce((sum, phase) => sum + getPhaseDuration(PHASES.indexOf(phase)), 0);
  const elapsedBefore = PHASES.slice(0, step).reduce((sum, phase) => sum + phase.duration, 0);
  const currentElapsed = Math.min(elapsed, getPhaseDuration(step));
  return Math.min(100, ((elapsedBefore + currentElapsed) / totalDuration) * 100);
}

export default function AcquirerWorkflowDemo() {
  const [step, setStep] = useState(0);
  const [phaseElapsed, setPhaseElapsed] = useState(0);
  const [isPlaying, setIsPlaying] = useState(true);
  const [loop, setLoop] = useState(true);
  const [phaseRenderKey, setPhaseRenderKey] = useState(0);
  const rafRef = useRef(0);
  const timeoutRef = useRef(0);
  const phaseStartRef = useRef(Date.now());

  const activePhase = PHASES[step];
  const ActiveScreen = SCREENS[activePhase.id];
  const phaseDuration = getPhaseDuration(step);
  const phaseProgress = Math.min(100, (phaseElapsed / phaseDuration) * 100);
  const overallProgress = calculateOverallProgress(step, phaseElapsed);

  const clearPlaybackTimers = () => {
    window.cancelAnimationFrame(rafRef.current);
    window.clearTimeout(timeoutRef.current);
  };

  const refreshPhase = () => {
    setPhaseRenderKey((current) => current + 1);
  };

  const selectStep = (targetStep, autoplay = false) => {
    clearPlaybackTimers();
    phaseStartRef.current = Date.now();
    setStep(targetStep);
    setPhaseElapsed(0);
    setIsPlaying(autoplay);
    refreshPhase();
  };

  const pausePlayback = () => {
    clearPlaybackTimers();
    setIsPlaying(false);
  };

  const playPlayback = () => {
    clearPlaybackTimers();
    phaseStartRef.current = Date.now() - phaseElapsed;
    setIsPlaying(true);
  };

  const restartCurrentPhase = () => {
    clearPlaybackTimers();
    phaseStartRef.current = Date.now();
    setPhaseElapsed(0);
    setIsPlaying(false);
    refreshPhase();
  };

  const stepRelative = (direction) => {
    const nextStep = Math.min(PHASES.length - 1, Math.max(0, step + direction));
    selectStep(nextStep, false);
  };

  useEffect(() => {
    if (!isPlaying) {
      return undefined;
    }

    const tick = () => {
      const elapsed = Date.now() - phaseStartRef.current;
      setPhaseElapsed(elapsed);

      if (elapsed >= phaseDuration) {
        const nextStep = step + 1;
        if (nextStep < PHASES.length) {
          phaseStartRef.current = Date.now();
          setStep(nextStep);
          setPhaseElapsed(0);
          refreshPhase();
        } else if (loop) {
          clearPlaybackTimers();
          setIsPlaying(false);
          timeoutRef.current = window.setTimeout(() => {
            phaseStartRef.current = Date.now();
            setStep(0);
            setPhaseElapsed(0);
            setIsPlaying(true);
            refreshPhase();
          }, LOOP_DELAY);
        } else {
          clearPlaybackTimers();
          setIsPlaying(false);
          setPhaseElapsed(phaseDuration);
        }
        return;
      }

      rafRef.current = window.requestAnimationFrame(tick);
    };

    rafRef.current = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(rafRef.current);
  }, [isPlaying, loop, phaseDuration, step]);

  useEffect(() => {
    const handleKeyDown = (event) => {
      const target = event.target;
      if (target instanceof HTMLElement && target.closest("input, button, textarea, select")) {
        return;
      }

      if (event.code === "Space") {
        event.preventDefault();
        if (isPlaying) {
          pausePlayback();
        } else {
          playPlayback();
        }
        return;
      }

      if (event.key === "ArrowRight") {
        event.preventDefault();
        stepRelative(1);
        return;
      }

      if (event.key === "ArrowLeft") {
        event.preventDefault();
        stepRelative(-1);
        return;
      }

      if (event.key.toLowerCase() === "r") {
        event.preventDefault();
        restartCurrentPhase();
        return;
      }

      if (event.key.toLowerCase() === "o") {
        event.preventDefault();
        selectStep(0, false);
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isPlaying, step, phaseElapsed]);

  useEffect(() => () => clearPlaybackTimers(), []);

  return (
    <div className="iwf-shell">
      <header className="iwf-header">
        <div>
          <div className="iwf-brand-row">
            <span className="iwf-brand-dot" />
            <span className="iwf-brand-name">Model workflow demo</span>
          </div>
          <div className="iwf-brand-subtitle">Decision-quality system for Corp Dev and finance leadership</div>
        </div>

        <div className="iwf-controls">
          <button type="button" className="iwf-button iwf-button-primary" onClick={() => (isPlaying ? pausePlayback() : playPlayback())}>
            {isPlaying ? "Pause" : "Play"}
          </button>
          <button type="button" className="iwf-button" onClick={() => selectStep(0, false)}>
            Overview
          </button>
          <button type="button" className={`iwf-button${loop ? " is-selected" : ""}`} onClick={() => setLoop((current) => !current)}>
            {loop ? "Looping" : "Run once"}
          </button>
        </div>
      </header>

      <div className="iwf-body">
        <aside className="iwf-sidebar">
          <div className="iwf-sidebar-header">
            <div className="iwf-eyebrow">Workflow spine</div>
            <div className="iwf-support-copy">
              Each phase answers one leadership question: what changed, what was approved, and what was independently checked.
            </div>
          </div>

          <nav className="iwf-rail">
            {PHASES.map((phase, index) => {
              const active = index === step;
              const complete = step > index;
              const future = step < index;

              return (
                <button
                  key={phase.id}
                  type="button"
                  className={`iwf-rail-item${active ? " is-active" : ""}${complete ? " is-complete" : ""}${future ? " is-future" : ""}`}
                  onClick={() => selectStep(index, false)}
                >
                  <PhaseIcon name={phase.icon} active={active || complete} />
                  <div className="iwf-rail-copy">
                    <div className="iwf-rail-topline">
                      <span className="iwf-rail-label">{phase.label}</span>
                      <span className="iwf-chip iwf-chip-muted">{phase.badge}</span>
                    </div>
                    <div className="iwf-rail-subtitle">{phase.subtitle}</div>
                  </div>
                </button>
              );
            })}
          </nav>

          <div className="iwf-context-card">
            <div className="iwf-section-title">Leadership lens</div>
            <div className="iwf-context-question">{activePhase.question}</div>
            <div className="iwf-context-answer">{activePhase.outcome}</div>
          </div>

          <div className="iwf-progress-card">
            <div className="iwf-progress-row">
              <span>Progress</span>
              <span>{Math.round(overallProgress)}%</span>
            </div>
            <div className="iwf-progress-track">
              <div className="iwf-progress-fill" style={{ width: `${overallProgress}%` }} />
            </div>
            <div className="iwf-progress-note">
              Stage {step + 1} of {PHASES.length}
            </div>
          </div>
        </aside>

        <main className="iwf-main">
          <div key={`${activePhase.id}-${phaseRenderKey}`} className="iwf-phase-shell">
            <section className="iwf-phase-banner">
              <div>
                <div className="iwf-eyebrow">Current phase</div>
                <div className="iwf-phase-heading">
                  <PhaseIcon name={activePhase.icon} active />
                  <div>
                    <h1>{activePhase.label}</h1>
                    <p>{activePhase.subtitle}</p>
                  </div>
                </div>
                <div className="iwf-phase-tag-row">
                  <span className="iwf-chip">Stage {step + 1}</span>
                  <span className="iwf-chip iwf-chip-muted">{activePhase.badge}</span>
                </div>
              </div>

              <div className="iwf-phase-progress">
                <div className="iwf-progress-row">
                  <span>Phase progress</span>
                  <span className="iwf-phase-progress-label">{Math.round(phaseProgress)}%</span>
                </div>
                <div className="iwf-progress-track">
                  <div className="iwf-progress-fill" style={{ width: `${phaseProgress}%` }} />
                </div>
              </div>
            </section>

            <section className="iwf-scrubber-card">
              <div className="iwf-scrubber-top">
                <div>
                  <div className="iwf-section-title">Presenter controls</div>
                  <div className="iwf-support-copy">
                    Pause anywhere, restart the current phase, or jump directly to a moment during a live walkthrough.
                  </div>
                </div>
                <div className="iwf-keyboard-hints">Space play/pause · ← → step · R restart phase · O overview</div>
              </div>

              <div className="iwf-scrubber-controls">
                <button type="button" className="iwf-button" onClick={() => stepRelative(-1)} disabled={step <= 0}>
                  Previous
                </button>
                <button type="button" className="iwf-button" onClick={restartCurrentPhase}>
                  Restart phase
                </button>
                <input
                  type="range"
                  min="0"
                  max={PHASES.length - 1}
                  step="1"
                  value={step}
                  className="iwf-scrubber-range"
                  onChange={(event) => selectStep(Number(event.target.value), false)}
                />
                <button type="button" className="iwf-button" onClick={() => stepRelative(1)} disabled={step >= PHASES.length - 1}>
                  Next
                </button>
              </div>

              <div className="iwf-jump-list">
                {PHASES.map((phase, index) => (
                  <button
                    key={phase.id}
                    type="button"
                    className={`iwf-jump-pill${index === step ? " is-active" : ""}`}
                    onClick={() => selectStep(index, false)}
                  >
                    {index + 1}. {phase.badge}
                  </button>
                ))}
              </div>
            </section>

            <section className="iwf-main-content">
              <ActiveScreen elapsed={phaseElapsed} />
            </section>
          </div>
        </main>
      </div>
    </div>
  );
}

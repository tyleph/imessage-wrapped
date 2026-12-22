import { useEffect, useState, useMemo, useRef } from "react";
import { motion, useReducedMotion } from "motion/react";
import type { Actions } from "./api";
import { StoryVisual, Starburst } from "./StoryVisual";
import { StoryProgress } from "./StoryProgress";
import { stories } from "./stories";
export function Story({
  d,
  share,
  replay,
  exit,
  blocked,
}: Actions & { exit: () => void; blocked: boolean }) {
  const slides = useMemo(() => stories(d), [d]);
  const [i, setIndex] = useState(0),
    [answers, setAnswers] = useState<Record<number, string>>({}),
    [skipped, setSkipped] = useState(false),
    [paused, setPaused] = useState(false),
    [held, setHeld] = useState(false);
  const s = slides[i],
    last = i === slides.length - 1,
    answer = answers[i],
    asking = !!s.quiz && !answer && !skipped,
    reduce = useReducedMotion();
  const down = useRef(0);
  const panel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    panel.current?.focus();
  }, [i, asking]);
  function restart() {
    setAnswers({});
    move(0);
  }
  function advance() {
    if (asking) setSkipped(true);
    else move(i + 1);
  }
  function move(n: number) {
    if (n >= slides.length) return exit();
    setIndex(Math.max(0, n));
    setSkipped(false);
    setHeld(false);
    setPaused(false);
  }
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (blocked) return;
      if (e.key === "Escape") exit();
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") e.preventDefault();
      if (e.key === "ArrowLeft") move(i - 1);
      if (e.key === "ArrowRight") advance();
      if (e.code === "Space" && !(e.target instanceof HTMLButtonElement)) {
        e.preventDefault();
        setPaused((x) => !x);
      }
    }
    function hide() {
      if (document.hidden) setPaused(true);
    }
    document.addEventListener("keydown", key);
    document.addEventListener("visibilitychange", hide);
    return () => {
      document.removeEventListener("keydown", key);
      document.removeEventListener("visibilitychange", hide);
    };
  });
  const attempts = Object.keys(answers).length;
  const correct = slides.filter(
    (slide, index) => answers[index] === slide.value,
  ).length;
  return (
    <div className="veil">
      <div
        className="story"
        data-ai={s.ai}
        ref={panel}
        tabIndex={-1}
        role="dialog"
        aria-label="Wrapped"
        style={{
          background: ["#5134d9", "#1262c6", "#b12865", "#166351"][
            Math.floor(i / 4) % 4
          ],
        }}
      >
        {!reduce && (last || answer === s.value) && <Starburst />}
        <StoryProgress
          key={i}
          index={i}
          count={slides.length}
          paused={asking || paused || held || blocked}
          duration={s.ai ? Math.max(8000, s.caption.length * 42) : 8000}
          onComplete={advance}
        />
        <div className="flex items-center justify-between">
          <b>Left on Read　{d.year}</b>
          {!asking && !last && (
            <button onClick={() => setPaused(!paused)}>
              {paused ? "Resume" : "Pause"}
            </button>
          )}
          <button onClick={exit}>Close ×</button>
        </div>
        <motion.div
          className="frame"
          aria-live="polite"
          key={i + "-" + asking}
          initial={reduce ? false : { opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          onPointerDown={(e) => {
            if (asking || e.target instanceof HTMLButtonElement) return;
            down.current = Date.now();
            setHeld(true);
            e.currentTarget.setPointerCapture(e.pointerId);
          }}
          onPointerCancel={() => setHeld(false)}
          onPointerUp={(e) => {
            setHeld(false);
            if (
              asking ||
              e.target instanceof HTMLButtonElement ||
              Date.now() - down.current > 320
            )
              return;
            const r = e.currentTarget.getBoundingClientRect();
            move(i + (e.clientX - r.left < r.width * 0.36 ? -1 : 1));
          }}
        >
          <h2>{s.title}</h2>
          {asking && s.quiz ? (
            <div className="choices">
              {s.quiz.map((x) => (
                <button
                  key={x}
                  onClick={() => setAnswers((prev) => ({ ...prev, [i]: x }))}
                >
                  {x}
                </button>
              ))}
              <button onClick={advance}>Skip to reveal</button>
            </div>
          ) : (
            <>
              {answer && (
                <span role="status" className="quiz-feedback">
                  {answer === s.value
                    ? "You called it!"
                    : "Good guess. Here’s the answer."}
                </span>
              )}
              {(s.visual !== "emoji" || d.emoji.length < 2) && (
                <strong>{s.value}</strong>
              )}
              {s.visual && s.visual !== "split" && (
                <StoryVisual visual={s.visual} d={d} />
              )}
              {s.name && s.name !== s.value && <h3>{s.name}</h3>}
              <p>{s.caption}</p>
              {s.visual === "split" && <StoryVisual visual={s.visual} d={d} />}
              {last && (
                <>
                  {attempts > 0 && (
                    <div className="quiz-feedback">
                      ✦ {correct} of {attempts} correct
                    </div>
                  )}
                  <button className="primary" onClick={restart}>
                    Play again
                  </button>
                </>
              )}
              {s.clip && (
                <button
                  className="primary"
                  onClick={() => {
                    setPaused(true);
                    replay(s.clip!, s.name!, s.focus);
                  }}
                >
                  ▶ Replay moment
                </button>
              )}
            </>
          )}
        </motion.div>
        <div className="flex justify-between">
          <button onClick={() => move(i - 1)} disabled={!i}>
            ‹ Back
          </button>
          {!asking && !s.ai && (
            <button
              onClick={() => {
                setPaused(true);
                share(s);
              }}
            >
              Share
            </button>
          )}
          <button onClick={advance}>{last ? "Done" : "Next ›"}</button>
        </div>
      </div>
    </div>
  );
}

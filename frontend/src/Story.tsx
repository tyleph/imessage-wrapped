import React, { useEffect, useState, useMemo, useRef } from "react";
import { motion, useReducedMotion } from "motion/react";
import type { Actions } from "./api";
import { stories } from "./stories";
export function Story({
  d,
  share,
  replay,
  exit,
  blocked,
}: Actions & { exit: () => void; blocked: boolean }) {
  const slides = useMemo(() => stories(d), [d]);
  const [i, set] = useState(0),
    [answer, A] = useState(""),
    [paused, P] = useState(false),
    [held, H] = useState(false),
    [progress, F] = useState(0);
  const s = slides[i],
    last = i === slides.length - 1,
    asking = s.quiz && !answer,
    reduce = useReducedMotion();
  const down = useRef(0);
  const panel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    panel.current?.focus();
  }, []);
  function move(n: number) {
    if (n >= slides.length) return exit();
    set(Math.max(0, n));
    A("");
    P(false);
    F(0);
  }
  useEffect(() => {
    if (asking || paused || held || blocked || last) return;
    const id = setInterval(
      () => F((x) => x + 1),
      s.ai ? Math.max(80, s.caption.length * 0.42) : 80,
    );
    return () => clearInterval(id);
  }, [asking, paused, held, blocked, last, i, s]);
  useEffect(() => {
    if (progress >= 100 && !paused && !blocked) move(i + 1);
  }, [progress, paused, blocked]);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (blocked) return;
      if (e.key === "Escape") exit();
      if (e.key === "ArrowLeft") move(i - 1);
      if (e.key === "ArrowRight") asking ? A(" ") : move(i + 1);
      if (e.code === "Space" && !(e.target instanceof HTMLButtonElement)) {
        e.preventDefault();
        P((x) => !x);
      }
    }
    function hide() {
      if (document.hidden) P(true);
    }
    document.addEventListener("keydown", key);
    document.addEventListener("visibilitychange", hide);
    return () => {
      document.removeEventListener("keydown", key);
      document.removeEventListener("visibilitychange", hide);
    };
  });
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
        <div className="flex gap-1">
          {slides.map((_, j) => (
            <div className="track" key={j}>
              <div
                style={{
                  width: (j < i || last ? 100 : i === j ? progress : 0) + "%",
                }}
              />
            </div>
          ))}
        </div>
        <div className="flex items-center justify-between">
          <b>Left on Read　{d.year}</b>
          {!asking && !last && (
            <button onClick={() => P(!paused)}>
              {paused ? "Resume" : "Pause"}
            </button>
          )}
          <button onClick={exit}>Close ×</button>
        </div>
        <motion.div
          className="frame"
          key={i + answer}
          initial={reduce ? false : { opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          onPointerDown={(e) => {
            if (asking || e.target instanceof HTMLButtonElement) return;
            down.current = Date.now();
            H(true);
            e.currentTarget.setPointerCapture(e.pointerId);
          }}
          onPointerCancel={() => H(false)}
          onPointerUp={(e) => {
            H(false);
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
          {asking ? (
            <div className="choices">
              {s.quiz!.map((x) => (
                <button key={x} onClick={() => A(x)}>
                  {x}
                </button>
              ))}
              <button onClick={() => A(" ")}>Skip to reveal</button>
            </div>
          ) : (
            <>
              {answer.trim() && (
                <span>
                  {answer === s.value
                    ? "You called it!"
                    : "Good guess. Here’s the answer."}
                </span>
              )}
              <strong>{s.value}</strong>
              {s.name && s.name !== s.value && <h3>{s.name}</h3>}
              <p>{s.caption}</p>
              {s.clip && (
                <button
                  className="primary"
                  onClick={() => {
                    P(true);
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
                P(true);
                share(s);
              }}
            >
              Share
            </button>
          )}
          <button onClick={() => (asking ? A(" ") : move(i + 1))}>
            {last ? "Done" : "Next ›"}
          </button>
        </div>
      </div>
    </div>
  );
}

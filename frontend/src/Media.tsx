import React, { useEffect, useState, useRef } from "react";
import { api, type Line, type Card, type Data } from "./api";
export function Modal({
  close,
  children,
}: {
  close: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current!.showModal();
  }, []);
  return (
    <dialog ref={ref} onCancel={close}>
      <button className="float-right" onClick={close}>
        Close ×
      </button>
      {children}
    </dialog>
  );
}
export function Replay({
  d,
  clip,
}: {
  d: Data;
  clip: { key: string; name: string; focus?: number };
}) {
  const [lines, setLines] = useState<Line[]>([]);
  const [error, setError] = useState("");
  const ref = useRef<HTMLDivElement>(null);
  const match = lines.findIndex((line) => line.focus);
  const selected = match >= 0 ? match : clip.focus;
  useEffect(() => {
    let active = true;
    api<Line[]>("years/" + d.year + "/" + d.id + "/replays/" + clip.key)
      .then((rows) => {
        if (active) setLines(rows);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [d.year, d.id, clip.key]);
  useEffect(() => {
    const thread = ref.current;
    const focus = thread?.querySelector<HTMLElement>('[data-focus="true"]');
    if (!thread || !focus) return;
    const offset =
      focus.getBoundingClientRect().top - thread.getBoundingClientRect().top;
    thread.scrollTop +=
      offset - Math.max(0, (thread.clientHeight - focus.offsetHeight) / 2);
  }, [lines, selected]);
  return (
    <>
      <h3>{clip.name}</h3>
      <p>
        {error ||
          (!lines.length ? "Loading…" : lines.length + " messages · private")}
      </p>
      <div ref={ref} className="thread">
        {lines.map((l, j) => (
          <div
            key={j}
            data-focus={selected === j}
            className={l.mine ? "mine" : ""}
          >
            <small>
              {selected === j ? "✦ Moment · " : ""}
              {l.who} · {l.time}
            </small>
            <div>{l.text}</div>
          </div>
        ))}
      </div>
    </>
  );
}
export function Share({ card, year }: { card: Card; year: number }) {
  const [hide, H] = useState(true),
    ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const ctx = ref.current!.getContext("2d")!,
      grad = ctx.createLinearGradient(0, 0, 1080, 1920);
    grad.addColorStop(0, "#2f1ea6");
    grad.addColorStop(0.6, "#7441fc");
    grad.addColorStop(1, "#ff6380");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 1080, 1920);
    ctx.textAlign = "center";
    function draw(text: string, y: number, size: number, color = "#fff") {
      ctx.fillStyle = color;
      ctx.font = "bold " + size + "px Arial";
      ctx.fillText(text, 540, y, 960);
    }
    draw("LEFT ON READ   /   " + year, 150, 45);
    draw(card.title, 660, 68);
    draw(
      hide && card.value === card.name ? "#1" : card.value,
      940,
      196,
      "#c1fb79",
    );
    if (!hide && card.name !== card.value) draw(card.name || "", 1100, 74);
    draw(card.caption, 1250, 54);
    draw("✦", 1710, 135, "#c1fb79");
  }, [hide, card, year]);
  return (
    <>
      <h3>Share preview</h3>
      <canvas ref={ref} width={1080} height={1920} />
      <label className="block my-4">
        <input
          type="checkbox"
          checked={hide}
          onChange={(e) => H(e.target.checked)}
        />{" "}
        Hide names
      </label>
      <button
        className="primary"
        onClick={() => {
          const a = document.createElement("a");
          a.download = "wrapped-" + year + ".png";
          a.href = ref.current!.toDataURL();
          a.click();
        }}
      >
        Save PNG ↓
      </button>
    </>
  );
}
